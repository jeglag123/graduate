"""Crossref API adapter with injectable transport, caching, and retries."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from typing import Any

import requests

from src.models import Paper
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import (
    ApiRequestError,
    ApiTimeoutError,
    RateLimitError,
    SerializationError,
    ValidationError,
)


CROSSREF_ENDPOINT = "https://api.crossref.org/works"
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 60.0


def fetch_crossref_papers(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    *,
    session: requests.Session | None = None,
    cache: ResponseCache | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    retry_delay: float = DEFAULT_RETRY_DELAY_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> list[Paper]:
    """Fetch and normalize Crossref works for a topic and year range."""
    _validate_arguments(
        topic,
        start_year,
        end_year,
        limit,
        max_retries,
        timeout,
        retry_delay,
        sleep,
    )
    params = {
        "query": topic.strip(),
        "filter": (
            f"from-pub-date:{start_year}-01-01,"
            f"until-pub-date:{end_year}-12-31"
        ),
        "rows": limit,
    }
    cache_key = build_cache_key("crossref", CROSSREF_ENDPOINT, params)
    response_cache = ResponseCache() if cache is None else cache

    if session is None:
        with requests.Session() as active_session:
            payload = response_cache.get_or_fetch(
                cache_key,
                lambda: _fetch_json_with_retries(
                    active_session,
                    params,
                    max_retries,
                    timeout,
                    retry_delay,
                    sleep,
                ),
            )
    else:
        payload = response_cache.get_or_fetch(
            cache_key,
            lambda: _fetch_json_with_retries(
                session,
                params,
                max_retries,
                timeout,
                retry_delay,
                sleep,
            ),
        )

    try:
        return _parse_crossref_response(payload, limit)
    except Exception:
        response_cache.delete(cache_key)
        raise


def _validate_arguments(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    max_retries: int,
    timeout: float,
    retry_delay: float,
    sleep: Callable[[float], None],
) -> None:
    if not isinstance(topic, str) or not topic.strip():
        raise ValidationError("topic cannot be empty")
    if not _is_int(start_year):
        raise ValidationError("start_year must be an integer")
    if not _is_int(end_year):
        raise ValidationError("end_year must be an integer")
    if start_year > end_year:
        raise ValidationError("start_year must be less than or equal to end_year")
    if not _is_int(limit) or limit <= 0:
        raise ValidationError("limit must be a positive integer")
    if not _is_int(max_retries) or max_retries < 0:
        raise ValidationError("max_retries must be a non-negative integer")
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValidationError("timeout must be a positive number")
    if not isinstance(retry_delay, (int, float)) or retry_delay < 0:
        raise ValidationError("retry_delay must be a non-negative number")
    if not callable(sleep):
        raise ValidationError("sleep must be callable")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _fetch_json_with_retries(
    session: requests.Session,
    params: dict[str, Any],
    max_retries: int,
    timeout: float,
    retry_delay: float,
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    for attempt in range(max_retries + 1):
        try:
            response = session.get(
                CROSSREF_ENDPOINT,
                params=params,
                timeout=timeout,
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"Crossref request timed out after {attempt + 1} attempts"
                ) from exc
            sleep(_retry_delay(None, attempt, retry_delay, None))
            continue

        status_code = response.status_code
        if status_code == 429:
            if attempt >= max_retries:
                raise RateLimitError(
                    f"Crossref rate limit persisted after {attempt + 1} attempts"
                )
            sleep(_retry_delay(response, attempt, retry_delay, status_code))
            continue
        if 500 <= status_code < 600:
            if attempt >= max_retries:
                raise ApiRequestError(
                    f"Crossref server error persisted after "
                    f"{attempt + 1} attempts: {status_code}"
                )
            sleep(_retry_delay(response, attempt, retry_delay, status_code))
            continue
        if status_code < 200 or status_code >= 300:
            raise ApiRequestError(f"Crossref request failed with status {status_code}")

        try:
            payload = response.json()
        except (TypeError, ValueError) as exc:
            raise SerializationError("Crossref response is not valid JSON") from exc
        if not isinstance(payload, dict):
            raise SerializationError("Crossref response must be a JSON object")
        return payload

    raise ApiRequestError("Crossref request retries were exhausted")


def _parse_crossref_response(payload: dict[str, Any], limit: int) -> list[Paper]:
    if not isinstance(payload, dict):
        raise SerializationError("Crossref payload must be a JSON object")
    message = payload.get("message")
    if not isinstance(message, dict):
        raise SerializationError("Crossref payload has no message object")
    items = message.get("items")
    if not isinstance(items, list):
        raise SerializationError("Crossref message items must be a list")
    return [_parse_crossref_item(item) for item in items[:limit]]


def _retry_delay(
    response: Any,
    attempt: int,
    retry_delay: float,
    status_code: int | None,
) -> float:
    fallback = min(
        MAX_RETRY_AFTER_SECONDS,
        retry_delay * (2 ** min(attempt, 16)),
    )
    if status_code != 429 or response is None:
        return fallback

    retry_after = response.headers.get("Retry-After")
    try:
        seconds = float(retry_after)
    except (TypeError, ValueError):
        return fallback
    return max(0.0, min(seconds, MAX_RETRY_AFTER_SECONDS))


def _parse_crossref_item(item: dict[str, Any]) -> Paper:
    if not isinstance(item, dict):
        raise SerializationError("Crossref item must be a JSON object")

    doi = _clean_text(item.get("DOI"))
    normalized_doi = doi.lower() if doi is not None else None
    paper_id = (
        f"crossref:{normalized_doi}"
        if normalized_doi
        else f"crossref:{_stable_identity_hash(item)}"
    )
    title = _first_text(item.get("title")) or "Untitled Crossref record"

    return Paper(
        paper_id=paper_id,
        doi=normalized_doi,
        title=title,
        year=_parse_year(item.get("issued")),
        venue=_first_text(item.get("container-title")),
        authors=_parse_authors(item.get("author")),
        keywords=_parse_string_list(item.get("subject")),
        abstract=_clean_text(item.get("abstract")),
        citation_count=_parse_citation_count(item.get("is-referenced-by-count")),
        source=["crossref"],
        raw=item,
    )


def _stable_identity_hash(item: dict[str, Any]) -> str:
    identity = {
        "title": _normalize_identity_text(
            _first_text(item.get("title")) or "Untitled Crossref record"
        ),
        "year": _parse_year(item.get("issued")),
        "venue": _normalize_identity_text(_first_text(item.get("container-title"))),
        "first_author": _normalize_identity_text(
            (_parse_authors(item.get("author")) or [""])[0]
        ),
    }
    serialized = json.dumps(
        identity,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _parse_year(issued: Any) -> int | None:
    if not isinstance(issued, dict):
        return None
    date_parts = issued.get("date-parts")
    if not isinstance(date_parts, list) or not date_parts or not isinstance(date_parts[0], list):
        return None
    year = date_parts[0][0] if date_parts[0] else None
    if not _is_int(year):
        return None
    return year


def _parse_authors(authors: Any) -> list[str]:
    if not isinstance(authors, list):
        return []
    parsed: list[str] = []
    for author in authors:
        if isinstance(author, dict):
            given = _clean_text(author.get("given")) or ""
            family = _clean_text(author.get("family")) or ""
            name = _clean_text(author.get("name")) or ""
            value = f"{given} {family}".strip() or name
        else:
            value = _clean_text(author) or ""
        if value:
            parsed.append(value)
    return parsed


def _parse_string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [text for text in value if isinstance(text, str) and text.strip()]


def _parse_citation_count(value: Any) -> int:
    return value if _is_int(value) and value >= 0 else 0


def _normalize_identity_text(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.casefold().split())


def _first_text(value: Any) -> str | None:
    if isinstance(value, list):
        candidate = value[0] if value else None
    else:
        candidate = value
    return _clean_text(candidate)


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None
