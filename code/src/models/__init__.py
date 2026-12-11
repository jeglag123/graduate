"""Unified data models for the academic literature platform."""

from .author import Author
from .citation import Citation
from .keyword import Keyword
from .paper import Paper
from .venue import Venue

SUPPORTED_SOURCES = ("crossref", "openalex", "semantic_scholar", "arxiv")

__all__ = ["SUPPORTED_SOURCES", "Author", "Citation", "Keyword", "Paper", "Venue"]
