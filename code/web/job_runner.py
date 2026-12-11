"""Online and offline pipeline execution for background jobs."""

from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from inspect import Parameter, signature
import json
from pathlib import Path
from typing import Any, Callable, Mapping

from src.apis import (
    SourceFetchResult,
    extract_citations_with_diagnostics,
    fetch_arxiv_papers,
    fetch_crossref_papers,
    fetch_openalex_papers,
    fetch_semantic_scholar_papers,
)
from src.models import Citation, Paper
from src.pipeline import PipelineResult, run_pipeline
from src.utils.errors import ValidationError
from web.job_models import (
    JobExecutionContext,
    JobTimedOutError,
    classify_exception,
)


DEFAULT_FETCHERS = {
    "crossref": fetch_crossref_papers,
    "openalex": fetch_openalex_papers,
    "semantic_scholar": fetch_semantic_scholar_papers,
    "arxiv": fetch_arxiv_papers,
}
DEFAULT_DEMO_FIXTURE_DIR = (
    Path(__file__).resolve().parents[1] / "tests" / "fixtures"
)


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
            else DEFAULT_DEMO_FIXTURE_DIR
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
                        error_code, message = classify_exception(
                            exc,
                            context.api_key,
                        )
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
                            error_code,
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
        papers = _load_demo_papers(
            self.demo_fixture_dir / "sample_papers.json"
        )
        citations = _load_demo_citations(
            self.demo_fixture_dir / "sample_citations.json"
        )
        source_results: list[SourceFetchResult] = []
        for source in context.sources:
            count = _demo_source_count(papers, source)
            status = "success" if count else "empty"
            context.source_started(source)
            context.source_finished(source, status, count)
            source_results.append(
                SourceFetchResult(
                    source=source,
                    status=status,
                    paper_count=count,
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
    if source == "semantic_scholar" and _supports_keyword(
        fetcher,
        "include_references",
    ):
        kwargs["include_references"] = context.include_references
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


def _demo_source_count(papers: list[Paper], source: str) -> int:
    return sum(source in paper.source for paper in papers)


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
