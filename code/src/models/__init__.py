"""Unified data models for the academic literature platform."""

from .author import Author
from .citation import Citation
from .keyword import Keyword
from .paper import Paper
from .venue import Venue

SUPPORTED_SOURCES = ("crossref", "openalex", "arxiv")
RETIRED_SOURCES = ("semantic_scholar",)


def is_retired_source(source: str) -> bool:
    """Return whether a persisted source is retained for display only."""
    if not isinstance(source, str):
        return False
    normalized = source.strip().casefold().replace("-", "_")
    normalized = "_".join(normalized.split())
    return normalized in RETIRED_SOURCES


__all__ = [
    "RETIRED_SOURCES",
    "SUPPORTED_SOURCES",
    "Author",
    "Citation",
    "Keyword",
    "Paper",
    "Venue",
    "is_retired_source",
]
