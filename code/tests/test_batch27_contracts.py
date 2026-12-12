from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
import requests

import src.apis.openalex as openalex_module
from src.apis.aggregator import fetch_papers
from src.models import Paper
from src.utils.cache import ResponseCache
from src.utils.errors import ApiRequestError, RateLimitError
from web.app import API_VERSION, create_app
from web.job_models import safe_exception_message
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest


class FakeResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.headers: dict[str, str] = {}

    def json(self):
        return self._payload


class HeaderRecordingSession:
    def __init__(self, payload: dict):
        self.headers: dict[str, str] = {}
        self.calls: list[dict] = []
        self._response = FakeResponse(200, payload)

    def get(self, url, params=None, timeout=None):
        self.calls.append(
            {
                "url": url,
                "params": dict(params or {}),
                "headers": dict(self.headers),
                "timeout": timeout,
            }
        )
        return self._response


def _openalex_payload() -> dict:
    return {
        "results": [
            {
                "id": "https://openalex.org/W27",
                "doi": "https://doi.org/10.1000/batch27",
                "title": "Reliable software testing",
                "publication_year": 2025,
                "primary_location": {
                    "source": {"display_name": "Testing Journal"}
                },
                "authorships": [
                    {"author": {"display_name": "Alice Tester"}}
                ],
                "keywords": [{"keyword": "software testing"}],
                "abstract_inverted_index": {"Testing": [0]},
                "cited_by_count": 5,
            }
        ],
        "meta": {},
    }


def _paper(paper_id: str, source: str) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=f"Reliable {source} testing",
        year=2025,
        venue="Testing Journal",
        authors=["Alice Tester"],
        keywords=["software testing"],
        abstract="Reliable software testing.",
        citation_count=3,
        source=[source],
        raw={"id": paper_id},
    )


def _wait_for_job(manager: JobManager, job_id: str):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        job = manager.get_job(job_id)
        if job.is_terminal:
            return job
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def test_batch27_api_and_frontend_versions_are_aligned():
    package = (
        Path(__file__).resolve().parents[1]
        / "frontend"
        / "package.json"
    ).read_text(encoding="utf-8")

    assert API_VERSION == "batch-28"
    assert '"version": "0.28.0"' in package


def test_openalex_uses_polite_pool_mailto_and_stable_user_agent(
    monkeypatch,
    tmp_path,
):
    mailto = "polite-pool@example.test"
    monkeypatch.setenv("OPENALEX_MAILTO", mailto)
    session = HeaderRecordingSession(_openalex_payload())

    papers = openalex_module.fetch_openalex_papers(
        "software testing",
        2021,
        2026,
        5,
        session=session,
        cache=ResponseCache(tmp_path),
        max_retries=0,
    )

    assert len(papers) == 1
    assert session.calls[0]["params"]["mailto"] == mailto
    user_agent = session.calls[0]["headers"].get("User-Agent", "")
    assert user_agent.startswith("Wenmai-Research-Atlas/")
    assert "github.com/jeglag123/graduate" in user_agent


def test_openalex_capabilities_expose_only_configuration_state(
    monkeypatch,
    tmp_path,
):
    mailto = "private-contact@example.test"
    monkeypatch.setenv("OPENALEX_MAILTO", mailto)
    capabilities = getattr(
        openalex_module,
        "openalex_capabilities",
        lambda: {},
    )()

    assert capabilities["openalex_mailto_configured"] is True
    assert mailto not in repr(capabilities)

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(),
    )
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=tmp_path / "static",
        )
    )
    try:
        response = client.get("/api/capabilities")

        assert response.status_code == 200
        assert response.json()["openalex_mailto_configured"] is True
        assert mailto not in response.text
    finally:
        manager.shutdown()


def test_openalex_mailto_is_redacted_from_job_errors(monkeypatch):
    mailto = "redaction-contact@example.test"
    monkeypatch.setenv("OPENALEX_MAILTO", mailto)
    error = RuntimeError(
        "GET https://api.openalex.org/works"
        f"?search=testing&mailto={mailto} timed out"
    )

    message = safe_exception_message(error)

    assert mailto not in message
    assert "[已隐藏]" in message


def test_openalex_transport_error_does_not_echo_mailto(
    monkeypatch,
    tmp_path,
):
    mailto = "transport-secret@example.test"
    monkeypatch.setenv("OPENALEX_MAILTO", mailto)

    class FailingSession:
        headers: dict[str, str] = {}

        def get(self, url, params=None, timeout=None):
            raise requests.exceptions.ConnectionError(
                f"failed GET {url}?mailto={mailto}"
            )

    with pytest.raises(ApiRequestError) as caught:
        openalex_module.fetch_openalex_papers(
            "software testing",
            2021,
            2026,
            5,
            session=FailingSession(),
            cache=ResponseCache(tmp_path),
            max_retries=0,
            timeout=1,
        )

    assert mailto not in str(caught.value)


def test_aggregator_marks_final_rate_limit_as_structured_retryable(
    tmp_path,
):
    def successful_fetcher(*_args, **_kwargs):
        return [_paper("crossref-paper", "crossref")]

    def rate_limited_fetcher(*_args, **_kwargs):
        raise RateLimitError("OpenAlex rate limit persisted after 2 attempts")

    result = fetch_papers(
        "software testing",
        2021,
        2026,
        ["crossref", "openalex"],
        5,
        fetchers={
            "crossref": successful_fetcher,
            "openalex": rate_limited_fetcher,
        },
    )

    limited = next(
        source
        for source in result.source_results
        if source.source == "openalex"
    )
    assert limited.status == "failed"
    assert limited.error_code == "rate_limited"
    assert limited.retryable is True
    assert result.partial_failure is True


def test_all_rate_limited_sources_keep_job_level_rate_limit_code(tmp_path):
    def rate_limited_fetcher(*_args, **_kwargs):
        raise RateLimitError("rate limit persisted after 2 attempts")

    sources = ["openalex", "semantic_scholar"]
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        retention_days=None,
        runner=PipelineRunner(
            fetchers={
                source: rate_limited_fetcher
                for source in sources
            },
            source_start_interval_seconds=0,
        ),
    )
    created = manager.create_search(
        SearchRequest(
            topic="software testing",
            start_year=2021,
            end_year=2026,
            sources=sources,
            limit_per_source=5,
            timeout_seconds=2,
        )
    )
    try:
        job = _wait_for_job(manager, created.job_id)

        assert job.status == "failed"
        assert job.errors[-1]["code"] == "rate_limited"
        assert "限流" in job.errors[-1]["message"]
        assert all(
            source.error_code == "rate_limited"
            and source.retryable is True
            for source in job.sources
        )
    finally:
        manager.shutdown()


def test_pipeline_runner_staggers_source_start_times(tmp_path):
    starts: list[tuple[str, float]] = []

    def fetcher(source: str):
        def run(*_args, **_kwargs):
            starts.append((source, time.perf_counter()))
            return []

        return run

    sources = [
        "crossref",
        "openalex",
        "semantic_scholar",
        "arxiv",
    ]
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        retention_days=None,
        runner=PipelineRunner(
            fetchers={source: fetcher(source) for source in sources},
            source_start_interval_seconds=0.06,
        ),
    )
    created = manager.create_search(
        SearchRequest(
            topic="software testing",
            start_year=2021,
            end_year=2026,
            sources=sources,
            limit_per_source=5,
            timeout_seconds=2,
        )
    )
    try:
        job = _wait_for_job(manager, created.job_id)

        assert job.status == "completed"
        assert [source for source, _started in starts] == sources
        gaps = [
            right - left
            for (_, left), (_, right) in zip(starts, starts[1:])
        ]
        assert all(gap >= 0.04 for gap in gaps)
        assert starts[-1][1] - starts[0][1] < 0.8
    finally:
        manager.shutdown()
