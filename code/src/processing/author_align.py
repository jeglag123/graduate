"""Conservative author alignment across normalized papers."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any, Callable

from src.models import Author, Paper
from src.utils.errors import ValidationError


@dataclass
class _AuthorCandidate:
    name: str
    affiliation: str | None
    paper_ids: list[str] = field(default_factory=list)
    source: list[str] = field(default_factory=list)
    affiliation_paper_id: str = ""
    occurrence_index: int | None = None

    @property
    def normalized_affiliation(self) -> str | None:
        return _normalize_affiliation(self.affiliation)


@dataclass(frozen=True)
class _AuthorMention:
    name: str
    affiliation: str | None
    sources: tuple[str, ...] = ()


def align_authors(
    papers: list[Paper],
    allow_fuzzy: bool = True,
    *,
    check_stop: Callable[[], None] | None = None,
) -> list[Author]:
    """Align authors without merging uncertain identities."""
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if not isinstance(allow_fuzzy, bool):
        raise ValidationError("allow_fuzzy must be a boolean")
    if check_stop is not None and not callable(check_stop):
        raise ValidationError("check_stop must be callable or None")

    candidates: dict[
        tuple[str, str | None, str | None, int | None],
        _AuthorCandidate,
    ] = {}
    for paper_index, paper in enumerate(papers):
        if check_stop is not None and paper_index % 256 == 0:
            check_stop()
        if not isinstance(paper, Paper):
            raise ValidationError("papers must contain Paper instances")
        paper_sources = _paper_sources(paper)
        missing_affiliation_counts: dict[tuple[str, str], int] = {}
        for mention in _paper_author_mentions(paper):
            normalized_affiliation = _normalize_affiliation(mention.affiliation)
            occurrence_index: int | None = None
            if normalized_affiliation is None:
                occurrence_key = (mention.name, paper.paper_id)
                occurrence_index = missing_affiliation_counts.get(
                    occurrence_key,
                    0,
                )
                missing_affiliation_counts[occurrence_key] = occurrence_index + 1
                merge_key = (mention.name, None, paper.paper_id, occurrence_index)
            else:
                merge_key = (mention.name, normalized_affiliation, None, None)

            candidate = candidates.get(merge_key)
            if candidate is None:
                candidate = _AuthorCandidate(
                    name=mention.name,
                    affiliation=mention.affiliation,
                    affiliation_paper_id=paper.paper_id,
                    occurrence_index=occurrence_index,
                )
                candidates[merge_key] = candidate
            elif (
                mention.affiliation is not None
                and paper.paper_id < candidate.affiliation_paper_id
            ):
                candidate.affiliation = mention.affiliation
                candidate.affiliation_paper_id = paper.paper_id
            _append_unique(candidate.paper_ids, paper.paper_id)
            for source in (mention.sources or tuple(paper_sources)):
                _append_unique(candidate.source, source)

    ordered = sorted(
        candidates.values(),
        key=lambda candidate: (
            candidate.name.casefold(),
            (candidate.normalized_affiliation or ""),
            candidate.paper_ids,
        ),
    )
    authors = [
        Author(
            author_id=_author_id(candidate),
            name=candidate.name,
            affiliation=candidate.affiliation,
            paper_ids=sorted(candidate.paper_ids),
            source=sorted(candidate.source),
        )
        for candidate in ordered
    ]

    if allow_fuzzy:
        _mark_suspected_links(authors, check_stop=check_stop)
    return authors


def _paper_sources(paper: Paper) -> list[str]:
    sources: list[str] = []
    for source in paper.source:
        if not isinstance(source, str):
            continue
        cleaned = re.sub(r"[\s-]+", "_", source.strip().casefold())
        if cleaned:
            _append_unique(sources, cleaned)
    return sources


def _paper_author_mentions(paper: Paper) -> list[_AuthorMention]:
    mentions: list[_AuthorMention] = []
    for raw, sources in _paper_source_records(paper):
        mentions.extend(_mentions_from_raw(raw, sources))

    if not mentions:
        mentions = [
            _AuthorMention(
                name=_clean_text(name),
                affiliation=None,
                sources=tuple(_paper_sources(paper)),
            )
            for name in paper.authors
            if _clean_text(name) is not None
        ]

    cleaned_mentions: list[_AuthorMention] = []
    for mention in mentions:
        name = _clean_text(mention.name)
        if name is None:
            continue
        affiliation = _clean_affiliation_list(mention.affiliation)
        sources = tuple(
            _normalize_sources(mention.sources)
            or tuple(_paper_sources(paper))
        )
        cleaned_mentions.append(
            _AuthorMention(name, affiliation, sources)
        )

    known_names = {
        _author_name_key(mention.name)
        for mention in cleaned_mentions
    }
    for value in paper.authors:
        name = _clean_text(value)
        if name is None:
            continue
        name_key = _author_name_key(name)
        if name_key in known_names:
            continue
        cleaned_mentions.append(
            _AuthorMention(
                name,
                None,
                tuple(_paper_sources(paper)),
            )
        )
        known_names.add(name_key)
    return cleaned_mentions


def _paper_source_records(
    paper: Paper,
) -> list[tuple[dict[str, Any], tuple[str, ...]]]:
    paper_sources = tuple(_paper_sources(paper))
    records: list[tuple[dict[str, Any], tuple[str, ...]]] = []
    for record in paper.source_records:
        if not isinstance(record, dict):
            continue
        raw = record.get("raw")
        if not isinstance(raw, dict):
            continue
        sources = _normalize_sources(record.get("source"))
        if not sources:
            sources = tuple(
                _source_from_paper_id(record.get("paper_id"))
            )
        records.append((raw, tuple(sources or paper_sources)))
    if not records:
        raw = paper.raw if isinstance(paper.raw, dict) else {}
        records.append((raw, paper_sources))
    return records


def _mentions_from_raw(
    raw: dict[str, Any],
    sources: tuple[str, ...],
) -> list[_AuthorMention]:
    source = sources[0] if sources else None
    if source == "crossref":
        mentions = _crossref_mentions(raw.get("author"))
    elif source == "openalex":
        mentions = _openalex_mentions(raw.get("authorships"))
        if not mentions:
            mentions = _generic_mentions(raw.get("authors"))
    elif source in {"semantic_scholar", "arxiv"}:
        mentions = _generic_mentions(raw.get("authors"))
    else:
        mentions = []
    return [
        _AuthorMention(
            mention.name,
            mention.affiliation,
            sources,
        )
        for mention in mentions
    ]


def _normalize_sources(value: Any) -> list[str]:
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, (list, tuple)):
        values = list(value)
    else:
        return []
    sources: list[str] = []
    for source in values:
        normalized = _normalize_source(source)
        if normalized is not None:
            _append_unique(sources, normalized)
    return sources


def _source_from_paper_id(value: Any) -> list[str]:
    if not isinstance(value, str):
        return []
    prefix = value.partition(":")[0]
    normalized = _normalize_source(prefix)
    return [] if normalized is None else [normalized]


def _normalize_source(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = re.sub(r"[\s-]+", "_", value.strip().casefold())
    return normalized or None


def _crossref_mentions(value: Any) -> list[_AuthorMention]:
    if not isinstance(value, list):
        return []
    mentions: list[_AuthorMention] = []
    for entry in value:
        if not isinstance(entry, dict):
            continue
        given = _clean_text(entry.get("given")) or ""
        family = _clean_text(entry.get("family")) or ""
        name = (
            _clean_text(f"{given} {family}")
            or _clean_text(entry.get("name"))
        )
        if name is None:
            continue
        mentions.append(
            _AuthorMention(name, _extract_affiliation(entry.get("affiliation")))
        )
    return mentions


def _openalex_mentions(value: Any) -> list[_AuthorMention]:
    if not isinstance(value, list):
        return []
    mentions: list[_AuthorMention] = []
    for entry in value:
        if not isinstance(entry, dict):
            continue
        author = entry.get("author")
        if not isinstance(author, dict):
            continue
        name = _clean_text(author.get("display_name"))
        if name is None:
            continue
        affiliations = _extract_affiliation(entry.get("institutions"))
        if affiliations is None:
            affiliations = _extract_affiliation(author.get("affiliations"))
        if affiliations is None:
            affiliations = _extract_affiliation(
                entry.get("raw_affiliation_strings")
            )
        if affiliations is None:
            affiliations = _extract_affiliation(
                author.get("raw_affiliation_strings")
            )
        mentions.append(_AuthorMention(name, affiliations))
    return mentions


def _generic_mentions(value: Any) -> list[_AuthorMention]:
    if not isinstance(value, list):
        return []
    mentions: list[_AuthorMention] = []
    for entry in value:
        if isinstance(entry, str):
            name = _clean_text(entry)
            affiliation = None
        elif isinstance(entry, dict):
            name = (
                _clean_text(entry.get("name"))
                or _clean_text(entry.get("display_name"))
            )
            affiliation = _extract_affiliation(
                entry.get("affiliations")
                if "affiliations" in entry
                else entry.get("affiliation")
            )
            if affiliation is None:
                institutions = _extract_affiliation(entry.get("institutions"))
                affiliation = institutions
        else:
            continue
        if name is not None:
            mentions.append(_AuthorMention(name, affiliation))
    return mentions


def _extract_affiliation(value: Any) -> str | None:
    if isinstance(value, str):
        return _clean_text(value)
    if isinstance(value, dict):
        return (
            _clean_text(value.get("display_name"))
            or _clean_text(value.get("name"))
            or _clean_text(value.get("affiliation"))
        )
    if not isinstance(value, (list, tuple)):
        return None

    names: list[str] = []
    for entry in value:
        name: str | None = None
        if isinstance(entry, str):
            name = _clean_text(entry)
        elif isinstance(entry, dict):
            name = (
                _clean_text(entry.get("display_name"))
                or _clean_text(entry.get("name"))
                or _clean_text(entry.get("affiliation"))
            )
        if name is not None:
            _append_unique(names, name)
    return "; ".join(names) or None


def _clean_affiliation_list(value: str | None) -> str | None:
    if value is None:
        return None
    names = [_clean_text(part) for part in value.split(";")]
    cleaned = [name for name in names if name is not None]
    return "; ".join(sorted(set(cleaned), key=str.casefold)) or None


def _mark_suspected_links(
    authors: list[Author],
    *,
    check_stop: Callable[[], None] | None = None,
) -> None:
    buckets: dict[tuple[str, ...], list[int]] = {}
    for index, author in enumerate(authors):
        if check_stop is not None and index % 256 == 0:
            check_stop()
        keys = _suspected_candidate_keys(author.name)
        for key in keys:
            buckets.setdefault(key, []).append(index)

    compared: set[tuple[int, int]] = set()
    comparison_count = 0
    for indices in buckets.values():
        if len(indices) < 2:
            continue
        for left_position, left_index in enumerate(indices):
            for right_index in indices[left_position + 1 :]:
                pair = (
                    min(left_index, right_index),
                    max(left_index, right_index),
                )
                if pair in compared:
                    continue
                compared.add(pair)
                comparison_count += 1
                if (
                    check_stop is not None
                    and comparison_count % 256 == 0
                ):
                    check_stop()
                left = authors[pair[0]]
                right = authors[pair[1]]
                if not _should_mark_suspected(left, right):
                    continue
                _append_unique(left.suspected_author_ids, right.author_id)
                _append_unique(right.suspected_author_ids, left.author_id)


def _suspected_candidate_keys(name: str) -> list[tuple[str, ...]]:
    tokens = _name_tokens(name)
    if not tokens:
        return []
    keys = [
        ("name", " ".join(tokens)),
        ("tokens", *sorted(tokens)),
    ]
    if len(tokens) >= 2:
        keys.extend(
            [
                (
                    "surname-initial",
                    tokens[-1],
                    tokens[0][0],
                ),
                (
                    "first-token-last-initial",
                    tokens[0][0],
                    tokens[0],
                    tokens[-1][0],
                ),
            ]
        )
    elif len(tokens[0]) >= 2:
        keys.append(("single", tokens[0]))
    return keys


def _should_mark_suspected(left: Author, right: Author) -> bool:
    if left.name == right.name:
        return True
    return _names_are_similar(left.name, right.name)


def _names_are_similar(left: str, right: str) -> bool:
    left_tokens = _name_tokens(left)
    right_tokens = _name_tokens(right)
    if not left_tokens or not right_tokens:
        return False

    if sorted(left_tokens) == sorted(right_tokens):
        return True
    if (
        left_tokens[-1] == right_tokens[-1]
        and left_tokens[0][0] == right_tokens[0][0]
    ):
        return True

    left_normalized = " ".join(left_tokens)
    right_normalized = " ".join(right_tokens)
    if left_normalized == right_normalized:
        return True
    return SequenceMatcher(
        None,
        left_normalized,
        right_normalized,
    ).ratio() >= 0.86


def _name_tokens(name: str) -> list[str]:
    return re.findall(r"[\w]+", name.casefold(), flags=re.UNICODE)


def _author_name_key(name: str) -> str:
    return " ".join(name.casefold().split())


def _author_id(candidate: _AuthorCandidate) -> str:
    identity = {
        "name": candidate.name,
        "affiliation": candidate.normalized_affiliation,
        "paper_id": (
            candidate.paper_ids[0] if candidate.normalized_affiliation is None else None
        ),
        "occurrence": candidate.occurrence_index,
    }
    serialized = json.dumps(
        identity,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return f"author:{digest}"


def _normalize_affiliation(value: str | None) -> str | None:
    cleaned = _clean_affiliation_list(value)
    return cleaned.casefold() if cleaned is not None else None


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def _append_unique(values: list[str], value: str) -> None:
    if value not in values:
        values.append(value)
