"""Semantic Scholar Graph API adapter with injectable transport and caching."""

from __future__ import annotations

import os
import random
import time
from collections.abc import Callable
from typing import Any

import requests

from src.models import Paper
from src.apis.deadline import (
    bounded_timeout,
    check_operation_guard,
    sleep_before_retry,
    validate_operation_guard,
)
from src.processing.normalize import normalize_paper_for_year_range
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import (
    ApiRequestError,
    ApiTimeoutError,
    RateLimitError,
    SerializationError,
    ValidationError,
)


SEMANTIC_SCHOLAR_ENDPOINT = (
    "https://api.semanticscholar.org/graph/v1/paper/search"
)
SEMANTIC_SCHOLAR_FIELDS = (
    "paperId,title,year,venue,authors,fieldsOfStudy,s2FieldsOfStudy,"
    "abstract,citationCount,externalIds,publicationVenue,journal"
)
SEMANTIC_SCHOLAR_REFERENCE_FIELDS = (
    "references.paperId,references.title,references.year,"
    "references.externalIds"
)
SEMANTIC_SCHOLAR_MAX_RESULTS = 1000
SEMANTIC_SCHOLAR_MAX_PER_PAGE = 100

# Nested references materially increase response size and request cost. They
# are opt-in so ordinary topic searches do not spend that budget by default.
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 1
DEFAULT_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 60.0
ANONYMOUS_RECOMMENDED_LIMIT = 20
AUTHENTICATED_RECOMMENDED_LIMIT = 100
ANONYMOUS_RATE_LIMIT_NOTICE = (
    "未配置 Semantic Scholar Key，公共额度可能触发 429。"
    "系统会优先遵循 Retry-After，自动重试一次；建议匿名查询每源不超过 20 条。"
)


def fetch_semantic_scholar_papers(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    api_key: str | None = None,
    *,
    include_references: bool = False,
    session: requests.Session | None = None,
    cache: ResponseCache | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    retry_delay: float = DEFAULT_RETRY_DELAY_SECONDS,
    force_refresh: bool = False,
    sleep: Callable[[float], None] = time.sleep,
    deadline: float | None = None,
    stop_requested: Callable[[], bool] | None = None,
) -> list[Paper]:
    """Fetch Semantic Scholar papers for a topic and inclusive year range."""
    _validate_arguments(
        topic,
        start_year,
        end_year,
        limit,
        api_key,
        include_references,
        max_retries,
        timeout,
        retry_delay,
        force_refresh,
        sleep,
        deadline,
        stop_requested,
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
                include_references,
                response_cache,
                max_retries,
                timeout,
                retry_delay,
                force_refresh,
                sleep,
                deadline,
                stop_requested,
            )

    return _fetch_pages(
        session,
        topic,
        start_year,
        end_year,
        limit,
        headers,
        include_references,
        response_cache,
        max_retries,
        timeout,
        retry_delay,
        force_refresh,
        sleep,
        deadline,
        stop_requested,
    )


def _fetch_pages(
    session: Any,
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    headers: dict[str, str],
    include_references: bool,
    response_cache: ResponseCache,
    max_retries: int,
    timeout: float,
    retry_delay: float,
    force_refresh: bool,
    sleep: Callable[[float], None],
    deadline: float | None,
    stop_requested: Callable[[], bool] | None,
) -> list[Paper]:
    papers: list[Paper] = []
    seen_paper_ids: set[str] = set()
    seen_offsets: set[int] = set()
    seen_items = 0
    expected_total: int | None = None
    offset = 0

    while (
        len(papers) < limit
        and offset < SEMANTIC_SCHOLAR_MAX_RESULTS
    ):
        check_operation_guard(deadline, stop_requested)
        requested_limit = min(
            SEMANTIC_SCHOLAR_MAX_PER_PAGE,
            limit - len(papers),
        )
        params = _page_params(
            topic,
            start_year,
            end_year,
            offset,
            requested_limit,
            include_references,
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
                deadline,
                stop_requested,
            ),
            force_refresh=force_refresh,
            is_empty=_is_empty_semantic_scholar_payload,
        )

        try:
            items, total, page_offset, next_offset = _parse_page(
                payload,
                requested_limit,
                offset,
            )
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
            if not items and next_offset is not None:
                raise SerializationError(
                    "Semantic Scholar returned an empty page before "
                    "the reported total"
                )
            if not items and seen_items < total:
                raise SerializationError(
                    "Semantic Scholar returned an empty page before "
                    "the reported total"
                )
            if (
                next_offset is None
                and len(papers) < limit
                and seen_items + len(items) < total
            ):
                raise SerializationError(
                    "Semantic Scholar reached the final page before "
                    "the reported total"
                )
            if page_offset != offset:
                raise SerializationError(
                    "Semantic Scholar returned an unexpected page offset"
                )
            if next_offset is not None and next_offset in seen_offsets:
                raise SerializationError(
                    "Semantic Scholar returned a repeated pagination offset"
                )
            for item in items:
                paper = normalize_paper_for_year_range(
                    item,
                    "semantic_scholar",
                    start_year,
                    end_year,
                )
                if paper is None or paper.paper_id in seen_paper_ids:
                    continue
                seen_paper_ids.add(paper.paper_id)
                papers.append(paper)
                if len(papers) >= limit:
                    break
        except Exception:
            response_cache.delete_if_payload(cache_key, payload)
            raise

        seen_items += len(items)
        if next_offset is None or seen_items >= total or not items:
            break
        seen_offsets.add(next_offset)
        offset = next_offset

    return sorted(
        papers,
        key=lambda paper: (
            -paper.citation_count,
            paper.paper_id.casefold(),
            paper.paper_id,
        ),
    )[:limit]


def _validate_arguments(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
    api_key: str | None,
    include_references: bool,
    max_retries: int,
    timeout: float,
    retry_delay: float,
    force_refresh: bool,
    sleep: Callable[[float], None],
    deadline: float | None = None,
    stop_requested: Callable[[], bool] | None = None,
) -> None:
    if not isinstance(topic, str) or not topic.strip():
        raise ValidationError("topic cannot be empty")
    if not _is_int(start_year):
        raise ValidationError("start_year must be an integer")
    if not _is_int(end_year):
        raise ValidationError("end_year must be an integer")
    if not 1 <= start_year <= 9999:
        raise ValidationError("start_year must be between 1 and 9999")
    if not 1 <= end_year <= 9999:
        raise ValidationError("end_year must be between 1 and 9999")
    if start_year > end_year:
        raise ValidationError("start_year must be less than or equal to end_year")
    if not _is_int(limit) or limit <= 0:
        raise ValidationError("limit must be a positive integer")
    if limit > SEMANTIC_SCHOLAR_MAX_RESULTS:
        raise ValidationError(
            "limit must be less than or equal to 1000 for "
            "Semantic Scholar relevance search"
        )
    if api_key is not None and not isinstance(api_key, str):
        raise ValidationError("api_key must be a string or None")
    if not isinstance(include_references, bool):
        raise ValidationError("include_references must be a boolean")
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
    validate_operation_guard(deadline, stop_requested)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _page_params(
    topic: str,
    start_year: int,
    end_year: int,
    offset: int,
    limit: int,
    include_references: bool,
) -> dict[str, Any]:
    fields = SEMANTIC_SCHOLAR_FIELDS
    if include_references:
        fields = f"{fields},{SEMANTIC_SCHOLAR_REFERENCE_FIELDS}"
    return {
        "query": topic.strip(),
        "year": f"{start_year}-{end_year}",
        "fields": fields,
        "offset": offset,
        "limit": limit,
    }


def _request_headers(api_key: str | None) -> dict[str, str]:
    if api_key is None:
        api_key = os.environ.get("S2_API_KEY")
    if api_key is None:
        return {}
    cleaned = api_key.strip()
    return {} if not cleaned else {"x-api-key": cleaned}


def semantic_scholar_key_configured() -> bool:
    """Return whether an environment key exists without exposing its value."""
    return bool(os.environ.get("S2_API_KEY", "").strip())


def semantic_scholar_capabilities() -> dict[str, Any]:
    """Return public Semantic Scholar limits without returning the API key."""
    configured = semantic_scholar_key_configured()
    return {
        "semantic_scholar_key_configured": configured,
        "recommended_limit": (
            AUTHENTICATED_RECOMMENDED_LIMIT
            if configured
            else ANONYMOUS_RECOMMENDED_LIMIT
        ),
        "anonymous_rate_limit_notice": ANONYMOUS_RATE_LIMIT_NOTICE,
    }


def _fetch_json_with_retries(
    session: Any,
    params: dict[str, Any],
    headers: dict[str, str],
    max_retries: int,
    timeout: float,
    retry_delay: float,
    sleep: Callable[[float], None],
    deadline: float | None,
    stop_requested: Callable[[], bool] | None,
) -> dict[str, Any]:
    for attempt in range(max_retries + 1):
        check_operation_guard(deadline, stop_requested)
        try:
            response = session.get(
                SEMANTIC_SCHOLAR_ENDPOINT,
                params=params,
                headers=headers,
                timeout=bounded_timeout(timeout, deadline),
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"Semantic Scholar request timed out after "
                    f"{attempt + 1} attempts"
                ) from exc
            sleep_before_retry(
                _retry_delay(None, attempt, retry_delay, None),
                deadline,
                stop_requested,
                sleep,
            )
            continue

        status_code = response.status_code
        if status_code == 429:
            if attempt >= max_retries:
                raise RateLimitError(
                    f"Semantic Scholar rate limit persisted after "
                    f"{attempt + 1} attempts"
                )
            sleep_before_retry(
                _retry_delay(
                    response,
                    attempt,
                    retry_delay,
                    status_code,
                ),
                deadline,
                stop_requested,
                sleep,
            )
            continue
        if 500 <= status_code < 600:
            if attempt >= max_retries:
                raise ApiRequestError(
                    f"Semantic Scholar server error persisted after "
                    f"{attempt + 1} attempts: {status_code}"
                )
            sleep_before_retry(
                _retry_delay(
                    response,
                    attempt,
                    retry_delay,
                    status_code,
                ),
                deadline,
                stop_requested,
                sleep,
            )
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
    requested_limit: int,
    expected_offset: int,
) -> tuple[list[dict[str, Any]], int, int, int | None]:
    if not isinstance(payload, dict):
        raise SerializationError(
            "Semantic Scholar payload must be a JSON object"
        )
    items = payload.get("data")
    if not isinstance(items, list):
        raise SerializationError(
            "Semantic Scholar payload data must be a list"
        )
    if len(items) > requested_limit:
        raise SerializationError(
            "Semantic Scholar returned more items than requested"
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
    if "offset" not in payload:
        raise SerializationError(
            "Semantic Scholar payload has no pagination offset"
        )
    page_offset = payload.get("offset")
    if not _is_int(page_offset) or page_offset < 0:
        raise SerializationError(
            "Semantic Scholar offset must be a non-negative integer"
        )
    if page_offset != expected_offset:
        raise SerializationError(
            "Semantic Scholar returned an unexpected page offset"
        )
    if "next" not in payload:
        raise SerializationError(
            "Semantic Scholar payload has no next offset"
        )
    next_offset = payload.get("next")
    if next_offset is not None:
        if not _is_int(next_offset) or next_offset <= page_offset:
            raise SerializationError(
                "Semantic Scholar next offset must advance or be null"
            )
        if next_offset != page_offset + len(items):
            raise SerializationError(
                "Semantic Scholar next offset does not match the returned page"
            )
        if next_offset > total:
            raise SerializationError(
                "Semantic Scholar next offset exceeds total"
            )
    return items, total, page_offset, next_offset


def _retry_delay(
    response: Any,
    attempt: int,
    retry_delay: float,
    status_code: int | None,
) -> float:
    if status_code == 429 and response is not None:
        retry_after = response.headers.get("Retry-After")
        try:
            seconds = float(retry_after)
        except (TypeError, ValueError):
            pass
        else:
            return max(0.0, min(seconds, MAX_RETRY_AFTER_SECONDS))

    exponential = retry_delay * (2 ** min(attempt, 16))
    jittered = exponential * random.uniform(0.8, 1.2)
    return min(MAX_RETRY_AFTER_SECONDS, max(0.0, jittered))


def _is_empty_semantic_scholar_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    items = payload.get("data")
    total = payload.get("total")
    return (
        isinstance(items, list)
        and not items
        and _is_int(total)
        and total == 0
    )
