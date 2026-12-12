"""Conservative paper-quality assessment and metadata completeness."""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Iterable

from src.models import Paper
from src.processing.normalize import extract_authors
from src.utils.errors import ValidationError


QUALITY_FLAG_METADATA_INCOMPLETE = "metadata_incomplete"
QUALITY_FLAG_AUTHORS_MISSING = "authors_missing"
QUALITY_FLAG_LOW_QUALITY_INCLUDED = "low_quality_included"
QUALITY_FLAG_PLACEHOLDER_TITLE = "placeholder_title"

REASON_IEEE_FRONT_MATTER = "ieee_computer_society_front_matter"
REASON_COVER_PAGE = "cover_page"
REASON_TABLE_OF_CONTENTS = "table_of_contents"
REASON_EDITORIAL_BOARD = "editorial_board"
REASON_FRONT_MATTER = "front_matter"
REASON_INDEX_PAGE = "index_page"
REASON_ISBN_PAGE = "isbn_page"
REASON_PUBLISHER_NOTE = "publisher_note"
REASON_PLACEHOLDER_TITLE = QUALITY_FLAG_PLACEHOLDER_TITLE

_METADATA_FLAGS = {
    QUALITY_FLAG_METADATA_INCOMPLETE,
    QUALITY_FLAG_AUTHORS_MISSING,
    QUALITY_FLAG_PLACEHOLDER_TITLE,
}
_NON_RESEARCH_EXACT = {
    "back cover": REASON_COVER_PAGE,
    "book cover": REASON_COVER_PAGE,
    "cover": REASON_COVER_PAGE,
    "cover page": REASON_COVER_PAGE,
    "front cover": REASON_COVER_PAGE,
    "table of contents": REASON_TABLE_OF_CONTENTS,
    "contents": REASON_TABLE_OF_CONTENTS,
    "contents page": REASON_TABLE_OF_CONTENTS,
    "editorial board": REASON_EDITORIAL_BOARD,
    "editorial committee": REASON_EDITORIAL_BOARD,
    "masthead": REASON_EDITORIAL_BOARD,
    "front matter": REASON_FRONT_MATTER,
    "frontmatter": REASON_FRONT_MATTER,
    "title page": REASON_FRONT_MATTER,
    "copyright page": REASON_FRONT_MATTER,
    "copyright notice": REASON_FRONT_MATTER,
    "preface": REASON_FRONT_MATTER,
    "foreword": REASON_FRONT_MATTER,
    "index": REASON_INDEX_PAGE,
    "author index": REASON_INDEX_PAGE,
    "subject index": REASON_INDEX_PAGE,
    "back matter": REASON_INDEX_PAGE,
    "isbn": REASON_ISBN_PAGE,
    "isbn page": REASON_ISBN_PAGE,
    "publisher note": REASON_PUBLISHER_NOTE,
    "publisher s note": REASON_PUBLISHER_NOTE,
    "publisher statement": REASON_PUBLISHER_NOTE,
    "publisher s statement": REASON_PUBLISHER_NOTE,
    "publishers note": REASON_PUBLISHER_NOTE,
    "publishers statement": REASON_PUBLISHER_NOTE,
    "about the publisher": REASON_PUBLISHER_NOTE,
    "publication information": REASON_PUBLISHER_NOTE,
    "publication notice": REASON_PUBLISHER_NOTE,
}
_NON_RESEARCH_PREFIXES = (
    ("front matter", REASON_FRONT_MATTER),
    ("back matter", REASON_INDEX_PAGE),
    ("front cover", REASON_COVER_PAGE),
    ("back cover", REASON_COVER_PAGE),
    ("copyright", REASON_FRONT_MATTER),
    ("table of contents", REASON_TABLE_OF_CONTENTS),
    ("editorial board", REASON_EDITORIAL_BOARD),
    ("author index", REASON_INDEX_PAGE),
    ("subject index", REASON_INDEX_PAGE),
)
_PLACEHOLDER_TITLE_PATTERN = re.compile(
    r"^untitled(?: (?:crossref|openalex|semantic scholar|arxiv))? "
    r"record(?: \d+)?$"
)
_RELATED_METADATA_KEYS = {
    "container-title",
    "container_title",
    "display_name",
    "journal",
    "journal_ref",
    "publisher",
    "publicationVenue",
    "short-container-title",
    "short_container_title",
    "source",
    "venue",
}


@dataclass(frozen=True)
class QualityAssessment:
    """The research status and stable reasons for one paper."""

    is_research: bool
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class SourceQualityReport:
    """Quality counts for one source."""

    source: str
    fetched_count: int
    retained_count: int
    filtered_count: int
    reason_counts: dict[str, int] = field(default_factory=dict)
    elapsed_ms: float = 0.0
    retryable: bool = False

    @property
    def quality_retained_count(self) -> int:
        """Canonical name for records retained before deduplication."""
        return self.retained_count

@dataclass(frozen=True)
class QualityReport:
    """Aggregated quality-gate counts across all selected sources."""

    total_fetched_count: int
    total_retained_count: int
    total_filtered_count: int
    reason_counts: dict[str, int] = field(default_factory=dict)
    sources: list[SourceQualityReport] = field(default_factory=list)
    include_low_quality: bool = False
    total_deduplicated_count: int = 0

    @property
    def total_quality_retained_count(self) -> int:
        """Canonical name for quality-retained records."""
        return self.total_retained_count

    def to_dict(self) -> dict[str, Any]:
        """Return the public JSON contract without losing compatibility."""
        return {
            "total_fetched_count": self.total_fetched_count,
            "total_quality_retained_count": (
                self.total_quality_retained_count
            ),
            "total_retained_count": self.total_retained_count,
            "total_filtered_count": self.total_filtered_count,
            "total_deduplicated_count": self.total_deduplicated_count,
            "reason_counts": dict(sorted(self.reason_counts.items())),
            "sources": [
                {
                    "source": source.source,
                    "fetched_count": source.fetched_count,
                    "quality_retained_count": (
                        source.quality_retained_count
                    ),
                    "retained_count": source.retained_count,
                    "filtered_count": source.filtered_count,
                    "reason_counts": dict(
                        sorted(source.reason_counts.items())
                    ),
                    "elapsed_ms": source.elapsed_ms,
                    "retryable": source.retryable,
                }
                for source in self.sources
            ],
            "include_low_quality": self.include_low_quality,
        }


@dataclass
class QualityGateResult:
    """Retained and filtered papers plus their aggregate report."""

    papers: list[Paper]
    filtered_papers: list[Paper]
    report: QualityReport
    reason_counts: dict[str, int] = field(default_factory=dict)


class PaperQualityEvaluator:
    """Identify obvious front matter while preserving sparse research papers."""

    def assess(self, paper: Paper) -> QualityAssessment:
        if not isinstance(paper, Paper):
            raise ValidationError("paper must be a Paper instance")
        prepared = complete_paper_authors(paper)
        title_key = _title_key(prepared.title)
        if not title_key:
            return QualityAssessment(True)

        if title_key == "ieee computer society" and _is_ieee_front_page(
            prepared
        ):
            return QualityAssessment(False, (REASON_IEEE_FRONT_MATTER,))

        reason = _marker_reason(title_key)
        placeholder = _is_placeholder_title(title_key)
        if (reason is not None or placeholder) and not _has_research_evidence(
            prepared
        ):
            return QualityAssessment(
                False,
                (
                    reason
                    or (
                        REASON_PLACEHOLDER_TITLE
                        if placeholder
                        else REASON_FRONT_MATTER
                    ),
                ),
            )

        if (
            re.search(r"\bisbn\b", _plain_title(prepared.title)) is not None
            and not _has_research_evidence(prepared)
        ):
            return QualityAssessment(False, (REASON_ISBN_PAGE,))
        return QualityAssessment(True)


def assess_paper_quality(
    paper: Paper,
    evaluator: PaperQualityEvaluator | None = None,
) -> QualityAssessment:
    """Assess one paper with the default conservative quality gate."""
    return (evaluator or PaperQualityEvaluator()).assess(paper)


def complete_paper_authors(paper: Paper) -> Paper:
    """Hydrate top-level authors from every real source-record author field."""
    if not isinstance(paper, Paper):
        raise ValidationError("paper must be a Paper instance")
    recovered = _real_authors(paper)
    if recovered == paper.authors:
        return annotate_metadata_completeness(paper)
    rebuilt = Paper.from_dict(paper.to_dict())
    rebuilt.authors = recovered
    return annotate_metadata_completeness(rebuilt)


def annotate_metadata_completeness(paper: Paper) -> Paper:
    """Mark sparse research records without dropping them."""
    if not isinstance(paper, Paper):
        raise ValidationError("paper must be a Paper instance")
    completeness = _metadata_completeness(paper)
    flags = [
        flag
        for flag in paper.quality_flags
        if flag not in _METADATA_FLAGS
    ]
    if not all(completeness.values()):
        flags.append(QUALITY_FLAG_METADATA_INCOMPLETE)
    if not completeness["authors"]:
        flags.append(QUALITY_FLAG_AUTHORS_MISSING)
    if _is_placeholder_title(_title_key(paper.title)):
        flags.append(QUALITY_FLAG_PLACEHOLDER_TITLE)
    if completeness == paper.metadata_completeness and flags == paper.quality_flags:
        return paper
    rebuilt = Paper.from_dict(paper.to_dict())
    rebuilt.metadata_completeness = completeness
    rebuilt.quality_flags = _ordered_unique(flags)
    return rebuilt


def apply_quality_gate(
    papers: list[Paper],
    *,
    include_low_quality: bool = False,
    evaluator: PaperQualityEvaluator | None = None,
) -> QualityGateResult:
    """Apply the default gate and return traceable per-source counts."""
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")
    if not isinstance(include_low_quality, bool):
        raise ValidationError("include_low_quality must be a boolean")

    active_evaluator = evaluator or PaperQualityEvaluator()
    retained: list[Paper] = []
    filtered: list[Paper] = []
    reasons: dict[str, int] = {}
    source_counts: dict[str, dict[str, Any]] = {}

    for paper in papers:
        completed = complete_paper_authors(paper)
        assessment = active_evaluator.assess(completed)
        source = _paper_source(completed)
        counts = source_counts.setdefault(
            source,
            {
                "fetched": 0,
                "retained": 0,
                "filtered": 0,
                "reasons": {},
            },
        )
        counts["fetched"] += 1

        if assessment.is_research or include_low_quality:
            annotated = annotate_metadata_completeness(completed)
            if not assessment.is_research:
                annotated = _append_quality_flags(
                    annotated,
                    [QUALITY_FLAG_LOW_QUALITY_INCLUDED, *assessment.reasons],
                )
            retained.append(annotated)
            counts["retained"] += 1
            continue

        filtered.append(completed)
        counts["filtered"] += 1
        for reason in assessment.reasons:
            reasons[reason] = reasons.get(reason, 0) + 1
            source_reasons = counts["reasons"]
            source_reasons[reason] = source_reasons.get(reason, 0) + 1

    source_reports = [
        SourceQualityReport(
            source=source,
            fetched_count=counts["fetched"],
            retained_count=counts["retained"],
            filtered_count=counts["filtered"],
            reason_counts=dict(sorted(counts["reasons"].items())),
        )
        for source, counts in sorted(source_counts.items())
    ]
    report = QualityReport(
        total_fetched_count=sum(
            source.fetched_count for source in source_reports
        ),
        total_retained_count=sum(
            source.retained_count for source in source_reports
        ),
        total_filtered_count=sum(
            source.filtered_count for source in source_reports
        ),
        reason_counts=dict(sorted(reasons.items())),
        sources=source_reports,
        include_low_quality=include_low_quality,
    )
    return QualityGateResult(
        papers=retained,
        filtered_papers=filtered,
        report=report,
        reason_counts=dict(sorted(reasons.items())),
    )


def empty_quality_report(
    *,
    include_low_quality: bool = False,
) -> QualityReport:
    """Return a payload-compatible empty report for legacy results."""
    return QualityReport(
        total_fetched_count=0,
        total_retained_count=0,
        total_filtered_count=0,
        reason_counts={},
        sources=[],
        include_low_quality=include_low_quality,
    )


def _real_authors(paper: Paper) -> list[str]:
    names = list(paper.authors)
    records = list(paper.source_records)
    records.append(
        {
            "source": paper.source,
            "raw": paper.raw,
        }
    )
    for record in records:
        if not isinstance(record, dict):
            continue
        raw = record.get("raw")
        source = _record_source(record, paper)
        if isinstance(raw, dict) and source is not None:
            names.extend(_safe_extract_authors(raw, source))
        record_authors = record.get("authors")
        if isinstance(record_authors, list):
            names.extend(
                _safe_extract_authors(
                    {"authors": record_authors},
                    source or _paper_source(paper),
                )
            )
    return _ordered_unique(names)


def _safe_extract_authors(raw: dict[str, Any], source: str) -> list[str]:
    try:
        return extract_authors(raw, source)
    except (ValidationError, TypeError, ValueError):
        return []


def _record_source(
    record: dict[str, Any],
    paper: Paper,
) -> str | None:
    value = record.get("source")
    if isinstance(value, str) and value.strip():
        return _normalize_source(value)
    if isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, str):
                normalized = _normalize_source(item)
                if normalized is not None:
                    return normalized
    for source in paper.source:
        normalized = _normalize_source(source)
        if normalized is not None:
            return normalized
    return None


def _paper_source(paper: Paper) -> str:
    for source in paper.source:
        normalized = _normalize_source(source)
        if normalized is not None:
            return normalized
    return "unknown"


def _normalize_source(value: str) -> str | None:
    cleaned = re.sub(r"[\s-]+", "_", value.strip().casefold())
    if cleaned == "semanticscholar":
        cleaned = "semantic_scholar"
    if cleaned in {"crossref", "openalex", "semantic_scholar", "arxiv"}:
        return cleaned
    return None


def _metadata_completeness(paper: Paper) -> dict[str, bool]:
    return {
        "authors": bool(paper.authors),
        "abstract": _has_abstract(paper),
        "doi": bool(paper.doi and paper.doi.strip()),
        "venue": bool(paper.venue and paper.venue.strip()),
        "year": paper.year is not None,
        "keywords": bool(paper.keywords),
    }


def _has_abstract(paper: Paper) -> bool:
    return bool(paper.abstract and paper.abstract.strip())


def _append_quality_flags(paper: Paper, flags: Iterable[str]) -> Paper:
    merged = _ordered_unique([*paper.quality_flags, *flags])
    if merged == paper.quality_flags:
        return paper
    rebuilt = Paper.from_dict(paper.to_dict())
    rebuilt.quality_flags = merged
    return rebuilt


def _is_ieee_front_page(paper: Paper) -> bool:
    return (
        not paper.authors
        and not _has_abstract(paper)
        and not paper.keywords
        and paper.citation_count == 0
        and _has_ieee_computer_metadata(paper)
    )


def _has_ieee_computer_metadata(paper: Paper) -> bool:
    values: list[str] = [paper.venue or ""]
    raws = [paper.raw]
    raws.extend(
        record.get("raw")
        for record in paper.source_records
        if isinstance(record, dict) and isinstance(record.get("raw"), dict)
    )
    for raw in raws:
        if not isinstance(raw, dict):
            continue
        values.extend(_metadata_values(raw))
    text = " ".join(values).casefold()
    source_names = {
        source.casefold()
        for source in paper.source
        if isinstance(source, str)
    }
    return (
        "ieee computer society" in text
        or ("computer" in text and "crossref" in source_names)
        or ("ieee" in text and "computer" in text)
    )


def _metadata_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        values: list[str] = []
        for key, item in value.items():
            if str(key) in _RELATED_METADATA_KEYS:
                values.extend(_metadata_values(item))
        return values
    if isinstance(value, (list, tuple)):
        values = []
        for item in value:
            values.extend(_metadata_values(item))
        return values
    return []


def _marker_reason(title_key: str) -> str | None:
    if title_key in _NON_RESEARCH_EXACT:
        return _NON_RESEARCH_EXACT[title_key]
    for prefix, reason in _NON_RESEARCH_PREFIXES:
        if title_key.startswith(prefix + " "):
            return reason
    return None


def _is_placeholder_title(title_key: str) -> bool:
    return _PLACEHOLDER_TITLE_PATTERN.fullmatch(title_key) is not None


def _has_research_evidence(paper: Paper) -> bool:
    return bool(
        paper.authors
        or _has_abstract(paper)
        or paper.keywords
        or paper.citation_count > 0
    )


def _plain_title(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = html.unescape(unicodedata.normalize("NFKC", value))
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.casefold().split())


def _title_key(value: Any) -> str:
    text = _plain_title(value)
    text = re.sub(r"[^\w]+", " ", text, flags=re.UNICODE)
    return " ".join(text.replace("_", " ").split())


def _ordered_unique(values: Iterable[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            continue
        cleaned = " ".join(value.split())
        key = cleaned.casefold()
        if not cleaned or key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
    return result
