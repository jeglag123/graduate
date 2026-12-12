"""Crossref API adapter with injectable transport, caching, and retries."""

from __future__ import annotations

import math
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


CROSSREF_ENDPOINT = "https://api.crossref.org/works"
CROSSREF_MAX_PER_PAGE = 1000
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
    force_refresh: bool = False,
    sleep: Callable[[float], None] = time.sleep,
    deadline: float | None = None,
    stop_requested: Callable[[], bool] | None = None,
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
        force_refresh,
        sleep,
        deadline,
        stop_requested,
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
    session: requests.Session,
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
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
    seen_items = 0
    expected_total: int | None = None
    cursor = "*"
    seen_cursors = {cursor}

    while len(papers) < limit:
        check_operation_guard(deadline, stop_requested)
        rows = min(CROSSREF_MAX_PER_PAGE, limit - len(papers))
        params = _page_params(
            topic,
            start_year,
            end_year,
            rows,
            cursor,
        )
        cache_key = build_cache_key(
            "crossref",
            CROSSREF_ENDPOINT,
            params,
        )
        payload = response_cache.get_or_fetch(
            cache_key,
            lambda: _fetch_json_with_retries(
                session,
                params,
                max_retries,
                timeout,
                retry_delay,
                sleep,
                deadline,
                stop_requested,
            ),
            force_refresh=force_refresh,
            is_empty=_is_empty_crossref_payload,
        )

        try:
            items, total, next_cursor = _parse_crossref_page(
                payload,
                rows,
            )
            if expected_total is None:
                expected_total = total
            elif total != expected_total:
                raise SerializationError(
                    "Crossref total-results changed between pages"
                )
            if seen_items + len(items) > total:
                raise SerializationError(
                    "Crossref returned more items than its reported total"
                )
            if not items and seen_items < total:
                raise SerializationError(
                    "Crossref returned an empty page before the reported total"
                )

            for item in items:
                paper = _parse_crossref_item(
                    item,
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
        if seen_items >= total or len(papers) >= limit:
            break
        if not items:
            raise SerializationError(
                "Crossref returned an empty page before the reported total"
            )
        if next_cursor is None:
            raise SerializationError(
                "Crossref reached the final page before the reported total"
            )
        if next_cursor in seen_cursors:
            raise SerializationError(
                "Crossref returned a repeated pagination cursor"
            )
        seen_cursors.add(next_cursor)
        cursor = next_cursor

    return sorted(
        papers,
        key=_paper_stable_order,
    )[:limit]


def _page_params(
    topic: str,
    start_year: int,
    end_year: int,
    rows: int,
    cursor: str,
) -> dict[str, Any]:
    return {
        "query": topic.strip(),
        "filter": (
            f"from-pub-date:{start_year}-01-01,"
            f"until-pub-date:{end_year}-12-31"
        ),
        "rows": rows,
        "cursor": cursor,
        "sort": "score",
        "order": "desc",
    }


def _validate_arguments(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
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


def _fetch_json_with_retries(
    session: requests.Session,
    params: dict[str, Any],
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
                CROSSREF_ENDPOINT,
                params=params,
                timeout=bounded_timeout(timeout, deadline),
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"Crossref request timed out after {attempt + 1} attempts"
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
                    f"Crossref rate limit persisted after {attempt + 1} attempts"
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
                    f"Crossref server error persisted after "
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


def _parse_crossref_page(
    payload: dict[str, Any],
    requested_rows: int,
) -> tuple[list[dict[str, Any]], int, str | None]:
    if not isinstance(payload, dict):
        raise SerializationError("Crossref payload must be a JSON object")
    if payload.get("status") != "ok":
        raise SerializationError("Crossref response status must be 'ok'")
    message = payload.get("message")
    if not isinstance(message, dict):
        raise SerializationError("Crossref payload has no message object")
    if "total-results" not in message:
        raise SerializationError("Crossref message has no total-results")
    total = message.get("total-results")
    if not _is_int(total) or total < 0:
        raise SerializationError(
            "Crossref total-results must be a non-negative integer"
        )
    items = message.get("items")
    if not isinstance(items, list):
        raise SerializationError("Crossref message items must be a list")
    if len(items) > requested_rows:
        raise SerializationError(
            "Crossref returned more items than requested"
        )
    for item in items:
        if not isinstance(item, dict):
            raise SerializationError(
                "Crossref item must be a JSON object"
            )
    next_cursor = message.get("next-cursor")
    if next_cursor is not None:
        if not isinstance(next_cursor, str) or not next_cursor.strip():
            raise SerializationError(
                "Crossref next-cursor must be a non-empty string or null"
            )
        next_cursor = next_cursor.strip()
    return items, total, next_cursor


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


def _parse_crossref_item(
    item: dict[str, Any],
    start_year: int,
    end_year: int,
) -> Paper | None:
    if not isinstance(item, dict):
        raise SerializationError("Crossref item must be a JSON object")
    try:
        return normalize_paper_for_year_range(
            item,
            "crossref",
            start_year,
            end_year,
        )
    except ValidationError as exc:
        raise SerializationError("Invalid Crossref item") from exc


def _paper_stable_order(paper: Paper) -> tuple[float, str, str]:
    score = 0.0
    if isinstance(paper.raw, dict):
        raw_score = paper.raw.get("score")
        if (
            not isinstance(raw_score, bool)
            and isinstance(raw_score, (int, float))
        ):
            candidate = float(raw_score)
            if math.isfinite(candidate):
                score = candidate
    return (-score, paper.paper_id.casefold(), paper.paper_id)


def _is_empty_crossref_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    if payload.get("status") != "ok":
        return False
    message = payload.get("message")
    if not isinstance(message, dict):
        return False
    items = message.get("items")
    total = message.get("total-results")
    return (
        isinstance(items, list)
        and not items
        and _is_int(total)
        and total == 0
    )
