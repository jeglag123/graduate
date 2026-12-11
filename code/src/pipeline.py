"""Offline pipeline from standardized papers to analysis products."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import networkx as nx

from src.analysis import (
    TrendReport,
    TopicSuggestion,
    analyze_trends,
    build_citation_graph,
    build_keyword_graph,
    explain_suggestion_readiness,
    extract_keywords,
    recommend_topics,
)
from src.models import Citation, Keyword, Paper
from src.processing import DeduplicateResult, deduplicate_papers
from src.utils.errors import ValidationError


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

    @property
    def total_count(self) -> int:
        return self.deduplicate_result.total_count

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


def run_pipeline(
    topic: str,
    start_year: int,
    end_year: int,
    papers: list[Paper],
    citations: list[Citation] | None = None,
    *,
    top_n: int = 5,
) -> PipelineResult:
    """Deduplicate and analyze a bounded, already-fetched paper collection."""
    normalized_topic = _validate_topic(topic)
    _validate_years(start_year, end_year)
    _validate_papers(papers)
    citation_records = [] if citations is None else citations
    _validate_citations(citation_records)
    if not _is_positive_int(top_n):
        raise ValidationError("top_n must be a positive integer")

    deduplicate_result = deduplicate_papers(papers)
    unique_papers = deduplicate_result.unique_papers
    remapped_citations, unmatched_count = _remap_citations(
        citation_records,
        unique_papers,
    )

    keywords = extract_keywords(unique_papers, top_n=None)
    trend_report = analyze_trends(unique_papers, keywords)
    keyword_graph = build_keyword_graph(unique_papers)
    citation_graph = build_citation_graph(remapped_citations)
    readiness_messages = explain_suggestion_readiness(
        trend_report,
        keyword_graph,
        citation_graph,
        unique_papers,
        top_n=top_n,
    )
    suggestions = recommend_topics(
        trend_report,
        keyword_graph,
        citation_graph,
        unique_papers,
        top_n=top_n,
    )

    source_counts = _source_counts(papers)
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
        unmatched_citation_count=unmatched_count,
        source_statuses={
            source: "success" if count > 0 else "empty"
            for source, count in source_counts.items()
        },
    )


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


def _remap_citations(
    citations: list[Citation],
    papers: list[Paper],
) -> tuple[list[Citation], int]:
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
    unmatched = 0
    for citation in sorted(
        citations,
        key=lambda item: (
            str(item.citation_id or "").casefold(),
            str(item.citation_id or ""),
            str(item.source_paper_id or "").casefold(),
            str(item.target_paper_id or "").casefold(),
        ),
    ):
        cited_id = aliases.get(_clean_id(citation.source_paper_id) or "")
        citing_id = aliases.get(_clean_id(citation.target_paper_id) or "")
        if cited_id is None or citing_id is None:
            unmatched += 1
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
    return remapped, unmatched


def _source_counts(papers: list[Paper]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for paper in papers:
        for source in paper.source:
            if isinstance(source, str) and source.strip():
                counts[source.strip().casefold()] += 1
    return dict(sorted(counts.items()))


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_positive_int(value: Any) -> bool:
    return _is_int(value) and value > 0


def _clean_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None
