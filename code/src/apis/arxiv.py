"""arXiv Atom API adapter with injectable transport and caching."""

from __future__ import annotations

import logging
import re
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import unquote, urlparse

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


ARXIV_ENDPOINT = "https://export.arxiv.org/api/query"
ATOM_NAMESPACE = "http://www.w3.org/2005/Atom"
ARXIV_NAMESPACE = "http://arxiv.org/schemas/atom"
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_AFTER_SECONDS = 60.0
_MODERN_ARXIV_ID_PATTERN = r"\d{4}\.\d{4,5}(?:v\d+)?"
_LEGACY_ARXIV_ID_PATTERN = (
    r"[A-Za-z][A-Za-z-]*(?:\.[A-Za-z-]+)?/\d{7}(?:v\d+)?"
)
_ARXIV_ID_PATTERN = re.compile(
    rf"(?:{_MODERN_ARXIV_ID_PATTERN}|{_LEGACY_ARXIV_ID_PATTERN})"
)
_RFC3339_DATETIME_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
_ARXIV_URL_HOSTS = {
    "arxiv.org",
    "www.arxiv.org",
    "export.arxiv.org",
}

logger = logging.getLogger(__name__)


def fetch_arxiv_papers(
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
    """Fetch arXiv entries for a topic and inclusive year range."""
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
    params = _request_params(topic, start_year, end_year, limit)
    cache_key = build_cache_key("arxiv", ARXIV_ENDPOINT, params)
    response_cache = ResponseCache() if cache is None else cache

    def load_xml(active_session: Any) -> str:
        return response_cache.get_or_fetch(
            cache_key,
            lambda: _fetch_xml_with_retries(
                active_session,
                params,
                max_retries,
                timeout,
                retry_delay,
                sleep,
                deadline,
                stop_requested,
            ),
            force_refresh=force_refresh,
            is_empty=_is_empty_arxiv_feed,
        )

    if session is None:
        with requests.Session() as active_session:
            xml_text = load_xml(active_session)
    else:
        xml_text = load_xml(session)

    try:
        return _parse_arxiv_feed(
            xml_text,
            start_year,
            end_year,
            limit,
        )
    except Exception:
        response_cache.delete_if_payload(cache_key, xml_text)
        raise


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


def _request_params(
    topic: str,
    start_year: int,
    end_year: int,
    limit: int,
) -> dict[str, Any]:
    escaped_topic = topic.strip().replace("\\", "\\\\").replace('"', '\\"')
    return {
        "search_query": (
            f'all:"{escaped_topic}" AND '
            f"submittedDate:[{start_year}01010000 TO {end_year}12312359]"
        ),
        "start": 0,
        "max_results": limit,
    }


def _fetch_xml_with_retries(
    session: Any,
    params: dict[str, Any],
    max_retries: int,
    timeout: float,
    retry_delay: float,
    sleep: Callable[[float], None],
    deadline: float | None,
    stop_requested: Callable[[], bool] | None,
) -> str:
    for attempt in range(max_retries + 1):
        check_operation_guard(deadline, stop_requested)
        try:
            response = session.get(
                ARXIV_ENDPOINT,
                params=params,
                timeout=bounded_timeout(timeout, deadline),
            )
        except requests.exceptions.Timeout as exc:
            if attempt >= max_retries:
                raise ApiTimeoutError(
                    f"arXiv request timed out after {attempt + 1} attempts"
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
                    f"arXiv rate limit persisted after {attempt + 1} attempts"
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
                    f"arXiv server error persisted after "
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
            raise ApiRequestError(
                f"arXiv request failed with status {status_code}"
            )

        xml_text = response.text
        if not isinstance(xml_text, str) or not xml_text.strip():
            raise SerializationError("arXiv response is not valid XML text")
        return xml_text

    raise ApiRequestError("arXiv request retries were exhausted")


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
        try:
            retry_at = parsedate_to_datetime(str(retry_after))
        except (TypeError, ValueError, OverflowError):
            return fallback
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        seconds = (
            retry_at - datetime.now(timezone.utc)
        ).total_seconds()
    return max(0.0, min(seconds, MAX_RETRY_AFTER_SECONDS))


def _parse_arxiv_feed(
    xml_text: str,
    start_year: int,
    end_year: int,
    limit: int,
) -> list[Paper]:
    if not isinstance(xml_text, str):
        raise SerializationError("arXiv response must be XML text")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise SerializationError("arXiv response is not valid XML") from exc

    if root.tag != f"{{{ATOM_NAMESPACE}}}feed":
        raise SerializationError("arXiv response root must be an Atom feed")

    papers: list[Paper] = []
    processed = 0
    filtered = 0
    for entry in root:
        if entry.tag != f"{{{ATOM_NAMESPACE}}}entry":
            if _local_name(entry.tag) == "entry":
                raise SerializationError(
                    "arXiv entry must use the Atom namespace"
                )
            continue
        processed += 1
        item = _parse_arxiv_entry(entry)
        paper = normalize_paper_for_year_range(
            item,
            "arxiv",
            start_year,
            end_year,
        )
        if paper is not None:
            papers.append(paper)
        else:
            filtered += 1
        if len(papers) >= limit:
            break
    logger.info(
        "arXiv feed processed: processed=%d retained=%d filtered=%d",
        processed,
        len(papers),
        filtered,
    )
    return papers


def _parse_arxiv_entry(entry: ET.Element) -> dict[str, Any]:
    title = _required_text(entry, "title", "title")
    identifier = _required_text(entry, "id", "id")
    _validate_arxiv_identifier(identifier)
    published = _required_text(entry, "published", "published")
    _validate_published(published)
    summary = _child_text(entry, "summary")

    authors: list[dict[str, str]] = []
    for child in entry:
        if child.tag != f"{{{ATOM_NAMESPACE}}}author":
            continue
        name = _child_text(child, "name")
        if name is None:
            raise SerializationError("arXiv entry author has no name")
        authors.append({"name": name})
    if not authors:
        raise SerializationError("arXiv entry has no authors")

    categories: list[str] = []
    for child in entry:
        if child.tag != f"{{{ATOM_NAMESPACE}}}category":
            continue
        term = _clean_text(child.get("term"))
        if term is not None and term not in categories:
            categories.append(term)

    item: dict[str, Any] = {
        "id": identifier,
        "title": title,
        "summary": summary,
        "authors": authors,
        "published": published,
        "categories": categories,
    }

    doi = _child_text(entry, "doi", namespace=ARXIV_NAMESPACE)
    if doi is not None:
        item["doi"] = doi
    journal_ref = _child_text(
        entry,
        "journal_ref",
        namespace=ARXIV_NAMESPACE,
    )
    if journal_ref is not None:
        item["journal_ref"] = journal_ref
    return item


def _validate_published(value: str) -> None:
    if _RFC3339_DATETIME_PATTERN.fullmatch(value) is None:
        raise SerializationError("arXiv entry has an invalid published date")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SerializationError("arXiv entry has an invalid published date") from exc


def _validate_arxiv_identifier(value: str) -> None:
    identifier = value.strip()
    parsed = urlparse(identifier)
    if parsed.scheme or parsed.netloc:
        if (
            parsed.scheme not in {"http", "https"}
            or parsed.netloc.casefold() not in _ARXIV_URL_HOSTS
            or parsed.query
            or parsed.fragment
        ):
            raise SerializationError("arXiv entry has an invalid arXiv id")
        path = unquote(parsed.path).strip("/")
        if not path.startswith("abs/"):
            raise SerializationError("arXiv entry has an invalid arXiv id")
        identifier = path[4:]
    elif identifier.casefold().startswith("arxiv:"):
        identifier = identifier[6:].strip()

    if _ARXIV_ID_PATTERN.fullmatch(identifier) is None:
        raise SerializationError("arXiv entry has an invalid arXiv id")


def _required_text(
    element: ET.Element,
    child_name: str,
    field_name: str,
) -> str:
    value = _child_text(element, child_name)
    if value is None:
        raise SerializationError(f"arXiv entry is missing {field_name}")
    return value


def _child_text(
    element: ET.Element,
    child_name: str,
    *,
    namespace: str = ATOM_NAMESPACE,
) -> str | None:
    for child in element:
        if child.tag != f"{{{namespace}}}{child_name}":
            continue
        return _clean_text("".join(child.itertext()))
    return None


def _local_name(tag: Any) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def _is_empty_arxiv_feed(xml_text: Any) -> bool:
    if not isinstance(xml_text, str):
        return False
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return False
    return root.tag == f"{{{ATOM_NAMESPACE}}}feed" and not any(
        child.tag == f"{{{ATOM_NAMESPACE}}}entry"
        for child in root
    )
