"""Lifecycle orchestration for persistent Research Atlas jobs."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import time
import uuid
from typing import Any, Callable

from src.pipeline import PipelineResult
from src.utils.errors import (
    DeadlineExceededError,
    OperationCancelledError,
    ValidationError,
)
from src.utils.export import export_report
from web.job_models import (
    ACTIVE_STATUSES,
    DEFAULT_JOB_TIMEOUT_SECONDS,
    RESTRICTED_NETWORK_CODE,
    RESTRICTED_NETWORK_MESSAGE,
    RATE_LIMITED_CODE,
    SOURCE_ACTIVE_STATUSES,
    TERMINAL_STATUSES,
    JobCancelledError,
    JobExecutionContext,
    JobNotFoundError,
    JobRecord,
    JobRetryConflictError,
    JobResultUnavailableError,
    JobTimedOutError,
    SourceProgressState,
    classify_exception,
    error_code_for_message,
    find_source,
    finish_record,
    finish_source,
    utc_now,
    validate_timeout,
)
from web.job_runner import DEFAULT_FETCHERS, PipelineRunner
from web.job_store import DEFAULT_DATA_DIR, JobStore
from web.schemas import SearchRequest
from web.serializers import (
    normalize_result_payload,
    serialize_pipeline_result,
    serialize_retry_snapshot,
)


__all__ = [
    "ACTIVE_STATUSES",
    "DEFAULT_DATA_DIR",
    "DEFAULT_FETCHERS",
    "DEFAULT_JOB_TIMEOUT_SECONDS",
    "JobCancelledError",
    "JobExecutionContext",
    "JobManager",
    "JobNotFoundError",
    "JobRecord",
    "JobRetryConflictError",
    "JobResultUnavailableError",
    "JobStore",
    "JobTimedOutError",
    "PipelineRunner",
    "RESTRICTED_NETWORK_CODE",
    "RESTRICTED_NETWORK_MESSAGE",
    "SOURCE_ACTIVE_STATUSES",
    "SourceProgressState",
    "TERMINAL_STATUSES",
]


class JobManager:
    """Create, persist, recover, cancel, and complete background jobs."""

    def __init__(
        self,
        *,
        data_dir: Path | str | None = None,
        runner: Callable[[JobExecutionContext], PipelineResult] | None = None,
        max_workers: int = 2,
        default_timeout_seconds: float = DEFAULT_JOB_TIMEOUT_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        retention_days: float | None = 30.0,
        max_records: int = 100,
    ) -> None:
        self.store = JobStore(data_dir)
        self.data_dir = self.store.data_dir
        self.runner = runner or PipelineRunner()
        self.default_timeout_seconds = validate_timeout(
            default_timeout_seconds
        )
        if (
            retention_days is not None
            and (
                isinstance(retention_days, bool)
                or float(retention_days) < 0
            )
        ):
            raise ValidationError("retention_days 必须是非负数或 None")
        if isinstance(max_records, bool) or int(max_records) < 0:
            raise ValidationError("max_records 必须是非负整数")
        self.retention_days = (
            None if retention_days is None else float(retention_days)
        )
        self.max_records = int(max_records)
        self._clock = clock
        self._lock = threading.RLock()
        self._started = False
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, int(max_workers)),
            thread_name_prefix="web-job",
        )

    def start(self) -> None:
        """Run explicit startup recovery and retention cleanup once."""
        with self._lock:
            if self._started:
                return
            self._recover_interrupted_jobs()
            self.store.cleanup_orphaned_results()
            self.store.cleanup_retention(
                retention_days=self.retention_days,
                max_records=self.max_records,
            )
            self._started = True

    def create_search(self, request: SearchRequest) -> JobRecord:
        self.start()
        if not isinstance(request, SearchRequest):
            raise ValidationError("request 必须是 SearchRequest")
        timeout = (
            self.default_timeout_seconds
            if request.timeout_seconds is None
            else validate_timeout(request.timeout_seconds)
        )
        record = self._new_record(
            topic=request.topic,
            start_year=request.start_year,
            end_year=request.end_year,
            sources=request.sources,
            limit_per_source=request.limit_per_source,
            timeout_seconds=timeout,
            force_refresh=request.force_refresh,
            include_references=request.include_references,
            include_low_quality=request.include_low_quality,
            is_demo=False,
        )
        api_key = (
            request.semantic_scholar_api_key.get_secret_value()
            if request.semantic_scholar_api_key is not None
            else None
        )
        with self._lock:
            self._save_record(record)
            self._executor.submit(
                self._execute_job,
                record.job_id,
                api_key,
            )
        return record

    def create_demo(self) -> JobRecord:
        self.start()
        record = self._new_record(
            topic="observability resilience security",
            start_year=2023,
            end_year=2024,
            sources=["crossref", "openalex", "semantic_scholar", "arxiv"],
            limit_per_source=20,
            timeout_seconds=self.default_timeout_seconds,
            force_refresh=False,
            include_references=False,
            include_low_quality=False,
            is_demo=True,
        )
        with self._lock:
            self._save_record(record)
            self._executor.submit(self._execute_demo, record.job_id)
        return record

    def retry_failed(self, job_id: str) -> JobRecord:
        """Create a child job that retries only sources that failed."""
        self.start()
        with self._lock:
            parent = self._load_record(job_id)
            if not parent.is_terminal:
                raise JobRetryConflictError(
                    "父任务尚未结束，暂时不能重试失败来源",
                    code="parent_not_terminal",
                )
            retry_sources = [
                source.source
                for source in parent.sources
                if source.status == "failed"
            ]
            if not retry_sources:
                raise JobRetryConflictError(
                    "当前任务没有可重试的失败来源",
                )
            snapshot = self._load_retry_snapshot(parent)
            if snapshot is None:
                raise JobRetryConflictError(
                    "父任务完整快照不可用，不能安全合并剩余来源，请重新检索",
                    code="retry_snapshot_unavailable",
                )
            record = self._new_record(
                topic=parent.topic,
                start_year=parent.start_year,
                end_year=parent.end_year,
                sources=retry_sources,
                limit_per_source=parent.limit_per_source,
                timeout_seconds=parent.timeout_seconds,
                force_refresh=parent.force_refresh,
                include_references=parent.include_references,
                include_low_quality=parent.include_low_quality,
                is_demo=parent.is_demo,
            )
            record.parent_job_id = parent.job_id
            record.retry_sources = list(retry_sources)
            self._save_record(record)
            self._executor.submit(
                self._execute_retry,
                record.job_id,
                snapshot,
            )
            return record

    def get_job(self, job_id: str) -> JobRecord:
        with self._lock:
            return self._load_record(job_id)

    def get_result(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._load_record(job_id)
            if record.status not in {"completed", "partial"}:
                return None
            payload = self.store.read_result(record)
            return (
                None
                if payload is None
                else normalize_result_payload(payload)
            )

    def get_report(self, job_id: str, format_name: str) -> Path:
        normalized = format_name.strip().casefold()
        if normalized not in {"md", "csv"}:
            raise ValidationError("报告格式仅支持 md 或 csv")
        with self._lock:
            record = self._load_record(job_id)
            if record.status not in {"completed", "partial"}:
                raise JobResultUnavailableError("任务未成功完成，无法下载报告")
            path = record.reports.get(normalized)
            if path is None or not path.exists():
                raise JobResultUnavailableError("报告文件尚未生成")
            return path

    def cancel(self, job_id: str) -> JobRecord:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return record
            record.status = "cancelled"
            record.current_stage = "cancelled"
            record.progress = max(record.progress, 1)
            finish_record(record)
            for source in record.sources:
                if source.status in SOURCE_ACTIVE_STATUSES:
                    finish_source(source, "cancelled")
            record.errors.append(
                {
                    "code": "cancelled",
                    "message": "任务已由用户取消",
                }
            )
            self._save_record(record)
            return record

    def wait(self, job_id: str, timeout: float = 30.0) -> JobRecord:
        deadline = time.monotonic() + max(0.0, float(timeout))
        while True:
            record = self.get_job(job_id)
            if record.is_terminal:
                return record
            if time.monotonic() >= deadline:
                return record
            time.sleep(0.01)

    def shutdown(self, wait: bool = True) -> None:
        self._executor.shutdown(wait=wait, cancel_futures=True)
        self._started = False

    def _new_record(
        self,
        *,
        topic: str,
        start_year: int,
        end_year: int,
        sources: list[str],
        limit_per_source: int,
        timeout_seconds: float,
        force_refresh: bool,
        include_references: bool,
        include_low_quality: bool,
        is_demo: bool,
    ) -> JobRecord:
        return JobRecord(
            job_id=uuid.uuid4().hex,
            status="queued",
            progress=0,
            current_stage="queued",
            topic=topic,
            start_year=start_year,
            end_year=end_year,
            sources=[
                SourceProgressState(source=source)
                for source in sources
            ],
            limit_per_source=limit_per_source,
            timeout_seconds=timeout_seconds,
            force_refresh=force_refresh,
            include_references=include_references,
            include_low_quality=include_low_quality,
            is_demo=is_demo,
            created_at=utc_now(),
        )

    def _execute_job(
        self,
        job_id: str,
        api_key: str | None,
    ) -> None:
        record = self._begin_running(job_id)
        if record is None:
            return
        context = self._context_for_record(
            record,
            is_demo=False,
            api_key=api_key,
        )
        self._run_context(context, secret=api_key)

    def _execute_demo(self, job_id: str) -> None:
        record = self._begin_running(job_id)
        if record is None:
            return
        context = self._context_for_record(
            record,
            is_demo=True,
            api_key=None,
        )
        self._run_context(context)

    def _execute_retry(
        self,
        job_id: str,
        snapshot: dict[str, Any] | None,
    ) -> None:
        record = self._begin_running(job_id)
        if record is None:
            return
        context = self._context_for_record(
            record,
            is_demo=record.is_demo,
            api_key=None,
            retry_snapshot=snapshot,
        )
        self._run_context(context)

    def _context_for_record(
        self,
        record: JobRecord,
        *,
        is_demo: bool,
        api_key: str | None,
        retry_snapshot: dict[str, Any] | None = None,
    ) -> JobExecutionContext:
        return JobExecutionContext(
            job_id=record.job_id,
            topic=record.topic,
            start_year=record.start_year,
            end_year=record.end_year,
            sources=[source.source for source in record.sources],
            limit_per_source=record.limit_per_source,
            timeout_seconds=record.timeout_seconds,
            force_refresh=record.force_refresh,
            include_references=record.include_references,
            include_low_quality=record.include_low_quality,
            is_demo=is_demo,
            api_key=api_key,
            report_dir=self.store.report_dir(record.job_id),
            _manager=self,
            _deadline=time.monotonic() + record.timeout_seconds,
            parent_job_id=record.parent_job_id,
            retry_sources=list(record.retry_sources),
            retry_snapshot=retry_snapshot,
        )

    def _run_context(
        self,
        context: JobExecutionContext,
        *,
        secret: str | None = None,
    ) -> None:
        timer = threading.Timer(
            context.timeout_seconds,
            self._expire_job,
            args=(context.job_id,),
        )
        timer.daemon = True
        timer.start()
        try:
            result = self.runner(context)
            self._complete_with_result(context.job_id, result)
        except JobTimedOutError:
            self._expire_job(context.job_id)
        except JobCancelledError:
            self.cancel(context.job_id)
        except DeadlineExceededError:
            self._expire_job(context.job_id)
        except OperationCancelledError:
            self.cancel(context.job_id)
        except Exception as exc:
            error_code, message = classify_exception(exc, secret)
            self._fail_job(context.job_id, message, error_code)
        finally:
            timer.cancel()

    def _begin_running(self, job_id: str) -> JobRecord | None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return None
            record.status = "running"
            record.progress = 1
            record.current_stage = (
                "fetching_sources" if not record.is_demo else "loading_demo"
            )
            record.started_at = utc_now()
            self._save_record(record)
            return record

    def _complete_with_result(
        self,
        job_id: str,
        result: PipelineResult,
    ) -> None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return
            failed = [
                source
                for source in result.source_results
                if source.status == "failed"
            ]
            successful = [
                source
                for source in result.source_results
                if source.status in {"success", "empty"}
            ]
            if failed and not successful:
                rate_limited = [
                    source
                    for source in result.source_results
                    if source.error_code == RATE_LIMITED_CODE
                ]
                if any(
                    source.error_code == RESTRICTED_NETWORK_CODE
                    for source in record.sources
                ):
                    error_code = RESTRICTED_NETWORK_CODE
                    message = RESTRICTED_NETWORK_MESSAGE
                elif len(rate_limited) == len(failed):
                    error_code = RATE_LIMITED_CODE
                    message = (
                        "所有数据来源均触发上游限流，"
                        "请稍后重试或配置来源凭据后重新检索。"
                    )
                else:
                    error_code = "job_failed"
                    message = (
                        "全部数据来源请求失败，未生成分析结果"
                        + (
                            f"；其中 {len(rate_limited)} 个来源受到上游限流"
                            if rate_limited
                            else ""
                        )
                    )
                self._fail_job_locked(
                    record,
                    message,
                    error_code,
                )
                return

            status = (
                "partial"
                if failed or result.errors
                else "completed"
            )
            if result.errors:
                for component, message in sorted(result.errors.items()):
                    record.errors.append(
                        {
                            "code": f"analysis_{component}",
                            "message": (
                                f"分析组件 {component} 失败：{message}"
                            ),
                        }
                    )
            result_payload = serialize_pipeline_result(
                result,
                job_id=job_id,
                status=status,
                is_demo=record.is_demo,
            )
            result_path = self.store.write_result(job_id, result_payload)
            self.store.write_retry_snapshot(
                job_id,
                serialize_retry_snapshot(result),
            )

            report_paths: dict[str, Path] = {}
            generated_at = utc_now()
            for format_name in ("md", "csv"):
                report_paths[format_name] = export_report(
                    result,
                    format_name,
                    output_dir=self.store.report_dir(job_id),
                    generated_at=generated_at,
                    cache_status=_cache_status_label(record),
                    partial_analysis=(
                        status == "partial" or bool(result.errors)
                    ),
                )

            record.status = status
            record.progress = 100
            record.current_stage = status
            record.result_file = str(result_path)
            record.reports = report_paths
            for source_result in result.source_results:
                progress = next(
                    (
                        item
                        for item in record.sources
                        if item.source == source_result.source
                    ),
                    None,
                )
                if (
                    progress is not None
                ):
                    if progress.status in SOURCE_ACTIVE_STATUSES:
                        progress.status = source_result.status
                    progress.fetched_count = source_result.fetched_count
                    progress.quality_retained_count = (
                        source_result.quality_retained_count
                    )
                    progress.deduplicated_count = (
                        source_result.deduplicated_count
                    )
                    progress.filtered_count = source_result.filtered_count
                    progress.filter_reasons = dict(
                        source_result.filter_reasons
                    )
                    progress.elapsed_ms = source_result.elapsed_ms
                    progress.elapsed_seconds = (
                        source_result.elapsed_ms / 1000
                    )
                    progress.retryable = source_result.retryable
                    progress.error = source_result.error_message
                    if progress.error_code is None:
                        progress.error_code = error_code_for_message(
                            source_result.error_message
                        )
            finish_record(record)
            self._save_record(record)

    def _update_stage(self, job_id: str, name: str, progress: int) -> None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return
            record.current_stage = name
            record.progress = max(0, min(99, int(progress)))
            self._save_record(record)

    def _source_started(self, job_id: str, source_name: str) -> None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                raise JobCancelledError("job is no longer active")
            source = find_source(record, source_name)
            source.status = "running"
            source._started_monotonic = self._clock()
            self._save_record(record)

    def _source_finished(
        self,
        job_id: str,
        source_name: str,
        status: str,
        fetched_count: int,
        quality_retained_count: int,
        error: str | None = None,
        error_code: str | None = None,
        elapsed_ms: float | None = None,
        retryable: bool = False,
        filtered_count: int = 0,
        filter_reasons: dict[str, int] | None = None,
    ) -> None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return
            source = find_source(record, source_name)
            source.status = status
            source.fetched_count = max(0, int(fetched_count))
            source.quality_retained_count = max(
                0,
                int(quality_retained_count),
            )
            source.error = error
            source.error_code = error_code
            finish_source(
                source,
                fetched_count=fetched_count,
                quality_retained_count=quality_retained_count,
                elapsed_ms=elapsed_ms,
                retryable=retryable,
                filtered_count=filtered_count,
                filter_reasons=filter_reasons,
            )
            self._save_record(record)

    def _expire_job(self, job_id: str) -> None:
        with self._lock:
            try:
                record = self._load_record(job_id)
            except JobNotFoundError:
                return
            if record.is_terminal:
                return
            record.status = "timed_out"
            record.current_stage = "timed_out"
            record.progress = max(record.progress, 1)
            for source in record.sources:
                if source.status in SOURCE_ACTIVE_STATUSES:
                    finish_source(source, "timed_out")
            record.errors.append(
                {
                    "code": "timeout",
                    "message": "任务超过总超时预算，已停止等待",
                }
            )
            finish_record(record)
            self._save_record(record)

    def _fail_job(
        self,
        job_id: str,
        message: str,
        error_code: str = "job_failed",
    ) -> None:
        with self._lock:
            try:
                record = self._load_record(job_id)
            except JobNotFoundError:
                return
            if record.is_terminal:
                return
            self._fail_job_locked(record, message, error_code)

    def _fail_job_locked(
        self,
        record: JobRecord,
        message: str,
        error_code: str = "job_failed",
    ) -> None:
        record.status = "failed"
        record.current_stage = "failed"
        record.progress = max(record.progress, 1)
        for source in record.sources:
            if source.status in SOURCE_ACTIVE_STATUSES:
                finish_source(
                    source,
                    status="failed",
                    error=message,
                    error_code=error_code,
                )
        record.errors.append(
            {
                "code": error_code,
                "message": message,
            }
        )
        finish_record(record)
        self._save_record(record)

    def _recover_interrupted_jobs(self) -> None:
        with self._lock:
            for record in self.store.iter_records():
                if record.status not in ACTIVE_STATUSES:
                    continue
                record.status = "failed"
                record.current_stage = "failed"
                record.errors.append(
                    {
                        "code": "interrupted",
                        "message": "服务重启，后台任务已中断",
                    }
                )
                for source in record.sources:
                    if source.status in SOURCE_ACTIVE_STATUSES:
                        finish_source(
                            source,
                            status="failed",
                            error="服务重启，任务已中断",
                        )
                finish_record(record)
                self._save_record(record)

    def _load_record(self, job_id: str) -> JobRecord:
        return self.store.load_record(job_id)

    def _cancellation_requested(self, job_id: str) -> bool:
        try:
            return self.get_job(job_id).is_terminal
        except JobNotFoundError:
            return True

    def _load_retry_snapshot(
        self,
        parent: JobRecord,
    ) -> dict[str, Any] | None:
        snapshot = self.store.read_retry_snapshot(parent.job_id)
        if snapshot is not None:
            papers = snapshot.get("papers")
            citations = snapshot.get("citations")
            source_results = snapshot.get("source_results")
            if (
                isinstance(papers, list)
                and isinstance(citations, list)
                and isinstance(source_results, list)
            ):
                return snapshot
        return None

    def _save_record(self, record: JobRecord) -> None:
        self.store.save_record(record)


def _cache_status_label(record: JobRecord) -> str:
    if record.is_demo:
        return "离线演示，不访问外部缓存"
    if record.parent_job_id:
        return (
            "失败来源重试；已成功来源复用父任务结果快照，"
            "不重新请求"
        )
    if record.force_refresh:
        return "强制刷新，本次不读取缓存"
    return "允许读取缓存；命中状态由各来源响应决定"
