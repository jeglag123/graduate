"""Compute graph centrality metrics and table-ready exports."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import math
from typing import Any

import networkx as nx

from src.utils.errors import ValidationError


@dataclass(frozen=True)
class GraphMetrics:
    """Finite centrality metrics for a directed or undirected graph."""

    degree_centrality: dict[Any, float]
    pagerank: dict[Any, float]
    node_count: int = 0
    edge_count: int = 0
    is_directed: bool = False
    used_unweighted_pagerank: bool = False


def compute_graph_metrics(graph: nx.Graph) -> GraphMetrics:
    """Compute finite degree centrality and PageRank values.

    PageRank uses positive finite edge weights when available. Zero, negative,
    NaN, infinite, or otherwise unusable weights trigger an unweighted fallback
    so the result remains interpretable instead of failing on division by zero.
    """
    _validate_graph(graph)
    if graph.number_of_nodes() == 0:
        return GraphMetrics(
            degree_centrality={},
            pagerank={},
            node_count=0,
            edge_count=graph.number_of_edges(),
            is_directed=graph.is_directed(),
        )

    weight, used_unweighted = _pagerank_weight(graph)
    raw_degree = nx.degree_centrality(graph)
    degree_centrality = {
        node: _finite_non_negative(raw_degree.get(node, 0.0))
        for node in _sorted_nodes(graph)
    }
    pagerank = _try_pagerank(graph, weight)
    if pagerank is None and weight is not None:
        used_unweighted = True
        pagerank = _try_pagerank(graph, None)
    if pagerank is None:
        pagerank = _uniform_pagerank(graph)

    return GraphMetrics(
        degree_centrality=degree_centrality,
        pagerank=pagerank,
        node_count=graph.number_of_nodes(),
        edge_count=graph.number_of_edges(),
        is_directed=graph.is_directed(),
        used_unweighted_pagerank=used_unweighted,
    )


def graph_to_node_table(
    graph: nx.Graph,
    metrics: GraphMetrics | None = None,
) -> list[dict[str, Any]]:
    """Return deterministic node rows for front-end display or export."""
    _validate_graph(graph)
    if metrics is None:
        metrics = compute_graph_metrics(graph)
    if not isinstance(metrics, GraphMetrics):
        raise ValidationError("metrics must be a GraphMetrics instance")

    rows: list[dict[str, Any]] = []
    for node in _sorted_nodes(graph):
        row = deepcopy(dict(graph.nodes[node]))
        row.update(
            {
                "node_id": str(node),
                "degree": int(graph.degree(node)),
                "degree_centrality": metrics.degree_centrality.get(node, 0.0),
                "pagerank": metrics.pagerank.get(node, 0.0),
            }
        )
        if graph.is_directed():
            row["in_degree"] = int(graph.in_degree(node))
            row["out_degree"] = int(graph.out_degree(node))
        rows.append(row)
    return rows


def graph_to_edge_table(graph: nx.Graph) -> list[dict[str, Any]]:
    """Return deterministic edge rows for front-end display or export."""
    _validate_graph(graph)
    edges: list[tuple[Any, Any, dict[str, Any]]] = []
    for source, target, attributes in graph.edges(data=True):
        if not graph.is_directed() and _node_sort_key(target) < _node_sort_key(
            source
        ):
            source, target = target, source
        edges.append((source, target, attributes))
    edges.sort(
        key=lambda edge: (
            _node_sort_key(edge[0]),
            _node_sort_key(edge[1]),
        )
    )

    rows: list[dict[str, Any]] = []
    for source, target, attributes in edges:
        row = deepcopy(dict(attributes))
        row["source"] = str(source)
        row["target"] = str(target)
        row.setdefault("weight", 1)
        rows.append(row)
    return rows


def _validate_graph(graph: Any) -> None:
    if not isinstance(graph, nx.Graph):
        raise ValidationError("graph must be a NetworkX Graph or DiGraph")


def _pagerank_weight(graph: nx.Graph) -> tuple[str | None, bool]:
    if graph.number_of_edges() == 0:
        return None, False

    has_weight_attribute = False
    used_unweighted = False
    for _source, _target, attributes in graph.edges(data=True):
        if "weight" not in attributes:
            continue
        has_weight_attribute = True
        try:
            weight = float(attributes["weight"])
        except (TypeError, ValueError, OverflowError):
            used_unweighted = True
            continue
        if not math.isfinite(weight) or weight <= 0:
            used_unweighted = True

    if used_unweighted:
        return None, True
    if has_weight_attribute:
        return "weight", False
    return None, False


def _try_pagerank(
    graph: nx.Graph,
    weight: str | None,
) -> dict[Any, float] | None:
    try:
        raw_values = nx.pagerank(graph, weight=weight)
    except (
        ArithmeticError,
        TypeError,
        ValueError,
        nx.NetworkXException,
    ):
        return None

    values: dict[Any, float] = {}
    for node in _sorted_nodes(graph):
        value = _finite_non_negative(raw_values.get(node, 0.0))
        values[node] = value
    total = sum(values.values())
    if not math.isfinite(total) or total <= 0:
        return None
    return {node: value / total for node, value in values.items()}


def _uniform_pagerank(graph: nx.Graph) -> dict[Any, float]:
    nodes = _sorted_nodes(graph)
    if not nodes:
        return {}
    value = 1.0 / len(nodes)
    return {node: value for node in nodes}


def _finite_non_negative(value: Any) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(numeric) or numeric < 0:
        return 0.0
    return numeric


def _sorted_nodes(graph: nx.Graph) -> list[Any]:
    return sorted(graph.nodes, key=_node_sort_key)


def _node_sort_key(node: Any) -> tuple[str, str, str, str]:
    node_type = type(node)
    return (
        str(node).casefold(),
        str(node),
        f"{node_type.__module__}.{node_type.__qualname__}",
        repr(node),
    )
