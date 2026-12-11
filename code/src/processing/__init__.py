"""Normalization and alignment utilities for academic metadata."""

from .author_align import align_authors
from .deduplicate import (
    DeduplicateResult,
    SuspectedDuplicateGroup,
    deduplicate_papers,
)
from .normalize import normalize_paper

__all__ = [
    "DeduplicateResult",
    "SuspectedDuplicateGroup",
    "align_authors",
    "deduplicate_papers",
    "normalize_paper",
]
