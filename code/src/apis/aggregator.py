"""Aggregate the supported academic adapters with source-level status."""

from __future__ import annotations

import re
from inspect import Parameter, signature
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any
from urllib.parse import unquote, urlparse

from src.apis.arxiv import fetch_arxiv_papers
from src.apis.crossref import fetch_crossref_papers
from src.apis.openalex import fetch_openalex_papers
from src.apis.semantic_scholar import fetch_semantic_scholar_papers
from src.models import Citation, Paper, SUPPORTED_SOURCES
from src.processing import (
    DeduplicateResult,
    QualityReport,
    SourceQualityReport,
    apply_quality_gate,
    deduplicate_papers,
    empty_quality_report,
)
from src.utils.errors import AcademicPlatformError, RateLimitError, ValidationError


SourceFetcher = Callable[..., list[Paper]]


class InvalidSourceResultError(AcademicPlatformError):
    """Raised when an injected source fetcher violates the list contract."""


@dataclass(frozen=True, init=False)
class SourceFetchResult:
    """Outcome and explicitly named counts for one configured source."""

    source: str
    status: str
    fetched_count: int
    quality_retained_count: int
    deduplicated_count: int
    error_type: str | None = None
    error_message: str | None = None
    elapsed_ms: float = 0.0
    retryable: bool = False
    filtered_count: int = 0
    filter_reasons: dict[str, int] = field(default_factory=dict)
    error_code: str | None = None

    def __init__(
        self,
        source: str,
        status: str,
        paper_count: int | None = None,
        error_type: str | None = None,
        error_message: str | None = None,
        elapsed_ms: float = 0.0,
        retryable: bool = False,
        filtered_count: int = 0,
        filter_reasons: dict[str, int] | None = None,
        error_code: str | None = None,
        *,
        fetched_count: int | None = None,
        quality_retained_count: int | None = None,
        deduplicated_count: int = 0,
    ) -> None:
        retained = (
            max(0, int(quality_retained_count))
            if quality_retained_count is not None
            else max(0, int(paper_count or 0))
        )
        fetched = (
            max(0, int(fetched_count))
            if fetched_count is not None
            else retained + max(0, int(filtered_count))
        )
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "fetched_count", fetched)
        object.__setattr__(
            self,
            "quality_retained_count",
            retained,
        )
        object.__setattr__(
            self,
            "deduplicated_count",
            max(0, int(deduplicated_count)),
        )
        object.__setattr__(self, "error_type", error_type)
        object.__setattr__(self, "error_message", error_message)
        object.__setattr__(self, "elapsed_ms", float(elapsed_ms))
        object.__setattr__(self, "retryable", bool(retryable))
        object.__setattr__(self, "filtered_count", int(filtered_count))
        object.__setattr__(
            self,
            "filter_reasons",
            dict(filter_reasons or {}),
        )
        object.__setattr__(self, "error_code", error_code)

    @property
    def has_papers(self) -> bool:
        return self.quality_retained_count > 0

    @property
    def retained_count(self) -> int:
        """Backward-compatible alias for quality-retained records."""
        return self.quality_retained_count

    @property
    def paper_count(self) -> int:
        """Backward-compatible alias for quality-retained records."""
        return self.quality_retained_count


@dataclass
class MultiSourceFetchResult:
    """Combined result of a multi-source topic search."""

    topic: str
    start_year: int
    end_year: int
    requested_limit_per_source: int
    source_results: list[SourceFetchResult]
    papers: list[Paper]
    citations: list[Citation]
    deduplicate_result: DeduplicateResult
    candidate_reference_count: int = 0
    citation_record_count: int = 0
    unmatched_citation_count: int = 0
    unmatched_citation_reasons: dict[str, int] = field(
        default_factory=dict
    )
    quality_report: QualityReport = field(
        default_factory=empty_quality_report
    )
    include_low_quality: bool = False

    @property
    def total_fetched(self) -> int:
        return sum(result.fetched_count for result in self.source_results)

    @property
    def quality_retained_count(self) -> int:
        return sum(
            result.quality_retained_count
            for result in self.source_results
        )

    @property
    def unique_count(self) -> int:
        return self.deduplicate_result.unique_count

    @property
    def duplicate_count(self) -> int:
        return self.deduplicate_result.duplicate_count

    @property
    def duplicate_rate(self) -> float:
        return self.deduplicate_result.duplicate_rate

    @property
    def citation_count(self) -> int:
        return len(self.citations)

    @property
    def successful_source_count(self) -> int:
        return sum(
            result.status in {"success", "empty"}
            for result in self.source_results
        )

    @property
    def failed_source_count(self) -> int:
        return sum(
            result.status == "failed"
            for result in self.source_results
        )

    @property
    def partial_failure(self) -> bool:
        return self.failed_source_count > 0 and self.successful_source_count > 0

    @property
    def all_failed(self) -> bool:
        return bool(self.source_results) and self.successful_source_count == 0

    @property
    def has_papers(self) -> bool:
        return bool(self.papers)

    @property
    def failed_sources(self) -> list[SourceFetchResult]:
        return [
            result
            for result in self.source_results
            if result.status == "failed"
        ]


@dataclass(frozen=True)
class CitationExtractionResult:
    """Matched citation records plus traceable extraction diagnostics."""

    citations: list[Citation]
    candidate_reference_count: int
    unmatched_citation_count: int
    unmatched_citation_reasons: dict[str, int]


DEFAULT_SOURCE_FETCHERS: dict[str, SourceFetcher] = {
    "crossref": fetch_crossref_papers,
    "openalex": fetch_openalex_papers,
    "semantic_scholar": fetch_semantic_scholar_papers,
    "arxiv": fetch_arxiv_papers,
}


def fetch_papers(
    topic: str,
    start_year: int,
    end_year: int,
    sources: list[str],
    limit_per_source: int,
    *,
    fetchers: Mapping[str, SourceFetcher] | None = None,
    force_refresh: bool = False,
    include_low_quality: bool = False,
) -> MultiSourceFetchResult:
    """Fetch, normalize, deduplicate, and summarize selected academic sources."""
    normalized_sources = _validate_inputs(
        topic,
        start_year,
        end_year,
        sources,
        limit_per_source,
    )
    if not isinstance(force_refresh, bool):
        raise ValidationError("force_refresh must be a boolean")
    if not isinstance(include_low_quality, bool):
        raise ValidationError("include_low_quality must be a boolean")
    active_fetchers = (
        dict(DEFAULT_SOURCE_FETCHERS)
        if fetchers is None
        else dict(fetchers)
    )
    missing = [
        source
        for source in normalized_sources
        if not callable(active_fetchers.get(source))
    ]
    if missing:
        raise ValidationError(
            "missing fetcher for source(s): " + ", ".join(missing)
        )

    combined: list[Paper] = []
    statuses: list[SourceFetchResult] = []
    with ThreadPoolExecutor(
        max_workers=max(1, len(normalized_sources)),
        thread_name_prefix="academic-source",
    ) as executor:
        futures = {
            source: executor.submit(
                _fetch_one_source,
                active_fetchers[source],
                source,
                topic.strip(),
                start_year,
                end_year,
                limit_per_source,
                force_refresh,
                include_low_quality,
            )
            for source in normalized_sources
        }
        for source in normalized_sources:
            papers, status = futures[source].result()
            combined.extend(papers)
            statuses.append(status)

    deduplicate_result = deduplicate_papers(combined)
    citation_extraction = extract_citations_with_diagnostics(
        deduplicate_result.unique_papers
    )
    return MultiSourceFetchResult(
        topic=topic.strip(),
        start_year=start_year,
        end_year=end_year,
        requested_limit_per_source=limit_per_source,
        source_results=statuses,
        papers=deduplicate_result.unique_papers,
        citations=citation_extraction.citations,
        deduplicate_result=deduplicate_result,
        candidate_reference_count=(
            citation_extraction.candidate_reference_count
        ),
        citation_record_count=len(citation_extraction.citations),
        unmatched_citation_count=(
            citation_extraction.unmatched_citation_count
        ),
        unmatched_citation_reasons=dict(
            citation_extraction.unmatched_citation_reasons
        ),
        quality_report=build_quality_report_from_source_results(
            statuses,
            include_low_quality=include_low_quality,
        ),
        include_low_quality=include_low_quality,
    )


def _validate_inputs(
    topic: Any,
    start_year: Any,
    end_year: Any,
    sources: Any,
    limit_per_source: Any,
) -> list[str]:
    if not isinstance(topic, str) or not topic.strip():
        raise ValidationError("topic cannot be empty")
    if not _is_int(start_year):
        raise ValidationError("start_year must be an integer")
    if not _is_int(end_year):
        raise ValidationError("end_year must be an integer")
    if not 1 <= start_year <= 9999:
        raise ValidationError("start_year must be between 1 and 9999")
    if not 1 <= end_year <= 9999:
        raise ValidationError("end_year must be between 1 and 9999")
    if start_year > end_year:
        raise ValidationError(
            "start_year must be less than or equal to end_year"
        )
    if not isinstance(sources, list) or not sources:
        raise ValidationError("sources must be a non-empty list")
    if not _is_int(limit_per_source) or limit_per_source <= 0:
        raise ValidationError("limit_per_source must be a positive integer")

    normalized: list[str] = []
    seen: set[str] = set()
    for source in sources:
        if not isinstance(source, str):
            raise ValidationError(
                "sources must contain supported API names"
            )
        canonical = re.sub(
            r"[\s-]+",
            "_",
            source.strip().casefold(),
        )
        if canonical == "semanticscholar":
            canonical = "semantic_scholar"
        if canonical not in SUPPORTED_SOURCES:
            raise ValidationError(f"unsupported source: {source}")
        if canonical not in seen:
            normalized.append(canonical)
            seen.add(canonical)
    return normalized


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _fetch_one_source(
    fetcher: SourceFetcher,
    source: str,
    topic: str,
    start_year: int,
    end_year: int,
    limit_per_source: int,
    force_refresh: bool,
    include_low_quality: bool,
) -> tuple[list[Paper], SourceFetchResult]:
    started = perf_counter()
    fetched_count = 0
    filtered_count = 0
    filter_reasons: dict[str, int] = {}
    try:
        fetch_args = (topic, start_year, end_year, limit_per_source)
        if force_refresh:
            if not _supports_keyword(fetcher, "force_refresh"):
                raise InvalidSourceResultError(
                    f"{source} fetcher does not support force_refresh"
                )
            papers = fetcher(*fetch_args, force_refresh=True)
        else:
            papers = fetcher(*fetch_args)
        if not isinstance(papers, list):
            raise InvalidSourceResultError(
                f"{source} fetcher must return a list of Paper instances"
            )
        if any(not isinstance(paper, Paper) for paper in papers):
            raise InvalidSourceResultError(
                f"{source} fetcher must return only Paper instances"
            )
        papers = papers[:limit_per_source]
        fetched_count = len(papers)
        quality_result = apply_quality_gate(
            papers,
            include_low_quality=include_low_quality,
        )
        papers = quality_result.papers
        filtered_count = quality_result.report.total_filtered_count
        filter_reasons = dict(quality_result.report.reason_counts)
    except Exception as exc:
        message = str(exc).strip() or exc.__class__.__name__
        return [], SourceFetchResult(
            source=source,
            status="failed",
            fetched_count=0,
            quality_retained_count=0,
            error_type=exc.__class__.__name__,
            error_message=message,
            elapsed_ms=_elapsed_ms(started),
            retryable=bool(getattr(exc, "retryable", False)),
            error_code=(
                "rate_limited"
                if isinstance(exc, RateLimitError)
                else None
            ),
        )

    status = "success" if fetched_count else "empty"
    return papers, SourceFetchResult(
        source=source,
        status=status,
        fetched_count=fetched_count,
        quality_retained_count=len(papers),
        elapsed_ms=_elapsed_ms(started),
        filtered_count=filtered_count,
        filter_reasons=filter_reasons,
    )


def _elapsed_ms(started: float) -> float:
    return max(0.001, round((perf_counter() - started) * 1000, 3))


def build_quality_report_from_source_results(
    source_results: list[SourceFetchResult],
    *,
    include_low_quality: bool,
) -> QualityReport:
    sources = [
        SourceQualityReport(
            source=result.source,
            fetched_count=result.fetched_count,
            retained_count=result.retained_count,
            filtered_count=result.filtered_count,
            reason_counts=dict(sorted(result.filter_reasons.items())),
            elapsed_ms=result.elapsed_ms,
            retryable=result.retryable,
        )
        for result in source_results
    ]
    reason_counts: dict[str, int] = {}
    for result in source_results:
        for reason, count in result.filter_reasons.items():
            reason_counts[reason] = reason_counts.get(reason, 0) + count
    return QualityReport(
        total_fetched_count=sum(
            source.fetched_count for source in sources
        ),
        total_retained_count=sum(
            source.retained_count for source in sources
        ),
        total_filtered_count=sum(
            source.filtered_count for source in sources
        ),
        reason_counts=dict(sorted(reason_counts.items())),
        sources=sources,
        include_low_quality=include_low_quality,
    )


def _supports_keyword(fetcher: SourceFetcher, name: str) -> bool:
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


def extract_citations_from_papers(papers: list[Paper]) -> list[Citation]:
    """Extract links whose cited endpoint is present in the supplied papers."""
    return extract_citations_with_diagnostics(papers).citations


def extract_citations_with_diagnostics(
    papers: list[Paper],
) -> CitationExtractionResult:
    """Extract citation records and retain unmatched-reference reasons."""
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")
    if not papers:
        return CitationExtractionResult(
            citations=[],
            candidate_reference_count=0,
            unmatched_citation_count=0,
            unmatched_citation_reasons={},
        )

    aliases: dict[str, set[str]] = {}
    for paper in papers:
        for key in _paper_identifier_keys(paper):
            aliases.setdefault(key, set()).add(paper.paper_id)

    by_id = {paper.paper_id: paper for paper in papers}
    citations: dict[tuple[str, str, str], Citation] = {}
    candidate_reference_count = 0
    unmatched_reasons: dict[str, int] = {}
    for paper in sorted(
        papers,
        key=lambda item: (item.paper_id.casefold(), item.paper_id),
    ):
        for record_source, raw in _source_raw_records(paper):
            for reference in _reference_values(raw, record_source):
                candidate_reference_count += 1
                reference_keys = _reference_identifier_keys(reference)
                cited_ids: set[str] = set()
                for key in reference_keys:
                    cited_ids.update(aliases.get(key, set()))
                if not reference_keys:
                    _increment_reason(
                        unmatched_reasons,
                        "reference_identifier_missing",
                    )
                    continue
                if not cited_ids:
                    _increment_reason(
                        unmatched_reasons,
                        "reference_not_in_result_set",
                    )
                    continue
                if len(cited_ids) > 1:
                    _increment_reason(
                        unmatched_reasons,
                        "ambiguous_reference",
                    )
                    continue
                for cited_id in sorted(
                    cited_ids,
                    key=lambda value: (value.casefold(), value),
                ):
                    if cited_id not in by_id:
                        continue
                    citation_id = (
                        f"{record_source}:{cited_id}->{paper.paper_id}"
                    )
                    citations[
                        (record_source, cited_id, paper.paper_id)
                    ] = Citation(
                        citation_id=citation_id,
                        source_paper_id=cited_id,
                        target_paper_id=paper.paper_id,
                        source=record_source,
                    )
    ordered = [
        citations[key]
        for key in sorted(
            citations,
            key=lambda item: (
                item[0].casefold(),
                item[0],
                item[1].casefold(),
                item[1],
                item[2].casefold(),
                item[2],
            ),
        )
    ]
    return CitationExtractionResult(
        citations=ordered,
        candidate_reference_count=candidate_reference_count,
        unmatched_citation_count=sum(unmatched_reasons.values()),
        unmatched_citation_reasons=dict(sorted(unmatched_reasons.items())),
    )


def _increment_reason(reasons: dict[str, int], reason: str) -> None:
    reasons[reason] = reasons.get(reason, 0) + 1


def _paper_identifier_keys(paper: Paper) -> set[str]:
    keys = _identifier_keys(paper.paper_id)
    keys.update(_identifier_keys(paper.doi))
    for value in paper.merged_paper_ids:
        keys.update(_identifier_keys(value))
    records = list(paper.source_records)
    if not records:
        records = [
            {
                "paper_id": paper.paper_id,
                "source": paper.source,
                "raw": paper.raw,
            }
        ]
    if not any(record.get("raw") == paper.raw for record in records):
        records.append(
            {
                "paper_id": paper.paper_id,
                "source": paper.source,
                "raw": paper.raw,
            }
        )
    for record in records:
        if not isinstance(record, dict):
            continue
        keys.update(_identifier_keys(record.get("paper_id")))
        raw = record.get("raw")
        if isinstance(raw, dict):
            keys.update(_raw_identifier_keys(raw))
    return keys


def _source_raw_records(paper: Paper) -> list[tuple[str, dict[str, Any]]]:
    records: list[tuple[str, dict[str, Any]]] = []
    for record in paper.source_records:
        if not isinstance(record, dict):
            continue
        raw = record.get("raw")
        if not isinstance(raw, dict):
            continue
        source = _first_source(record.get("source")) or _first_source(
            paper.source
        )
        if source is not None:
            records.append((source, raw))
    if not records and isinstance(paper.raw, dict):
        source = _first_source(paper.source)
        if source is not None:
            records.append((source, paper.raw))
    return records


def _first_source(value: Any) -> str | None:
    if isinstance(value, str):
        normalized = re.sub(r"[\s-]+", "_", value.strip().casefold())
    elif isinstance(value, (list, tuple)):
        normalized = next(
            (
                re.sub(
                    r"[\s-]+",
                    "_",
                    item.strip().casefold(),
                )
                for item in value
                if isinstance(item, str) and item.strip()
            ),
            "",
        )
    else:
        return None
    return normalized if normalized in SUPPORTED_SOURCES else None


def _raw_identifier_keys(raw: dict[str, Any]) -> set[str]:
    values: list[Any] = [
        raw.get("id"),
        raw.get("DOI"),
        raw.get("doi"),
        raw.get("paperId"),
        raw.get("paper_id"),
    ]
    for key in ("externalIds", "external_ids"):
        external_ids = raw.get(key)
        if isinstance(external_ids, dict):
            values.extend(
                external_ids.get(identifier)
                for identifier in ("DOI", "doi", "ArXiv", "CorpusId")
            )
    keys: set[str] = set()
    for value in values:
        keys.update(_identifier_keys(value))
    return keys


def _reference_values(
    raw: dict[str, Any],
    source: str,
) -> list[Any]:
    if source == "openalex":
        values = raw.get("referenced_works")
        return values if isinstance(values, list) else []
    if source == "crossref":
        values = raw.get("reference")
        return values if isinstance(values, list) else []
    if source == "semantic_scholar":
        values = raw.get("references")
        if not isinstance(values, list):
            values = raw.get("reference")
        return values if isinstance(values, list) else []
    return []


def _reference_identifier_keys(reference: Any) -> set[str]:
    if isinstance(reference, str):
        return _identifier_keys(reference)
    if not isinstance(reference, dict):
        return set()

    values: list[Any] = [
        reference.get("id"),
        reference.get("DOI"),
        reference.get("doi"),
        reference.get("paperId"),
        reference.get("paper_id"),
        reference.get("url"),
    ]
    external_ids = reference.get("externalIds")
    if isinstance(external_ids, dict):
        values.extend(
            external_ids.get(identifier)
            for identifier in ("DOI", "doi", "ArXiv", "CorpusId")
        )
    keys: set[str] = set()
    for value in values:
        keys.update(_identifier_keys(value))
    return keys


def _identifier_keys(value: Any) -> set[str]:
    if not isinstance(value, str):
        return set()
    text = unquote(value.strip())
    if not text:
        return set()

    keys: set[str] = {text.casefold()}
    parsed = urlparse(text)
    if parsed.scheme in {"http", "https"}:
        host = parsed.netloc.casefold()
        path = parsed.path.strip("/")
        if host in {"doi.org", "dx.doi.org"}:
            keys.add("doi:" + path.casefold())
        elif host.endswith("openalex.org") and re.fullmatch(
            r"W\d+",
            path,
        ):
            keys.add("openalex:" + path.casefold())
        elif host.endswith("arxiv.org"):
            identifier = path.split("/", 1)[-1]
            identifier = re.sub(
                r"v\d+$",
                "",
                identifier,
                flags=re.IGNORECASE,
            )
            keys.add("arxiv:" + identifier.casefold())

    lowered = text.casefold()
    if lowered.startswith("doi:"):
        keys.add("doi:" + lowered[4:].strip())
    elif lowered.startswith("https://doi.org/"):
        keys.add("doi:" + lowered[16:].strip())
    if re.fullmatch(r"10\.\d{4,9}/\S+", lowered):
        keys.add("doi:" + lowered.rstrip(".,;"))
    if re.fullmatch(r"W\d+", text, flags=re.IGNORECASE):
        keys.add("openalex:" + text.casefold())
    if re.fullmatch(r"[0-9a-f]{40}", lowered):
        keys.add("semantic_scholar:" + lowered)

    prefix, separator, suffix = lowered.partition(":")
    if separator and prefix in SUPPORTED_SOURCES and suffix:
        if prefix == "crossref" or re.fullmatch(
            r"10\.\d{4,9}/\S+",
            suffix,
        ):
            keys.add("doi:" + suffix)
        elif prefix == "openalex":
            keys.add("openalex:" + suffix)
        elif prefix == "semantic_scholar":
            keys.add("semantic_scholar:" + suffix)
        elif prefix == "arxiv":
            keys.add("arxiv:" + suffix)
    return keys
