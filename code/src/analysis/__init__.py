"""Keyword extraction and annual trend analysis."""

from .citation_graph import build_citation_graph
from .graph_metrics import (
    GraphMetrics,
    compute_graph_metrics,
    graph_to_edge_table,
    graph_to_node_table,
)
from .keywords import extract_keywords
from .keyword_graph import build_keyword_graph
from .trends import TrendReport, TrendThresholds, analyze_trends

__all__ = [
    "GraphMetrics",
    "TrendReport",
    "TrendThresholds",
    "analyze_trends",
    "build_citation_graph",
    "build_keyword_graph",
    "compute_graph_metrics",
    "extract_keywords",
    "graph_to_edge_table",
    "graph_to_node_table",
]
