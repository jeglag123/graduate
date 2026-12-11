"""Build a directed paper citation graph."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import networkx as nx

from src.models import Citation
from src.utils.errors import ValidationError


def build_citation_graph(citations: list[Citation]) -> nx.DiGraph:
    """Build a directed graph from explicit citation records.

    The unified citation model stores the cited paper in
    ``source_paper_id`` and the citing paper in ``target_paper_id``. For graph
    traversal, an edge points from the citing paper to the cited paper.
    Records missing either endpoint are skipped instead of being connected
    to a placeholder or zero node.
    """
    _validate_citations(citations)
    graph = nx.DiGraph(
        graph_type="paper_citation",
        directed=True,
    )
    if not citations:
        return graph

    records: list[tuple[str, str, str | None, str | None]] = []
    node_ids: set[str] = set()
    for citation in citations:
        source_paper_id = _clean_id(citation.source_paper_id)
        target_paper_id = _clean_id(citation.target_paper_id)
        if source_paper_id is None or target_paper_id is None:
            continue
        node_ids.update((source_paper_id, target_paper_id))
        records.append(
            (
                source_paper_id,
                target_paper_id,
                _clean_id(citation.citation_id),
                _clean_id(citation.source),
            )
        )

    for node_id in sorted(node_ids, key=_stable_key):
        graph.add_node(
            node_id,
            node_type="paper",
            paper_id=node_id,
            label=node_id,
        )

    grouped_records: dict[
        tuple[str, str],
        list[tuple[str, str, str | None, str | None]],
    ] = defaultdict(list)
    for record in sorted(records, key=_record_sort_key):
        grouped_records[(record[1], record[0])].append(record)

    incident_ids: dict[str, set[str]] = defaultdict(set)
    incident_sources: dict[str, set[str]] = defaultdict(set)
    incident_counts: dict[str, int] = defaultdict(int)
    for (citing_paper_id, cited_paper_id), edge_records in sorted(
        grouped_records.items(),
        key=lambda item: (_stable_key(item[0][0]), _stable_key(item[0][1])),
    ):
        citation_ids = sorted(
            {
                citation_id
                for _source, _target, citation_id, _api in edge_records
                if citation_id is not None
            },
            key=_stable_key,
        )
        sources = sorted(
            {
                source
                for _source, _target, _citation_id, source in edge_records
                if source is not None
            },
            key=_stable_key,
        )
        graph.add_edge(
            citing_paper_id,
            cited_paper_id,
            relation="cites",
            weight=len(edge_records),
            citation_ids=citation_ids,
            sources=sources,
            source_paper_id=cited_paper_id,
            target_paper_id=citing_paper_id,
        )
        for node_id in {citing_paper_id, cited_paper_id}:
            incident_ids[node_id].update(citation_ids)
            incident_sources[node_id].update(sources)
            incident_counts[node_id] += len(edge_records)

    for node_id in graph.nodes:
        graph.nodes[node_id]["citation_ids"] = sorted(
            incident_ids[node_id],
            key=_stable_key,
        )
        graph.nodes[node_id]["sources"] = sorted(
            incident_sources[node_id],
            key=_stable_key,
        )
        graph.nodes[node_id]["incident_citation_count"] = incident_counts[
            node_id
        ]

    return graph


def _validate_citations(citations: Any) -> None:
    if not isinstance(citations, list):
        raise ValidationError("citations must be a list")
    if any(not isinstance(citation, Citation) for citation in citations):
        raise ValidationError("citations must contain Citation instances")
    if any(
        not isinstance(citation.source, str)
        or not citation.source.strip()
        for citation in citations
    ):
        raise ValidationError(
            "citations must include source provenance"
        )


def _clean_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _stable_key(value: str) -> tuple[str, str]:
    return (value.casefold(), value)


def _record_sort_key(
    record: tuple[str, str, str | None, str | None],
) -> tuple[Any, ...]:
    source_paper_id, target_paper_id, citation_id, source = record
    return (
        _stable_key(source_paper_id),
        _stable_key(target_paper_id),
        ("", "") if citation_id is None else _stable_key(citation_id),
        ("", "") if source is None else _stable_key(source),
    )
