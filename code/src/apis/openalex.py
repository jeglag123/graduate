"""OpenAlex API adapter with injectable transport, caching, and retries."""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import unquote, urlparse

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


OPENALEX_ENDPOINT = "https://api.openalex.org/works"
OPENALEX_MAX_PER_PAGE = 200
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 60.0
_OPENALEX_WORK_ID_PATTERN = re.compile(r"W\d+")


def fetch_openalex_papers(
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
    """Fetch and normalize OpenAlex works for a topic and year range."""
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
    response_cache = ResponseCache() if cache is None else cache

    if session is None:
        with requests.Session() as active_session:
            return _fetch_pages(
                active_session,
                topic,
                start_year,
                end_year,
                limit,
                response_cache,
                max_retries,
                timeout,
                retry_delay,
                sleep,
            )

    return _fetch_pages(
        session,
        topic,
        start_year,
        end_year,
        limit,
        response_cache,
        max_retries,
        timeout,
        retry_delay,
        sleep,
    )


def _fetch_pages(
    session: requests.Session,
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    response_cache: ResponseCache,
    max_retries: int,
    timeout: float,
    retry_delay: float,
    sleep: Callable[[float], None],
) -> list[Paper]:
    cursor = "*"
    seen_cursors = {cursor}
    papers: list[Paper] = []

    while len(papers) < limit:
        remaining = limit - len(papers)
        per_page = min(OPENALEX_MAX_PER_PAGE, remaining)
        params = _page_params(topic, start_year, end_year, per_page, cursor)
        cache_key = build_cache_key("openalex", OPENALEX_ENDPOINT, params)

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
            results = _parse_openalex_results(payload)
            page_papers = [_parse_openalex_item(item) for item in results[:remaining]]
            next_cursor = _next_cursor(payload)
            if not page_papers and next_cursor is not None:
                raise SerializationError(
                    "OpenAlex returned an empty page with another cursor"
                )
            if next_cursor is not None and next_cursor in seen_cursors:
                raise SerializationError("OpenAlex returned a repeated pagination cursor")
        except Exception:
            response_cache.delete(cache_key)
            raise

        papers.extend(page_papers)
        if next_cursor is None or len(papers) >= limit:
            break
        seen_cursors.add(next_cursor)
        cursor = next_cursor

    return papers[:limit]


def _page_params(
    topic: str,
    start_year: int,
    end_year: int,
    per_page: int,
    cursor: str,
) -> dict[str, Any]:
    return {
        "search": topic.strip(),
        "filter": f"publication_year:{start_year}-{end_year}",
        "per-page": per_page,
        "cursor": cursor,
    }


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
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValidationError("timeout must be a positive number")
    if (
        isinstance(retry_delay, bool)
        or not isinstance(retry_delay, (int, float))
        or retry_delay < 0
    ):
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
                OPENALEX_ENDPOINT,
                params=params,
                timeout=timeout,
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"OpenAlex request timed out after {attempt + 1} attempts"
                ) from exc
            sleep(_retry_delay(None, attempt, retry_delay, None))
            continue

        status_code = response.status_code
        if status_code == 429:
            if attempt >= max_retries:
                raise RateLimitError(
                    f"OpenAlex rate limit persisted after {attempt + 1} attempts"
                )
            sleep(_retry_delay(response, attempt, retry_delay, status_code))
            continue
        if 500 <= status_code < 600:
            if attempt >= max_retries:
                raise ApiRequestError(
                    f"OpenAlex server error persisted after "
                    f"{attempt + 1} attempts: {status_code}"
                )
            sleep(_retry_delay(response, attempt, retry_delay, status_code))
            continue
        if status_code < 200 or status_code >= 300:
            raise ApiRequestError(f"OpenAlex request failed with status {status_code}")

        try:
            payload = response.json()
        except (TypeError, ValueError) as exc:
            raise SerializationError("OpenAlex response is not valid JSON") from exc
        if not isinstance(payload, dict):
            raise SerializationError("OpenAlex response must be a JSON object")
        return payload

    raise ApiRequestError("OpenAlex request retries were exhausted")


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


def _parse_openalex_results(payload: dict[str, Any]) -> list[Any]:
    if not isinstance(payload, dict):
        raise SerializationError("OpenAlex payload must be a JSON object")
    results = payload.get("results")
    if not isinstance(results, list):
        raise SerializationError("OpenAlex results must be a list")
    return results


def _next_cursor(payload: dict[str, Any]) -> str | None:
    meta = payload.get("meta")
    if not isinstance(meta, dict):
        raise SerializationError("OpenAlex payload has no meta object")
    if "next_cursor" not in meta:
        return None
    cursor = meta.get("next_cursor")
    if cursor is None:
        return None
    if not isinstance(cursor, str):
        raise SerializationError("OpenAlex next_cursor must be a string or null")
    cleaned = cursor.strip()
    if not cleaned:
        raise SerializationError("OpenAlex next_cursor cannot be empty")
    return cleaned


def _parse_openalex_item(item: dict[str, Any]) -> Paper:
    if not isinstance(item, dict):
        raise SerializationError("OpenAlex work must be a JSON object")

    doi = _parse_doi(item.get("doi"))
    work_id = _parse_work_id(item.get("id"))
    paper_id = (
        f"openalex:{doi}"
        if doi
        else f"openalex:{work_id if work_id else _stable_identity_hash(item)}"
    )
    title = _clean_text(item.get("title")) or "Untitled OpenAlex record"

    return Paper(
        paper_id=paper_id,
        doi=doi,
        title=title,
        year=_parse_year(item.get("publication_year")),
        venue=_parse_venue(item.get("primary_location")),
        authors=_parse_authors(item.get("authorships")),
        keywords=_parse_keywords(item.get("keywords")),
        abstract=_parse_abstract(item.get("abstract_inverted_index")),
        citation_count=_parse_citation_count(item.get("cited_by_count")),
        source=["openalex"],
        raw=item,
    )


def _parse_doi(value: Any) -> str | None:
    doi = _clean_text(value)
    if doi is None:
        return None

    parsed = urlparse(doi)
    if parsed.scheme in {"http", "https"} and parsed.netloc.lower() == "doi.org":
        doi = unquote(parsed.path).strip("/")
    cleaned = doi.strip().lower()
    return cleaned or None


def _parse_work_id(value: Any) -> str | None:
    work_id = _clean_text(value)
    if work_id is None:
        return None

    parsed = urlparse(work_id)
    if parsed.scheme in {"http", "https"} and parsed.netloc.lower() == "openalex.org":
        work_id = unquote(parsed.path).strip("/")
    if _OPENALEX_WORK_ID_PATTERN.fullmatch(work_id):
        return work_id
    return None


def _stable_identity_hash(item: dict[str, Any]) -> str:
    identity = {
        "title": _normalize_identity_text(
            _clean_text(item.get("title")) or "Untitled OpenAlex record"
        ),
        "year": _parse_year(item.get("publication_year")),
        "venue": _normalize_identity_text(
            _parse_venue(item.get("primary_location"))
        ),
        "first_author": _normalize_identity_text(
            (_parse_authors(item.get("authorships")) or [""])[0]
        ),
    }
    serialized = json.dumps(
        identity,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _parse_year(value: Any) -> int | None:
    return value if _is_int(value) else None


def _parse_venue(primary_location: Any) -> str | None:
    if not isinstance(primary_location, dict):
        return None
    source = primary_location.get("source")
    if not isinstance(source, dict):
        return None
    return _clean_text(source.get("display_name"))


def _parse_authors(authorships: Any) -> list[str]:
    if not isinstance(authorships, list):
        return []
    parsed: list[str] = []
    for authorship in authorships:
        if not isinstance(authorship, dict):
            continue
        author = authorship.get("author")
        if not isinstance(author, dict):
            continue
        name = _clean_text(author.get("display_name"))
        if name is not None:
            parsed.append(name)
    return parsed


def _parse_keywords(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    parsed: list[str] = []
    for keyword in value:
        if isinstance(keyword, dict):
            text = _clean_text(keyword.get("keyword"))
        else:
            text = _clean_text(keyword)
        if text is not None:
            parsed.append(text)
    return parsed


def _parse_abstract(inverted_index: Any) -> str | None:
    if not isinstance(inverted_index, dict):
        return None
    positioned_words: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for position in positions:
            if _is_int(position):
                positioned_words.append((position, word))
    if not positioned_words:
        return None
    return " ".join(word for _position, word in sorted(positioned_words))


def _parse_citation_count(value: Any) -> int:
    return value if _is_int(value) and value >= 0 else 0


def _normalize_identity_text(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.casefold().split())


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None
