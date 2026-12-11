"""Semantic Scholar Graph API adapter with injectable transport and caching."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import requests

from src.models import Paper
from src.processing.normalize import normalize_paper
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import (
    ApiRequestError,
    ApiTimeoutError,
    RateLimitError,
    SerializationError,
    ValidationError,
)


SEMANTIC_SCHOLAR_ENDPOINT = (
    "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
)
SEMANTIC_SCHOLAR_FIELDS = (
    "paperId,title,year,venue,authors,fieldsOfStudy,s2FieldsOfStudy,"
    "abstract,citationCount,externalIds,publicationVenue,journal"
)
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 60.0


def fetch_semantic_scholar_papers(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    api_key: str | None = None,
    *,
    session: requests.Session | None = None,
    cache: ResponseCache | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    retry_delay: float = DEFAULT_RETRY_DELAY_SECONDS,
    force_refresh: bool = False,
    sleep: Callable[[float], None] = time.sleep,
) -> list[Paper]:
    """Fetch Semantic Scholar papers for a topic and inclusive year range."""
    _validate_arguments(
        topic,
        start_year,
        end_year,
        limit,
        api_key,
        max_retries,
        timeout,
        retry_delay,
        force_refresh,
        sleep,
    )
    response_cache = ResponseCache() if cache is None else cache
    headers = _request_headers(api_key)

    if session is None:
        with requests.Session() as active_session:
            return _fetch_pages(
                active_session,
                topic,
                start_year,
                end_year,
                limit,
                headers,
                response_cache,
                max_retries,
                timeout,
                retry_delay,
                force_refresh,
                sleep,
            )

    return _fetch_pages(
        session,
        topic,
        start_year,
        end_year,
        limit,
        headers,
        response_cache,
        max_retries,
        timeout,
        retry_delay,
        force_refresh,
        sleep,
    )


def _fetch_pages(
    session: Any,
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    headers: dict[str, str],
    response_cache: ResponseCache,
    max_retries: int,
    timeout: float,
    retry_delay: float,
    force_refresh: bool,
    sleep: Callable[[float], None],
) -> list[Paper]:
    token: str | None = None
    seen_tokens: set[str] = set()
    seen_items = 0
    expected_total: int | None = None
    papers: list[Paper] = []

    while len(papers) < limit:
        params = _page_params(
            topic,
            start_year,
            end_year,
            token,
        )
        cache_key = build_cache_key(
            "semantic_scholar",
            SEMANTIC_SCHOLAR_ENDPOINT,
            params,
        )
        payload = response_cache.get_or_fetch(
            cache_key,
            lambda: _fetch_json_with_retries(
                session,
                params,
                headers,
                max_retries,
                timeout,
                retry_delay,
                sleep,
            ),
            force_refresh=force_refresh,
            is_empty=_is_empty_semantic_scholar_payload,
        )

        try:
            items, total, next_token = _parse_page(payload)
            if expected_total is None:
                expected_total = total
            elif total != expected_total:
                raise SerializationError(
                    "Semantic Scholar total changed between pages"
                )
            if seen_items + len(items) > total:
                raise SerializationError(
                    "Semantic Scholar returned more items than its reported total"
                )
            if not items and next_token is not None:
                raise SerializationError(
                    "Semantic Scholar returned an empty page before "
                    "the reported total"
                )
            if next_token is None and seen_items + len(items) != total:
                raise SerializationError(
                    "Semantic Scholar reached the final page before "
                    "the reported total"
                )
            if next_token is not None and next_token in seen_tokens:
                raise SerializationError(
                    "Semantic Scholar returned a repeated pagination token"
                )
            filtered_papers = [
                paper
                for paper in (
                    normalize_paper(item, "semantic_scholar")
                    for item in items
                )
                if (
                    paper.year is not None
                    and start_year <= paper.year <= end_year
                )
            ]
            papers.extend(filtered_papers)
        except Exception:
            response_cache.delete(cache_key)
            raise

        seen_items += len(items)
        if len(papers) >= limit:
            break
        if next_token is None:
            break
        seen_tokens.add(next_token)
        token = next_token

    return sorted(
        papers,
        key=lambda paper: (-paper.citation_count, paper.paper_id),
    )[:limit]


def _validate_arguments(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    api_key: str | None,
    max_retries: int,
    timeout: float,
    retry_delay: float,
    force_refresh: bool,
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
    if api_key is not None and not isinstance(api_key, str):
        raise ValidationError("api_key must be a string or None")
    if not _is_int(max_retries) or max_retries < 0:
        raise ValidationError("max_retries must be a non-negative integer")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or timeout <= 0
    ):
        raise ValidationError("timeout must be a positive number")
    if (
        isinstance(retry_delay, bool)
        or not isinstance(retry_delay, (int, float))
        or retry_delay < 0
    ):
        raise ValidationError("retry_delay must be a non-negative number")
    if not isinstance(force_refresh, bool):
        raise ValidationError("force_refresh must be a boolean")
    if not callable(sleep):
        raise ValidationError("sleep must be callable")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _page_params(
    topic: str,
    start_year: int,
    end_year: int,
    token: str | None,
) -> dict[str, Any]:
    params = {
        "query": topic.strip(),
        "year": f"{start_year}-{end_year}",
        "sort": "citationCount:desc",
        "fields": SEMANTIC_SCHOLAR_FIELDS,
    }
    if token is not None:
        params["token"] = token
    return params


def _request_headers(api_key: str | None) -> dict[str, str]:
    if api_key is None:
        return {}
    cleaned = api_key.strip()
    return {} if not cleaned else {"x-api-key": cleaned}


def _fetch_json_with_retries(
    session: Any,
    params: dict[str, Any],
    headers: dict[str, str],
    max_retries: int,
    timeout: float,
    retry_delay: float,
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    for attempt in range(max_retries + 1):
        try:
            response = session.get(
                SEMANTIC_SCHOLAR_ENDPOINT,
                params=params,
                headers=headers,
                timeout=timeout,
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"Semantic Scholar request timed out after "
                    f"{attempt + 1} attempts"
                ) from exc
            sleep(_retry_delay(None, attempt, retry_delay, None))
            continue

        status_code = response.status_code
        if status_code == 429:
            if attempt >= max_retries:
                raise RateLimitError(
                    f"Semantic Scholar rate limit persisted after "
                    f"{attempt + 1} attempts"
                )
            sleep(_retry_delay(response, attempt, retry_delay, status_code))
            continue
        if 500 <= status_code < 600:
            if attempt >= max_retries:
                raise ApiRequestError(
                    f"Semantic Scholar server error persisted after "
                    f"{attempt + 1} attempts: {status_code}"
                )
            sleep(_retry_delay(response, attempt, retry_delay, status_code))
            continue
        if status_code in {400, 422}:
            raise ApiRequestError(
                "Semantic Scholar rejected the invalid request parameters "
                f"with status {status_code}"
            )
        if status_code == 401:
            raise ApiRequestError(
                "Semantic Scholar authentication failed with status 401"
            )
        if status_code == 403:
            raise ApiRequestError(
                "Semantic Scholar authorization failed with status 403"
            )
        if status_code < 200 or status_code >= 300:
            raise ApiRequestError(
                f"Semantic Scholar request failed with status {status_code}"
            )

        try:
            payload = response.json()
        except (TypeError, ValueError) as exc:
            raise SerializationError(
                "Semantic Scholar response is not valid JSON"
            ) from exc
        if not isinstance(payload, dict):
            raise SerializationError(
                "Semantic Scholar response must be a JSON object"
            )
        return payload

    raise ApiRequestError(
        "Semantic Scholar request retries were exhausted"
    )


def _parse_page(
    payload: dict[str, Any],
) -> tuple[list[dict[str, Any]], int, str | None]:
    if not isinstance(payload, dict):
        raise SerializationError(
            "Semantic Scholar payload must be a JSON object"
        )
    items = payload.get("data")
    if not isinstance(items, list):
        raise SerializationError(
            "Semantic Scholar payload data must be a list"
        )

    for item in items:
        if not isinstance(item, dict):
            raise SerializationError(
                "Semantic Scholar paper must be a JSON object"
            )

    if "total" not in payload:
        raise SerializationError(
            "Semantic Scholar payload has no total"
        )
    total = payload.get("total")
    if not _is_int(total) or total < 0:
        raise SerializationError(
            "Semantic Scholar total must be a non-negative integer"
        )
    if "token" not in payload:
        raise SerializationError(
            "Semantic Scholar payload has no pagination token"
        )
    token = payload.get("token")
    if token is None:
        return items, total, None
    if not isinstance(token, str) or not token.strip():
        raise SerializationError(
            "Semantic Scholar pagination token must be a non-empty string or null"
        )
    return items, total, token.strip()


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


def _is_empty_semantic_scholar_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    items = payload.get("data")
    return isinstance(items, list) and not items
