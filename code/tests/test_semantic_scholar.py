import pytest
import requests

from src.apis import (
    fetch_semantic_scholar_papers as exported_fetch_semantic_scholar_papers,
)
from src.apis.semantic_scholar import (
    SEMANTIC_SCHOLAR_ENDPOINT,
    fetch_semantic_scholar_papers,
)
from src.models import Paper
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import (
    ApiRequestError,
    ApiTimeoutError,
    RateLimitError,
    SerializationError,
    ValidationError,
)


SEMANTIC_SCHOLAR_FIELDS = (
    "paperId,title,year,venue,authors,fieldsOfStudy,s2FieldsOfStudy,"
    "abstract,citationCount,externalIds,publicationVenue,journal"
)
SEMANTIC_SCHOLAR_PARAMS = {
    "query": "microservice reliability",
    "year": "2020-2024",
    "sort": "citationCount:desc",
    "fields": SEMANTIC_SCHOLAR_FIELDS,
}
CACHE_KEY = build_cache_key(
    "semantic_scholar",
    SEMANTIC_SCHOLAR_ENDPOINT,
    SEMANTIC_SCHOLAR_PARAMS,
)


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

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(
            {
                "url": url,
                "params": dict(params or {}),
                "headers": dict(headers or {}),
                "timeout": timeout,
            }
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


def semantic_scholar_item():
    return {
        "paperId": "S2-123",
        "externalIds": {"DOI": "https://doi.org/10.7777/SEMANTIC"},
        "title": " Reliable Microservices ",
        "year": 2024,
        "venue": " Journal of Software Systems ",
        "authors": [
            {"authorId": "A1", "name": " Alice Author "},
            {"authorId": "A2", "name": " Bob Reviewer "},
        ],
        "fieldsOfStudy": ["Computer Science", "Software Engineering"],
        "s2FieldsOfStudy": [{"category": "Computer Science"}],
        "abstract": " A study of reliable microservices. ",
        "citationCount": 42,
    }


def semantic_scholar_payload(data=None, total=None, token=None):
    resolved_data = [semantic_scholar_item()] if data is None else data
    resolved_total = len(resolved_data) if total is None else total
    return {
        "total": resolved_total,
        "token": token,
        "data": resolved_data,
    }


def semantic_scholar_items(count, *, year=2024, start=1):
    items = []
    for index in range(start, start + count):
        item = semantic_scholar_item()
        item["paperId"] = f"S2-{index}"
        item["title"] = f"Reliable Microservices {index}"
        item["year"] = year
        item["externalIds"] = {"DOI": f"10.7777/semantic-{index}"}
        items.append(item)
    return items


def fetch_with_fake_session(session, cache, **overrides):
    options = {
        "max_retries": 2,
        "retry_delay": 0.01,
        "sleep": lambda _seconds: None,
        "timeout": 10.0,
    }
    options.update(overrides)
    return fetch_semantic_scholar_papers(
        "microservice reliability",
        2020,
        2024,
        5,
        session=session,
        cache=cache,
        **options,
    )


def fetch_papers_with_fake_session(
    session,
    cache,
    *,
    limit,
    **overrides,
):
    options = {
        "max_retries": 2,
        "retry_delay": 0.01,
        "sleep": lambda _seconds: None,
        "timeout": 10.0,
    }
    options.update(overrides)
    return fetch_semantic_scholar_papers(
        "microservice reliability",
        2020,
        2024,
        limit,
        session=session,
        cache=cache,
        **options,
    )


def test_semantic_scholar_adapter_is_exported_from_apis_package():
    assert exported_fetch_semantic_scholar_papers is fetch_semantic_scholar_papers


@pytest.mark.parametrize(
    ("topic", "start_year", "end_year", "limit", "message"),
    [
        ("   ", 2020, 2024, 5, "topic cannot be empty"),
        (None, 2020, 2024, 5, "topic cannot be empty"),
        (42, 2020, 2024, 5, "topic cannot be empty"),
        ("testing", 2025, 2024, 5, "start_year must be less than or equal to end_year"),
        ("testing", "2020", 2024, 5, "start_year must be an integer"),
        ("testing", 2020, True, 5, "end_year must be an integer"),
        ("testing", 2020, 2024, 0, "limit must be a positive integer"),
        ("testing", 2020, 2024, -1, "limit must be a positive integer"),
        ("testing", 2020, 2024, 5.0, "limit must be a positive integer"),
        ("testing", 2020, 2024, True, "limit must be a positive integer"),
    ],
)
def test_rejects_invalid_arguments_before_network_access(
    topic, start_year, end_year, limit, message
):
    session = FakeSession([])
    cache = ResponseCache()

    with pytest.raises(ValidationError, match=message):
        fetch_semantic_scholar_papers(
            topic,
            start_year,
            end_year,
            limit,
            session=session,
            cache=cache,
        )

    assert session.calls == []


def test_sends_topic_year_range_limit_and_fields(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert SEMANTIC_SCHOLAR_ENDPOINT == (
        "https://api.semanticscholar.org/graph/v1/paper/search/bulk"
    )
    assert session.calls[0]["url"] == SEMANTIC_SCHOLAR_ENDPOINT
    assert session.calls[0]["params"] == SEMANTIC_SCHOLAR_PARAMS
    assert session.calls[0]["headers"] == {}
    assert session.calls[0]["timeout"] == 10.0
    assert len(papers) == 1


def test_sends_optional_api_key_without_putting_it_in_cache_params(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(
        session,
        cache,
        api_key="test-api-key",
    )

    assert len(papers) == 1
    assert session.calls[0]["headers"] == {"x-api-key": "test-api-key"}
    assert "test-api-key" not in str(session.calls[0]["params"])


def test_api_key_can_be_passed_as_the_fifth_positional_argument(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_semantic_scholar_papers(
        "microservice reliability",
        2020,
        2024,
        5,
        "test-api-key",
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 1
    assert session.calls[0]["headers"] == {"x-api-key": "test-api-key"}


def test_blank_api_key_is_not_sent_or_cached(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(
        session,
        cache,
        api_key="   ",
    )

    assert len(papers) == 1
    assert session.calls[0]["headers"] == {}
    assert cache.get(CACHE_KEY) == semantic_scholar_payload()


@pytest.mark.parametrize(
    ("option", "value", "message"),
    [
        ("api_key", 123, "api_key must be a string"),
        ("max_retries", -1, "max_retries must be a non-negative integer"),
        ("timeout", True, "timeout must be a positive number"),
        ("retry_delay", True, "retry_delay must be a non-negative number"),
        ("sleep", None, "sleep must be callable"),
    ],
)
def test_rejects_invalid_request_options_before_network_access(
    option,
    value,
    message,
):
    session = FakeSession([])
    cache = ResponseCache()

    with pytest.raises(ValidationError, match=message):
        fetch_semantic_scholar_papers(
            "microservice reliability",
            2020,
            2024,
            5,
            session=session,
            cache=cache,
            **{option: value},
        )

    assert session.calls == []


def test_parses_semantic_scholar_item_into_unified_paper(tmp_path):
    item = semantic_scholar_item()
    session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload([item]))]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == [
        Paper(
            paper_id="semantic_scholar:10.7777/semantic",
            doi="10.7777/semantic",
            title="Reliable Microservices",
            year=2024,
            venue="Journal of Software Systems",
            authors=["Alice Author", "Bob Reviewer"],
            keywords=["computer science", "software engineering"],
            abstract="A study of reliable microservices.",
            citation_count=42,
            source=["semantic_scholar"],
            raw=item,
        )
    ]


def test_empty_results_return_empty_list_and_are_cached(tmp_path):
    payload = semantic_scholar_payload(data=[], total=0)
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == []
    assert cache.get(CACHE_KEY) == payload


def test_cache_hit_avoids_network_access(tmp_path):
    payload = semantic_scholar_payload()
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, payload)
    session = FakeSession([])

    papers = fetch_with_fake_session(session, cache)

    assert len(papers) == 1
    assert session.calls == []


def test_force_refresh_bypasses_a_valid_cache_entry(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, semantic_scholar_payload())
    fresh_item = semantic_scholar_item()
    fresh_item["paperId"] = "S2-FRESH"
    fresh_item["title"] = "Fresh response"
    session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload([fresh_item]))]
    )

    papers = fetch_with_fake_session(
        session,
        cache,
        force_refresh=True,
    )

    assert len(session.calls) == 1
    assert papers[0].title == "Fresh response"


def test_empty_response_cache_expires_before_the_default_ttl(tmp_path):
    now = [1000.0]
    cache = ResponseCache(tmp_path, clock=lambda: now[0])
    empty_session = FakeSession(
        [
            FakeResponse(
                200,
                semantic_scholar_payload(data=[], total=0),
            )
        ]
    )
    fetch_with_fake_session(empty_session, cache)
    entry = cache.get_entry(CACHE_KEY)
    assert entry is not None
    assert entry.expires_at < 1000.0 + cache.ttl_seconds

    now[0] = entry.expires_at
    replacement_session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload())]
    )
    papers = fetch_with_fake_session(replacement_session, cache)

    assert len(replacement_session.calls) == 1
    assert len(papers) == 1


def test_filters_results_to_the_inclusive_year_range_and_drops_missing_years(
    tmp_path,
):
    before_item = semantic_scholar_item()
    before_item["paperId"] = "S2-BEFORE"
    before_item["year"] = 2019
    inside_item = semantic_scholar_item()
    inside_item["paperId"] = "S2-INSIDE"
    inside_item["year"] = 2020
    after_item = semantic_scholar_item()
    after_item["paperId"] = "S2-AFTER"
    after_item["year"] = 2025
    missing_year_item = semantic_scholar_item()
    missing_year_item["paperId"] = "S2-MISSING-YEAR"
    missing_year_item["year"] = None
    payload = semantic_scholar_payload(
        [before_item, inside_item, after_item, missing_year_item],
        total=4,
    )
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert [paper.paper_id for paper in papers] == [
        "semantic_scholar:10.7777/semantic"
    ]
    assert len(session.calls) == 1


def test_paginates_with_tokens_until_the_exact_limit_is_reached(tmp_path):
    first_page = semantic_scholar_items(3)
    first_page[0]["year"] = 2019
    first_page[1]["year"] = 2019
    second_page = semantic_scholar_items(2, start=4)
    session = FakeSession(
        [
            FakeResponse(
                200,
                semantic_scholar_payload(
                    first_page,
                    total=5,
                    token="page-2",
                ),
            ),
            FakeResponse(
                200,
                semantic_scholar_payload(second_page, total=5),
            ),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_papers_with_fake_session(session, cache, limit=3)

    assert [paper.paper_id for paper in papers] == [
        "semantic_scholar:10.7777/semantic-3",
        "semantic_scholar:10.7777/semantic-4",
        "semantic_scholar:10.7777/semantic-5",
    ]
    assert len(session.calls) == 2
    assert "token" not in session.calls[0]["params"]
    assert session.calls[1]["params"]["token"] == "page-2"


def test_partial_final_page_is_returned_without_requesting_past_total(
    tmp_path,
):
    first_page = semantic_scholar_items(5)
    second_page = semantic_scholar_items(2, start=6)
    session = FakeSession(
        [
            FakeResponse(
                200,
                semantic_scholar_payload(
                    first_page,
                    total=7,
                    token="page-2",
                ),
            ),
            FakeResponse(
                200,
                semantic_scholar_payload(second_page, total=7),
            ),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_papers_with_fake_session(session, cache, limit=10)

    assert len(papers) == 7
    assert len(session.calls) == 2
    assert session.calls[1]["params"]["token"] == "page-2"


def test_token_pagination_supports_limits_above_the_relevance_offset_cap(
    tmp_path,
):
    first_page = semantic_scholar_items(1000)
    second_page = semantic_scholar_items(1, start=1001)
    session = FakeSession(
        [
            FakeResponse(
                200,
                semantic_scholar_payload(
                    first_page,
                    total=1001,
                    token="page-2",
                ),
            ),
            FakeResponse(
                200,
                semantic_scholar_payload(second_page, total=1001),
            ),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_papers_with_fake_session(session, cache, limit=1001)

    assert len(papers) == 1001
    assert len(session.calls) == 2
    assert session.calls[1]["params"]["token"] == "page-2"


def test_limit_is_reached_without_requesting_another_page(tmp_path):
    payload = semantic_scholar_payload(
        semantic_scholar_items(5),
        total=20,
        token="page-2",
    )
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_papers_with_fake_session(session, cache, limit=5)

    assert len(papers) == 5
    assert len(session.calls) == 1


def test_extra_results_are_truncated_to_the_requested_limit(tmp_path):
    payload = semantic_scholar_payload(
        semantic_scholar_items(5),
        total=5,
    )
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_papers_with_fake_session(session, cache, limit=2)

    assert len(papers) == 2
    assert len(session.calls) == 1


def test_returns_highest_cited_results_first_with_stable_ties(tmp_path):
    lower = semantic_scholar_item()
    lower["paperId"] = "S2-LOWER"
    lower["externalIds"] = {"DOI": "10.7777/lower"}
    lower["citationCount"] = 5
    higher = semantic_scholar_item()
    higher["paperId"] = "S2-HIGHER"
    higher["externalIds"] = {"DOI": "10.7777/higher"}
    higher["citationCount"] = 50
    tie_b = semantic_scholar_item()
    tie_b["paperId"] = "S2-TIE-B"
    tie_b["externalIds"] = {"DOI": "10.7777/tie-b"}
    tie_b["citationCount"] = 10
    tie_a = semantic_scholar_item()
    tie_a["paperId"] = "S2-TIE-A"
    tie_a["externalIds"] = {"DOI": "10.7777/tie-a"}
    tie_a["citationCount"] = 10
    payload = semantic_scholar_payload(
        [lower, tie_b, higher, tie_a],
        total=4,
    )
    session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    papers = fetch_papers_with_fake_session(session, cache, limit=3)

    assert [paper.paper_id for paper in papers] == [
        "semantic_scholar:10.7777/higher",
        "semantic_scholar:10.7777/tie-a",
        "semantic_scholar:10.7777/tie-b",
    ]


def test_each_token_page_is_cached_and_replay_avoids_network(tmp_path):
    first_page = semantic_scholar_items(5)
    second_page = semantic_scholar_items(2, start=6)
    first_payload = semantic_scholar_payload(
        first_page,
        total=7,
        token="page-2",
    )
    second_payload = semantic_scholar_payload(second_page, total=7)
    session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, second_payload),
        ]
    )
    cache = ResponseCache(tmp_path)

    fetch_papers_with_fake_session(session, cache, limit=7)

    first_key = build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "sort": "citationCount:desc",
            "fields": SEMANTIC_SCHOLAR_FIELDS,
        },
    )
    second_key = build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "token": "page-2",
            "sort": "citationCount:desc",
            "fields": SEMANTIC_SCHOLAR_FIELDS,
        },
    )

    assert cache.get(first_key) == first_payload
    assert cache.get(second_key) == second_payload

    replay_session = FakeSession([])
    replayed_papers = fetch_papers_with_fake_session(
        replay_session,
        cache,
        limit=7,
    )

    assert replay_session.calls == []
    assert len(replayed_papers) == 7


@pytest.mark.parametrize(
    ("status_code", "message"),
    [
        (400, "invalid request parameters"),
        (401, "authentication failed"),
        (403, "authorization failed"),
    ],
)
def test_rejects_non_retryable_client_errors_with_clear_messages(
    status_code,
    message,
    tmp_path,
):
    session = FakeSession(
        [FakeResponse(status_code, {"message": "request rejected"})]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(ApiRequestError, match=message):
        fetch_with_fake_session(session, cache, max_retries=2)

    assert len(session.calls) == 1
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_retries_rate_limit_and_server_errors_before_success(
    status_code,
    tmp_path,
):
    session = FakeSession(
        [
            FakeResponse(status_code, {"message": "try again"}),
            FakeResponse(200, semantic_scholar_payload()),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache, max_retries=1)

    assert len(session.calls) == 2
    assert len(papers) == 1


@pytest.mark.parametrize(
    ("status_code", "expected_error", "message"),
    [
        (429, RateLimitError, "rate limit persisted"),
        (500, ApiRequestError, "server error persisted"),
    ],
)
def test_final_rate_limit_and_server_errors_are_bounded_and_not_cached(
    status_code,
    expected_error,
    message,
    tmp_path,
):
    session = FakeSession(
        [
            FakeResponse(status_code, {"message": "failed"}),
            FakeResponse(status_code, {"message": "failed"}),
            FakeResponse(status_code, {"message": "failed"}),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(expected_error, match=message):
        fetch_with_fake_session(session, cache, max_retries=2)

    assert len(session.calls) == 3
    assert list(tmp_path.iterdir()) == []


def test_retries_timeouts_before_success(tmp_path):
    session = FakeSession(
        [
            requests.exceptions.Timeout("connection timed out"),
            FakeResponse(200, semantic_scholar_payload()),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache, max_retries=1)

    assert len(session.calls) == 2
    assert len(papers) == 1


def test_final_timeout_failure_raises_clear_error_and_is_not_cached(tmp_path):
    timeout = requests.exceptions.Timeout("connection timed out")
    session = FakeSession([timeout, timeout, timeout])
    cache = ResponseCache(tmp_path)

    with pytest.raises(ApiTimeoutError, match="timed out"):
        fetch_with_fake_session(session, cache, max_retries=2)

    assert len(session.calls) == 3
    assert list(tmp_path.iterdir()) == []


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
    retry_after,
    expected_delay,
    tmp_path,
):
    headers = {} if retry_after is None else {"Retry-After": retry_after}
    session = FakeSession(
        [
            FakeResponse(429, {"message": "try again"}, headers),
            FakeResponse(200, semantic_scholar_payload()),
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


@pytest.mark.parametrize(
    "payload",
    [
        {"data": "not-a-list", "total": 0, "token": None},
        {"data": ["not-an-object"], "total": 1, "token": None},
        {"data": [], "total": -1, "token": None},
        {"data": [], "total": True, "token": None},
        {"data": [], "token": None},
        {"data": [], "total": 0},
        {"data": [], "total": None, "token": None},
        {"data": [], "total": 0, "token": True},
        {"data": [], "total": 0, "token": "next"},
        {
            "data": [semantic_scholar_item()],
            "total": 0,
            "token": None,
        },
        {
            "data": [semantic_scholar_item()],
            "total": 2,
            "token": None,
        },
    ],
)
def test_invalid_schema_is_not_cached_and_next_fetch_can_succeed(
    payload,
    tmp_path,
):
    failing_session = FakeSession([FakeResponse(200, payload)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_with_fake_session(failing_session, cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload())]
    )
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 1
    assert cache.get(CACHE_KEY) == semantic_scholar_payload()


def test_invalid_json_is_not_cached(tmp_path):
    session = FakeSession([InvalidJsonResponse()])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match="not valid JSON"):
        fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert list(tmp_path.iterdir()) == []


def test_empty_page_with_remaining_total_is_rejected_without_caching(
    tmp_path,
):
    empty_page = semantic_scholar_payload(
        data=[],
        total=3,
        token="page-2",
    )
    session = FakeSession([FakeResponse(200, empty_page)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(
        SerializationError,
        match="empty page before the reported total",
    ):
        fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert cache.get(CACHE_KEY) is None


def test_repeated_pagination_token_is_rejected_without_caching(tmp_path):
    first_page = semantic_scholar_items(2)
    second_page = semantic_scholar_items(1, start=3)
    first_payload = semantic_scholar_payload(
        first_page,
        total=3,
        token="page-2",
    )
    repeated_payload = semantic_scholar_payload(
        second_page,
        total=3,
        token="page-2",
    )
    session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, repeated_payload),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(
        SerializationError,
        match="repeated pagination token",
    ):
        fetch_papers_with_fake_session(session, cache, limit=3)

    assert len(session.calls) == 2
    second_key = build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "token": "page-2",
            "sort": "citationCount:desc",
            "fields": SEMANTIC_SCHOLAR_FIELDS,
        },
    )
    assert cache.get(CACHE_KEY) == first_payload
    assert cache.get(second_key) is None


def test_total_must_remain_consistent_across_pagination_pages(tmp_path):
    first_page = semantic_scholar_items(2)
    second_page = semantic_scholar_items(1, start=3)
    first_payload = semantic_scholar_payload(
        first_page,
        total=3,
        token="page-2",
    )
    changed_total_payload = semantic_scholar_payload(
        second_page,
        total=4,
    )
    session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, changed_total_payload),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(
        SerializationError,
        match="total changed between pages",
    ):
        fetch_papers_with_fake_session(session, cache, limit=3)

    second_key = build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "token": "page-2",
            "sort": "citationCount:desc",
            "fields": SEMANTIC_SCHOLAR_FIELDS,
        },
    )
    assert cache.get(CACHE_KEY) == first_payload
    assert cache.get(second_key) is None


def test_prepopulated_invalid_cache_is_removed_and_refetched(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(
        CACHE_KEY,
        {
            "total": 0,
            "data": [],
        },
    )
    valid_payload = semantic_scholar_payload()
    empty_session = FakeSession([])

    with pytest.raises(SerializationError):
        fetch_with_fake_session(empty_session, cache)

    assert empty_session.calls == []
    assert cache.get(CACHE_KEY) is None

    session = FakeSession([FakeResponse(200, valid_payload)])
    papers = fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert len(papers) == 1
    assert cache.get(CACHE_KEY) == valid_payload


def test_second_page_schema_failure_is_not_cached_and_can_be_retried(
    tmp_path,
):
    first_page = semantic_scholar_items(5)
    second_page = semantic_scholar_items(2, start=6)
    first_payload = semantic_scholar_payload(
        first_page,
        total=7,
        token="page-2",
    )
    invalid_second_payload = {
        "total": 7,
        "token": None,
        "data": "not-a-list",
    }
    failing_session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, invalid_second_payload),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_papers_with_fake_session(failing_session, cache, limit=7)

    first_key = build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "sort": "citationCount:desc",
            "fields": SEMANTIC_SCHOLAR_FIELDS,
        },
    )
    second_key = build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "token": "page-2",
            "sort": "citationCount:desc",
            "fields": SEMANTIC_SCHOLAR_FIELDS,
        },
    )

    assert cache.get(first_key) == first_payload
    assert cache.get(second_key) is None

    retry_session = FakeSession(
        [
            FakeResponse(
                200,
                semantic_scholar_payload(second_page, total=7),
            )
        ]
    )
    retried_papers = fetch_papers_with_fake_session(
        retry_session,
        cache,
        limit=7,
    )

    assert len(retry_session.calls) == 1
    assert len(retried_papers) == 7
    assert cache.get(second_key) is not None


def test_paper_id_is_stable_when_the_semantic_scholar_id_has_no_doi(
    tmp_path,
):
    first_item = semantic_scholar_item()
    first_item["paperId"] = "S2-STABLE"
    first_item.pop("externalIds")
    second_item = semantic_scholar_item()
    second_item["paperId"] = "S2-STABLE"
    second_item.pop("externalIds")
    second_item["title"] = "reliable microservices"
    second_item["venue"] = "Another Venue"

    first_papers = fetch_papers_with_fake_session(
        FakeSession(
            [FakeResponse(200, semantic_scholar_payload([first_item]))]
        ),
        ResponseCache(tmp_path / "first"),
        limit=1,
    )
    second_papers = fetch_papers_with_fake_session(
        FakeSession(
            [FakeResponse(200, semantic_scholar_payload([second_item]))]
        ),
        ResponseCache(tmp_path / "second"),
        limit=1,
    )

    assert first_papers[0].paper_id == "semantic_scholar:S2-STABLE"
    assert second_papers[0].paper_id == "semantic_scholar:S2-STABLE"
    assert first_papers[0].doi is None
    assert second_papers[0].doi is None


def test_missing_ids_fall_back_to_stable_normalized_metadata(tmp_path):
    first_item = semantic_scholar_item()
    first_item.pop("paperId")
    first_item.pop("externalIds")
    second_item = semantic_scholar_item()
    second_item.pop("paperId")
    second_item.pop("externalIds")
    second_item["title"] = "reliable microservices"
    second_item["venue"] = "journal of software systems"
    second_item["authors"] = [{"name": "alice author"}]
    different_item = semantic_scholar_item()
    different_item.pop("paperId")
    different_item.pop("externalIds")
    different_item["title"] = "Different Paper"

    first_papers = fetch_papers_with_fake_session(
        FakeSession(
            [FakeResponse(200, semantic_scholar_payload([first_item]))]
        ),
        ResponseCache(tmp_path / "first"),
        limit=1,
    )
    second_papers = fetch_papers_with_fake_session(
        FakeSession(
            [FakeResponse(200, semantic_scholar_payload([second_item]))]
        ),
        ResponseCache(tmp_path / "second"),
        limit=1,
    )
    different_papers = fetch_papers_with_fake_session(
        FakeSession(
            [FakeResponse(200, semantic_scholar_payload([different_item]))]
        ),
        ResponseCache(tmp_path / "different"),
        limit=1,
    )

    assert first_papers[0].paper_id == second_papers[0].paper_id
    assert first_papers[0].paper_id != different_papers[0].paper_id
