import pytest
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
from src.apis.openalex import (
    OPENALEX_ENDPOINT,
    fetch_openalex_papers,
)


OPENALEX_PARAMS = {
    "search": "microservice reliability",
    "filter": "publication_year:2020-2024",
    "per-page": 5,
    "cursor": "*",
}
CACHE_KEY = build_cache_key("openalex", OPENALEX_ENDPOINT, OPENALEX_PARAMS)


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


class InvalidJsonResponse:
    status_code = 200
    headers = {}

    def json(self):
        raise ValueError("invalid JSON")


def openalex_item():
    return {
        "id": "https://openalex.org/W123",
        "doi": "https://doi.org/10.1234/EXAMPLE",
        "title": "Reliable Microservices",
        "publication_year": 2024,
        "primary_location": {
            "source": {"display_name": "Journal of Software Systems"}
        },
        "authorships": [
            {
                "author": {"display_name": "Alice Author"},
                "institutions": [{"display_name": "MIT"}],
            }
        ],
        "keywords": [{"keyword": "microservices", "score": 1.0}],
        "abstract_inverted_index": {"A": [0], "study": [1]},
        "cited_by_count": 12,
        "referenced_works": ["https://openalex.org/W999"],
    }


def openalex_payload(results=None, next_cursor=None):
    resolved_results = [openalex_item()] if results is None else results
    meta = {"next_cursor": next_cursor} if next_cursor is not None else {}
    return {"results": resolved_results, "meta": meta}


def no_doi_item(work_id=None):
    item = {
        "title": " Reliable  Microservices ",
        "publication_year": 2024,
        "primary_location": {
            "source": {"display_name": " Journal of Software Systems "}
        },
        "authorships": [
            {"author": {"display_name": " alice  author "}}
        ],
    }
    if work_id is not None:
        item["id"] = f"https://openalex.org/{work_id}"
        item["score"] = 0.1
    else:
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
    return fetch_openalex_papers(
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
        ("testing", 2020, 2024, 5.0, "limit must be a positive integer"),
    ],
)
def test_rejects_invalid_arguments_before_network_access(
    topic, start_year, end_year, limit, message
):
    session = FakeSession([])
    cache = ResponseCache()

    with pytest.raises(ValidationError, match=message):
        fetch_openalex_papers(
            topic, start_year, end_year, limit, session=session, cache=cache
        )

    assert session.calls == []


def test_sends_topic_year_range_and_limit_to_openalex(tmp_path):
    session = FakeSession([FakeResponse(200, openalex_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert session.calls[0]["url"] == OPENALEX_ENDPOINT
    assert session.calls[0]["params"] == OPENALEX_PARAMS
    assert session.calls[0]["timeout"] == 10.0
    assert len(papers) == 1


def test_parses_openalex_work_into_unified_paper(tmp_path):
    session = FakeSession([FakeResponse(200, openalex_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == [
        Paper(
            paper_id="openalex:10.1234/example",
            doi="10.1234/example",
            title="Reliable Microservices",
            year=2024,
            venue="Journal of Software Systems",
            authors=["Alice Author"],
            keywords=["microservices"],
            abstract="A study",
            citation_count=12,
            source=["openalex"],
            raw=openalex_item(),
        )
    ]


def test_empty_results_return_empty_list_and_are_cached(tmp_path):
    payload = openalex_payload(results=[])
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == []
    assert cache.get(CACHE_KEY) == payload


def test_cache_hit_avoids_network_access(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, openalex_payload())
    session = FakeSession([])

    papers = fetch_with_fake_session(session, cache)

    assert session.calls == []
    assert len(papers) == 1


def test_force_refresh_bypasses_a_valid_cache_entry(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, openalex_payload())
    fresh_item = openalex_item()
    fresh_item["doi"] = "https://doi.org/10.1234/fresh"
    fresh_item["title"] = "Fresh response"
    session = FakeSession(
        [FakeResponse(200, openalex_payload([fresh_item]))]
    )

    papers = fetch_with_fake_session(
        session,
        cache,
        force_refresh=True,
    )

    assert len(session.calls) == 1
    assert papers[0].title == "Fresh response"
    assert cache.get(CACHE_KEY)["results"][0]["doi"] == (
        "https://doi.org/10.1234/fresh"
    )


def test_empty_response_cache_expires_before_the_default_ttl(tmp_path):
    now = [1000.0]
    cache = ResponseCache(tmp_path, clock=lambda: now[0])
    empty_session = FakeSession(
        [FakeResponse(200, openalex_payload(results=[]))]
    )
    fetch_with_fake_session(empty_session, cache)
    entry = cache.get_entry(CACHE_KEY)
    assert entry is not None
    assert entry.expires_at < 1000.0 + cache.ttl_seconds

    now[0] = entry.expires_at
    replacement_session = FakeSession(
        [FakeResponse(200, openalex_payload())]
    )
    papers = fetch_with_fake_session(replacement_session, cache)

    assert len(replacement_session.calls) == 1
    assert len(papers) == 1


@pytest.mark.parametrize("invalid_year", [0, -1, True, False])
def test_openalex_uses_unified_year_and_keyword_normalization(
    invalid_year,
    tmp_path,
):
    item = openalex_item()
    item["publication_year"] = invalid_year
    item["keywords"] = [
        {"keyword": "Reliable Systems"},
        {"keyword": "RELIABLE SYSTEMS"},
    ]
    session = FakeSession([FakeResponse(200, openalex_payload([item]))])

    papers = fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
    )

    assert papers[0].year is None
    assert papers[0].keywords == ["reliable systems"]


def test_pagination_requests_only_the_remaining_limit_on_the_next_page(tmp_path):
    first_page = [openalex_item() for _ in range(5)]
    second_page = [openalex_item()]
    session = FakeSession(
        [
            FakeResponse(200, openalex_payload(first_page, next_cursor="cursor-2")),
            FakeResponse(200, openalex_payload(second_page)),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        7,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 6
    assert len(session.calls) == 2
    assert session.calls[0]["params"]["per-page"] == 7
    assert session.calls[0]["params"]["cursor"] == "*"
    assert session.calls[1]["params"]["per-page"] == 2
    assert session.calls[1]["params"]["cursor"] == "cursor-2"


def test_each_cursor_page_is_cached_and_replay_avoids_network(tmp_path):
    first_page = [openalex_item() for _ in range(2)]
    second_page = [openalex_item()]
    first_payload = openalex_payload(first_page, next_cursor="cursor-2")
    second_payload = openalex_payload(second_page)
    session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, second_payload),
        ]
    )
    cache = ResponseCache(tmp_path)

    fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        3,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )
    first_key = build_cache_key(
        "openalex",
        OPENALEX_ENDPOINT,
        {
            "search": "microservice reliability",
            "filter": "publication_year:2020-2024",
            "per-page": 3,
            "cursor": "*",
        },
    )
    second_key = build_cache_key(
        "openalex",
        OPENALEX_ENDPOINT,
        {
            "search": "microservice reliability",
            "filter": "publication_year:2020-2024",
            "per-page": 1,
            "cursor": "cursor-2",
        },
    )

    assert cache.get(first_key) == first_payload
    assert cache.get(second_key) == second_payload

    replay_session = FakeSession([])
    replayed_papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        3,
        session=replay_session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert replay_session.calls == []
    assert len(replayed_papers) == 3


def test_limit_is_reached_without_requesting_another_page(tmp_path):
    results = [openalex_item() for _ in range(5)]
    session = FakeSession(
        [FakeResponse(200, openalex_payload(results, next_cursor="unused-cursor"))]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        5,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 5
    assert len(session.calls) == 1


def test_extra_results_are_truncated_to_the_requested_limit(tmp_path):
    results = [openalex_item() for _ in range(5)]
    session = FakeSession(
        [FakeResponse(200, openalex_payload(results, next_cursor="unused-cursor"))]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        2,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 2
    assert len(session.calls) == 1


def test_page_size_is_capped_at_openalex_maximum(tmp_path):
    first_page = [openalex_item() for _ in range(200)]
    second_page = [openalex_item()]
    session = FakeSession(
        [
            FakeResponse(200, openalex_payload(first_page, next_cursor="cursor-2")),
            FakeResponse(200, openalex_payload(second_page)),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        201,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 201
    assert session.calls[0]["params"]["per-page"] == 200
    assert session.calls[1]["params"]["per-page"] == 1


@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_retries_rate_limit_and_server_errors_before_success(
    status_code, tmp_path
):
    session = FakeSession(
        [
            FakeResponse(status_code, {"message": "try again"}),
            FakeResponse(200, openalex_payload()),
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
            FakeResponse(200, openalex_payload()),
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

    with pytest.raises(ApiTimeoutError, match="timed out"):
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


@pytest.mark.parametrize(
    "payload",
    [
        {"results": "not-a-list", "meta": {}},
        {"results": ["not-an-object"], "meta": {}},
    ],
)
def test_invalid_schema_is_not_cached_and_next_fetch_can_succeed(
    payload, tmp_path
):
    failing_session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_with_fake_session(failing_session, cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, openalex_payload())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 1
    assert cache.get(CACHE_KEY) == openalex_payload()


@pytest.mark.parametrize(
    "payload",
    [
        {"results": []},
        {"results": [], "meta": "not-an-object"},
        {"results": [], "meta": {"next_cursor": 123}},
        {"results": [], "meta": {"next_cursor": "   "}},
    ],
)
def test_invalid_pagination_metadata_is_not_cached_and_next_fetch_can_succeed(
    payload, tmp_path
):
    failing_session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_with_fake_session(failing_session, cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, openalex_payload())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 1
    assert cache.get(CACHE_KEY) == openalex_payload()


def test_empty_page_with_next_cursor_is_rejected_without_caching(tmp_path):
    payload = openalex_payload(results=[], next_cursor="cursor-2")
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(
        SerializationError,
        match="OpenAlex returned an empty page with another cursor",
    ):
        fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, openalex_payload())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 1


def test_invalid_json_is_not_cached(tmp_path):
    session = FakeSession([InvalidJsonResponse()])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match="not valid JSON"):
        fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("option", "value"),
    [("timeout", True), ("retry_delay", True)],
)
def test_boolean_numeric_options_are_rejected_before_network_access(
    option, value
):
    session = FakeSession([])
    cache = ResponseCache()

    with pytest.raises(ValidationError, match=f"{option} must be"):
        fetch_openalex_papers(
            "microservice reliability",
            2020,
            2024,
            5,
            session=session,
            cache=cache,
            **{option: value},
        )

    assert session.calls == []


def test_uses_unified_numeric_years_and_cleans_citation_counts(tmp_path):
    item = openalex_item()
    item["publication_year"] = "2024"
    item["cited_by_count"] = -12
    session = FakeSession([FakeResponse(200, openalex_payload([item]))])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers[0].year == 2024
    assert papers[0].citation_count == 0

    boolean_count_item = openalex_item()
    boolean_count_item["cited_by_count"] = True
    session = FakeSession(
        [FakeResponse(200, openalex_payload([boolean_count_item]))]
    )
    cache = ResponseCache(tmp_path / "boolean-count")

    papers = fetch_with_fake_session(session, cache)

    assert papers[0].citation_count == 0


def test_no_doi_paper_id_prefers_stable_openalex_work_id(tmp_path):
    first_item = no_doi_item("W123")
    second_item = no_doi_item("W123")
    third_item = no_doi_item("W456")
    second_item["title"] = "reliable microservices"
    second_item["authorships"] = [
        {"author": {"display_name": "Alice Author"}}
    ]
    third_item["title"] = "Reliable Microservices"

    first_papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        1,
        session=FakeSession([FakeResponse(200, openalex_payload([first_item]))]),
        cache=ResponseCache(tmp_path / "first"),
        sleep=lambda _seconds: None,
    )
    second_papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        1,
        session=FakeSession([FakeResponse(200, openalex_payload([second_item]))]),
        cache=ResponseCache(tmp_path / "second"),
        sleep=lambda _seconds: None,
    )
    third_papers = fetch_openalex_papers(
        "microservice reliability",
        2020,
        2024,
        1,
        session=FakeSession([FakeResponse(200, openalex_payload([third_item]))]),
        cache=ResponseCache(tmp_path / "third"),
        sleep=lambda _seconds: None,
    )

    assert first_papers[0].paper_id == second_papers[0].paper_id
    assert first_papers[0].paper_id == "openalex:W123"
    assert third_papers[0].paper_id == "openalex:W456"
    assert first_papers[0].doi is None


def test_missing_openalex_work_id_falls_back_to_stable_metadata_hash(tmp_path):
    first_item = no_doi_item()
    second_item = no_doi_item()
    second_item["title"] = "reliable microservices"
    second_item["authorships"] = [
        {"author": {"display_name": "Alice Author"}}
    ]

    first_papers = fetch_with_fake_session(
        FakeSession([FakeResponse(200, openalex_payload([first_item]))]),
        ResponseCache(tmp_path / "first"),
    )
    second_papers = fetch_with_fake_session(
        FakeSession([FakeResponse(200, openalex_payload([second_item]))]),
        ResponseCache(tmp_path / "second"),
    )

    assert first_papers[0].paper_id == second_papers[0].paper_id
    assert first_papers[0].doi is None
    assert second_papers[0].doi is None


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
            FakeResponse(200, openalex_payload()),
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
