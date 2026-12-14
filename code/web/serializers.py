"""JSON serializers for pipeline models and NetworkX graphs."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Any

import networkx as nx

from src.analysis import graph_to_edge_table, graph_to_node_table
from src.models import (
    Author,
    Citation,
    Keyword,
    Paper,
    Venue,
    is_retired_source,
)
from src.pipeline import PipelineResult
from src.processing import empty_quality_report


DEFAULT_RESULT_PAPER_LIMIT = 500
DEFAULT_RESULT_KEYWORD_LIMIT = 200
DEFAULT_RESULT_CITATION_LIMIT = 1000
DEFAULT_RESULT_AUTHOR_LIMIT = 500
DEFAULT_RESULT_VENUE_LIMIT = 200
DEFAULT_RESULT_KEYWORD_NODE_LIMIT = 200
DEFAULT_RESULT_CITATION_NODE_LIMIT = 500
DEFAULT_RESULT_GRAPH_EDGE_LIMIT = 1000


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
        "include_low_quality": bool(
            getattr(job, "include_low_quality", False)
        ),
        "parent_job_id": getattr(job, "parent_job_id", None),
        "retry_sources": list(
            getattr(job, "retry_sources", None) or []
        ),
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
    quality_retained_count = int(
        getattr(
            source,
            "quality_retained_count",
            getattr(source, "retained_count", 0),
        )
    )
    filtered_count = int(getattr(source, "filtered_count", 0))
    return {
        "source": source.source,
        "status": source.status,
        "fetched_count": int(
            getattr(
                source,
                "fetched_count",
                quality_retained_count + filtered_count,
            )
        ),
        "quality_retained_count": quality_retained_count,
        "deduplicated_count": int(
            getattr(source, "deduplicated_count", 0)
        ),
        "filtered_count": filtered_count,
        "filter_reasons": dict(
            sorted(
                (getattr(source, "filter_reasons", None) or {}).items()
            )
        ),
        "elapsed_seconds": getattr(source, "elapsed_seconds", None),
        "elapsed_ms": getattr(source, "elapsed_ms", None),
        "retryable": bool(getattr(source, "retryable", False)),
        "error": getattr(source, "error", None),
        "error_code": getattr(source, "error_code", None),
        "retired": is_retired_source(source.source),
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
    public_limits = _public_result_limits(
        paper_limit,
        keyword_limit,
    )
    bounded_papers = result.papers[: max(0, int(paper_limit))]
    returned_paper_ids = {
        paper.paper_id for paper in bounded_papers
    }
    paper_citation_counts = {
        paper.paper_id: paper.citation_count
        for paper in bounded_papers
    }
    bounded_keywords = _bounded_keywords(
        result.keywords,
        returned_paper_ids,
        keyword_limit,
    )
    bounded_citations = [
        citation
        for citation in result.citations
        if citation.source_paper_id in returned_paper_ids
        and citation.target_paper_id in returned_paper_ids
    ][: public_limits["citations"]]
    bounded_authors = _bounded_authors(
        result.authors,
        returned_paper_ids,
        public_limits["authors"],
    )
    bounded_venues = _bounded_venues(
        result.venues,
        returned_paper_ids,
        public_limits["venues"],
        paper_citation_counts,
    )
    keyword_graph = _bound_keyword_graph(
        serialize_graph(result.keyword_graph, directed=False),
        returned_paper_ids,
        node_limit=public_limits["keyword_graph_nodes"],
        edge_limit=public_limits["graph_edges"],
    )
    citation_graph = _bound_citation_graph(
        serialize_graph(result.citation_graph, directed=True),
        returned_paper_ids,
        node_limit=public_limits["citation_graph_nodes"],
        edge_limit=public_limits["graph_edges"],
    )
    source_results = {
        source.source: source for source in result.source_results
    }
    quality_sources = {
        source.source: source
        for source in result.quality_report.sources
    }
    bounded_directions = _bounded_directions(
        [
            serialize_direction_recommendation(direction)
            for direction in getattr(
                result,
                "direction_recommendations",
                [],
            )
        ],
        returned_paper_ids,
    )
    direction_readiness = _public_direction_readiness(
        list(
            getattr(
                result,
                "direction_readiness_messages",
                [],
            )
        ),
        bounded_directions,
    )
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
            "fetched_count": result.quality_report.total_fetched_count,
            "quality_retained_count": (
                result.quality_report.total_quality_retained_count
            ),
            "deduplicated_count": result.unique_count,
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
                "fetched_count": (
                    quality_sources[source].fetched_count
                    if source in quality_sources
                    else source_results[source].fetched_count
                    if source in source_results
                    else 0
                ),
                "quality_retained_count": (
                    quality_sources[source].quality_retained_count
                    if source in quality_sources
                    else source_results[source].quality_retained_count
                    if source in source_results
                    else result.source_counts.get(source, 0)
                ),
                "deduplicated_count": (
                    source_results[source].deduplicated_count
                    if source in source_results
                    else result.source_counts.get(source, 0)
                ),
                "filtered_count": (
                    quality_sources[source].filtered_count
                    if source in quality_sources
                    else 0
                ),
                "filter_reasons": (
                    dict(
                        sorted(
                            quality_sources[source].reason_counts.items()
                        )
                    )
                    if source in quality_sources
                    else {}
                ),
                "elapsed_ms": (
                    source_results[source].elapsed_ms
                    if source in source_results
                    else 0.0
                ),
                "retryable": (
                    source_results[source].retryable
                    if source in source_results
                    else False
                ),
                "error": result.source_errors.get(source),
                "error_code": (
                    source_results[source].error_code
                    if source in source_results
                    else None
                ),
                "retired": is_retired_source(source),
            }
            for source in sorted(
                set(result.source_counts)
                | set(result.source_statuses)
                | set(result.source_errors)
            )
        ],
        "papers": [serialize_paper(paper) for paper in bounded_papers],
        "citations": [
            serialize_citation(citation)
            for citation in bounded_citations
        ],
        "authors": [
            serialize_author(author) for author in bounded_authors
        ],
        "venues": [
            serialize_venue(venue) for venue in bounded_venues
        ],
        "keywords": [
            serialize_keyword(keyword)
            for keyword in bounded_keywords
        ],
        "trend": serialize_trend(result.trend_report),
        "graphs": {
            "keywords": keyword_graph,
            "citations": citation_graph,
        },
        "limits": public_limits,
        "totals": {
            "papers": result.unique_count,
            "keywords": len(result.keywords),
            "citations": len(result.citations),
            "authors": len(result.authors),
            "venues": len(result.venues),
            "keyword_graph_nodes": result.keyword_graph.number_of_nodes(),
            "keyword_graph_edges": result.keyword_graph.number_of_edges(),
            "citation_graph_nodes": result.citation_graph.number_of_nodes(),
            "citation_graph_edges": result.citation_graph.number_of_edges(),
        },
        "suggestions": [
            {
                **serialize_suggestion(suggestion),
                "representative_paper_ids": [
                    paper_id
                    for paper_id in suggestion.representative_paper_ids
                    if paper_id in returned_paper_ids
                ],
            }
            for suggestion in result.suggestions
        ],
        "direction_recommendations": bounded_directions,
        "diagnostics": {
            "errors": dict(sorted(result.errors.items())),
            "readiness_messages": list(result.readiness_messages),
            "direction_readiness_messages": direction_readiness,
            "unmatched_citation_reasons": dict(
                sorted(result.unmatched_citation_reasons.items())
            ),
        },
        "quality_report": result.quality_report.to_dict(),
        "generated_at": utc_now_iso(),
    }


def _bounded_keywords(
    keywords: list[Keyword],
    returned_paper_ids: set[str],
    limit: int,
) -> list[Keyword]:
    bounded: list[Keyword] = []
    for keyword in keywords:
        paper_ids = [
            paper_id
            for paper_id in keyword.paper_ids
            if paper_id in returned_paper_ids
        ]
        if not paper_ids:
            continue
        bounded.append(
            Keyword(
                keyword_id=keyword.keyword_id,
                term=keyword.term,
                paper_ids=paper_ids,
                frequency_by_year=dict(keyword.frequency_by_year),
                growth_rate=keyword.growth_rate,
            )
        )
        if len(bounded) >= max(0, int(limit)):
            break
    return bounded


def _bounded_authors(
    authors: list[Author],
    returned_paper_ids: set[str],
    limit: int,
) -> list[Author]:
    bounded: list[Author] = []
    for author in authors:
        paper_ids = [
            paper_id
            for paper_id in author.paper_ids
            if paper_id in returned_paper_ids
        ]
        if not paper_ids:
            continue
        bounded.append(
            Author(
                author_id=author.author_id,
                name=author.name,
                aliases=list(author.aliases),
                affiliation=author.affiliation,
                paper_ids=paper_ids,
                source=list(author.source),
                suspected_author_ids=list(
                    author.suspected_author_ids
                ),
            )
        )
        if len(bounded) >= max(0, int(limit)):
            break
    return bounded


def _bounded_venues(
    venues: list[Venue],
    returned_paper_ids: set[str],
    limit: int,
    paper_citation_counts: dict[str, Any],
) -> list[Venue]:
    bounded: list[Venue] = []
    for venue in venues:
        paper_ids = [
            paper_id
            for paper_id in venue.paper_ids
            if paper_id in returned_paper_ids
        ]
        if not paper_ids:
            continue
        citation_counts = [
            citation_count
            for paper_id in paper_ids
            if (
                citation_count := paper_citation_counts.get(paper_id)
            )
            is not None
            and isinstance(citation_count, int)
            and not isinstance(citation_count, bool)
        ]
        bounded.append(
            Venue(
                venue_id=venue.venue_id,
                name=venue.name,
                paper_ids=paper_ids,
                paper_count=len(paper_ids),
                average_citation_count=(
                    sum(citation_counts) / len(citation_counts)
                    if citation_counts
                    else 0.0
                ),
                source=list(venue.source),
            )
        )
        if len(bounded) >= max(0, int(limit)):
            break
    return bounded


def _bound_keyword_graph(
    graph: dict[str, Any],
    returned_paper_ids: set[str],
    *,
    node_limit: int = DEFAULT_RESULT_KEYWORD_NODE_LIMIT,
    edge_limit: int = DEFAULT_RESULT_GRAPH_EDGE_LIMIT,
) -> dict[str, Any]:
    nodes: list[dict[str, Any]] = []
    for node in graph.get("nodes", []):
        if not isinstance(node, dict):
            continue
        raw_paper_ids = node.get("paper_ids")
        paper_ids = (
            [
                paper_id
                for paper_id in raw_paper_ids
                if isinstance(paper_id, str)
                and paper_id in returned_paper_ids
            ]
            if isinstance(raw_paper_ids, list)
            else []
        )
        if not paper_ids:
            continue
        nodes.append({**node, "paper_ids": paper_ids})
        if len(nodes) >= max(0, int(node_limit)):
            break
    node_ids = {
        str(node.get("node_id"))
        for node in nodes
        if node.get("node_id") is not None
    }
    edges = [
        edge
        for edge in graph.get("edges", [])
        if isinstance(edge, dict)
        and str(edge.get("source")) in node_ids
        and str(edge.get("target")) in node_ids
    ][: max(0, int(edge_limit))]
    return {**graph, "nodes": nodes, "edges": edges}


def _bound_citation_graph(
    graph: dict[str, Any],
    returned_paper_ids: set[str],
    *,
    node_limit: int = DEFAULT_RESULT_CITATION_NODE_LIMIT,
    edge_limit: int = DEFAULT_RESULT_GRAPH_EDGE_LIMIT,
) -> dict[str, Any]:
    nodes = [
        node
        for node in graph.get("nodes", [])
        if isinstance(node, dict)
        and str(node.get("node_id")) in returned_paper_ids
    ][: max(0, int(node_limit))]
    node_ids = {str(node.get("node_id")) for node in nodes}
    edges = [
        edge
        for edge in graph.get("edges", [])
        if isinstance(edge, dict)
        and str(edge.get("source")) in node_ids
        and str(edge.get("target")) in node_ids
    ][: max(0, int(edge_limit))]
    return {**graph, "nodes": nodes, "edges": edges}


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
    raw_limits = normalized.get("limits")
    paper_limit = _non_negative_int(
        raw_limits.get("papers")
        if isinstance(raw_limits, dict)
        else None,
        DEFAULT_RESULT_PAPER_LIMIT,
    )
    keyword_limit = _non_negative_int(
        raw_limits.get("keywords")
        if isinstance(raw_limits, dict)
        else None,
        DEFAULT_RESULT_KEYWORD_LIMIT,
    )
    public_limits = _public_result_limits(
        min(paper_limit, DEFAULT_RESULT_PAPER_LIMIT),
        min(keyword_limit, DEFAULT_RESULT_KEYWORD_LIMIT),
    )
    normalized["papers"] = raw_papers[: public_limits["papers"]]
    normalized["keywords"] = raw_keywords[: public_limits["keywords"]]
    normalized["limits"] = public_limits
    if not isinstance(normalized.get("quality_report"), dict):
        normalized["quality_report"] = empty_quality_report().to_dict()
    if not isinstance(
        normalized.get("direction_recommendations"),
        list,
    ):
        normalized["direction_recommendations"] = []
    normalized["papers"] = [
        _normalize_legacy_paper(paper)
        for paper in normalized["papers"]
    ]
    _normalize_legacy_sources(normalized)
    if isinstance(summary, dict):
        quality = normalized["quality_report"]
        summary.setdefault(
            "fetched_count",
            _non_negative_int(
                quality.get("total_fetched_count"),
                0,
            ),
        )
        summary.setdefault(
            "quality_retained_count",
            _non_negative_int(
                quality.get(
                    "total_quality_retained_count",
                    quality.get("total_retained_count"),
                ),
                _non_negative_int(summary.get("total_count"), 0),
            ),
        )
        summary.setdefault(
            "deduplicated_count",
            _non_negative_int(
                quality.get("total_deduplicated_count"),
                _non_negative_int(summary.get("unique_count"), 0),
            ),
        )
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
    _normalize_public_boundary(normalized, public_limits)
    return normalized


def serialize_retry_snapshot(result: PipelineResult) -> dict[str, Any]:
    """Persist the complete internal result needed for source-level retries."""
    return {
        "papers": [
            _serialize_retry_snapshot_paper(paper)
            for paper in result.papers
        ],
        "citations": [
            citation.to_dict() for citation in result.citations
        ],
        "source_results": [
            _serialize_source_fetch_result(source)
            for source in result.source_results
        ],
    }


def _serialize_retry_snapshot_paper(paper: Paper) -> dict[str, Any]:
    data = paper.to_dict()
    data.pop("raw", None)
    data.pop("source_records", None)
    return data


def _serialize_source_fetch_result(source: Any) -> dict[str, Any]:
    return {
        "source": source.source,
        "status": source.status,
        "fetched_count": int(source.fetched_count),
        "quality_retained_count": int(
            source.quality_retained_count
        ),
        "deduplicated_count": int(source.deduplicated_count),
        "filtered_count": int(source.filtered_count),
        "filter_reasons": dict(
            sorted((source.filter_reasons or {}).items())
        ),
        "elapsed_ms": float(source.elapsed_ms),
        "retryable": bool(source.retryable),
        "error": source.error_message,
        "error_code": source.error_code,
    }


def _normalize_legacy_paper(paper: Any) -> Any:
    if not isinstance(paper, dict):
        return paper
    normalized = dict(paper)
    authors = normalized.get("authors")
    authors_available = bool(
        isinstance(authors, list) and authors
    )
    normalized["authors_available"] = authors_available
    completeness = normalized.get("metadata_completeness")
    if not isinstance(completeness, dict):
        normalized["metadata_completeness"] = {
            "authors": authors_available,
            "abstract": bool(normalized.get("abstract")),
            "doi": bool(normalized.get("doi")),
            "venue": bool(normalized.get("venue")),
            "year": normalized.get("year") is not None,
            "keywords": bool(normalized.get("keywords")),
        }
    flags = normalized.get("quality_flags")
    normalized["quality_flags"] = (
        flags if isinstance(flags, list) else []
    )
    return normalized


def _normalize_legacy_sources(payload: dict[str, Any]) -> None:
    sources = payload.get("sources")
    if not isinstance(sources, list):
        payload["sources"] = []
        return
    normalized_sources = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        normalized = dict(source)
        filtered_count = _non_negative_int(
            normalized.get("filtered_count"),
            0,
        )
        quality_retained_count = _non_negative_int(
            normalized.get(
                "quality_retained_count",
                normalized.get(
                    "retained_count",
                    normalized.get("paper_count"),
                ),
            ),
            0,
        )
        normalized["fetched_count"] = _non_negative_int(
            normalized.get("fetched_count"),
            quality_retained_count + filtered_count,
        )
        normalized["quality_retained_count"] = quality_retained_count
        normalized["deduplicated_count"] = _non_negative_int(
            normalized.get("deduplicated_count"),
            0,
        )
        normalized["filtered_count"] = filtered_count
        normalized.pop("paper_count", None)
        normalized.pop("retained_count", None)
        normalized.setdefault("filter_reasons", {})
        normalized.setdefault("elapsed_ms", 0.0)
        normalized.setdefault("retryable", False)
        normalized.setdefault("error_code", None)
        normalized["retired"] = is_retired_source(
            str(normalized.get("source", ""))
        )
        normalized_sources.append(normalized)
    payload["sources"] = normalized_sources


def _normalize_public_boundary(
    payload: dict[str, Any],
    limits: dict[str, int],
) -> None:
    papers = payload.get("papers")
    bounded_papers = papers if isinstance(papers, list) else []
    returned_paper_ids = {
        paper["paper_id"]
        for paper in bounded_papers
        if isinstance(paper, dict)
        and isinstance(paper.get("paper_id"), str)
    }
    paper_citation_counts = {
        paper["paper_id"]: paper.get("citation_count")
        for paper in bounded_papers
        if isinstance(paper, dict)
        and isinstance(paper.get("paper_id"), str)
    }
    for key in ("authors", "venues", "keywords"):
        rows = payload.get(key)
        if not isinstance(rows, list):
            payload[key] = []
            continue
        bounded_rows = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            paper_ids = [
                paper_id
                for paper_id in (
                    row.get("paper_ids")
                    if isinstance(row.get("paper_ids"), list)
                    else []
                )
                if paper_id in returned_paper_ids
            ]
            if not paper_ids:
                continue
            normalized_row = {**row, "paper_ids": paper_ids}
            if key == "venues":
                normalized_row["paper_count"] = len(paper_ids)
                citation_counts = [
                    citation_count
                    for paper_id in paper_ids
                    if (
                        citation_count := paper_citation_counts.get(
                            paper_id
                        )
                    )
                    is not None
                    and isinstance(citation_count, int)
                    and not isinstance(citation_count, bool)
                ]
                normalized_row["average_citation_count"] = (
                    sum(citation_counts) / len(citation_counts)
                    if citation_counts
                    else 0.0
                )
            bounded_rows.append(normalized_row)
        payload[key] = bounded_rows[: limits[key]]

    citations = payload.get("citations")
    payload["citations"] = [
        citation
        for citation in (citations if isinstance(citations, list) else [])
        if isinstance(citation, dict)
        and citation.get("citing_paper_id") in returned_paper_ids
        and citation.get("cited_paper_id") in returned_paper_ids
    ][: limits["citations"]]

    graphs = payload.get("graphs")
    if isinstance(graphs, dict):
        keyword_graph = graphs.get("keywords")
        if isinstance(keyword_graph, dict):
            graphs["keywords"] = _bound_keyword_graph(
                keyword_graph,
                returned_paper_ids,
                node_limit=limits["keyword_graph_nodes"],
                edge_limit=limits["graph_edges"],
            )
        citation_graph = graphs.get("citations")
        if isinstance(citation_graph, dict):
            graphs["citations"] = _bound_citation_graph(
                citation_graph,
                returned_paper_ids,
                node_limit=limits["citation_graph_nodes"],
                edge_limit=limits["graph_edges"],
            )

    suggestions = payload.get("suggestions")
    if isinstance(suggestions, list):
        for suggestion in suggestions:
            if not isinstance(suggestion, dict):
                continue
            representative_ids = suggestion.get(
                "representative_paper_ids"
            )
            suggestion["representative_paper_ids"] = [
                paper_id
                for paper_id in (
                    representative_ids
                    if isinstance(representative_ids, list)
                    else []
                )
                if paper_id in returned_paper_ids
            ]

    directions = payload.get("direction_recommendations")
    normalized_directions = _bounded_directions(
        directions if isinstance(directions, list) else [],
        returned_paper_ids,
    )
    payload["direction_recommendations"] = normalized_directions

    diagnostics = payload.get("diagnostics")
    if isinstance(diagnostics, dict):
        readiness = diagnostics.get(
            "direction_readiness_messages"
        )
        normalized_readiness = (
            [
                str(message)
                for message in readiness
                if isinstance(message, str) and message.strip()
            ]
            if isinstance(readiness, list)
            else []
        )
        diagnostics["direction_readiness_messages"] = (
            _public_direction_readiness(
                normalized_readiness,
                normalized_directions,
            )
        )


def _non_negative_int(value: Any, fallback: int) -> int:
    return (
        value
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0
        else fallback
    )


def _public_result_limits(
    paper_limit: int,
    keyword_limit: int,
) -> dict[str, int]:
    return {
        "papers": max(0, int(paper_limit)),
        "keywords": max(0, int(keyword_limit)),
        "citations": DEFAULT_RESULT_CITATION_LIMIT,
        "authors": DEFAULT_RESULT_AUTHOR_LIMIT,
        "venues": DEFAULT_RESULT_VENUE_LIMIT,
        "keyword_graph_nodes": DEFAULT_RESULT_KEYWORD_NODE_LIMIT,
        "citation_graph_nodes": DEFAULT_RESULT_CITATION_NODE_LIMIT,
        "graph_edges": DEFAULT_RESULT_GRAPH_EDGE_LIMIT,
    }


def serialize_paper(paper: Paper) -> dict[str, Any]:
    """Serialize the public paper fields; raw API payloads stay server-side."""
    return {
        "paper_id": paper.paper_id,
        "doi": paper.doi,
        "arxiv_id": paper.arxiv_id,
        "title": paper.title,
        "year": paper.year,
        "venue": paper.venue,
        "authors": list(paper.authors),
        "keywords": list(paper.keywords),
        "abstract": paper.abstract,
        "citation_count": paper.citation_count,
        "source": list(paper.source),
        "merged_paper_ids": list(paper.merged_paper_ids),
        "authors_available": paper.authors_available,
        "metadata_completeness": dict(paper.metadata_completeness),
        "quality_flags": list(paper.quality_flags),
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


def serialize_direction_recommendation(
    direction: Any,
) -> dict[str, Any]:
    """Serialize a direction clue and its related-paper recommendations."""
    return {
        "direction_id": direction.direction_id,
        "title": direction.title,
        "direction_type": direction.direction_type,
        "keywords": list(direction.keywords),
        "evidence": _safe_json(direction.evidence),
        "reason": direction.reason,
        "representative_paper_ids": list(
            direction.representative_paper_ids
        ),
        "related_papers": [
            {
                "paper_id": paper.paper_id,
                "title": paper.title,
                "doi": paper.doi,
                "year": paper.year,
                "source": list(paper.source),
                "score": paper.score,
                "match_reason": paper.match_reason,
                "evidence": _safe_json(paper.evidence),
            }
            for paper in direction.related_papers
        ],
        "confidence": direction.confidence,
        "data_gaps": list(direction.data_gaps),
        "related_paper_note": direction.related_paper_note,
        "signal_type": "heuristic",
    }


def _bounded_direction_recommendation(
    direction: dict[str, Any],
    returned_paper_ids: set[str],
) -> dict[str, Any]:
    representative_ids = direction.get(
        "representative_paper_ids"
    )
    bounded_representatives = [
        paper_id
        for paper_id in (
            representative_ids
            if isinstance(representative_ids, list)
            else []
        )
        if paper_id in returned_paper_ids
    ]
    related = direction.get("related_papers")
    bounded_related = [
        paper
        for paper in (related if isinstance(related, list) else [])
        if isinstance(paper, dict)
        and paper.get("paper_id") in returned_paper_ids
    ]
    return {
        **direction,
        "representative_paper_ids": bounded_representatives,
        "related_papers": bounded_related,
    }


def _bounded_directions(
    directions: list[Any],
    returned_paper_ids: set[str],
) -> list[dict[str, Any]]:
    bounded: list[dict[str, Any]] = []
    for direction in directions:
        if not isinstance(direction, dict):
            continue
        normalized = _bounded_direction_recommendation(
            direction,
            returned_paper_ids,
        )
        if normalized["representative_paper_ids"]:
            bounded.append(normalized)
    return bounded


def _public_direction_readiness(
    messages: list[str],
    directions: list[dict[str, Any]],
) -> list[str]:
    reset_prefixes = (
        "已生成 ",
        "方向卡片为空：",
        "新兴方向数据不足：",
        "交叉方向数据不足：",
        "基础方向数据不足：",
    )
    retained = [
        message
        for message in messages
        if (
            isinstance(message, str)
            and message.strip()
            and not message.startswith(reset_prefixes)
        )
    ]
    counts = {
        "emerging": sum(
            direction.get("direction_type") == "emerging"
            for direction in directions
        ),
        "bridging": sum(
            direction.get("direction_type") == "bridging"
            for direction in directions
        ),
        "foundational": sum(
            direction.get("direction_type") == "foundational"
            for direction in directions
        ),
    }
    for direction_type, label in (
        ("emerging", "新兴方向"),
        ("bridging", "交叉方向"),
        ("foundational", "基础方向"),
    ):
        if counts[direction_type] == 0:
            retained.append(
                f"{label}数据不足：当前公开论文窗口没有同时满足"
                "代表论文条件的候选。"
            )
    if directions:
        retained.append(
            "公开论文窗口内已生成 "
            f"{counts['emerging']} 个新兴方向、"
            f"{counts['bridging']} 个交叉方向和 "
            f"{counts['foundational']} 个基础方向；"
            "均只作为候选阅读线索。"
        )
    else:
        retained.append(
            "方向卡片为空：当前公开论文窗口没有保留带代表论文的方向。"
        )
    return list(dict.fromkeys(retained))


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
