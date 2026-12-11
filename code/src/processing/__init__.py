"""Normalization and alignment utilities for academic metadata."""

from .author_align import align_authors
from .deduplicate import (
    DeduplicateResult,
    SuspectedDuplicateGroup,
    deduplicate_papers,
)
from .normalize import normalize_paper, normalize_paper_for_year_range
from .venue_align import align_venues

__all__ = [
    "DeduplicateResult",
    "SuspectedDuplicateGroup",
    "align_authors",
    "align_venues",
    "deduplicate_papers",
    "normalize_paper",
    "normalize_paper_for_year_range",
]
