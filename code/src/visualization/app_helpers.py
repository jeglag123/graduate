"""Stable analysis state shared across Streamlit script reruns."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import networkx as nx

from src.analysis import (
    TrendReport,
    analyze_trends,
    build_citation_graph,
    build_keyword_graph,
    explain_suggestion_readiness,
    extract_keywords,
    recommend_topics,
)
from src.apis import MultiSourceFetchResult
from src.models import Keyword
from src.pipeline import PipelineResult
from src.processing import align_authors, align_venues


@dataclass
class AnalysisBundle:
    """Analysis products generated from one multi-source result."""

    keywords: list[Keyword] = field(default_factory=list)
    trend_report: TrendReport | None = None
    keyword_graph: nx.Graph | None = None
    citation_graph: nx.DiGraph | None = None
    suggestions: list[Any] = field(default_factory=list)
    readiness_messages: list[str] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)


def build_analysis_bundle(
    result: MultiSourceFetchResult,
) -> AnalysisBundle:
    """Compute each analysis independently so one failure cannot stop the page."""
    bundle = AnalysisBundle()
    papers = result.papers

    try:
        bundle.keywords = extract_keywords(papers, top_n=None)
    except Exception as exc:
        bundle.errors["keywords"] = _error_text(exc)

    try:
        bundle.trend_report = analyze_trends(
            papers,
            bundle.keywords,
        )
    except Exception as exc:
        bundle.errors["trend"] = _error_text(exc)

    try:
        bundle.keyword_graph = build_keyword_graph(
            papers,
            keywords=bundle.keywords,
        )
    except Exception as exc:
        bundle.errors["keyword_graph"] = _error_text(exc)

    try:
        bundle.citation_graph = build_citation_graph(result.citations)
    except Exception as exc:
        bundle.errors["citation_graph"] = _error_text(exc)

    if (
        bundle.trend_report is not None
        and bundle.keyword_graph is not None
        and bundle.citation_graph is not None
    ):
        try:
            bundle.readiness_messages = explain_suggestion_readiness(
                bundle.trend_report,
                bundle.keyword_graph,
                bundle.citation_graph,
                papers,
            )
            bundle.suggestions = recommend_topics(
                bundle.trend_report,
                bundle.keyword_graph,
                bundle.citation_graph,
                papers,
            )
        except Exception as exc:
            bundle.errors["suggestions"] = _error_text(exc)
    else:
        bundle.readiness_messages = [
            "趋势、关键词图或引用图分析未完成，暂不能生成选题建议。"
        ]
    return bundle


def build_pipeline_result_from_fetch_result(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle,
) -> PipelineResult:
    """Convert a stable UI analysis state into the export pipeline result."""
    errors = dict(bundle.errors)
    try:
        authors = align_authors(result.papers)
    except Exception as exc:
        authors = []
        errors["authors"] = _error_text(exc)
    try:
        venues = align_venues(result.papers)
    except Exception as exc:
        venues = []
        errors["venues"] = _error_text(exc)
    keyword_graph = bundle.keyword_graph
    citation_graph = bundle.citation_graph
    return PipelineResult(
        topic=result.topic,
        start_year=result.start_year,
        end_year=result.end_year,
        papers=result.papers,
        citations=result.citations,
        source_counts={
            status.source: status.paper_count
            for status in result.source_results
        },
        source_statuses={
            status.source: status.status
            for status in result.source_results
        },
        source_errors={
            status.source: status.error_message or ""
            for status in result.source_results
            if status.status == "failed"
        },
        deduplicate_result=result.deduplicate_result,
        keywords=bundle.keywords,
        trend_report=bundle.trend_report,
        keyword_graph=keyword_graph,
        citation_graph=citation_graph,
        suggestions=bundle.suggestions,
        readiness_messages=bundle.readiness_messages,
        errors=errors,
        authors=authors,
        venues=venues,
        citation_record_count=len(result.citations),
        candidate_reference_count=result.candidate_reference_count,
        citation_edge_count=(
            citation_graph.number_of_edges()
            if citation_graph is not None
            else 0
        ),
        unmatched_citation_count=result.unmatched_citation_count,
        unmatched_citation_reasons=dict(
            result.unmatched_citation_reasons
        ),
        keyword_graph_stats=(
            dict(keyword_graph.graph)
            if keyword_graph is not None
            else {}
        ),
        source_results=list(result.source_results),
    )


def _error_text(exc: Exception) -> str:
    return str(exc).strip() or exc.__class__.__name__
