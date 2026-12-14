"""Online and offline pipeline execution for background jobs."""

from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from inspect import Parameter, signature
import json
from pathlib import Path
import time
from time import perf_counter
from typing import Any, Callable, Mapping

from src.apis import (
    SourceFetchResult,
    build_quality_report_from_source_results,
    extract_citations_with_diagnostics,
    fetch_arxiv_papers,
    fetch_crossref_papers,
    fetch_openalex_papers,
)
from src.models import Citation, Paper
from src.pipeline import PipelineResult, run_pipeline
from src.processing import apply_quality_gate
from src.utils.errors import (
    ApiTimeoutError,
    DeadlineExceededError,
    OperationCancelledError,
    ValidationError,
)
from web.job_models import (
    JobExecutionContext,
    JobTimedOutError,
    classify_exception,
)
from web.schemas import SUPPORTED_SOURCES


DEFAULT_FETCHERS = {
    "crossref": fetch_crossref_papers,
    "openalex": fetch_openalex_papers,
    "arxiv": fetch_arxiv_papers,
}
DEFAULT_DEMO_FIXTURE_DIR = (
    Path(__file__).resolve().parents[1] / "tests" / "fixtures"
)
SOURCE_START_INTERVAL_SECONDS = 0.25


class PipelineRunner:
    """Run a real search or the bundled offline demo fixture."""

    def __init__(
        self,
        *,
        fetchers: Mapping[str, Callable[..., list[Paper]]] | None = None,
        demo_fixture_dir: Path | str | None = None,
        source_start_interval_seconds: float = SOURCE_START_INTERVAL_SECONDS,
    ) -> None:
        if (
            isinstance(source_start_interval_seconds, bool)
            or not isinstance(source_start_interval_seconds, (int, float))
            or source_start_interval_seconds < 0
        ):
            raise ValidationError(
                "source_start_interval_seconds must be a non-negative number"
            )
        self.fetchers = dict(DEFAULT_FETCHERS if fetchers is None else fetchers)
        self.source_start_interval_seconds = float(
            source_start_interval_seconds
        )
        self.demo_fixture_dir = (
            Path(demo_fixture_dir)
            if demo_fixture_dir is not None
            else DEFAULT_DEMO_FIXTURE_DIR
        )

    @property
    def source_names(self) -> list[str]:
        """Return registered source executors in the public source order."""
        return [
            source
            for source in SUPPORTED_SOURCES
            if callable(self.fetchers.get(source))
        ]

    def __call__(self, context: JobExecutionContext) -> PipelineResult:
        if context.parent_job_id is not None:
            return self._run_search(context)
        if context.is_demo:
            return self._run_demo(context)
        return self._run_search(context)

    def _run_search(self, context: JobExecutionContext) -> PipelineResult:
        papers, statuses = self._fetch_selected_sources(context)
        parent_papers: list[Paper] = []
        parent_statuses: list[SourceFetchResult] = []
        parent_citations: list[Citation] = []
        if context.retry_snapshot is not None:
            (
                parent_papers,
                parent_citations,
                parent_statuses,
            ) = _load_retry_snapshot(context.retry_snapshot)
            retried = set(context.retry_sources)
            statuses = sorted(
                [
                    source
                    for source in parent_statuses
                    if source.status in {"success", "empty"}
                    and source.source not in retried
                ]
                + statuses,
                key=lambda source: source.source,
            )
            papers = parent_papers + papers

        usable_sources = [
            status
            for status in statuses
            if status.status in {"success", "empty"}
        ]
        deadline_exhausted = (
            context.remaining_seconds <= 0
            or any(
                status.status in {"timed_out", "cancelled"}
                for status in statuses
            )
        )
        if not usable_sources and deadline_exhausted:
            raise JobTimedOutError("任务超过总超时预算")
        if deadline_exhausted:
            context.check_cancelled()
        else:
            context.checkpoint()
        context.stage("analyzing", 85)
        extraction = extract_citations_with_diagnostics(papers)
        citations = _merge_citations(
            parent_citations,
            extraction.citations,
        )
        result = run_pipeline(
            context.topic,
            context.start_year,
            context.end_year,
            papers,
            citations,
            source_results=statuses,
            citation_unmatched_reasons=(
                extraction.unmatched_citation_reasons
            ),
            candidate_reference_count=(
                extraction.candidate_reference_count
            ),
            include_low_quality=context.include_low_quality,
            quality_report=build_quality_report_from_source_results(
                statuses,
                include_low_quality=context.include_low_quality,
            ),
            check_stop=(
                context.check_cancelled
                if deadline_exhausted
                else context.checkpoint
            ),
        )
        if context.remaining_seconds <= 0 and not deadline_exhausted:
            raise JobTimedOutError("任务超过总超时预算")
        context.stage("serializing", 95)
        return result

    def _fetch_selected_sources(
        self,
        context: JobExecutionContext,
    ) -> tuple[list[Paper], list[SourceFetchResult]]:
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
        pending_futures: set[Future[list[Paper]]] = set()
        source_started_at: dict[str, float] = {}
        completed = 0
        statuses: list[SourceFetchResult] = []
        papers: list[Paper] = []
        next_source_index = 0
        schedule_started = perf_counter()
        try:
            while (
                next_source_index < len(context.sources)
                or pending_futures
            ):
                if context.remaining_seconds <= 0:
                    statuses.extend(
                        _finish_sources_at_deadline(
                            context,
                            {
                                result.source
                                for result in statuses
                            },
                        )
                    )
                    break
                now = perf_counter()
                while (
                    next_source_index < len(context.sources)
                    and now - schedule_started
                    >= (
                        next_source_index
                        * self.source_start_interval_seconds
                    )
                ):
                    if context.remaining_seconds <= 0:
                        statuses.extend(
                            _finish_sources_at_deadline(
                                context,
                                {
                                    result.source
                                    for result in statuses
                                },
                            )
                        )
                        break
                    context.check_cancelled()
                    source = context.sources[next_source_index]
                    context.source_started(source)
                    remaining = max(0.01, context.remaining_seconds)
                    future = executor.submit(
                        _invoke_fetcher,
                        self.fetchers[source],
                        source,
                        context,
                        remaining,
                    )
                    futures[future] = source
                    pending_futures.add(future)
                    source_started_at[source] = perf_counter()
                    next_source_index += 1
                    now = perf_counter()
                if (
                    next_source_index < len(context.sources)
                    and context.remaining_seconds <= 0
                ):
                    statuses.extend(
                        _finish_sources_at_deadline(
                            context,
                            {
                                result.source
                                for result in statuses
                            },
                        )
                    )
                    break

                if not pending_futures:
                    delay = (
                        next_source_index
                        * self.source_start_interval_seconds
                        - (perf_counter() - schedule_started)
                    )
                    if delay > 0:
                        time.sleep(
                            min(
                                delay,
                                max(0.0, context.remaining_seconds),
                            )
                        )
                    continue

                remaining = context.remaining_seconds
                if remaining <= 0:
                    statuses.extend(
                        _finish_sources_at_deadline(
                            context,
                            {
                                result.source
                                for result in statuses
                            },
                        )
                    )
                    break
                if next_source_index < len(context.sources):
                    next_due = (
                        schedule_started
                        + (
                            next_source_index
                            * self.source_start_interval_seconds
                        )
                    )
                    wait_timeout = min(
                        remaining,
                        max(0.0, next_due - perf_counter()),
                    )
                else:
                    wait_timeout = remaining
                if wait_timeout <= 0:
                    continue
                done, pending = wait(
                    pending_futures,
                    timeout=wait_timeout,
                    return_when=FIRST_COMPLETED,
                )
                if not done:
                    if context.remaining_seconds <= 0:
                        statuses.extend(
                            _finish_sources_at_deadline(
                                context,
                                {
                                    result.source
                                    for result in statuses
                                },
                            )
                        )
                        break
                    continue
                pending_futures = set(pending)
                for future in done:
                    source = futures[future]
                    elapsed_ms = _elapsed_ms(source_started_at[source])
                    try:
                        fetched_papers = future.result()
                        if not isinstance(fetched_papers, list):
                            raise RuntimeError(
                                f"{source} 执行器必须返回 Paper 列表"
                            )
                        if any(
                            not isinstance(paper, Paper)
                            for paper in fetched_papers
                        ):
                            raise RuntimeError(
                                f"{source} 执行器返回了非 Paper 数据"
                            )
                        fetched_papers = fetched_papers[
                            : context.limit_per_source
                        ]
                        quality = apply_quality_gate(
                            fetched_papers,
                            include_low_quality=context.include_low_quality,
                        )
                        source_papers = quality.papers
                        status = "success" if fetched_papers else "empty"
                        papers.extend(source_papers)
                        result = SourceFetchResult(
                            source=source,
                            status=status,
                            fetched_count=len(fetched_papers),
                            quality_retained_count=len(source_papers),
                            elapsed_ms=elapsed_ms,
                            filtered_count=(
                                quality.report.total_filtered_count
                            ),
                            filter_reasons=dict(
                                quality.report.reason_counts
                            ),
                        )
                        context.source_finished(
                            source,
                            status,
                            len(fetched_papers),
                            quality_retained_count=len(source_papers),
                            elapsed_ms=elapsed_ms,
                            filtered_count=(
                                quality.report.total_filtered_count
                            ),
                            filter_reasons=dict(
                                quality.report.reason_counts
                            ),
                        )
                    except Exception as exc:
                        if isinstance(exc, OperationCancelledError):
                            raise
                        if isinstance(exc, DeadlineExceededError):
                            message = "来源达到任务绝对截止时间"
                            result = SourceFetchResult(
                                source=source,
                                status="timed_out",
                                fetched_count=0,
                                quality_retained_count=0,
                                error_type=exc.__class__.__name__,
                                error_message=message,
                                elapsed_ms=elapsed_ms,
                                retryable=True,
                                error_code="deadline_exceeded",
                            )
                            context.source_finished(
                                source,
                                "timed_out",
                                fetched_count=0,
                                quality_retained_count=0,
                                error=message,
                                error_code="deadline_exceeded",
                                elapsed_ms=elapsed_ms,
                                retryable=True,
                            )
                        elif isinstance(exc, ApiTimeoutError):
                            message = "来源请求超过上游超时预算"
                            result = SourceFetchResult(
                                source=source,
                                status="timed_out",
                                fetched_count=0,
                                quality_retained_count=0,
                                error_type=exc.__class__.__name__,
                                error_message=message,
                                elapsed_ms=elapsed_ms,
                                retryable=True,
                                error_code="api_timeout",
                            )
                            context.source_finished(
                                source,
                                "timed_out",
                                fetched_count=0,
                                quality_retained_count=0,
                                error=message,
                                error_code="api_timeout",
                                elapsed_ms=elapsed_ms,
                                retryable=True,
                            )
                        else:
                            error_code, message = classify_exception(
                                exc,
                            )
                            result = SourceFetchResult(
                                source=source,
                                status="failed",
                                fetched_count=0,
                                quality_retained_count=0,
                                error_type=exc.__class__.__name__,
                                error_message=message,
                                elapsed_ms=elapsed_ms,
                                retryable=bool(
                                    getattr(exc, "retryable", False)
                                ),
                                error_code=error_code,
                            )
                            context.source_finished(
                                source,
                                "failed",
                                fetched_count=0,
                                quality_retained_count=0,
                                error=message,
                                error_code=error_code,
                                elapsed_ms=elapsed_ms,
                                retryable=bool(
                                    getattr(exc, "retryable", False)
                                ),
                            )
                    statuses.append(result)
                    completed += 1
                    context.stage(
                        "fetching_sources",
                        5 + int(75 * completed / len(context.sources)),
                    )

            return papers, statuses
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

    def _run_demo(self, context: JobExecutionContext) -> PipelineResult:
        papers = _load_demo_papers(
            self.demo_fixture_dir / "sample_papers.json"
        )
        citations = _load_demo_citations(
            self.demo_fixture_dir / "sample_citations.json"
        )
        quality = apply_quality_gate(
            papers,
            include_low_quality=context.include_low_quality,
        )
        papers = quality.papers
        quality_by_source = {
            report.source: report for report in quality.report.sources
        }
        source_results: list[SourceFetchResult] = []
        for source in context.sources:
            started = perf_counter()
            count = _demo_source_count(papers, source)
            status = "success" if count else "empty"
            elapsed_ms = _elapsed_ms(started)
            source_quality = quality_by_source.get(source)
            context.source_started(source)
            context.source_finished(
                source,
                status,
                fetched_count=(
                    source_quality.fetched_count
                    if source_quality is not None
                    else count
                ),
                quality_retained_count=(
                    source_quality.retained_count
                    if source_quality is not None
                    else count
                ),
                elapsed_ms=elapsed_ms,
                filtered_count=(
                    source_quality.filtered_count
                    if source_quality is not None
                    else 0
                ),
                filter_reasons=(
                    source_quality.reason_counts
                    if source_quality is not None
                    else {}
                ),
            )
            source_results.append(
                SourceFetchResult(
                    source=source,
                    status=status,
                    fetched_count=(
                        source_quality.fetched_count
                        if source_quality is not None
                        else count
                    ),
                    quality_retained_count=(
                        source_quality.retained_count
                        if source_quality is not None
                        else count
                    ),
                    elapsed_ms=elapsed_ms,
                    filtered_count=(
                        source_quality.filtered_count
                        if source_quality is not None
                        else 0
                    ),
                    filter_reasons=(
                        source_quality.reason_counts
                        if source_quality is not None
                        else {}
                    ),
                )
            )
        context.stage("analyzing", 85)
        result = run_pipeline(
            context.topic,
            context.start_year,
            context.end_year,
            papers,
            citations,
            source_results=source_results,
            candidate_reference_count=len(citations),
            include_low_quality=context.include_low_quality,
            quality_report=quality.report,
        )
        context.stage("serializing", 95)
        return result


def _invoke_fetcher(
    fetcher: Callable[..., list[Paper]],
    source: str,
    context: JobExecutionContext,
    remaining_seconds: float,
) -> list[Paper]:
    kwargs: dict[str, Any] = {}
    if _supports_keyword(fetcher, "timeout"):
        kwargs["timeout"] = max(0.01, remaining_seconds)
    if _supports_keyword(fetcher, "deadline"):
        kwargs["deadline"] = context.deadline_monotonic
    if _supports_keyword(fetcher, "stop_requested"):
        kwargs["stop_requested"] = context.cancel_requested
    if _supports_keyword(fetcher, "max_retries"):
        kwargs["max_retries"] = 0
    if _supports_keyword(fetcher, "retry_delay"):
        kwargs["retry_delay"] = 0
    if _supports_keyword(fetcher, "force_refresh"):
        kwargs["force_refresh"] = context.force_refresh
    elif context.force_refresh:
        raise ValidationError(f"{source} 执行器不支持 force_refresh")
    return fetcher(
        context.topic,
        context.start_year,
        context.end_year,
        context.limit_per_source,
        **kwargs,
    )


def _finish_sources_at_deadline(
    context: JobExecutionContext,
    completed_sources: set[str],
) -> list[SourceFetchResult]:
    results: list[SourceFetchResult] = []
    for source in context.sources:
        if source in completed_sources:
            continue
        message = "来源达到任务绝对截止时间"
        context.source_finished(
            source,
            "timed_out",
            fetched_count=0,
            quality_retained_count=0,
            error=message,
            error_code="deadline_exceeded",
            elapsed_ms=0.0,
            retryable=True,
        )
        results.append(
            SourceFetchResult(
                source=source,
                status="timed_out",
                fetched_count=0,
                quality_retained_count=0,
                error_type="DeadlineExceededError",
                error_message=message,
                elapsed_ms=0.0,
                retryable=True,
                error_code="deadline_exceeded",
            )
        )
    return results


def _elapsed_ms(started: float) -> float:
    return max(0.001, round((perf_counter() - started) * 1000, 3))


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


def _demo_source_count(papers: list[Paper], source: str) -> int:
    return sum(source in paper.source for paper in papers)


def _load_retry_snapshot(
    snapshot: Mapping[str, Any],
) -> tuple[list[Paper], list[Citation], list[SourceFetchResult]]:
    papers = [
        Paper.from_dict(item)
        for item in snapshot.get("papers", [])
        if isinstance(item, dict)
    ]
    citations = [
        Citation.from_dict(item)
        for item in snapshot.get("citations", [])
        if isinstance(item, dict) and isinstance(item.get("source"), str)
    ]
    statuses = [
        _source_result_from_snapshot(item)
        for item in snapshot.get("source_results", [])
        if isinstance(item, dict)
    ]
    return papers, citations, statuses


def _source_result_from_snapshot(
    item: Mapping[str, Any],
) -> SourceFetchResult:
    quality_retained_count = _non_negative_int(
        item.get(
            "quality_retained_count",
            item.get(
                "retained_count",
                item.get("paper_count"),
            ),
        ),
        0,
    )
    filtered_count = _non_negative_int(
        item.get("filtered_count"),
        0,
    )
    return SourceFetchResult(
        source=str(item.get("source", "")),
        status=str(item.get("status", "failed")),
        fetched_count=_non_negative_int(
            item.get("fetched_count"),
            quality_retained_count + filtered_count,
        ),
        quality_retained_count=quality_retained_count,
        deduplicated_count=_non_negative_int(
            item.get("deduplicated_count"),
            0,
        ),
        error_message=(
            str(item["error"])
            if item.get("error")
            else None
        ),
        elapsed_ms=_non_negative_float(item.get("elapsed_ms")),
        retryable=bool(item.get("retryable", False)),
        filtered_count=filtered_count,
        filter_reasons={
            str(reason): _non_negative_int(count, 0)
            for reason, count in (
                item.get("filter_reasons", {}).items()
                if isinstance(item.get("filter_reasons"), Mapping)
                else ()
            )
            if isinstance(reason, str)
        },
        error_code=(
            str(item["error_code"])
            if item.get("error_code")
            else None
        ),
    )


def _merge_citations(
    *groups: list[Citation],
) -> list[Citation]:
    merged: dict[tuple[str, str, str], Citation] = {}
    for group in groups:
        for citation in group:
            key = (
                citation.source,
                citation.source_paper_id or "",
                citation.target_paper_id or "",
            )
            merged[key] = citation
    return [
        merged[key]
        for key in sorted(merged)
    ]


def _non_negative_int(value: Any, fallback: int) -> int:
    if isinstance(value, bool):
        return fallback
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return fallback


def _non_negative_float(value: Any) -> float:
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return 0.0


def _load_demo_papers(path: Path) -> list[Paper]:
    payload = _read_demo_json(path)
    if not isinstance(payload, list):
        raise ValidationError("demo papers fixture must be a list")
    return [Paper.from_dict(item) for item in payload]


def _load_demo_citations(path: Path) -> list[Citation]:
    payload = _read_demo_json(path)
    if not isinstance(payload, list):
        raise ValidationError("demo citations fixture must be a list")
    return [Citation.from_dict(item) for item in payload]


def _read_demo_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
