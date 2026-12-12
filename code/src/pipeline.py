"""Offline pipeline from standardized papers to traceable analysis products."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

import networkx as nx

from src.analysis import (
    DirectionRecommendation,
    TrendReport,
    TopicSuggestion,
    analyze_trends,
    build_citation_graph,
    build_keyword_graph,
    explain_direction_readiness,
    explain_suggestion_readiness,
    extract_keywords,
    recommend_directions,
    recommend_topics,
)
from src.apis.aggregator import SourceFetchResult
from src.models import Author, Citation, Keyword, Paper, Venue
from src.processing import (
    DeduplicateResult,
    QualityReport,
    align_authors,
    align_venues,
    annotate_metadata_completeness,
    apply_quality_gate,
    complete_paper_authors,
    deduplicate_papers,
    empty_quality_report,
)
from src.utils.errors import CooperativeStop, ValidationError


@dataclass
class PipelineResult:
    """All analysis products produced by one offline pipeline run."""

    topic: str
    start_year: int
    end_year: int
    papers: list[Paper]
    citations: list[Citation]
    source_counts: dict[str, int]
    deduplicate_result: DeduplicateResult
    keywords: list[Keyword]
    trend_report: TrendReport
    keyword_graph: nx.Graph
    citation_graph: nx.DiGraph
    suggestions: list[TopicSuggestion]
    readiness_messages: list[str]
    unmatched_citation_count: int = 0
    source_statuses: dict[str, str] = field(default_factory=dict)
    source_errors: dict[str, str] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    authors: list[Author] = field(default_factory=list)
    venues: list[Venue] = field(default_factory=list)
    citation_record_count: int = 0
    citation_edge_count: int = 0
    candidate_reference_count: int = 0
    unmatched_citation_reasons: dict[str, int] = field(
        default_factory=dict
    )
    keyword_graph_stats: dict[str, Any] = field(default_factory=dict)
    source_results: list[SourceFetchResult] = field(default_factory=list)
    quality_report: QualityReport = field(default_factory=empty_quality_report)
    include_low_quality: bool = False
    direction_recommendations: list[DirectionRecommendation] = field(
        default_factory=list
    )
    direction_readiness_messages: list[str] = field(
        default_factory=list
    )

    def __post_init__(self) -> None:
        if self.citation_record_count == 0 and self.citations:
            self.citation_record_count = len(self.citations)
        if self.candidate_reference_count == 0:
            self.candidate_reference_count = (
                self.citation_record_count
                + self.unmatched_citation_count
            )
        if (
            self.citation_edge_count == 0
            and self.citation_graph is not None
        ):
            self.citation_edge_count = self.citation_graph.number_of_edges()
        if (
            not self.keyword_graph_stats
            and self.keyword_graph is not None
        ):
            self.keyword_graph_stats = dict(self.keyword_graph.graph)

    @property
    def total_count(self) -> int:
        return self.deduplicate_result.total_count

    @property
    def fetched_count(self) -> int:
        return self.quality_report.total_fetched_count

    @property
    def quality_retained_count(self) -> int:
        return self.quality_report.total_quality_retained_count

    @property
    def deduplicated_count(self) -> int:
        return self.deduplicate_result.unique_count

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
        """Backward-compatible count of matched citation records."""
        return self.citation_record_count


def run_pipeline(
    topic: str,
    start_year: int,
    end_year: int,
    papers: list[Paper],
    citations: list[Citation] | None = None,
    *,
    top_n: int = 5,
    source_results: list[SourceFetchResult] | None = None,
    citation_unmatched_reasons: Mapping[str, int] | None = None,
    candidate_reference_count: int | None = None,
    include_low_quality: bool = False,
    quality_report: QualityReport | None = None,
    check_stop: Any = None,
) -> PipelineResult:
    """Deduplicate and analyze a bounded collection without hiding failures."""
    normalized_topic = _validate_topic(topic)
    _validate_years(start_year, end_year)
    _validate_papers(papers)
    citation_records = [] if citations is None else citations
    _validate_citations(citation_records)
    validated_sources = _validate_source_results(source_results)
    external_unmatched = _validate_reason_counts(
        citation_unmatched_reasons
    )
    candidate_count = _validate_optional_non_negative_int(
        candidate_reference_count,
        "candidate_reference_count",
    )
    if not _is_positive_int(top_n):
        raise ValidationError("top_n must be a positive integer")
    if not isinstance(include_low_quality, bool):
        raise ValidationError("include_low_quality must be a boolean")
    if check_stop is not None and not callable(check_stop):
        raise ValidationError("check_stop must be callable or None")
    if quality_report is not None and not isinstance(
        quality_report,
        QualityReport,
    ):
        raise ValidationError(
            "quality_report must be a QualityReport or None"
        )

    if quality_report is None:
        quality_gate = apply_quality_gate(
            papers,
            include_low_quality=include_low_quality,
        )
        papers = quality_gate.papers
        quality_report = quality_gate.report
    else:
        papers = [
            annotate_metadata_completeness(
                complete_paper_authors(paper)
            )
            for paper in papers
        ]
    deduplicate_result = deduplicate_papers(papers)
    unique_papers = deduplicate_result.unique_papers
    remapped_citations, local_unmatched = _remap_citations(
        citation_records,
        unique_papers,
    )
    unmatched_reasons = _merge_reason_counts(
        local_unmatched,
        external_unmatched,
    )
    if candidate_count is None:
        candidate_count = len(remapped_citations) + sum(
            unmatched_reasons.values()
        )

    errors: dict[str, str] = {}
    authors = _run_component(
        "authors",
        errors,
        lambda: align_authors(
            unique_papers,
            check_stop=check_stop,
        ),
        fallback=[],
    )
    venues = _run_component(
        "venues",
        errors,
        lambda: align_venues(unique_papers),
        fallback=[],
    )

    keywords: list[Keyword] = []
    trend_report = _empty_trend_report()
    keyword_graph = _empty_keyword_graph()
    citation_graph = nx.DiGraph()
    suggestions: list[TopicSuggestion] = []
    readiness_messages: list[str] = []
    direction_recommendations: list[DirectionRecommendation] = []
    direction_readiness_messages: list[str] = []

    keywords_ok = True
    try:
        keywords = extract_keywords(unique_papers, top_n=None)
    except Exception as exc:
        keywords_ok = False
        errors["keywords"] = _error_text(exc)

    trend_ok = False
    if keywords_ok:
        trend_report = _run_component(
            "trend",
            errors,
            lambda: analyze_trends(unique_papers, keywords),
            fallback=_empty_trend_report(),
        )
        trend_ok = "trend" not in errors

    graph_ok = False
    if keywords_ok:
        keyword_graph = _run_component(
            "keyword_graph",
            errors,
            lambda: build_keyword_graph(
                unique_papers,
                keywords=keywords,
            ),
            fallback=_empty_keyword_graph(),
        )
        graph_ok = "keyword_graph" not in errors

    citation_graph = _run_component(
        "citation_graph",
        errors,
        lambda: build_citation_graph(remapped_citations),
        fallback=nx.DiGraph(),
    )
    citation_graph_ok = "citation_graph" not in errors

    if trend_ok and graph_ok and citation_graph_ok:
        try:
            readiness_messages = explain_suggestion_readiness(
                trend_report,
                keyword_graph,
                citation_graph,
                unique_papers,
                top_n=top_n,
            )
        except Exception as exc:
            errors["readiness"] = _error_text(exc)
        try:
            suggestions = recommend_topics(
                trend_report,
                keyword_graph,
                citation_graph,
                unique_papers,
                top_n=top_n,
            )
        except Exception as exc:
            errors["suggestions"] = _error_text(exc)
        try:
            direction_readiness_messages = explain_direction_readiness(
                trend_report,
                keyword_graph,
                citation_graph,
                unique_papers,
            )
        except Exception as exc:
            errors["direction_readiness"] = _error_text(exc)
        try:
            direction_recommendations = recommend_directions(
                trend_report,
                keyword_graph,
                citation_graph,
                unique_papers,
            )
        except Exception as exc:
            errors["direction_recommendations"] = _error_text(exc)
    else:
        readiness_messages = [
            "趋势、关键词图或引用图分析未完成，暂不能生成选题建议。"
        ]
        direction_readiness_messages = [
            "趋势、关键词图或引用图分析未完成，暂不能生成方向推荐。"
        ]

    source_counts = _source_counts(papers, validated_sources)
    source_results = [
        replace(
            source,
            deduplicated_count=source_counts.get(source.source, 0),
        )
        for source in validated_sources
    ]
    quality_report = replace(
        quality_report,
        total_deduplicated_count=len(unique_papers),
    )
    source_statuses, source_errors = _source_metadata(
        source_results,
        source_counts,
    )
    return PipelineResult(
        topic=normalized_topic,
        start_year=start_year,
        end_year=end_year,
        papers=unique_papers,
        citations=remapped_citations,
        source_counts=source_counts,
        deduplicate_result=deduplicate_result,
        keywords=keywords,
        trend_report=trend_report,
        keyword_graph=keyword_graph,
        citation_graph=citation_graph,
        suggestions=suggestions,
        readiness_messages=readiness_messages,
        unmatched_citation_count=sum(unmatched_reasons.values()),
        source_statuses=source_statuses,
        source_errors=source_errors,
        errors=errors,
        authors=authors,
        venues=venues,
        citation_record_count=len(remapped_citations),
        citation_edge_count=citation_graph.number_of_edges(),
        candidate_reference_count=candidate_count,
        unmatched_citation_reasons=unmatched_reasons,
        keyword_graph_stats=dict(keyword_graph.graph),
        source_results=source_results,
        quality_report=quality_report,
        include_low_quality=include_low_quality,
        direction_recommendations=direction_recommendations,
        direction_readiness_messages=(
            direction_readiness_messages
        ),
    )


def _run_component(
    name: str,
    errors: dict[str, str],
    operation: Any,
    *,
    fallback: Any,
) -> Any:
    try:
        value = operation()
    except CooperativeStop:
        raise
    except Exception as exc:
        errors[name] = _error_text(exc)
        return fallback
    return value


def _validate_topic(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("topic cannot be empty")
    return " ".join(value.split())


def _validate_years(start_year: Any, end_year: Any) -> None:
    if not _is_int(start_year):
        raise ValidationError("start_year must be an integer")
    if not _is_int(end_year):
        raise ValidationError("end_year must be an integer")
    if not 1 <= start_year <= 9999 or not 1 <= end_year <= 9999:
        raise ValidationError("years must be between 1 and 9999")
    if start_year > end_year:
        raise ValidationError(
            "start_year must be less than or equal to end_year"
        )


def _validate_papers(value: Any) -> None:
    if not isinstance(value, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in value):
        raise ValidationError("papers must contain Paper instances")


def _validate_citations(value: Any) -> None:
    if not isinstance(value, list):
        raise ValidationError("citations must be a list")
    if any(not isinstance(citation, Citation) for citation in value):
        raise ValidationError("citations must contain Citation instances")


def _validate_source_results(
    value: list[SourceFetchResult] | None,
) -> list[SourceFetchResult]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError("source_results must be a list or None")
    if any(not isinstance(result, SourceFetchResult) for result in value):
        raise ValidationError(
            "source_results must contain SourceFetchResult instances"
        )
    return list(value)


def _validate_reason_counts(
    value: Mapping[str, int] | None,
) -> dict[str, int]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ValidationError(
            "citation_unmatched_reasons must be a mapping or None"
        )
    result: dict[str, int] = {}
    for reason, count in value.items():
        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError(
                "citation unmatched reasons must be non-empty strings"
            )
        if not _is_int(count) or count < 0:
            raise ValidationError(
                "citation unmatched reason counts must be non-negative integers"
            )
        if count:
            result[reason.strip()] = count
    return dict(sorted(result.items()))


def _validate_optional_non_negative_int(
    value: int | None,
    name: str,
) -> int | None:
    if value is None:
        return None
    if not _is_int(value) or value < 0:
        raise ValidationError(
            f"{name} must be a non-negative integer or None"
        )
    return value


def _remap_citations(
    citations: list[Citation],
    papers: list[Paper],
) -> tuple[list[Citation], dict[str, int]]:
    paper_ids = {
        paper_id
        for paper in papers
        if (paper_id := _clean_id(paper.paper_id)) is not None
    }
    aliases: dict[str, str] = {
        paper_id: paper_id for paper_id in paper_ids
    }
    for paper in papers:
        if _clean_id(paper.paper_id) is None:
            continue
        for merged_id in paper.merged_paper_ids:
            merged_id = _clean_id(merged_id)
            if merged_id is not None and merged_id not in aliases:
                aliases[merged_id] = paper.paper_id

    remapped: list[Citation] = []
    reasons: Counter[str] = Counter()
    for citation in sorted(
        citations,
        key=lambda item: (
            str(item.citation_id or "").casefold(),
            str(item.citation_id or ""),
            str(item.source_paper_id or "").casefold(),
            str(item.target_paper_id or "").casefold(),
        ),
    ):
        source_id = _clean_id(citation.source_paper_id)
        target_id = _clean_id(citation.target_paper_id)
        cited_id = aliases.get(source_id or "")
        citing_id = aliases.get(target_id or "")
        if source_id is None and target_id is None:
            reasons["citation_endpoint_ids_missing"] += 1
            continue
        if source_id is None:
            reasons["source_paper_id_missing"] += 1
            continue
        if target_id is None:
            reasons["target_paper_id_missing"] += 1
            continue
        if cited_id is None and citing_id is None:
            reasons["citation_endpoints_not_found"] += 1
            continue
        if cited_id is None:
            reasons["source_paper_not_found"] += 1
            continue
        if citing_id is None:
            reasons["target_paper_not_found"] += 1
            continue
        remapped.append(
            Citation(
                citation_id=(
                    _clean_id(citation.citation_id)
                    or f"{citation.source}:{cited_id}->{citing_id}"
                ),
                source_paper_id=cited_id,
                target_paper_id=citing_id,
                source=citation.source,
            )
        )
    return remapped, dict(sorted(reasons.items()))


def _merge_reason_counts(*groups: Mapping[str, int]) -> dict[str, int]:
    merged: Counter[str] = Counter()
    for group in groups:
        merged.update(group)
    return {
        reason: merged[reason]
        for reason in sorted(merged)
        if merged[reason]
    }


def _source_counts(
    papers: list[Paper],
    source_results: list[SourceFetchResult],
) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for paper in papers:
        for source in paper.source:
            if isinstance(source, str) and source.strip():
                counts[source.strip().casefold()] += 1
    for result in source_results:
        counts.setdefault(result.source, 0)
    return dict(sorted(counts.items()))


def _source_metadata(
    source_results: list[SourceFetchResult],
    source_counts: dict[str, int],
) -> tuple[dict[str, str], dict[str, str]]:
    statuses = {
        result.source: result.status
        for result in source_results
    }
    if not source_results:
        for source, count in source_counts.items():
            statuses[source] = "success" if count > 0 else "empty"
    errors = {
        result.source: result.error_message or ""
        for result in source_results
        if result.status not in {"success", "empty"}
    }
    return dict(sorted(statuses.items())), dict(sorted(errors.items()))


def _empty_trend_report() -> TrendReport:
    return TrendReport(
        papers_by_year={},
        keyword_frequency_by_year={},
        rising_keywords=[],
        stable_keywords=[],
        declining_keywords=[],
    )


def _empty_keyword_graph() -> nx.Graph:
    graph = nx.Graph(
        graph_type="keyword_cooccurrence",
        directed=False,
        paper_count=0,
        keyword_count=0,
        node_count=0,
        edge_count=0,
        candidate_edge_count=0,
        candidate_pair_count=0,
        skipped_low_support_edge_count=0,
        truncated_paper_count=0,
        truncated_keyword_assignment_count=0,
    )
    return graph


def _error_text(exc: Exception) -> str:
    return str(exc).strip() or exc.__class__.__name__


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_positive_int(value: Any) -> bool:
    return _is_int(value) and value > 0


def _clean_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None
