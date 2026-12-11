import pytest
import requests

from src.models import Paper
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import (
    ApiRequestError,
    RateLimitError,
    SerializationError,
    ValidationError,
)
from src.apis.crossref import CROSSREF_ENDPOINT, fetch_crossref_papers


CROSSREF_PARAMS = {
    "query": "microservice reliability",
    "filter": "from-pub-date:2020-01-01,until-pub-date:2024-12-31",
    "rows": 5,
}
CACHE_KEY = build_cache_key("crossref", CROSSREF_ENDPOINT, CROSSREF_PARAMS)


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append(
            {"url": url, "params": dict(params or {}), "timeout": timeout}
        )
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def crossref_item():
    return {
        "DOI": "10.1234/EXAMPLE",
        "title": ["Reliable Microservices"],
        "issued": {"date-parts": [[2024, 3]]},
        "container-title": ["Journal of Software Systems"],
        "author": [
            {"given": "Alice", "family": "Author"},
            {"name": "Example Lab"},
        ],
        "subject": ["software engineering"],
        "abstract": "A study of microservice reliability.",
        "is-referenced-by-count": 12,
    }


def crossref_payload(items=None):
    resolved_items = [crossref_item()] if items is None else items
    return {"status": "ok", "message": {"items": resolved_items}}


def fetch_with_fake_session(session, cache, **overrides):
    options = {
        "max_retries": 2,
        "retry_delay": 0.01,
        "sleep": lambda _seconds: None,
        "timeout": 10.0,
    }
    options.update(overrides)
    return fetch_crossref_papers(
        "microservice reliability",
        2020,
        2024,
        5,
        session=session,
        cache=cache,
        **options,
    )


@pytest.mark.parametrize(
    ("topic", "start_year", "end_year", "limit", "message"),
    [
        ("   ", 2020, 2024, 5, "topic cannot be empty"),
        ("testing", 2025, 2024, 5, "start_year must be less than or equal to end_year"),
        ("testing", 2020, 2024, 0, "limit must be a positive integer"),
        ("testing", 2020, 2024, -1, "limit must be a positive integer"),
    ],
)
def test_rejects_invalid_arguments_before_network_access(
    topic, start_year, end_year, limit, message
):
    session = FakeSession([])
    cache = ResponseCache()

    with pytest.raises(ValidationError, match=message):
        fetch_crossref_papers(
            topic, start_year, end_year, limit, session=session, cache=cache
        )

    assert session.calls == []


def test_sends_topic_year_range_and_limit_to_crossref(tmp_path):
    session = FakeSession([FakeResponse(200, crossref_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert session.calls[0]["url"] == CROSSREF_ENDPOINT
    assert session.calls[0]["params"] == CROSSREF_PARAMS
    assert session.calls[0]["timeout"] == 10.0
    assert len(papers) == 1


def test_parses_successful_crossref_items_into_unified_papers(tmp_path):
    session = FakeSession([FakeResponse(200, crossref_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == [
        Paper(
            paper_id="crossref:10.1234/example",
            doi="10.1234/example",
            title="Reliable Microservices",
            year=2024,
            venue="Journal of Software Systems",
            authors=["Alice Author", "Example Lab"],
            keywords=["software engineering"],
            abstract="A study of microservice reliability.",
            citation_count=12,
            source=["crossref"],
            raw=crossref_item(),
        )
    ]


def test_empty_items_return_empty_list_and_are_cached(tmp_path):
    payload = crossref_payload(items=[])
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == []
    assert cache.get(CACHE_KEY) == payload


def test_cache_hit_avoids_network_access(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, crossref_payload())
    session = FakeSession([])

    papers = fetch_with_fake_session(session, cache)

    assert session.calls == []
    assert len(papers) == 1


@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_retries_rate_limit_and_server_errors_before_success(
    status_code, tmp_path
):
    session = FakeSession(
        [
            FakeResponse(status_code, {"message": "try again"}),
            FakeResponse(200, crossref_payload()),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache, max_retries=1)

    assert len(session.calls) == 2
    assert len(papers) == 1


def test_retries_timeouts_before_success(tmp_path):
    session = FakeSession(
        [
            requests.exceptions.Timeout("connection timed out"),
            FakeResponse(200, crossref_payload()),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache, max_retries=1)

    assert len(session.calls) == 2
    assert len(papers) == 1


@pytest.mark.parametrize(
    ("status_code", "expected_error"),
    [(429, RateLimitError), (500, ApiRequestError)],
)
def test_final_rate_limit_and_server_failures_raise_clear_errors(
    status_code, expected_error, tmp_path
):
    session = FakeSession(
        [
            FakeResponse(status_code, {"message": "failed"}),
            FakeResponse(status_code, {"message": "failed"}),
            FakeResponse(status_code, {"message": "failed"}),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(expected_error):
        fetch_with_fake_session(session, cache, max_retries=2)

    assert len(session.calls) == 3
    assert list(tmp_path.iterdir()) == []


def test_final_timeout_failure_raises_clear_error_and_is_not_cached(tmp_path):
    timeout = requests.exceptions.Timeout("connection timed out")
    session = FakeSession([timeout, timeout, timeout])
    cache = ResponseCache(tmp_path)

    with pytest.raises(ApiRequestError, match="timed out"):
        fetch_with_fake_session(session, cache, max_retries=2)

    assert len(session.calls) == 3
    assert list(tmp_path.iterdir()) == []


def test_non_retryable_client_error_does_not_retry(tmp_path):
    session = FakeSession([FakeResponse(404, {"message": "not found"})])
    cache = ResponseCache(tmp_path)

    with pytest.raises(ApiRequestError, match="404"):
        fetch_with_fake_session(session, cache, max_retries=2)

    assert len(session.calls) == 1
    assert list(tmp_path.iterdir()) == []


def test_successful_http_response_is_cached_before_parsing(tmp_path):
    malformed_payload = {"status": "ok", "message": {"items": "not-a-list"}}
    session = FakeSession([FakeResponse(200, malformed_payload)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_with_fake_session(session, cache)

    assert cache.get(CACHE_KEY) == malformed_payload
