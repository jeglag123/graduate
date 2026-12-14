"""OpenAlex API adapter with injectable transport, caching, and retries."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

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


OPENALEX_ENDPOINT = "https://api.openalex.org/works"
OPENALEX_MAX_PER_PAGE = 200
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 60.0
OPENALEX_USER_AGENT = (
    "Wenmai-Research-Atlas/0.28 "
    "(academic literature analysis; "
    "+https://github.com/jeglag123/graduate)"
)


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
    force_refresh: bool = False,
    sleep: Callable[[float], None] = time.sleep,
    deadline: float | None = None,
    stop_requested: Callable[[], bool] | None = None,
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
        force_refresh,
        sleep,
        deadline,
        stop_requested,
    )
    response_cache = ResponseCache() if cache is None else cache

    if session is None:
        with requests.Session() as active_session:
            _prepare_session(active_session)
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

    _prepare_session(session)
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
    cursor = "*"
    seen_cursors = {cursor}
    papers: list[Paper] = []

    while len(papers) < limit:
        check_operation_guard(deadline, stop_requested)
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
                deadline,
                stop_requested,
            ),
            force_refresh=force_refresh,
            is_empty=_is_empty_openalex_payload,
        )
        try:
            results = _parse_openalex_results(payload)
            page_papers = [
                paper
                for paper in (
                    _parse_openalex_item(
                        item,
                        start_year,
                        end_year,
                    )
                    for item in results[:remaining]
                )
                if paper is not None
            ]
            next_cursor = _next_cursor(payload)
            if not results and next_cursor is not None:
                raise SerializationError(
                    "OpenAlex returned an empty page with another cursor"
                )
            if next_cursor is not None and next_cursor in seen_cursors:
                raise SerializationError("OpenAlex returned a repeated pagination cursor")
        except Exception:
            response_cache.delete_if_payload(cache_key, payload)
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
    params: dict[str, Any] = {
        "search": topic.strip(),
        "filter": f"publication_year:{start_year}-{end_year}",
        "per-page": per_page,
        "cursor": cursor,
    }
    mailto = _openalex_mailto()
    if mailto is not None:
        params["mailto"] = mailto
    return params


def _openalex_mailto() -> str | None:
    mailto = os.environ.get("OPENALEX_MAILTO", "").strip()
    return mailto or None


def _request_headers() -> dict[str, str]:
    return {"User-Agent": OPENALEX_USER_AGENT}


def _prepare_session(session: Any) -> None:
    """Attach a stable identifying header when the session supports it."""
    headers = getattr(session, "headers", None)
    if headers is not None and hasattr(headers, "update"):
        headers.update(_request_headers())


def openalex_mailto_configured() -> bool:
    """Return whether the server has a polite-pool contact configured."""
    return _openalex_mailto() is not None


def openalex_capabilities() -> dict[str, bool]:
    """Return public polite-pool status without exposing the contact."""
    return {
        "openalex_mailto_configured": openalex_mailto_configured(),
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
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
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
                OPENALEX_ENDPOINT,
                params=params,
                timeout=bounded_timeout(timeout, deadline),
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"OpenAlex request timed out after {attempt + 1} attempts"
                ) from exc
            sleep_before_retry(
                _retry_delay(None, attempt, retry_delay, None),
                deadline,
                stop_requested,
                sleep,
            )
            continue
        except requests.exceptions.RequestException as exc:
            cause = _redact_openalex_contact(
                str(exc).strip() or exc.__class__.__name__
            )
            raise ApiRequestError(
                "OpenAlex request failed before a response was received: "
                f"{cause}"
            ) from exc

        status_code = response.status_code
        if status_code == 429:
            if attempt >= max_retries:
                raise RateLimitError(
                    f"OpenAlex rate limit persisted after {attempt + 1} attempts"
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
                    f"OpenAlex server error persisted after "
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


def _parse_openalex_item(
    item: dict[str, Any],
    start_year: int,
    end_year: int,
) -> Paper | None:
    if not isinstance(item, dict):
        raise SerializationError("OpenAlex work must be a JSON object")
    try:
        return normalize_paper_for_year_range(
            item,
            "openalex",
            start_year,
            end_year,
        )
    except ValidationError as exc:
        raise SerializationError("Invalid OpenAlex work") from exc


def _is_empty_openalex_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    results = payload.get("results")
    return isinstance(results, list) and not results


def _redact_openalex_contact(message: str) -> str:
    mailto = os.environ.get("OPENALEX_MAILTO", "").strip()
    if not mailto:
        return message
    redacted = message.replace(mailto, "[已隐藏]")
    encoded = quote(mailto, safe="")
    if encoded != mailto:
        redacted = redacted.replace(encoded, "[已隐藏]")
    return redacted
