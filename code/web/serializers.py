"""JSON serializers for pipeline models and NetworkX graphs."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Any

import networkx as nx

from src.analysis import graph_to_edge_table, graph_to_node_table
from src.models import Author, Citation, Keyword, Paper, Venue
from src.pipeline import PipelineResult


DEFAULT_RESULT_PAPER_LIMIT = 500
DEFAULT_RESULT_KEYWORD_LIMIT = 200


def utc_now_iso() -> str:
    """Return a stable UTC timestamp for API responses."""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def serialize_job(job: Any) -> dict[str, Any]:
    """Serialize a job record without exposing request secrets."""
    reports = getattr(job, "reports", {})
    return {
        "job_id": job.job_id,
        "status": job.status,
        "progress": job.progress,
        "current_stage": job.current_stage,
        "topic": job.topic,
        "is_demo": job.is_demo,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "duration_seconds": job.duration_seconds,
        "timeout_seconds": job.timeout_seconds,
        "force_refresh": job.force_refresh,
        "include_references": job.include_references,
        "sources": [serialize_source_progress(source) for source in job.sources],
        "errors": list(job.errors),
        "report_formats": sorted(
            format_name
            for format_name, path in reports.items()
            if path is not None and Path(path).exists()
        ),
    }


def serialize_source_progress(source: Any) -> dict[str, Any]:
    """Serialize one source progress record."""
    return {
        "source": source.source,
        "status": source.status,
        "paper_count": source.paper_count,
        "elapsed_seconds": source.elapsed_seconds,
        "error": source.error,
        "error_code": source.error_code,
    }


def serialize_pipeline_result(
    result: PipelineResult,
    *,
    job_id: str = "",
    status: str = "completed",
    is_demo: bool = False,
    paper_limit: int = DEFAULT_RESULT_PAPER_LIMIT,
    keyword_limit: int = DEFAULT_RESULT_KEYWORD_LIMIT,
) -> dict[str, Any]:
    """Convert a complete pipeline result into the public JSON contract."""
    keyword_graph = serialize_graph(result.keyword_graph, directed=False)
    citation_graph = serialize_graph(result.citation_graph, directed=True)
    bounded_papers = result.papers[: max(0, int(paper_limit))]
    bounded_keywords = result.keywords[: max(0, int(keyword_limit))]
    return {
        "job_id": job_id,
        "status": status,
        "is_demo": is_demo,
        "query": {
            "topic": result.topic,
            "start_year": result.start_year,
            "end_year": result.end_year,
        },
        "summary": {
            "total_count": result.deduplicate_result.total_count,
            "unique_count": result.unique_count,
            "duplicate_count": result.duplicate_count,
            "duplicate_rate": result.duplicate_rate,
            "citation_record_count": result.citation_record_count,
            "citation_edge_count": result.citation_edge_count,
            "candidate_reference_count": result.candidate_reference_count,
            "unmatched_citation_count": result.unmatched_citation_count,
            "source_count": len(result.source_statuses),
        },
        "sources": [
            {
                "source": source,
                "status": result.source_statuses.get(
                    source,
                    "success" if result.source_counts.get(source, 0) else "empty",
                ),
                "paper_count": result.source_counts.get(source, 0),
                "error": result.source_errors.get(source),
            }
            for source in sorted(
                set(result.source_counts)
                | set(result.source_statuses)
                | set(result.source_errors)
            )
        ],
        "papers": [serialize_paper(paper) for paper in bounded_papers],
        "citations": [serialize_citation(citation) for citation in result.citations],
        "authors": [serialize_author(author) for author in result.authors],
        "venues": [serialize_venue(venue) for venue in result.venues],
        "keywords": [
            serialize_keyword(keyword)
            for keyword in bounded_keywords
        ],
        "trend": serialize_trend(result.trend_report),
        "graphs": {
            "keywords": keyword_graph,
            "citations": citation_graph,
        },
        "limits": {
            "papers": max(0, int(paper_limit)),
            "keywords": max(0, int(keyword_limit)),
        },
        "totals": {
            "papers": result.unique_count,
            "keywords": len(result.keywords),
        },
        "suggestions": [
            serialize_suggestion(suggestion) for suggestion in result.suggestions
        ],
        "diagnostics": {
            "errors": dict(sorted(result.errors.items())),
            "readiness_messages": list(result.readiness_messages),
            "unmatched_citation_reasons": dict(
                sorted(result.unmatched_citation_reasons.items())
            ),
        },
        "generated_at": utc_now_iso(),
    }


def normalize_result_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Upgrade persisted legacy results to the canonical public contract."""
    normalized = dict(payload)
    normalized.pop("keyword_graph", None)
    normalized.pop("citation_graph", None)
    papers = normalized.get("papers")
    keywords = normalized.get("keywords")
    summary = normalized.get("summary")
    raw_papers = papers if isinstance(papers, list) else []
    raw_keywords = keywords if isinstance(keywords, list) else []
    limits = normalized.get("limits")
    paper_limit = _non_negative_int(
        limits.get("papers") if isinstance(limits, dict) else None,
        DEFAULT_RESULT_PAPER_LIMIT,
    )
    keyword_limit = _non_negative_int(
        limits.get("keywords") if isinstance(limits, dict) else None,
        DEFAULT_RESULT_KEYWORD_LIMIT,
    )
    normalized["papers"] = raw_papers[:paper_limit]
    normalized["keywords"] = raw_keywords[:keyword_limit]
    normalized["limits"] = {
        "papers": paper_limit,
        "keywords": keyword_limit,
    }
    if not isinstance(normalized.get("totals"), dict):
        unique_count = (
            summary.get("unique_count")
            if isinstance(summary, dict)
            else None
        )
        normalized["totals"] = {
            "papers": (
                unique_count
                if isinstance(unique_count, int)
                else len(raw_papers)
            ),
            "keywords": len(raw_keywords),
        }
    return normalized


def _non_negative_int(value: Any, fallback: int) -> int:
    return (
        value
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0
        else fallback
    )


def serialize_paper(paper: Paper) -> dict[str, Any]:
    """Serialize the public paper fields; raw API payloads stay server-side."""
    return {
        "paper_id": paper.paper_id,
        "doi": paper.doi,
        "title": paper.title,
        "year": paper.year,
        "venue": paper.venue,
        "authors": list(paper.authors),
        "keywords": list(paper.keywords),
        "abstract": paper.abstract,
        "citation_count": paper.citation_count,
        "source": list(paper.source),
        "merged_paper_ids": list(paper.merged_paper_ids),
    }


def serialize_citation(citation: Citation) -> dict[str, Any]:
    """Serialize a citation with explicit endpoint names for the frontend."""
    return {
        "citation_id": citation.citation_id,
        "source_paper_id": citation.source_paper_id,
        "target_paper_id": citation.target_paper_id,
        "citing_paper_id": citation.target_paper_id,
        "cited_paper_id": citation.source_paper_id,
        "source": citation.source,
        "direction": "citing->cited",
    }


def serialize_author(author: Author) -> dict[str, Any]:
    """Serialize an aligned author."""
    return {
        "author_id": author.author_id,
        "name": author.name,
        "aliases": list(author.aliases),
        "affiliation": author.affiliation,
        "paper_ids": list(author.paper_ids),
        "source": list(author.source),
        "suspected_author_ids": list(author.suspected_author_ids),
    }


def serialize_venue(venue: Venue) -> dict[str, Any]:
    """Serialize an aligned venue."""
    return {
        "venue_id": venue.venue_id,
        "name": venue.name,
        "paper_ids": list(venue.paper_ids),
        "paper_count": venue.paper_count,
        "average_citation_count": venue.average_citation_count,
        "source": list(venue.source),
    }


def serialize_keyword(keyword: Keyword) -> dict[str, Any]:
    """Serialize a keyword and its yearly frequency."""
    return {
        "keyword_id": keyword.keyword_id,
        "term": keyword.term,
        "paper_ids": list(keyword.paper_ids),
        "frequency_by_year": [
            {"year": int(year), "count": int(count)}
            for year, count in sorted(keyword.frequency_by_year.items())
        ],
        "growth_rate": keyword.growth_rate,
    }


def serialize_trend(report: Any) -> dict[str, Any]:
    """Serialize trend data using list rows instead of integer-keyed objects."""
    thresholds = getattr(report, "thresholds", None)
    return {
        "papers_by_year": [
            {"year": int(year), "count": int(count)}
            for year, count in sorted(report.papers_by_year.items())
        ],
        "keyword_frequency_by_year": [
            {
                "term": term,
                "years": [
                    {"year": int(year), "count": int(count)}
                    for year, count in sorted(frequency.items())
                ],
            }
            for term, frequency in sorted(report.keyword_frequency_by_year.items())
        ],
        "rising_keywords": list(report.rising_keywords),
        "stable_keywords": list(report.stable_keywords),
        "declining_keywords": list(report.declining_keywords),
        "emerging_keywords": list(report.emerging_keywords),
        "insufficient_data_keywords": list(report.insufficient_data_keywords),
        "growth_rates": dict(sorted(report.growth_rates.items())),
        "comparison_windows": [
            {"term": term, "start_year": int(window[0]), "end_year": int(window[1])}
            for term, window in sorted(report.comparison_windows.items())
        ],
        "thresholds": _safe_json(asdict(thresholds)) if is_dataclass(thresholds) else {},
    }


def serialize_suggestion(suggestion: Any) -> dict[str, Any]:
    """Serialize an explainable topic clue."""
    return {
        "title": suggestion.title,
        "keywords": list(suggestion.keywords),
        "representative_paper_ids": list(suggestion.representative_paper_ids),
        "trend_evidence": suggestion.trend_evidence,
        "reason": suggestion.reason,
        "confidence": suggestion.confidence,
        "score_components": dict(
            sorted(suggestion.score_components.items())
        ),
        "score_weights": dict(
            sorted(suggestion.score_weights.items())
        ),
        "signal_type": "heuristic",
    }


def serialize_graph(
    graph: nx.Graph,
    *,
    directed: bool | None = None,
) -> dict[str, Any]:
    """Serialize a graph as explicit node and edge tables."""
    if graph is None:
        graph = nx.DiGraph() if directed else nx.Graph()
    if directed is None:
        directed = graph.is_directed()
    return {
        "directed": bool(graph.is_directed()),
        "nodes": _safe_json(graph_to_node_table(graph)),
        "edges": _safe_json(graph_to_edge_table(graph)),
        "metadata": _safe_json(dict(graph.graph)),
    }


def _safe_json(value: Any) -> Any:
    """Convert sets, tuples, paths, and dataclasses into JSON-safe values."""
    if isinstance(value, dict):
        return {
            str(key): _safe_json(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple, set, frozenset)):
        items = [_safe_json(item) for item in value]
        if isinstance(value, (set, frozenset)):
            items.sort(key=lambda item: repr(item))
        return items
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return _safe_json(asdict(value))
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    if hasattr(value, "item"):
        try:
            return value.item()
        except (TypeError, ValueError):
            pass
    return str(value)
