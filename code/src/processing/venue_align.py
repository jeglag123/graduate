"""Conservative venue alignment across normalized papers."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from src.models import Paper, Venue
from src.processing.normalize import normalize_paper
from src.utils.errors import ValidationError


def align_venues(papers: list[Paper]) -> list[Venue]:
    """Group only exact normalized venue names and retain provenance."""
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")

    by_name: dict[str, dict[str, Paper]] = {}
    for paper in papers:
        venue_record = _paper_venue(paper)
        if venue_record is None:
            continue
        name, normalized, venue_sources = venue_record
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
                    sum(citation_counts) / len(citation_counts)
                    if citation_counts
                    else 0.0
                ),
                source=_venue_sources(
                    source
                    for paper in ordered
                    for source in (
                        _paper_venue(paper)[2]
                        if _paper_venue(paper) is not None
                        else []
                    )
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


def _paper_venue(paper: Paper) -> tuple[str, str, list[str]] | None:
    mentions: list[tuple[str, str, list[str]]] = []
    for record in paper.source_records:
        if not isinstance(record, dict):
            continue
        raw = record.get("raw")
        if not isinstance(raw, dict):
            continue
        sources = _record_sources(record)
        if not sources:
            continue
        for source in sources:
            try:
                venue = normalize_paper(raw, source).venue
            except ValidationError:
                continue
            name = _clean_venue(venue)
            if name is not None:
                mentions.append(
                    (name, _normalize_venue(name), sources)
                )
                break

    if not mentions and paper.venue is not None:
        name = _clean_venue(paper.venue)
        if name is not None:
            mentions.append(
                (name, _normalize_venue(name), _paper_sources(paper))
            )
    if not mentions:
        return None

    paper_name = _clean_venue(paper.venue)
    target = (
        _normalize_venue(paper_name)
        if paper_name is not None
        else min(item[1] for item in mentions)
    )
    matching = [item for item in mentions if item[1] == target]
    if not matching:
        return None
    names = sorted(
        {item[0] for item in matching},
        key=lambda value: (value.casefold(), value),
    )
    sources = _venue_sources(
        source
        for item in matching
        for source in item[2]
    )
    return names[0], target, sources


def _record_sources(record: dict[str, Any]) -> list[str]:
    return _venue_sources(
        [record.get("source")]
        if isinstance(record.get("source"), str)
        else record.get("source", [])
    )


def _paper_sources(paper: Paper) -> list[str]:
    return _venue_sources(paper.source)


def _normalize_venue(name: str) -> str:
    return " ".join(
        unicodedata.normalize("NFKC", name).casefold().split()
    )


def _clean_venue(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    return cleaned or None
