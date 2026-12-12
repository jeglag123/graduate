"""Academic API adapters."""

from .aggregator import (
    CitationExtractionResult,
    MultiSourceFetchResult,
    SourceFetchResult,
    build_quality_report_from_source_results,
    extract_citations_from_papers,
    extract_citations_with_diagnostics,
    fetch_papers,
)
from .arxiv import fetch_arxiv_papers
from .crossref import fetch_crossref_papers
from .openalex import fetch_openalex_papers
from .semantic_scholar import (
    fetch_semantic_scholar_papers,
    semantic_scholar_capabilities,
    semantic_scholar_key_configured,
)

__all__ = [
    "CitationExtractionResult",
    "MultiSourceFetchResult",
    "SourceFetchResult",
    "build_quality_report_from_source_results",
    "extract_citations_from_papers",
    "extract_citations_with_diagnostics",
    "fetch_papers",
    "fetch_arxiv_papers",
    "fetch_crossref_papers",
    "fetch_openalex_papers",
    "fetch_semantic_scholar_papers",
    "semantic_scholar_capabilities",
    "semantic_scholar_key_configured",
]
