import logging
from pathlib import Path

import pytest
import requests

from src.apis import fetch_arxiv_papers as exported_fetch_arxiv_papers
from src.apis.arxiv import ARXIV_ENDPOINT, fetch_arxiv_papers
from src.models import Paper
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import (
    ApiRequestError,
    ApiTimeoutError,
    RateLimitError,
    SerializationError,
    ValidationError,
)


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "arxiv_sample.xml"
ARXIV_PARAMS = {
    "search_query": (
        'all:"microservice reliability" AND '
        "submittedDate:[202001010000 TO 202412312359]"
    ),
    "start": 0,
    "max_results": 5,
}
CACHE_KEY = build_cache_key("arxiv", ARXIV_ENDPOINT, ARXIV_PARAMS)


class FakeResponse:
    def __init__(self, status_code, text, headers=None):
        self.status_code = status_code
        self.text = text
        self.headers = dict(headers or {})


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append(
            {
                "url": url,
                "params": dict(params or {}),
                "timeout": timeout,
            }
        )
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def load_fixture():
    return FIXTURE_PATH.read_text(encoding="utf-8")


def fetch_with_fake_session(session, cache, **overrides):
    options = {
        "max_retries": 2,
        "retry_delay": 0.01,
        "sleep": lambda _seconds: None,
        "timeout": 10.0,
    }
    options.update(overrides)
    limit = options.pop("limit", 5)
    return fetch_arxiv_papers(
        "microservice reliability",
        2020,
        2024,
        limit,
        session=session,
        cache=cache,
        **options,
    )


def test_arxiv_adapter_is_exported_from_apis_package():
    assert exported_fetch_arxiv_papers is fetch_arxiv_papers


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
    cache = ResponseCache()

    with pytest.raises(ValidationError, match=message):
        fetch_arxiv_papers(
            topic,
            start_year,
            end_year,
            limit,
            session=session,
            cache=cache,
        )

    assert session.calls == []


def test_sends_atom_query_with_year_filter_and_limit(tmp_path):
    session = FakeSession([FakeResponse(200, load_fixture())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert ARXIV_ENDPOINT == "https://export.arxiv.org/api/query"
    assert session.calls == [
        {
            "url": ARXIV_ENDPOINT,
            "params": ARXIV_PARAMS,
            "timeout": 10.0,
        }
    ]
    assert len(papers) == 2


def test_parses_atom_fields_into_unified_paper(tmp_path):
    session = FakeSession([FakeResponse(200, load_fixture())])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers[0] == Paper(
        paper_id="arxiv:2401.00001",
        doi=None,
        arxiv_id="2401.00001",
        title="Reliable Microservices",
        year=2024,
        venue=None,
        authors=["Alice Author", "Bob Reviewer"],
        keywords=["cs.se", "cs.dc"],
        abstract="A study of reliable microservices.",
        citation_count=0,
        source=["arxiv"],
        raw={
            "id": "http://arxiv.org/abs/2401.00001v3",
            "title": "Reliable Microservices",
            "summary": "A study of reliable microservices.",
            "authors": [
                {"name": "Alice Author"},
                {"name": "Bob Reviewer"},
            ],
            "published": "2024-02-03T12:30:00Z",
            "categories": ["cs.SE", "cs.DC"],
        },
    )


def test_arxiv_without_doi_uses_versionless_stable_identifier(tmp_path):
    first_xml = """
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>https://arxiv.org/abs/2401.00001v2</id>
        <published>2024-01-01T00:00:00Z</published>
        <title>First title</title>
        <summary>First summary.</summary>
        <author><name>Alice Author</name></author>
        <category term="cs.SE" />
      </entry>
    </feed>
    """
    second_xml = first_xml.replace(
        "2401.00001v2",
        "2401.00001v7",
    ).replace("First title", "Changed title")

    first_papers = fetch_with_fake_session(
        FakeSession([FakeResponse(200, first_xml)]),
        ResponseCache(tmp_path / "first"),
    )
    second_papers = fetch_with_fake_session(
        FakeSession([FakeResponse(200, second_xml)]),
        ResponseCache(tmp_path / "second"),
    )

    assert first_papers[0].doi is None
    assert first_papers[0].paper_id == "arxiv:2401.00001"
    assert second_papers[0].paper_id == first_papers[0].paper_id


def test_filters_entries_to_the_inclusive_year_range(tmp_path):
    session = FakeSession([FakeResponse(200, load_fixture())])
    cache = ResponseCache(tmp_path)

    papers = fetch_arxiv_papers(
        "microservice reliability",
        2019,
        2024,
        5,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert [paper.year for paper in papers] == [2024, 2023, 2019]


def test_limit_is_an_upper_bound_after_year_filtering(tmp_path):
    xml = """
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/1901.00001v1</id>
        <published>2019-01-01T00:00:00Z</published>
        <title>Outside</title>
        <summary>Outside.</summary>
        <author><name>Outside Author</name></author>
        <category term="cs.SE" />
      </entry>
      <entry>
        <id>http://arxiv.org/abs/2401.00002v1</id>
        <published>2024-01-01T00:00:00Z</published>
        <title>Inside</title>
        <summary>Inside.</summary>
        <author><name>Inside Author</name></author>
        <category term="cs.SE" />
      </entry>
    </feed>
    """
    session = FakeSession([FakeResponse(200, xml)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(
        session,
        cache,
        limit=1,
    )

    assert [paper.title for paper in papers] == ["Inside"]


def test_empty_feed_returns_empty_list(tmp_path):
    xml = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
    session = FakeSession([FakeResponse(200, xml)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers == []


def test_empty_feed_is_cached(tmp_path):
    xml = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
    session = FakeSession([FakeResponse(200, xml)])
    cache = ResponseCache(tmp_path)

    fetch_with_fake_session(session, cache)

    assert cache.get(CACHE_KEY) == xml


def test_feed_processing_counts_are_logged_for_traceability(tmp_path, caplog):
    session = FakeSession([FakeResponse(200, load_fixture())])
    cache = ResponseCache(tmp_path)

    with caplog.at_level(logging.INFO, logger="src.apis.arxiv"):
        papers = fetch_with_fake_session(session, cache)

    assert len(papers) == 2
    assert "processed=4 retained=2 filtered=2" in caplog.text


def test_cache_hit_avoids_network_access(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, load_fixture())
    session = FakeSession([])

    papers = fetch_with_fake_session(session, cache)

    assert session.calls == []
    assert len(papers) == 2


def test_force_refresh_bypasses_a_valid_cache_entry(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, load_fixture())
    empty_xml = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
    session = FakeSession([FakeResponse(200, empty_xml)])

    papers = fetch_with_fake_session(
        session,
        cache,
        force_refresh=True,
    )

    assert len(session.calls) == 1
    assert papers == []


def test_empty_response_cache_expires_before_the_default_ttl(tmp_path):
    now = [1000.0]
    cache = ResponseCache(tmp_path, clock=lambda: now[0])
    empty_xml = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
    empty_session = FakeSession([FakeResponse(200, empty_xml)])
    fetch_with_fake_session(empty_session, cache)
    entry = cache.get_entry(CACHE_KEY)
    assert entry is not None
    assert entry.expires_at < 1000.0 + cache.ttl_seconds

    now[0] = entry.expires_at
    replacement_session = FakeSession(
        [FakeResponse(200, load_fixture())]
    )
    papers = fetch_with_fake_session(replacement_session, cache)

    assert len(replacement_session.calls) == 1
    assert len(papers) == 2


@pytest.mark.parametrize(
    ("xml", "message"),
    [
        ("<feed><entry></feed>", "not valid XML"),
        ("<not-a-feed></not-a-feed>", "root must be an Atom feed"),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom">
              <entry>
                <id>http://arxiv.org/abs/2401.00001v1</id>
                <published>2024-01-01T00:00:00Z</published>
                <title>Missing author</title>
                <summary>Summary.</summary>
                <category term="cs.SE" />
              </entry>
            </feed>
            """,
            "has no authors",
        ),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom">
              <entry>
                <id>http://arxiv.org/abs/2401.00001v1</id>
                <published>2024-01-01T00:00:00Z</published>
                <summary>Summary.</summary>
                <author><name>Alice Author</name></author>
                <category term="cs.SE" />
              </entry>
            </feed>
            """,
            "missing title",
        ),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom">
              <entry>
                <id>http://arxiv.org/abs/2401.00001v1</id>
                <published>not-a-date</published>
                <title>Bad date</title>
                <summary>Summary.</summary>
                <author><name>Alice Author</name></author>
                <category term="cs.SE" />
              </entry>
            </feed>
            """,
            "invalid published date",
        ),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom">
              <entry>
                <id>http://arxiv.org/abs/2401.00001v1</id>
                <published>2024-01-01</published>
                <title>Date without time</title>
                <summary>Summary.</summary>
                <author><name>Alice Author</name></author>
              </entry>
            </feed>
            """,
            "invalid published date",
        ),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom">
              <entry>
                <id>http://arxiv.org/abs/2401.00001v1</id>
                <published>2024-01-01T00:00:00</published>
                <title>Date without timezone</title>
                <summary>Summary.</summary>
                <author><name>Alice Author</name></author>
              </entry>
            </feed>
            """,
            "invalid published date",
        ),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom">
              <entry>
                <id>http://arxiv.org/abs/2401.00001v1</id>
                <published>2024-W01-1T00:00:00Z</published>
                <title>ISO week date</title>
                <summary>Summary.</summary>
                <author><name>Alice Author</name></author>
              </entry>
            </feed>
            """,
            "invalid published date",
        ),
    ],
)
def test_malformed_xml_or_entry_is_not_cached_and_can_retry(
    xml,
    message,
    tmp_path,
):
    failing_session = FakeSession([FakeResponse(200, xml)])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match=message):
        fetch_with_fake_session(failing_session, cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, load_fixture())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 2


@pytest.mark.parametrize(
    ("identifier", "message"),
    [
        ("not-an-arxiv-id", "invalid arXiv id"),
        ("https://example.com/abs/2401.00001v1", "invalid arXiv id"),
        ("https://arxiv.org/pdf/2401.00001v1", "invalid arXiv id"),
    ],
)
def test_malformed_arxiv_id_is_not_cached_and_can_retry(
    identifier,
    message,
    tmp_path,
):
    xml = f"""
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>{identifier}</id>
        <published>2024-01-01T00:00:00Z</published>
        <title>Malformed identifier</title>
        <summary>Summary.</summary>
        <author><name>Alice Author</name></author>
      </entry>
    </feed>
    """
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match=message):
        fetch_with_fake_session(
            FakeSession([FakeResponse(200, xml)]),
            cache,
        )

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, load_fixture())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 2


@pytest.mark.parametrize(
    "identifier",
    [
        "2401.00001",
        "2401.00001v2",
        "hep-th/9901001",
        "hep-th/9901001v3",
        "https://arxiv.org/abs/2401.00001v4",
        "http://export.arxiv.org/abs/math.GT/0309136v2",
    ],
)
def test_accepts_modern_legacy_and_arxiv_url_identifiers(
    identifier,
    tmp_path,
):
    xml = f"""
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>{identifier}</id>
        <published>2024-01-01T00:00:00Z</published>
        <title>Valid identifier</title>
        <summary>Summary.</summary>
        <author><name>Alice Author</name></author>
      </entry>
    </feed>
    """
    session = FakeSession([FakeResponse(200, xml)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert len(papers) == 1
    assert papers[0].doi is None
    assert papers[0].paper_id.startswith("arxiv:")


@pytest.mark.parametrize(
    ("xml", "message"),
    [
        ("<feed></feed>", "root must be an Atom feed"),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom"
                  xmlns:other="https://example.com/other">
              <other:entry>
                <other:id>2401.00001</other:id>
                <other:title>Wrong namespace</other:title>
              </other:entry>
            </feed>
            """,
            "entry must use the Atom namespace",
        ),
        (
            """
            <feed xmlns="http://www.w3.org/2005/Atom"
                  xmlns:other="https://example.com/other">
              <entry>
                <id>2401.00001</id>
                <published>2024-01-01T00:00:00Z</published>
                <other:title>Wrong namespace</other:title>
                <author><name>Alice Author</name></author>
              </entry>
            </feed>
            """,
            "missing title",
        ),
    ],
)
def test_atom_namespace_is_required_and_invalid_feed_is_not_cached(
    xml,
    message,
    tmp_path,
):
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match=message):
        fetch_with_fake_session(
            FakeSession([FakeResponse(200, xml)]),
            cache,
        )

    assert cache.get(CACHE_KEY) is None


def test_prepopulated_invalid_xml_cache_is_removed_and_refetched(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, "<feed><entry></feed>")

    with pytest.raises(SerializationError, match="not valid XML"):
        fetch_with_fake_session(FakeSession([]), cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, load_fixture())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 2


def test_non_text_cached_payload_is_removed_and_refetched(tmp_path):
    cache = ResponseCache(tmp_path)
    cache.set(CACHE_KEY, {"feed": "not XML text"})

    with pytest.raises(SerializationError, match="must be XML text"):
        fetch_with_fake_session(FakeSession([]), cache)

    assert cache.get(CACHE_KEY) is None

    valid_session = FakeSession([FakeResponse(200, load_fixture())])
    papers = fetch_with_fake_session(valid_session, cache)

    assert len(valid_session.calls) == 1
    assert len(papers) == 2


def test_blank_http_body_is_not_cached(tmp_path):
    session = FakeSession([FakeResponse(200, "   ")])
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match="not valid XML text"):
        fetch_with_fake_session(session, cache)

    assert cache.get(CACHE_KEY) is None


def test_extracts_arxiv_doi_and_journal_reference_when_present(tmp_path):
    xml = """
    <feed xmlns="http://www.w3.org/2005/Atom"
          xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>http://arxiv.org/abs/2401.00001v1</id>
        <published>2024-01-01T00:00:00Z</published>
        <title>Published preprint</title>
        <summary>Summary.</summary>
        <author><name>Alice Author</name></author>
        <category term="cs.SE" />
        <arxiv:doi>10.1234/ARXIV.EXAMPLE</arxiv:doi>
        <arxiv:journal_ref>Journal of Tests</arxiv:journal_ref>
      </entry>
    </feed>
    """
    session = FakeSession([FakeResponse(200, xml)])
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(session, cache)

    assert papers[0].doi == "10.1234/arxiv.example"
    assert papers[0].paper_id == "arxiv:10.1234/arxiv.example"
    assert papers[0].venue == "Journal of Tests"


@pytest.mark.parametrize(
    ("option", "value", "message"),
    [
        ("max_retries", -1, "max_retries must be a non-negative integer"),
        ("max_retries", True, "max_retries must be a non-negative integer"),
        ("timeout", True, "timeout must be a positive number"),
        ("timeout", 0, "timeout must be a positive number"),
        ("retry_delay", True, "retry_delay must be a non-negative number"),
        ("retry_delay", -1, "retry_delay must be a non-negative number"),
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
        fetch_arxiv_papers(
            "microservice reliability",
            2020,
            2024,
            5,
            session=session,
            cache=cache,
            **{option: value},
        )

    assert session.calls == []


@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_retries_rate_limit_and_server_errors_before_success(
    status_code,
    tmp_path,
):
    session = FakeSession(
        [
            FakeResponse(status_code, "temporary failure"),
            FakeResponse(200, load_fixture()),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(
        session,
        cache,
        max_retries=1,
    )

    assert len(session.calls) == 2
    assert len(papers) == 2


def test_retries_timeouts_before_success(tmp_path):
    session = FakeSession(
        [
            requests.exceptions.Timeout("connection timed out"),
            FakeResponse(200, load_fixture()),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_with_fake_session(
        session,
        cache,
        max_retries=1,
    )

    assert len(session.calls) == 2
    assert len(papers) == 2


@pytest.mark.parametrize(
    ("status_code", "expected_error", "message"),
    [
        (429, RateLimitError, "rate limit persisted"),
        (500, ApiRequestError, "server error persisted"),
    ],
)
def test_final_rate_limit_and_server_failures_are_bounded_and_not_cached(
    status_code,
    expected_error,
    message,
    tmp_path,
):
    session = FakeSession(
        [
            FakeResponse(status_code, "failed"),
            FakeResponse(status_code, "failed"),
            FakeResponse(status_code, "failed"),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(expected_error, match=message):
        fetch_with_fake_session(
            session,
            cache,
            max_retries=2,
        )

    assert len(session.calls) == 3
    assert list(tmp_path.iterdir()) == []


def test_final_timeout_failure_is_clear_bounded_and_not_cached(tmp_path):
    timeout = requests.exceptions.Timeout("connection timed out")
    session = FakeSession([timeout, timeout, timeout])
    cache = ResponseCache(tmp_path)

    with pytest.raises(ApiTimeoutError, match="timed out"):
        fetch_with_fake_session(
            session,
            cache,
            max_retries=2,
        )

    assert len(session.calls) == 3
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("status_code", [400, 404])
def test_non_retryable_client_errors_do_not_retry(status_code, tmp_path):
    session = FakeSession([FakeResponse(status_code, "rejected")])
    cache = ResponseCache(tmp_path)

    with pytest.raises(ApiRequestError, match=str(status_code)):
        fetch_with_fake_session(
            session,
            cache,
            max_retries=2,
        )

    assert len(session.calls) == 1
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("retry_after", "expected_delay"),
    [
        ("3", 3.0),
        ("999", 60.0),
        ("Wed, 21 Oct 2099 07:28:00 GMT", 60.0),
        ("Wed, 21 Oct 2015 07:28:00 GMT", 0.0),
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
            FakeResponse(429, "try again", headers),
            FakeResponse(200, load_fixture()),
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

    assert len(papers) == 2
    assert delays == [expected_delay]
