"""Academic API adapters."""

from .crossref import fetch_crossref_papers
from .openalex import fetch_openalex_papers
from .semantic_scholar import fetch_semantic_scholar_papers

__all__ = [
    "fetch_crossref_papers",
    "fetch_openalex_papers",
    "fetch_semantic_scholar_papers",
]
