"""Keyword extraction and annual trend analysis."""

from .citation_graph import build_citation_graph
from .direction_recommendation import (
    DirectionKeywordEvidence,
    DirectionRecommendation,
    DirectionType,
    RelatedPaperRecommendation,
    explain_direction_readiness,
    recommend_directions,
)
from .graph_metrics import (
    GraphMetrics,
    compute_graph_metrics,
    graph_to_edge_table,
    graph_to_node_table,
)
from .keywords import extract_keywords
from .keyword_graph import build_keyword_graph
from .topic_suggestion import (
    TopicSuggestion,
    explain_suggestion_readiness,
    recommend_topics,
)
from .trends import TrendReport, TrendThresholds, analyze_trends

__all__ = [
    "GraphMetrics",
    "DirectionKeywordEvidence",
    "DirectionRecommendation",
    "DirectionType",
    "RelatedPaperRecommendation",
    "TopicSuggestion",
    "TrendReport",
    "TrendThresholds",
    "analyze_trends",
    "build_citation_graph",
    "build_keyword_graph",
    "compute_graph_metrics",
    "explain_direction_readiness",
    "explain_suggestion_readiness",
    "extract_keywords",
    "graph_to_edge_table",
    "graph_to_node_table",
    "recommend_topics",
    "recommend_directions",
]
