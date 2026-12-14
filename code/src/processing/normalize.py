"""Map source-specific academic records into the unified paper model."""

from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from typing import Any
from urllib.parse import unquote, urlparse

from src.models import Paper, SUPPORTED_SOURCES
from src.utils.errors import ValidationError


_SOURCE_ALIASES = {
    "crossref": "crossref",
    "openalex": "openalex",
    "arxiv": "arxiv",
}
_YEAR_STRING_PATTERN = re.compile(
    r"^(\d{4})(?:[-/]\d{1,2}(?:[-/]\d{1,2})?)?(?:[T\s].*)?$"
)


def normalize_paper(raw: dict[str, Any], source: str) -> Paper:
    """Normalize one source record without discarding its raw payload."""
    if not isinstance(raw, dict):
        raise ValidationError("raw must be a dictionary")
    normalized_source = _normalize_source(source)
    raw_copy = deepcopy(raw)

    doi = _extract_doi(raw)
    arxiv_id = _extract_arxiv_id(raw, normalized_source, doi)
    title = _extract_title(raw, normalized_source)
    year = _extract_year(raw, normalized_source)
    authors = _extract_authors(raw, normalized_source)
    venue = _extract_venue(raw, normalized_source)

    return Paper(
        paper_id=_build_paper_id(
            raw,
            normalized_source,
            doi,
            title,
            year,
            venue,
            authors,
        ),
        doi=doi,
        arxiv_id=arxiv_id,
        title=title,
        year=year,
        venue=venue,
        authors=authors,
        keywords=_extract_keywords(raw, normalized_source),
        abstract=_extract_abstract(raw, normalized_source),
        citation_count=_extract_citation_count(raw),
        source=[normalized_source],
        raw=raw_copy,
    )


def extract_authors(raw: dict[str, Any], source: str) -> list[str]:
    """Extract only real author fields from one normalized source record."""
    if not isinstance(raw, dict):
        raise ValidationError("raw must be a dictionary")
    return _extract_authors(raw, _normalize_source(source))


def normalize_paper_for_year_range(
    raw: dict[str, Any],
    source: str,
    start_year: int,
    end_year: int,
) -> Paper | None:
    """Normalize a record and retain it only for the requested year range.

    All adapters use this boundary so missing or invalid years are handled
    consistently instead of leaking source-specific records into analysis.
    """
    paper = normalize_paper(raw, source)
    if paper.year is None or not start_year <= paper.year <= end_year:
        return None
    return paper


def _normalize_source(source: Any) -> str:
    if not isinstance(source, str):
        raise ValidationError("source must be a supported API name")
    cleaned = re.sub(r"[\s-]+", "_", source.strip().casefold())
    normalized = _SOURCE_ALIASES.get(cleaned)
    if normalized not in SUPPORTED_SOURCES:
        raise ValidationError("source must be a supported API name")
    return normalized


def _extract_doi(raw: dict[str, Any]) -> str | None:
    candidates: list[Any] = [raw.get("doi"), raw.get("DOI")]
    external_ids = raw.get("externalIds")
    if isinstance(external_ids, dict):
        candidates.extend(
            external_ids.get(key)
            for key in ("DOI", "doi", "Doi")
        )
    external_ids_snake = raw.get("external_ids")
    if isinstance(external_ids_snake, dict):
        candidates.extend(
            external_ids_snake.get(key)
            for key in ("DOI", "doi", "Doi")
        )

    for candidate in candidates:
        value = _first_text(candidate)
        doi = _clean_doi(value)
        if doi is not None:
            return doi
    return None


def _clean_doi(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = unquote(value.strip())
    if not cleaned:
        return None

    parsed = urlparse(cleaned)
    if parsed.scheme in {"http", "https"} and parsed.netloc.casefold() in {
        "doi.org",
        "dx.doi.org",
    }:
        cleaned = unquote(parsed.path).strip("/")
    elif cleaned.casefold().startswith("doi:"):
        cleaned = cleaned[4:].strip()

    cleaned = cleaned.casefold()
    return cleaned or None


def _extract_arxiv_id(
    raw: dict[str, Any],
    source: str,
    doi: str | None,
) -> str | None:
    candidates: list[Any] = [raw.get("arxiv_id")]
    if source == "arxiv":
        candidates.append(raw.get("id"))

    for container_key in ("externalIds", "external_ids", "ids"):
        container = raw.get(container_key)
        if not isinstance(container, dict):
            continue
        candidates.extend(
            container.get(key)
            for key in ("ArXiv", "arxiv", "ARXIV")
        )

    for candidate in candidates:
        value = _first_text(candidate)
        identifier = _arxiv_identifier(value)
        if identifier is not None:
            return identifier

    if doi and doi.startswith("10.48550/arxiv."):
        return _arxiv_identifier(doi.removeprefix("10.48550/arxiv."))
    return None


def _extract_title(raw: dict[str, Any], source: str) -> str:
    title = _first_text(raw.get("title"))
    if title is None:
        title = _first_text(raw.get("display_name"))
    return title or f"Untitled {source} record"


def _extract_year(raw: dict[str, Any], source: str) -> int | None:
    if source == "crossref":
        candidates = (
            raw.get("issued"),
            raw.get("published-print"),
            raw.get("published-online"),
            raw.get("published"),
            raw.get("created"),
            raw.get("year"),
        )
    elif source == "openalex":
        candidates = (
            raw.get("publication_year"),
            raw.get("publication_date"),
            raw.get("year"),
            raw.get("published"),
        )
    else:
        candidates = (
            raw.get("published"),
            raw.get("updated"),
            raw.get("year"),
            raw.get("publication_date"),
        )

    for candidate in candidates:
        year = _year_from_date_object(candidate)
        if year is not None:
            return year
    return None


def _year_from_date_object(value: Any) -> int | None:
    if isinstance(value, dict):
        date_parts = value.get("date-parts")
        if isinstance(date_parts, list) and date_parts:
            first_part = date_parts[0]
            if isinstance(first_part, list) and first_part:
                return _coerce_year(first_part[0])
        for key in ("year", "date", "value"):
            if key in value:
                year = _coerce_year(value.get(key))
                if year is not None:
                    return year
        return None
    return _coerce_year(value)


def _coerce_year(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 9999 else None
    if isinstance(value, float):
        if not value.is_integer():
            return None
        return _coerce_year(int(value))
    if isinstance(value, str):
        match = _YEAR_STRING_PATTERN.fullmatch(value.strip())
        if match is None:
            return None
        return _coerce_year(int(match.group(1)))
    return None


def _extract_authors(raw: dict[str, Any], source: str) -> list[str]:
    if source == "crossref":
        values = raw.get("author")
    elif source == "openalex":
        values = raw.get("authorships")
    else:
        values = raw.get("authors")

    names = _extract_author_names(values, source)
    if not names and source == "openalex":
        names = _extract_author_names(raw.get("authors"), source)
    if not names and source != "crossref":
        names = _extract_author_names(raw.get("author"), source)
    return names


def _extract_author_names(values: Any, source: str) -> list[str]:
    if not isinstance(values, (list, tuple)):
        return []

    names: list[str] = []
    for value in values:
        name: str | None = None
        if isinstance(value, str):
            name = _clean_text(value)
        elif isinstance(value, dict):
            if source == "openalex":
                author = value.get("author")
                if isinstance(author, dict):
                    name = _first_text(author.get("display_name"))
            if name is None:
                given = _first_text(value.get("given")) or ""
                family = _first_text(value.get("family")) or ""
                name = _clean_text(f"{given} {family}") or _first_text(
                    value.get("name")
                ) or _first_text(value.get("display_name"))
        if name is not None:
            names.append(name)
    return _deduplicate_exact(names)


def _extract_venue(raw: dict[str, Any], source: str) -> str | None:
    if source == "crossref":
        return (
            _first_text(raw.get("container-title"))
            or _nested_text(raw, "event", "name")
        )
    if source == "openalex":
        return (
            _nested_text(raw, "primary_location", "source", "display_name")
            or _nested_text(raw, "host_venue", "display_name")
            or _first_text(raw.get("venue"))
        )
    if source == "arxiv":
        return (
            _first_text(raw.get("journal_ref"))
            or _first_text(raw.get("journal"))
            or _first_text(raw.get("venue"))
        )
    return _first_text(raw.get("venue"))


def _extract_keywords(raw: dict[str, Any], source: str) -> list[str]:
    if source == "crossref":
        candidate_values = [raw.get("subject")]
    elif source == "openalex":
        candidate_values = [raw.get("keywords")]
    else:
        candidate_values = [
            raw.get("categories"),
            raw.get("keywords"),
        ]

    for values in candidate_values:
        keywords = _parse_keywords(values)
        if keywords:
            return keywords
    return []


def _parse_keywords(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple)):
        return []

    keywords: list[str] = []
    for value in values:
        text: str | None = None
        if isinstance(value, str):
            text = _clean_text(value)
        elif isinstance(value, dict):
            text = (
                _first_text(value.get("keyword"))
                or _first_text(value.get("name"))
                or _first_text(value.get("category"))
                or _first_text(value.get("display_name"))
            )
        if text is not None:
            keywords.append(text.casefold())
    return _deduplicate_exact(keywords)


def _extract_abstract(raw: dict[str, Any], source: str) -> str | None:
    if source == "arxiv":
        abstract = _first_text(raw.get("summary"))
    else:
        abstract = _first_text(raw.get("abstract"))
    if abstract is not None:
        return abstract
    return _abstract_from_inverted_index(raw.get("abstract_inverted_index"))


def _abstract_from_inverted_index(value: Any) -> str | None:
    if not isinstance(value, dict):
        return None
    positioned_words: list[tuple[int, str]] = []
    for word, positions in value.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for position in positions:
            if isinstance(position, int) and not isinstance(position, bool):
                positioned_words.append((position, word))
    if not positioned_words:
        return None
    return " ".join(word for _position, word in sorted(positioned_words))


def _extract_citation_count(raw: dict[str, Any]) -> int:
    for key in (
        "citationCount",
        "cited_by_count",
        "is-referenced-by-count",
        "citation_count",
    ):
        value = raw.get(key)
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            if value >= 0:
                return value
            continue
        if isinstance(value, str) and value.strip().isdigit():
            return int(value.strip())
    return 0


def _build_paper_id(
    raw: dict[str, Any],
    source: str,
    doi: str | None,
    title: str,
    year: int | None,
    venue: str | None,
    authors: list[str],
) -> str:
    if doi is not None:
        return f"{source}:{doi}"

    source_identifier = _source_identifier(raw, source)
    if source_identifier is not None:
        return f"{source}:{source_identifier}"

    identity = {
        "source": source,
        "title": " ".join(title.casefold().split()),
        "year": year,
        "venue": _normalized_identity_text(venue),
        "first_author": _normalized_identity_text(
            authors[0] if authors else None
        ),
    }
    serialized = json.dumps(
        identity,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return f"{source}:{digest}"


def _source_identifier(raw: dict[str, Any], source: str) -> str | None:
    if source == "openalex":
        return _openalex_identifier(raw.get("id"))
    if source == "arxiv":
        return _arxiv_identifier(raw.get("id"))
    return _first_text(raw.get("paper_id"))


def _openalex_identifier(value: Any) -> str | None:
    text = _first_text(value)
    if text is None:
        return None
    parsed = urlparse(text)
    if parsed.scheme in {"http", "https"}:
        text = unquote(parsed.path).strip("/")
    return text if re.fullmatch(r"W\d+", text) else None


def _arxiv_identifier(value: Any) -> str | None:
    text = _first_text(value)
    if text is None:
        return None
    parsed = urlparse(text)
    if parsed.scheme in {"http", "https"}:
        text = unquote(parsed.path).strip("/")
        for marker in ("abs/", "pdf/"):
            if marker in text:
                text = text.split(marker, 1)[1]
                break
    elif text.casefold().startswith("arxiv:"):
        text = text[6:].strip()

    text = text.rstrip("/")
    if text.casefold().endswith(".pdf"):
        text = text[:-4]
    text = re.sub(r"v\d+$", "", text, flags=re.IGNORECASE)
    return text or None


def _nested_text(value: Any, *keys: str) -> str | None:
    current = value
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return _first_text(current)


def _first_text(value: Any) -> str | None:
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    return _clean_text(value)


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def _deduplicate_exact(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def _normalized_identity_text(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.casefold().split())
