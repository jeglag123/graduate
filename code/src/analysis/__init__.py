"""Keyword extraction and annual trend analysis."""

from .keywords import extract_keywords
from .trends import TrendReport, TrendThresholds, analyze_trends

__all__ = [
    "TrendReport",
    "TrendThresholds",
    "analyze_trends",
    "extract_keywords",
]
