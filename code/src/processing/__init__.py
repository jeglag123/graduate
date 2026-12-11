"""Normalization and alignment utilities for academic metadata."""

from .author_align import align_authors
from .normalize import normalize_paper

__all__ = ["align_authors", "normalize_paper"]
