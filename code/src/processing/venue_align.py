"""Conservative venue alignment across normalized papers."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from src.models import Paper, Venue
from src.utils.errors import ValidationError


def align_venues(papers: list[Paper]) -> list[Venue]:
    """Group only exact normalized venue names and retain provenance."""
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")

    by_name: dict[str, dict[str, Paper]] = {}
    for paper in papers:
        name = _clean_venue(paper.venue)
        if name is None:
            continue
        normalized = " ".join(
            unicodedata.normalize("NFKC", name).casefold().split()
        )
        paper_id = str(paper.paper_id)
        existing = by_name.setdefault(normalized, {}).get(paper_id)
        if existing is None or _paper_quality(paper) > _paper_quality(existing):
            by_name[normalized][paper_id] = paper

    venues: list[Venue] = []
    for normalized, records in sorted(by_name.items()):
        ordered = sorted(
            records.values(),
            key=lambda paper: (
                str(paper.paper_id).casefold(),
                str(paper.paper_id),
            ),
        )
        names = sorted(
            {
                name
                for paper in ordered
                if (name := _clean_venue(paper.venue)) is not None
            },
            key=lambda value: (value.casefold(), value),
        )
        canonical = names[0]
        paper_ids = [str(paper.paper_id) for paper in ordered]
        citation_counts = [
            max(0, int(paper.citation_count))
            for paper in ordered
            if isinstance(paper.citation_count, int)
            and not isinstance(paper.citation_count, bool)
        ]
        venues.append(
            Venue(
                venue_id=_venue_id(normalized),
                name=canonical,
                paper_ids=paper_ids,
                paper_count=len(paper_ids),
                average_citation_count=(
                    sum(citation_counts) / len(paper_ids)
                    if paper_ids
                    else 0.0
                ),
                source=_venue_sources(
                    source
                    for paper in ordered
                    for source in paper.source
                ),
            )
        )
    return venues


def _paper_quality(paper: Paper) -> tuple[int, int, str, str]:
    year = (
        paper.year
        if isinstance(paper.year, int)
        and not isinstance(paper.year, bool)
        and 1 <= paper.year <= 9999
        else 0
    )
    citations = (
        paper.citation_count
        if isinstance(paper.citation_count, int)
        and not isinstance(paper.citation_count, bool)
        else 0
    )
    return (
        1 if year else 0,
        max(0, citations),
        str(paper.title).casefold(),
        str(paper.title),
    )


def _venue_id(normalized: str) -> str:
    serialized = json.dumps(
        normalized,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return f"venue:{digest}"


def _venue_sources(values: Iterable[Any]) -> list[str]:
    sources: list[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        normalized = re.sub(
            r"[\s-]+",
            "_",
            value.strip().casefold(),
        )
        if normalized and normalized not in sources:
            sources.append(normalized)
    return sorted(sources)


def _clean_venue(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    return cleaned or None
