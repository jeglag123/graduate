"""Academic API adapters."""

from .arxiv import fetch_arxiv_papers
from .crossref import fetch_crossref_papers
from .openalex import fetch_openalex_papers
from .semantic_scholar import fetch_semantic_scholar_papers

__all__ = [
    "fetch_arxiv_papers",
    "fetch_crossref_papers",
    "fetch_openalex_papers",
    "fetch_semantic_scholar_papers",
]
