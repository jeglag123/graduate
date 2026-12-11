"""Persistent background job execution for the Research Atlas API."""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
import uuid
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import datetime, timezone
from inspect import Parameter, signature
from pathlib import Path
from typing import Any, Callable, Mapping

from src.apis import (
    SourceFetchResult,
    fetch_arxiv_papers,
    fetch_crossref_papers,
    fetch_openalex_papers,
    fetch_semantic_scholar_papers,
    extract_citations_with_diagnostics,
)
from src.models import Citation, Paper
from src.pipeline import PipelineResult, run_pipeline
from src.utils.export import export_report
from src.utils.errors import ValidationError
from web.schemas import SearchRequest
from web.serializers import serialize_pipeline_result


ACTIVE_STATUSES = frozenset({"queued", "running"})
TERMINAL_STATUSES = frozenset(
    {"completed", "partial", "failed", "cancelled", "timed_out"}
)
SOURCE_ACTIVE_STATUSES = frozenset({"queued", "running"})
JOB_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")
DEFAULT_JOB_TIMEOUT_SECONDS = 30.0
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "jobs"
DEFAULT_FETCHERS = {
    "crossref": fetch_crossref_papers,
    "openalex": fetch_openalex_papers,
    "semantic_scholar": fetch_semantic_scholar_papers,
    "arxiv": fetch_arxiv_papers,
}


class JobError(Exception):
    """Base class for expected job API failures."""


class JobNotFoundError(JobError):
    """Raised when a requested job does not exist."""


class JobResultUnavailableError(JobError):
    """Raised when a terminal job has no downloadable result."""


class JobCancelledError(JobError):
    """Raised internally when a runner observes cancellation."""


class JobTimedOutError(JobError):
    """Raised internally when the total task budget expires."""


@dataclass
class SourceProgressState:
    """Mutable per-source state persisted with the job."""

    source: str
    status: str = "queued"
    paper_count: int = 0
    elapsed_seconds: float | None = None
    error: str | None = None
    _started_monotonic: float | None = field(default=None, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "status": self.status,
            "paper_count": self.paper_count,
            "elapsed_seconds": self.elapsed_seconds,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SourceProgressState":
        return cls(
            source=str(data["source"]),
            status=str(data.get("status", "queued")),
            paper_count=int(data.get("paper_count", 0)),
            elapsed_seconds=_optional_float(data.get("elapsed_seconds")),
            error=_optional_str(data.get("error")),
        )


@dataclass
class JobRecord:
    """Persisted public job state."""

    job_id: str
    status: str
    progress: int
    current_stage: str
    topic: str
    start_year: int
    end_year: int
    sources: list[SourceProgressState]
    limit_per_source: int
    timeout_seconds: float
    force_refresh: bool
    is_demo: bool
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None
    errors: list[dict[str, str]] = field(default_factory=list)
    reports: dict[str, Path] = field(default_factory=dict)
    result_file: str | None = None

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "progress": self.progress,
            "current_stage": self.current_stage,
            "topic": self.topic,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "sources": [source.to_dict() for source in self.sources],
            "limit_per_source": self.limit_per_source,
            "timeout_seconds": self.timeout_seconds,
            "force_refresh": self.force_refresh,
            "is_demo": self.is_demo,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": self.duration_seconds,
            "errors": list(self.errors),
            "reports": {
                format_name: str(path)
                for format_name, path in sorted(self.reports.items())
            },
            "result_file": self.result_file,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "JobRecord":
        return cls(
            job_id=str(data["job_id"]),
            status=str(data["status"]),
            progress=int(data.get("progress", 0)),
            current_stage=str(data.get("current_stage", "queued")),
            topic=str(data.get("topic", "")),
            start_year=int(data.get("start_year", 1)),
            end_year=int(data.get("end_year", 1)),
            sources=[
                SourceProgressState.from_dict(item)
                for item in data.get("sources", [])
                if isinstance(item, dict)
            ],
            limit_per_source=int(data.get("limit_per_source", 20)),
            timeout_seconds=float(data.get("timeout_seconds", DEFAULT_JOB_TIMEOUT_SECONDS)),
            force_refresh=bool(data.get("force_refresh", False)),
            is_demo=bool(data.get("is_demo", False)),
            created_at=str(data.get("created_at", _utc_now())),
            started_at=_optional_str(data.get("started_at")),
            finished_at=_optional_str(data.get("finished_at")),
            duration_seconds=_optional_float(data.get("duration_seconds")),
            errors=[
                {
                    "code": str(item.get("code", "job_error")),
                    "message": str(item.get("message", "")),
                }
                for item in data.get("errors", [])
                if isinstance(item, dict)
            ],
            reports={
                str(format_name): Path(str(path))
                for format_name, path in data.get("reports", {}).items()
                if path
            },
            result_file=_optional_str(data.get("result_file")),
        )


@dataclass
class JobExecutionContext:
    """Inputs and progress callbacks supplied to a job runner."""

    job_id: str
    topic: str
    start_year: int
    end_year: int
    sources: list[str]
    limit_per_source: int
    timeout_seconds: float
    force_refresh: bool
    is_demo: bool
    api_key: str | None
    report_dir: Path
    _manager: "JobManager" = field(repr=False)
    _deadline: float = field(repr=False)

    def stage(self, name: str, progress: int) -> None:
        self._manager._update_stage(self.job_id, name, progress)

    def source_started(self, source: str) -> None:
        self._manager._source_started(self.job_id, source)

    def source_finished(
        self,
        source: str,
        status: str,
        paper_count: int,
        error: str | None = None,
    ) -> None:
        self._manager._source_finished(
            self.job_id,
            source,
            status,
            paper_count,
            error,
        )

    @property
    def remaining_seconds(self) -> float:
        return max(0.0, self._deadline - time.monotonic())


class PipelineRunner:
    """Run a real search or the bundled offline demo fixture."""

    def __init__(
        self,
        *,
        fetchers: Mapping[str, Callable[..., list[Paper]]] | None = None,
        demo_fixture_dir: Path | str | None = None,
    ) -> None:
        self.fetchers = dict(DEFAULT_FETCHERS if fetchers is None else fetchers)
        self.demo_fixture_dir = (
            Path(demo_fixture_dir)
            if demo_fixture_dir is not None
            else Path(__file__).resolve().parents[1] / "tests" / "fixtures"
        )

    def __call__(self, context: JobExecutionContext) -> PipelineResult:
        if context.is_demo:
            return self._run_demo(context)
        return self._run_search(context)

    def _run_search(self, context: JobExecutionContext) -> PipelineResult:
        missing = [
            source
            for source in context.sources
            if not callable(self.fetchers.get(source))
        ]
        if missing:
            raise ValidationError(
                "缺少数据源执行器：" + "、".join(missing)
            )

        executor = ThreadPoolExecutor(
            max_workers=max(1, len(context.sources)),
            thread_name_prefix="web-source",
        )
        futures: dict[Future[list[Paper]], str] = {}
        completed = 0
        statuses: list[SourceFetchResult] = []
        papers: list[Paper] = []
        try:
            for source in context.sources:
                context.source_started(source)
                fetcher = self.fetchers[source]
                remaining = max(0.01, context.remaining_seconds)
                future = executor.submit(
                    _invoke_fetcher,
                    fetcher,
                    source,
                    context,
                    remaining,
                )
                futures[future] = source

            pending = set(futures)
            while pending:
                remaining = context.remaining_seconds
                if remaining <= 0:
                    raise JobTimedOutError("任务超过总超时预算")
                done, pending = wait(
                    pending,
                    timeout=remaining,
                    return_when=FIRST_COMPLETED,
                )
                if not done:
                    raise JobTimedOutError("任务超过总超时预算")
                for future in done:
                    source = futures[future]
                    try:
                        source_papers = future.result()
                        if not isinstance(source_papers, list):
                            raise RuntimeError(
                                f"{source} 执行器必须返回 Paper 列表"
                            )
                        if any(
                            not isinstance(paper, Paper)
                            for paper in source_papers
                        ):
                            raise RuntimeError(
                                f"{source} 执行器返回了非 Paper 数据"
                            )
                        source_papers = source_papers[: context.limit_per_source]
                        status = "success" if source_papers else "empty"
                        papers.extend(source_papers)
                        result = SourceFetchResult(
                            source=source,
                            status=status,
                            paper_count=len(source_papers),
                        )
                        context.source_finished(
                            source,
                            status,
                            len(source_papers),
                        )
                    except Exception as exc:
                        message = _safe_exception_message(exc, context.api_key)
                        result = SourceFetchResult(
                            source=source,
                            status="failed",
                            paper_count=0,
                            error_type=exc.__class__.__name__,
                            error_message=message,
                        )
                        context.source_finished(
                            source,
                            "failed",
                            0,
                            message,
                        )
                    statuses.append(result)
                    completed += 1
                    context.stage(
                        "fetching_sources",
                        5 + int(75 * completed / len(context.sources)),
                    )

            if context.remaining_seconds <= 0:
                raise JobTimedOutError("任务超过总超时预算")
            context.stage("analyzing", 85)
            extraction = extract_citations_with_diagnostics(papers)
            result = run_pipeline(
                context.topic,
                context.start_year,
                context.end_year,
                papers,
                extraction.citations,
                source_results=statuses,
                citation_unmatched_reasons=(
                    extraction.unmatched_citation_reasons
                ),
                candidate_reference_count=(
                    extraction.candidate_reference_count
                ),
            )
            if context.remaining_seconds <= 0:
                raise JobTimedOutError("任务超过总超时预算")
            context.stage("serializing", 95)
            return result
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

    def _run_demo(self, context: JobExecutionContext) -> PipelineResult:
        papers = _load_demo_papers(self.demo_fixture_dir / "sample_papers.json")
        citations = _load_demo_citations(
            self.demo_fixture_dir / "sample_citations.json"
        )
        for source in context.sources:
            context.source_started(source)
            count = sum(source in paper.source for paper in papers)
            context.source_finished(
                source,
                "success" if count else "empty",
                count,
            )
        context.stage("analyzing", 85)
        result = run_pipeline(
            context.topic,
            context.start_year,
            context.end_year,
            papers,
            citations,
            source_results=[
                SourceFetchResult(
                    source=source,
                    status=(
                        "success"
                        if sum(source in paper.source for paper in papers)
                        else "empty"
                    ),
                    paper_count=sum(
                        source in paper.source
                        for paper in papers
                    ),
                )
                for source in context.sources
            ],
            candidate_reference_count=len(citations),
        )
        context.stage("serializing", 95)
        return result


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
    ) -> None:
        self.data_dir = Path(
            DEFAULT_DATA_DIR if data_dir is None else data_dir
        ).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.runner = runner or PipelineRunner()
        self.default_timeout_seconds = _validate_timeout(default_timeout_seconds)
        self._clock = clock
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, int(max_workers)),
            thread_name_prefix="web-job",
        )
        self._recover_interrupted_jobs()

    def create_search(self, request: SearchRequest) -> JobRecord:
        if not isinstance(request, SearchRequest):
            raise ValidationError("request 必须是 SearchRequest")
        timeout = (
            self.default_timeout_seconds
            if request.timeout_seconds is None
            else _validate_timeout(request.timeout_seconds)
        )
        record = self._new_record(
            topic=request.topic,
            start_year=request.start_year,
            end_year=request.end_year,
            sources=request.sources,
            limit_per_source=request.limit_per_source,
            timeout_seconds=timeout,
            force_refresh=request.force_refresh,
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
                request,
                api_key,
            )
        return record

    def create_demo(self) -> JobRecord:
        record = self._new_record(
            topic="observability resilience security",
            start_year=2023,
            end_year=2024,
            sources=["crossref", "openalex", "semantic_scholar", "arxiv"],
            limit_per_source=20,
            timeout_seconds=self.default_timeout_seconds,
            force_refresh=False,
            is_demo=True,
        )
        with self._lock:
            self._save_record(record)
            self._executor.submit(self._execute_demo, record.job_id)
        return record

    def get_job(self, job_id: str) -> JobRecord:
        with self._lock:
            return self._load_record(job_id)

    def get_result(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._load_record(job_id)
            if record.status not in {"completed", "partial"}:
                return None
            if not record.result_file:
                return None
            path = Path(record.result_file)
            if not path.exists():
                return None
            return _read_json(path)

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
            _finish_record(record)
            for source in record.sources:
                if source.status in SOURCE_ACTIVE_STATUSES:
                    _finish_source(source, "cancelled")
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
            is_demo=is_demo,
            created_at=_utc_now(),
        )

    def _execute_job(
        self,
        job_id: str,
        request: SearchRequest,
        api_key: str | None,
    ) -> None:
        record = self._begin_running(job_id)
        if record is None:
            return
        timer = threading.Timer(
            record.timeout_seconds,
            self._expire_job,
            args=(job_id,),
        )
        timer.daemon = True
        timer.start()
        context = JobExecutionContext(
            job_id=job_id,
            topic=record.topic,
            start_year=record.start_year,
            end_year=record.end_year,
            sources=[source.source for source in record.sources],
            limit_per_source=record.limit_per_source,
            timeout_seconds=record.timeout_seconds,
            force_refresh=record.force_refresh,
            is_demo=False,
            api_key=api_key,
            report_dir=self.data_dir / job_id / "reports",
            _manager=self,
            _deadline=time.monotonic() + record.timeout_seconds,
        )
        try:
            result = self.runner(context)
            self._complete_with_result(job_id, result)
        except JobTimedOutError:
            self._expire_job(job_id)
        except JobCancelledError:
            self.cancel(job_id)
        except Exception as exc:
            self._fail_job(
                job_id,
                _safe_exception_message(exc, api_key),
            )
        finally:
            timer.cancel()

    def _execute_demo(self, job_id: str) -> None:
        record = self._begin_running(job_id)
        if record is None:
            return
        timer = threading.Timer(
            record.timeout_seconds,
            self._expire_job,
            args=(job_id,),
        )
        timer.daemon = True
        timer.start()
        context = JobExecutionContext(
            job_id=job_id,
            topic=record.topic,
            start_year=record.start_year,
            end_year=record.end_year,
            sources=[source.source for source in record.sources],
            limit_per_source=record.limit_per_source,
            timeout_seconds=record.timeout_seconds,
            force_refresh=False,
            is_demo=True,
            api_key=None,
            report_dir=self.data_dir / job_id / "reports",
            _manager=self,
            _deadline=time.monotonic() + record.timeout_seconds,
        )
        try:
            result = self.runner(context)
            self._complete_with_result(job_id, result)
        except JobTimedOutError:
            self._expire_job(job_id)
        except JobCancelledError:
            self.cancel(job_id)
        except Exception as exc:
            self._fail_job(job_id, _safe_exception_message(exc))
        finally:
            timer.cancel()

    def _begin_running(self, job_id: str) -> JobRecord | None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return None
            record.status = "running"
            record.progress = 1
            record.current_stage = "fetching_sources" if not record.is_demo else "loading_demo"
            record.started_at = _utc_now()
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
                self._fail_job_locked(
                    record,
                    "全部数据来源请求失败，未生成分析结果",
                )
                return
            status = "partial" if failed else "completed"
            result_payload = serialize_pipeline_result(
                result,
                job_id=job_id,
                status=status,
                is_demo=record.is_demo,
            )
            result_path = self.data_dir / f"{job_id}.result.json"
            _write_json_atomic(result_path, result_payload)

            report_paths: dict[str, Path] = {}
            report_dir = self.data_dir / job_id / "reports"
            generated_at = _utc_now()
            for format_name in ("md", "csv"):
                report_paths[format_name] = export_report(
                    result,
                    format_name,
                    output_dir=report_dir,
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
                if progress is not None and progress.status in SOURCE_ACTIVE_STATUSES:
                    progress.status = source_result.status
                    progress.paper_count = source_result.paper_count
                    progress.error = source_result.error_message
                    if progress.elapsed_seconds is None:
                        progress.elapsed_seconds = 0.0
            _finish_record(record)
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
            source = _find_source(record, source_name)
            source.status = "running"
            source._started_monotonic = self._clock()
            self._save_record(record)

    def _source_finished(
        self,
        job_id: str,
        source_name: str,
        status: str,
        paper_count: int,
        error: str | None = None,
    ) -> None:
        with self._lock:
            record = self._load_record(job_id)
            if record.is_terminal:
                return
            source = _find_source(record, source_name)
            source.status = status
            source.paper_count = max(0, int(paper_count))
            source.error = error
            _finish_source(source)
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
                    _finish_source(source, "timed_out")
            record.errors.append(
                {
                    "code": "timeout",
                    "message": "任务超过总超时预算，已停止等待",
                }
            )
            _finish_record(record)
            self._save_record(record)

    def _fail_job(self, job_id: str, message: str) -> None:
        with self._lock:
            try:
                record = self._load_record(job_id)
            except JobNotFoundError:
                return
            if record.is_terminal:
                return
            self._fail_job_locked(record, message)

    def _fail_job_locked(self, record: JobRecord, message: str) -> None:
        record.status = "failed"
        record.current_stage = "failed"
        record.progress = max(record.progress, 1)
        for source in record.sources:
            if source.status in SOURCE_ACTIVE_STATUSES:
                _finish_source(source, "failed", message)
        record.errors.append(
            {
                "code": "job_failed",
                "message": message,
            }
        )
        _finish_record(record)
        self._save_record(record)

    def _recover_interrupted_jobs(self) -> None:
        with self._lock:
            for path in self.data_dir.glob("*.json"):
                if path.name.endswith(".result.json"):
                    continue
                try:
                    record = JobRecord.from_dict(_read_json(path))
                except (OSError, ValueError, KeyError, TypeError):
                    continue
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
                        _finish_source(source, "failed", "服务重启，任务已中断")
                _finish_record(record)
                self._save_record(record)

    def _load_record(self, job_id: str) -> JobRecord:
        if not isinstance(job_id, str) or not JOB_ID_PATTERN.fullmatch(job_id):
            raise JobNotFoundError("任务不存在")
        path = self.data_dir / f"{job_id}.json"
        if not path.exists():
            raise JobNotFoundError("任务不存在")
        try:
            return JobRecord.from_dict(_read_json(path))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise JobNotFoundError("任务记录无法读取") from exc

    def _save_record(self, record: JobRecord) -> None:
        _write_json_atomic(
            self.data_dir / f"{record.job_id}.json",
            record.to_dict(),
        )


def _invoke_fetcher(
    fetcher: Callable[..., list[Paper]],
    source: str,
    context: JobExecutionContext,
    remaining_seconds: float,
) -> list[Paper]:
    kwargs: dict[str, Any] = {}
    if _supports_keyword(fetcher, "timeout"):
        kwargs["timeout"] = max(0.01, remaining_seconds)
    if _supports_keyword(fetcher, "max_retries"):
        kwargs["max_retries"] = 0
    if _supports_keyword(fetcher, "retry_delay"):
        kwargs["retry_delay"] = 0
    if _supports_keyword(fetcher, "force_refresh"):
        kwargs["force_refresh"] = context.force_refresh
    elif context.force_refresh:
        raise ValidationError(f"{source} 执行器不支持 force_refresh")
    if source == "semantic_scholar" and context.api_key is not None:
        if _supports_keyword(fetcher, "api_key"):
            kwargs["api_key"] = context.api_key
    return fetcher(
        context.topic,
        context.start_year,
        context.end_year,
        context.limit_per_source,
        **kwargs,
    )


def _supports_keyword(fetcher: Callable[..., Any], name: str) -> bool:
    try:
        parameters = signature(fetcher).parameters
    except (TypeError, ValueError):
        return False
    if name in parameters:
        return parameters[name].kind in {
            Parameter.POSITIONAL_OR_KEYWORD,
            Parameter.KEYWORD_ONLY,
        }
    return any(
        parameter.kind == Parameter.VAR_KEYWORD
        for parameter in parameters.values()
    )


def _load_demo_papers(path: Path) -> list[Paper]:
    payload = _read_json(path)
    if not isinstance(payload, list):
        raise ValidationError("demo papers fixture must be a list")
    return [Paper.from_dict(item) for item in payload]


def _load_demo_citations(path: Path) -> list[Citation]:
    payload = _read_json(path)
    if not isinstance(payload, list):
        raise ValidationError("demo citations fixture must be a list")
    return [Citation.from_dict(item) for item in payload]


def _find_source(record: JobRecord, source_name: str) -> SourceProgressState:
    for source in record.sources:
        if source.source == source_name:
            return source
    raise ValidationError(f"unknown source in job record: {source_name}")


def _finish_source(
    source: SourceProgressState,
    status: str | None = None,
    error: str | None = None,
) -> None:
    if status is not None:
        source.status = status
    if error is not None:
        source.error = error
    if source._started_monotonic is not None:
        source.elapsed_seconds = max(
            0.0,
            time.monotonic() - source._started_monotonic,
        )
    elif source.elapsed_seconds is None:
        source.elapsed_seconds = 0.0


def _finish_record(record: JobRecord) -> None:
    if record.finished_at is None:
        record.finished_at = _utc_now()
    if record.duration_seconds is None and record.started_at:
        try:
            started = datetime.fromisoformat(
                record.started_at.replace("Z", "+00:00")
            )
            finished = datetime.fromisoformat(
                record.finished_at.replace("Z", "+00:00")
            )
            record.duration_seconds = max(
                0.0,
                (finished - started).total_seconds(),
            )
        except ValueError:
            record.duration_seconds = 0.0


def _safe_exception_message(
    exc: Exception,
    secret: str | None = None,
) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if secret:
        message = message.replace(secret, "[已隐藏]")
    return message


def _cache_status_label(record: JobRecord) -> str:
    if record.is_demo:
        return "离线演示，不访问外部缓存"
    if record.force_refresh:
        return "强制刷新，本次不读取缓存"
    return "允许读取缓存；命中状态由各来源响应决定"


def _validate_timeout(value: Any) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or float(value) <= 0
    ):
        raise ValidationError("timeout_seconds 必须是正数")
    return float(value)


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text if text else None


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(
        payload,
        ensure_ascii=False,
        indent=2,
    )
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
