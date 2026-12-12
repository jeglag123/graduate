"""Normalization and alignment utilities for academic metadata."""

from .author_align import align_authors
from .deduplicate import (
    DeduplicateResult,
    SuspectedDuplicateGroup,
    deduplicate_papers,
)
from .normalize import normalize_paper, normalize_paper_for_year_range
from .quality import (
    PaperQualityEvaluator,
    QualityAssessment,
    QualityGateResult,
    QualityReport,
    SourceQualityReport,
    annotate_metadata_completeness,
    apply_quality_gate,
    assess_paper_quality,
    complete_paper_authors,
    empty_quality_report,
)
from .venue_align import align_venues

__all__ = [
    "DeduplicateResult",
    "PaperQualityEvaluator",
    "QualityAssessment",
    "QualityGateResult",
    "QualityReport",
    "SourceQualityReport",
    "SuspectedDuplicateGroup",
    "align_authors",
    "align_venues",
    "annotate_metadata_completeness",
    "apply_quality_gate",
    "assess_paper_quality",
    "complete_paper_authors",
    "deduplicate_papers",
    "empty_quality_report",
    "normalize_paper",
    "normalize_paper_for_year_range",
]
