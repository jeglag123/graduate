import pytest
import requests

import src.apis.semantic_scholar as semantic_scholar_module
from src.apis import (
    fetch_semantic_scholar_papers as exported_fetch_semantic_scholar_papers,
)
from src.apis.aggregator import extract_citations_with_diagnostics
from src.apis.semantic_scholar import (
    SEMANTIC_SCHOLAR_ENDPOINT,
    SEMANTIC_SCHOLAR_FIELDS,
    SEMANTIC_SCHOLAR_MAX_RESULTS,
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


SEMANTIC_SCHOLAR_PARAMS = {
    "query": "microservice reliability",
    "year": "2020-2024",
    "fields": SEMANTIC_SCHOLAR_FIELDS,
    "offset": 0,
    "limit": 5,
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


def semantic_scholar_payload(
    data=None,
    total=None,
    *,
    offset=0,
    next_offset=None,
):
    resolved_data = [semantic_scholar_item()] if data is None else data
    resolved_total = len(resolved_data) if total is None else total
    return {
        "total": resolved_total,
        "offset": offset,
        "next": next_offset,
        "data": resolved_data,
    }


def semantic_scholar_items(count, *, year=2024, start=1, citations=42):
    items = []
    for index in range(start, start + count):
        item = semantic_scholar_item()
        item["paperId"] = f"S2-{index}"
        item["title"] = f"Reliable Microservices {index}"
        item["year"] = year
        item["externalIds"] = {"doi": f"10.7777/semantic-{index}"}
        item["citationCount"] = citations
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


def page_cache_key(offset, limit, *, include_references=False):
    fields = SEMANTIC_SCHOLAR_FIELDS
    if include_references:
        fields += (
            ",references.title,references.year,references.externalIds"
        )
    return build_cache_key(
        "semantic_scholar",
        SEMANTIC_SCHOLAR_ENDPOINT,
        {
            "query": "microservice reliability",
            "year": "2020-2024",
            "fields": fields,
            "offset": offset,
            "limit": limit,
        },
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
    topic,
    start_year,
    end_year,
    limit,
    message,
):
    session = FakeSession([])

    with pytest.raises(ValidationError, match=message):
        fetch_semantic_scholar_papers(
            topic,
            start_year,
            end_year,
            limit,
            session=session,
            cache=ResponseCache(),
        )

    assert session.calls == []


def test_rejects_limits_above_the_relevance_result_cap(tmp_path):
    session = FakeSession([])

    with pytest.raises(ValidationError, match="1000"):
        fetch_papers_with_fake_session(
            session,
            ResponseCache(tmp_path),
            limit=SEMANTIC_SCHOLAR_MAX_RESULTS + 1,
        )

    assert session.calls == []


def test_sends_relevance_search_parameters_without_a_citation_sort(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])

    papers = fetch_with_fake_session(session, ResponseCache(tmp_path))

    assert len(session.calls) == 1
    assert SEMANTIC_SCHOLAR_ENDPOINT.endswith("/paper/search")
    assert session.calls[0]["url"] == SEMANTIC_SCHOLAR_ENDPOINT
    assert session.calls[0]["params"] == SEMANTIC_SCHOLAR_PARAMS
    assert "sort" not in session.calls[0]["params"]
    assert session.calls[0]["headers"] == {}
    assert len(papers) == 1


def test_sends_explicit_api_key_without_putting_it_in_cache_params(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])

    papers = fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
        api_key="test-api-key",
    )

    assert len(papers) == 1
    assert session.calls[0]["headers"] == {"x-api-key": "test-api-key"}
    assert "test-api-key" not in str(session.calls[0]["params"])


def test_uses_server_environment_api_key(monkeypatch, tmp_path):
    monkeypatch.setenv("S2_API_KEY", "environment-key")
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])

    fetch_with_fake_session(session, ResponseCache(tmp_path))

    assert session.calls[0]["headers"] == {
        "x-api-key": "environment-key"
    }


def test_blank_explicit_api_key_is_not_sent(tmp_path):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])
    cache = ResponseCache(tmp_path)

    fetch_with_fake_session(session, cache, api_key="   ")

    assert session.calls[0]["headers"] == {}
    assert cache.get(CACHE_KEY) == semantic_scholar_payload()


def test_references_are_opt_in_because_they_cost_extra_request_budget(
    tmp_path,
):
    session = FakeSession([FakeResponse(200, semantic_scholar_payload())])

    fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
        include_references=True,
    )

    fields = session.calls[0]["params"]["fields"]
    assert "references.title" in fields
    assert "references.year" in fields
    assert "references.externalIds" in fields


def test_nested_reference_paper_id_can_match_result_set(tmp_path):
    cited = semantic_scholar_item()
    cited["paperId"] = "S2-CITED"
    cited.pop("externalIds")
    citing = semantic_scholar_item()
    citing["paperId"] = "S2-CITING"
    citing.pop("externalIds")
    citing["references"] = [{"paperId": "S2-CITED"}]
    payload = semantic_scholar_payload([cited, citing], total=2)
    session = FakeSession([FakeResponse(200, payload)])

    papers = fetch_papers_with_fake_session(
        session,
        ResponseCache(tmp_path),
        limit=2,
        include_references=True,
    )
    extraction = extract_citations_with_diagnostics(papers)

    assert "references.paperId" in session.calls[0]["params"]["fields"]
    assert len(extraction.citations) == 1
    assert extraction.citations[0].source_paper_id == (
        "semantic_scholar:S2-CITED"
    )
    assert extraction.citations[0].target_paper_id == (
        "semantic_scholar:S2-CITING"
    )


@pytest.mark.parametrize(
    ("option", "value", "message"),
    [
        ("api_key", 123, "api_key must be a string"),
        ("include_references", 1, "include_references must be a boolean"),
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

    with pytest.raises(ValidationError, match=message):
        fetch_semantic_scholar_papers(
            "microservice reliability",
            2020,
            2024,
            5,
            session=session,
            cache=ResponseCache(),
            **{option: value},
        )

    assert session.calls == []


def test_parses_semantic_scholar_item_into_unified_paper(tmp_path):
    item = semantic_scholar_item()
    session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload([item]))]
    )

    papers = fetch_with_fake_session(session, ResponseCache(tmp_path))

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
    empty_payload = semantic_scholar_payload(data=[], total=0)
    fetch_with_fake_session(
        FakeSession([FakeResponse(200, empty_payload)]),
        cache,
    )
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


def test_filters_results_to_inclusive_years_and_drops_missing_years(tmp_path):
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

    papers = fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
    )

    assert [paper.paper_id for paper in papers] == [
        "semantic_scholar:10.7777/semantic"
    ]


def test_paginates_by_advancing_offsets_until_the_limit_is_reached(tmp_path):
    first_page = semantic_scholar_items(2)
    second_page = semantic_scholar_items(1, start=3)
    session = FakeSession(
        [
            FakeResponse(
                200,
                semantic_scholar_payload(
                    first_page,
                    total=5,
                    offset=0,
                    next_offset=2,
                ),
            ),
            FakeResponse(
                200,
                semantic_scholar_payload(
                    second_page,
                    total=5,
                    offset=2,
                    next_offset=3,
                ),
            ),
        ]
    )

    papers = fetch_papers_with_fake_session(
        session,
        ResponseCache(tmp_path),
        limit=3,
    )

    assert len(papers) == 3
    assert [call["params"]["offset"] for call in session.calls] == [0, 2]
    assert [call["params"]["limit"] for call in session.calls] == [3, 1]


def test_limit_is_reached_without_requesting_another_page(tmp_path):
    payload = semantic_scholar_payload(
        semantic_scholar_items(5),
        total=20,
        next_offset=5,
    )
    session = FakeSession([FakeResponse(200, payload)])

    papers = fetch_papers_with_fake_session(
        session,
        ResponseCache(tmp_path),
        limit=5,
    )

    assert len(papers) == 5
    assert len(session.calls) == 1


def test_stops_at_the_relevance_offset_cap_when_filtering_prevents_filling_limit(
    tmp_path,
):
    responses = []
    for page in range(10):
        items = semantic_scholar_items(100, start=page * 100 + 1)
        items[0]["year"] = None
        offset = page * 100
        responses.append(
            FakeResponse(
                200,
                semantic_scholar_payload(
                    items,
                    total=1100,
                    offset=offset,
                    next_offset=offset + 100,
                ),
            )
        )
    session = FakeSession(responses)

    papers = fetch_papers_with_fake_session(
        session,
        ResponseCache(tmp_path),
        limit=1000,
    )

    assert len(papers) == 990
    assert len(session.calls) == 10
    assert [call["params"]["offset"] for call in session.calls] == [
        page * 100 for page in range(10)
    ]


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

    papers = fetch_papers_with_fake_session(
        session,
        ResponseCache(tmp_path),
        limit=4,
    )

    assert [paper.paper_id for paper in papers] == [
        "semantic_scholar:10.7777/higher",
        "semantic_scholar:10.7777/tie-a",
        "semantic_scholar:10.7777/tie-b",
        "semantic_scholar:10.7777/lower",
    ]


def test_each_offset_page_is_cached_and_replay_avoids_network(tmp_path):
    first_payload = semantic_scholar_payload(
        semantic_scholar_items(2),
        total=3,
        offset=0,
        next_offset=2,
    )
    second_payload = semantic_scholar_payload(
        semantic_scholar_items(1, start=3),
        total=3,
        offset=2,
        next_offset=3,
    )
    session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, second_payload),
        ]
    )
    cache = ResponseCache(tmp_path)

    fetched = fetch_papers_with_fake_session(
        session,
        cache,
        limit=3,
    )
    replay_session = FakeSession([])
    replayed = fetch_papers_with_fake_session(
        replay_session,
        cache,
        limit=3,
    )

    assert replay_session.calls == []
    assert [paper.paper_id for paper in replayed] == [
        paper.paper_id for paper in fetched
    ]
    assert cache.get(page_cache_key(0, 3)) == first_payload
    assert cache.get(page_cache_key(2, 1)) == second_payload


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

    with pytest.raises(ApiRequestError, match=message):
        fetch_with_fake_session(
            session,
            ResponseCache(tmp_path),
            max_retries=2,
        )

    assert len(session.calls) == 1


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

    papers = fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
        max_retries=1,
    )

    assert len(session.calls) == 2
    assert len(papers) == 1


@pytest.mark.parametrize(
    ("status_code", "expected_error", "message"),
    [
        (429, RateLimitError, "rate limit persisted"),
        (500, ApiRequestError, "server error persisted"),
    ],
)
def test_final_rate_limit_and_server_errors_are_bounded(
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

    with pytest.raises(expected_error, match=message):
        fetch_with_fake_session(
            session,
            ResponseCache(tmp_path),
            max_retries=2,
        )

    assert len(session.calls) == 3


def test_retries_timeouts_before_success(tmp_path):
    session = FakeSession(
        [
            requests.exceptions.Timeout("connection timed out"),
            FakeResponse(200, semantic_scholar_payload()),
        ]
    )

    papers = fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
        max_retries=1,
    )

    assert len(session.calls) == 2
    assert len(papers) == 1


def test_final_timeout_failure_raises_clear_error(tmp_path):
    timeout = requests.exceptions.Timeout("connection timed out")
    session = FakeSession([timeout, timeout, timeout])

    with pytest.raises(ApiTimeoutError, match="timed out"):
        fetch_with_fake_session(
            session,
            ResponseCache(tmp_path),
            max_retries=2,
        )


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
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(
        semantic_scholar_module.random,
        "uniform",
        lambda _low, _high: 1.0,
    )
    headers = {} if retry_after is None else {"Retry-After": retry_after}
    session = FakeSession(
        [
            FakeResponse(429, {"message": "try again"}, headers),
            FakeResponse(200, semantic_scholar_payload()),
        ]
    )
    delays = []

    fetch_with_fake_session(
        session,
        ResponseCache(tmp_path),
        max_retries=1,
        sleep=delays.append,
    )

    assert delays == [expected_delay]


@pytest.mark.parametrize(
    "payload",
    [
        {"data": "not-a-list", "total": 0, "offset": 0, "next": None},
        {"data": ["not-an-object"], "total": 1, "offset": 0, "next": None},
        {"data": [], "total": -1, "offset": 0, "next": None},
        {"data": [], "total": True, "offset": 0, "next": None},
        {"data": [], "offset": 0, "next": None},
        {"data": [], "total": 0, "next": None},
        {"data": [], "total": 0, "offset": None, "next": None},
        {"data": [], "total": 0, "offset": 0},
        {"data": [], "total": 0, "offset": 0, "next": "next"},
        {"data": [], "total": 0, "offset": 1, "next": None},
        {
            "data": [semantic_scholar_item()],
            "total": 0,
            "offset": 0,
            "next": None,
        },
        {
            "data": [semantic_scholar_item()],
            "total": 2,
            "offset": 0,
            "next": 3,
        },
    ],
)
def test_invalid_schema_is_not_cached_and_next_fetch_can_succeed(
    payload,
    tmp_path,
):
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_with_fake_session(
            FakeSession([FakeResponse(200, payload)]),
            cache,
        )

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload())]
    )
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 1


def test_invalid_json_is_not_cached(tmp_path):
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match="not valid JSON"):
        fetch_with_fake_session(
            FakeSession([InvalidJsonResponse()]),
            cache,
        )

    assert cache.get(CACHE_KEY) is None


def test_empty_page_with_remaining_total_is_rejected(tmp_path):
    empty_page = semantic_scholar_payload(
        data=[],
        total=3,
        next_offset=0,
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(
        SerializationError,
        match="next offset must advance",
    ):
        fetch_with_fake_session(
            FakeSession([FakeResponse(200, empty_page)]),
            cache,
        )

    assert cache.get(CACHE_KEY) is None


def test_final_page_before_reported_total_is_rejected(tmp_path):
    payload = semantic_scholar_payload(
        semantic_scholar_items(2),
        total=3,
        next_offset=None,
    )
    session = FakeSession([FakeResponse(200, payload)])

    with pytest.raises(
        SerializationError,
        match="final page before the reported total",
    ):
        fetch_papers_with_fake_session(
            session,
            ResponseCache(tmp_path),
            limit=3,
        )


def test_repeated_or_nonadvancing_offset_is_rejected(tmp_path):
    first_payload = semantic_scholar_payload(
        semantic_scholar_items(2),
        total=3,
        next_offset=2,
    )
    repeated_payload = semantic_scholar_payload(
        semantic_scholar_items(1, start=3),
        total=3,
        offset=2,
        next_offset=2,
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
        match="next offset must advance",
    ):
        fetch_papers_with_fake_session(session, cache, limit=3)

    assert cache.get(page_cache_key(0, 3)) == first_payload
    assert cache.get(page_cache_key(2, 1)) is None


def test_total_must_remain_consistent_across_pages(tmp_path):
    first_payload = semantic_scholar_payload(
        semantic_scholar_items(2),
        total=3,
        next_offset=2,
    )
    changed_total_payload = semantic_scholar_payload(
        semantic_scholar_items(1, start=3),
        total=4,
        offset=2,
        next_offset=3,
    )
    session = FakeSession(
        [
            FakeResponse(200, first_payload),
            FakeResponse(200, changed_total_payload),
        ]
    )

    with pytest.raises(
        SerializationError,
        match="total changed between pages",
    ):
        fetch_papers_with_fake_session(
            session,
            ResponseCache(tmp_path),
            limit=3,
        )


def test_prepopulated_invalid_cache_is_removed_and_refetched(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, {"total": 0, "data": []})

    with pytest.raises(SerializationError):
        fetch_with_fake_session(FakeSession([]), cache)

    assert cache.get(CACHE_KEY) is None

    session = FakeSession(
        [FakeResponse(200, semantic_scholar_payload())]
    )
    papers = fetch_with_fake_session(session, cache)

    assert len(session.calls) == 1
    assert len(papers) == 1


def test_second_page_schema_failure_is_not_cached_and_can_be_retried(
    tmp_path,
):
    first_payload = semantic_scholar_payload(
        semantic_scholar_items(2),
        total=3,
        next_offset=2,
    )
    invalid_second_payload = {
        "total": 3,
        "offset": 2,
        "next": None,
        "data": "not-a-list",
    }
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError):
        fetch_papers_with_fake_session(
            FakeSession(
                [
                    FakeResponse(200, first_payload),
                    FakeResponse(200, invalid_second_payload),
                ]
            ),
            cache,
            limit=3,
        )

    assert cache.get(page_cache_key(0, 3)) == first_payload
    assert cache.get(page_cache_key(2, 1)) is None

    valid_second_payload = semantic_scholar_payload(
        semantic_scholar_items(1, start=3),
        total=3,
        offset=2,
        next_offset=3,
    )
    retry_session = FakeSession(
        [FakeResponse(200, valid_second_payload)]
    )
    retried = fetch_papers_with_fake_session(
        retry_session,
        cache,
        limit=3,
    )

    assert len(retry_session.calls) == 1
    assert len(retried) == 3


def test_paper_id_is_stable_without_doi(tmp_path):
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
