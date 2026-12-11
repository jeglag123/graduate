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
    "cursor": "*",
    "sort": "score",
    "order": "desc",
}
CACHE_KEY = build_cache_key("crossref", CROSSREF_ENDPOINT, CROSSREF_PARAMS)


class FakeResponse:
    def __init__(self, status_code, payload, headers=None):
        self.status_code = status_code
        self._payload = payload
        self.headers = dict(headers or {})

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


def crossref_payload(
    items=None,
    total_results=None,
    *,
    next_cursor=None,
):
    resolved_items = [crossref_item()] if items is None else items
    return {
        "status": "ok",
        "message": {
            "total-results": (
                len(resolved_items)
                if total_results is None
                else total_results
            ),
            "next-cursor": next_cursor,
            "items": resolved_items,
        },
    }


def no_doi_item(variant):
    item = {
        "title": [" Reliable  Microservices "],
        "issued": {"date-parts": [[2024, 3]]},
        "container-title": [" Journal of Software Systems "],
        "author": [{"given": "Alice", "family": "Author"}],
    }
    if variant == 1:
        item["publisher"] = "First publisher"
        item["score"] = 0.1
    else:
        item["publisher"] = "Second publisher"
        item["score"] = 99.9
    return item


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


def test_force_refresh_bypasses_a_valid_cache_entry(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, crossref_payload())
    fresh_item = crossref_item()
    fresh_item["DOI"] = "10.1234/fresh"
    fresh_item["title"] = ["Fresh response"]
    session = FakeSession(
        [FakeResponse(200, crossref_payload([fresh_item]))]
    )

    papers = fetch_with_fake_session(
        session,
        cache,
        force_refresh=True,
    )

    assert len(session.calls) == 1
    assert papers[0].title == "Fresh response"
    assert cache.get(CACHE_KEY)["message"]["items"][0]["DOI"] == (
        "10.1234/fresh"
    )


def test_empty_response_cache_expires_before_the_default_ttl(tmp_path):
    now = [1000.0]
    cache = ResponseCache(tmp_path, clock=lambda: now[0])
    empty_session = FakeSession(
        [FakeResponse(200, crossref_payload(items=[]))]
    )
    fetch_with_fake_session(empty_session, cache)
    entry = cache.get_entry(CACHE_KEY)
    assert entry is not None
    assert entry.expires_at < 1000.0 + cache.ttl_seconds

    now[0] = entry.expires_at
    replacement_session = FakeSession(
        [FakeResponse(200, crossref_payload())]
    )
    papers = fetch_with_fake_session(replacement_session, cache)

    assert len(replacement_session.calls) == 1
    assert len(papers) == 1


@pytest.mark.parametrize("invalid_year", [0, True, False])
def test_crossref_uses_unified_year_and_keyword_normalization(
    invalid_year,
    tmp_path,
):
    item = crossref_item()
    item["issued"] = {"date-parts": [[invalid_year, 3]]}
    item["subject"] = [
        "Software Engineering",
        "SOFTWARE ENGINEERING",
    ]
    session = FakeSession([FakeResponse(200, crossref_payload([item]))])

    papers = fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
    )

    assert papers == []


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


def test_invalid_schema_is_not_cached_and_next_fetch_can_succeed(tmp_path):
    malformed_payload = {"status": "ok", "message": {"items": "not-a-list"}}
    failing_session = FakeSession([FakeResponse(200, malformed_payload)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_with_fake_session(failing_session, cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, crossref_payload())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 1
    assert cache.get(CACHE_KEY) == crossref_payload()


def test_rejects_non_ok_response_status_without_caching(tmp_path):
    payload = crossref_payload()
    payload["status"] = "failed"
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match="status"):
        fetch_with_fake_session(
            FakeSession([FakeResponse(200, payload)]),
            cache,
        )

    assert cache.get(CACHE_KEY) is None


def test_no_doi_paper_id_uses_stable_normalized_fields(tmp_path):
    first_item = no_doi_item(1)
    second_item = no_doi_item(2)
    second_item["title"] = ["reliable microservices"]
    second_item["author"] = [{"given": "ALICE", "family": "author"}]

    first_papers = fetch_with_fake_session(
        FakeSession([FakeResponse(200, crossref_payload([first_item]))]),
        ResponseCache(tmp_path / "first"),
    )
    second_papers = fetch_with_fake_session(
        FakeSession([FakeResponse(200, crossref_payload([second_item]))]),
        ResponseCache(tmp_path / "second"),
    )

    assert first_papers[0].paper_id == second_papers[0].paper_id
    assert first_papers[0].doi is None
    assert second_papers[0].doi is None


def test_rejects_non_integer_years_and_negative_citation_counts(tmp_path):
    item = crossref_item()
    item["issued"] = {"date-parts": [[2024.7]]}
    item["is-referenced-by-count"] = -12
    session = FakeSession([FakeResponse(200, crossref_payload([item]))])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == []


@pytest.mark.parametrize(
    ("retry_after", "expected_delay"),
    [
        ("3", 3.0),
        ("999", 60.0),
        ("soon", 0.01),
        (None, 0.01),
    ],
)
def test_429_retry_uses_capped_retry_after_or_exponential_fallback(
    retry_after, expected_delay, tmp_path
):
    headers = {} if retry_after is None else {"Retry-After": retry_after}
    session = FakeSession(
        [
            FakeResponse(429, {"message": "try again"}, headers),
            FakeResponse(200, crossref_payload()),
        ]
    )
    cache = ResponseCache(tmp_path)
    delays = []

    papers = fetch_with_fake_session(
        session,
        cache,
        max_retries=1,
        sleep=delays.append,
    )

    assert len(papers) == 1
    assert delays == [expected_delay]
