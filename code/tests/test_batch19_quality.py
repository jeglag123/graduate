from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import src.apis.semantic_scholar as semantic_scholar_module
from src.apis import fetch_papers, fetch_semantic_scholar_papers
from src.models import Paper
from src.processing.deduplicate import deduplicate_papers
from src.processing.quality import apply_quality_gate
from src.utils.cache import ResponseCache
from src.utils.errors import RateLimitError
from web.app import create_app
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest
from web.serializers import normalize_result_payload


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def research_paper(index: int) -> Paper:
    return Paper(
        paper_id=f"research-{index:02d}",
        doi=f"10.1000/research-{index:02d}",
        title=f"Reliable systems research contribution {index:02d}",
        year=2024,
        venue="Journal of Reliable Systems",
        authors=[f"Researcher {index:02d}"],
        keywords=["reliability", "testing"],
        abstract="A peer-reviewed study of reliable computer systems.",
        citation_count=index,
        source=["crossref"],
        raw={"title": f"Reliable systems research contribution {index:02d}"},
    )


def ieee_front_matter(index: int) -> Paper:
    return Paper(
        paper_id=f"ieee-front-{index:02d}",
        doi=f"10.1109/front-{index:02d}",
        title="IEEE Computer Society",
        year=2021 + index % 4,
        venue="Computer",
        authors=[],
        keywords=[],
        abstract=None,
        citation_count=0,
        source=["crossref"],
        raw={
            "title": ["IEEE Computer Society"],
            "publisher": "Institute of Electrical and Electronics Engineers (IEEE)",
            "container-title": ["Computer"],
        },
    )


def isbn_page() -> Paper:
    return Paper(
        paper_id="isbn-page",
        doi=None,
        title=(
            "26th International Computer Conference, "
            "Computer Society of Iran [ISBN]"
        ),
        year=2021,
        venue="2021 26th International Computer Conference (CSICC)",
        authors=[],
        keywords=[],
        abstract=None,
        citation_count=0,
        source=["crossref"],
        raw={"title": ["Computer Society of Iran [ISBN]"]},
    )


def missing_author_research_paper() -> Paper:
    return Paper(
        paper_id="missing-author-research",
        doi="10.1000/missing-author",
        title="Computers and Artificial Intelligence",
        year=2022,
        venue="WORLD SCIENTIFIC eBooks",
        authors=[],
        keywords=["computers", "artificial intelligence"],
        abstract=None,
        citation_count=138,
        source=["openalex"],
        raw={
            "title": ["Computers and Artificial Intelligence"],
            "cited_by_count": 138,
        },
    )


def computer_sample() -> list[Paper]:
    return [
        *(ieee_front_matter(index) for index in range(19)),
        isbn_page(),
        *(research_paper(index) for index in range(39)),
        missing_author_research_paper(),
    ]


def test_default_quality_gate_filters_ieee_front_matter_and_keeps_real_research():
    sample = computer_sample()

    result = fetch_papers(
        "computer",
        2021,
        2024,
        ["crossref"],
        limit_per_source=60,
        fetchers={"crossref": lambda *_args, **_kwargs: sample},
    )

    assert len(result.papers) == 40
    assert result.quality_report.total_fetched_count == 60
    assert result.quality_report.total_retained_count == 40
    assert result.quality_report.total_filtered_count == 20
    assert result.quality_report.reason_counts[
        "ieee_computer_society_front_matter"
    ] == 19
    assert result.quality_report.reason_counts["isbn_page"] == 1
    source_report = result.quality_report.sources[0]
    assert source_report.source == "crossref"
    assert source_report.fetched_count == 60
    assert source_report.retained_count == 40
    assert source_report.filtered_count == 20
    assert all(
        paper.title != "IEEE Computer Society"
        for paper in result.papers
    )
    retained_missing_author = next(
        paper
        for paper in result.papers
        if paper.paper_id == "missing-author-research"
    )
    assert retained_missing_author.authors_available is False
    assert retained_missing_author.metadata_completeness["authors"] is False
    assert "authors_missing" in retained_missing_author.quality_flags
    assert "metadata_incomplete" in retained_missing_author.quality_flags


def test_include_low_quality_keeps_front_matter_for_future_review_ui():
    sample = computer_sample()

    result = fetch_papers(
        "computer",
        2021,
        2024,
        ["crossref"],
        limit_per_source=60,
        fetchers={"crossref": lambda *_args, **_kwargs: sample},
        include_low_quality=True,
    )

    assert len(result.papers) == 60
    assert result.quality_report.total_filtered_count == 0
    assert result.quality_report.include_low_quality is True


def test_ieee_front_matter_is_filtered_without_private_raw_payload():
    paper = Paper(
        paper_id="crossref:ieee-public",
        doi="10.1109/public",
        title="IEEE Computer Society",
        year=2022,
        venue="Computer",
        authors=[],
        keywords=[],
        abstract=None,
        citation_count=0,
        source=["crossref"],
        raw={},
    )

    result = apply_quality_gate([paper])

    assert result.papers == []
    assert result.reason_counts == {
        "ieee_computer_society_front_matter": 1
    }


def test_deduplication_recovers_authors_from_all_source_records_without_fake_names():
    crossref_raw = {
        "title": ["Shared reliable systems paper"],
        "publisher": "IEEE Computer Society",
        "container-title": ["Computer"],
        "author": [{"given": "Alice", "family": "Smith"}],
    }
    openalex_raw = {
        "title": "Shared reliable systems paper",
        "primary_location": {"source": {"display_name": "Computer"}},
        "authorships": [
            {"author": {"display_name": "Bob Jones"}}
        ],
    }
    records = [
        Paper(
            paper_id="crossref:shared",
            doi="10.1000/shared",
            title="Shared reliable systems paper",
            year=2024,
            venue="Computer",
            authors=[],
            keywords=["reliability"],
            abstract="A shared paper.",
            citation_count=8,
            source=["crossref"],
            raw=crossref_raw,
            source_records=[
                {
                    "paper_id": "crossref:shared",
                    "source": "crossref",
                    "raw": crossref_raw,
                }
            ],
        ),
        Paper(
            paper_id="openalex:shared",
            doi="10.1000/shared",
            title="Shared reliable systems paper",
            year=2024,
            venue="Computer",
            authors=[],
            keywords=["reliability"],
            abstract="A shared paper.",
            citation_count=8,
            source=["openalex"],
            raw=openalex_raw,
            source_records=[
                {
                    "paper_id": "openalex:shared",
                    "source": "openalex",
                    "raw": openalex_raw,
                    "authors": ["Carol Lee"],
                }
            ],
        ),
    ]

    merged = deduplicate_papers(records).unique_papers[0]

    assert set(merged.authors) == {"Alice Smith", "Bob Jones", "Carol Lee"}
    assert "IEEE Computer Society" not in merged.authors
    assert "Computer" not in merged.authors
    assert "crossref" not in merged.authors
    assert merged.authors_available is True
    assert merged.metadata_completeness["authors"] is True
    assert "authors_missing" not in merged.quality_flags


def test_source_results_include_perf_counter_timing_and_retryable_failures():
    paper = research_paper(1)

    def slow_fetcher(*_args, **_kwargs):
        time.sleep(0.01)
        return [paper]

    successful = fetch_papers(
        "computer",
        2021,
        2024,
        ["crossref"],
        1,
        fetchers={"crossref": slow_fetcher},
    )
    success_source = successful.source_results[0]
    assert success_source.elapsed_ms >= 5
    assert success_source.retryable is False
    assert successful.quality_report.sources[0].elapsed_ms >= 5

    def rate_limited_fetcher(*_args, **_kwargs):
        time.sleep(0.005)
        raise RateLimitError("rate limit persisted")

    failed = fetch_papers(
        "computer",
        2021,
        2024,
        ["semantic_scholar"],
        1,
        fetchers={"semantic_scholar": rate_limited_fetcher},
    )
    failed_source = failed.source_results[0]
    assert failed_source.status == "failed"
    assert failed_source.retryable is True
    assert failed_source.elapsed_ms > 0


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
        self.calls.append((url, dict(params or {}), dict(headers or {})))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_semantic_scholar_default_429_policy_retries_exactly_once(tmp_path):
    session = FakeSession(
        [
            FakeResponse(429, {"message": "limited"}),
            FakeResponse(429, {"message": "limited"}),
            FakeResponse(429, {"message": "limited"}),
        ]
    )

    with pytest.raises(RateLimitError):
        fetch_semantic_scholar_papers(
            "reliable systems",
            2020,
            2024,
            1,
            session=session,
            cache=ResponseCache(tmp_path),
            retry_delay=0.001,
            sleep=lambda _seconds: None,
        )

    assert len(session.calls) == 2


def test_semantic_scholar_429_fallback_backoff_includes_jitter(
    monkeypatch,
    tmp_path,
):
    delays = []
    session = FakeSession(
        [
            FakeResponse(429, {"message": "limited"}),
            FakeResponse(
                200,
                {"total": 0, "offset": 0, "next": None, "data": []},
            ),
        ]
    )
    monkeypatch.setattr(
        semantic_scholar_module.random,
        "uniform",
        lambda _low, _high: 1.25,
    )

    fetch_semantic_scholar_papers(
        "reliable systems",
        2020,
        2024,
        1,
        session=session,
        cache=ResponseCache(tmp_path),
        retry_delay=0.01,
        sleep=delays.append,
    )

    assert delays == pytest.approx([0.0125])


def test_capabilities_reports_semantic_scholar_key_state_without_secret(
    monkeypatch,
    tmp_path,
):
    monkeypatch.delenv("S2_API_KEY", raising=False)
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={},
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )
    client = TestClient(
        create_app(job_manager=manager, static_dir=tmp_path / "static")
    )
    try:
        anonymous = client.get("/api/capabilities")
        assert anonymous.status_code == 200
        anonymous_payload = anonymous.json()
        assert anonymous_payload["semantic_scholar_key_configured"] is False
        assert anonymous_payload["recommended_limit"] == 20
        assert anonymous_payload["anonymous_rate_limit_notice"]
        assert set(anonymous_payload) == {
            "openalex_mailto_configured",
            "semantic_scholar_key_configured",
            "recommended_limit",
            "anonymous_rate_limit_notice",
            "sources",
        }
        assert anonymous_payload["sources"] == []

        secret = "s2-super-secret-value"
        monkeypatch.setenv("S2_API_KEY", secret)
        configured = client.get("/api/capabilities")
        assert configured.status_code == 200
        assert configured.json()["semantic_scholar_key_configured"] is True
        assert configured.json()["recommended_limit"] == 100
        assert secret not in configured.text
    finally:
        manager.shutdown()


def test_result_contract_exposes_quality_and_source_reliability(tmp_path):
    sample = [
        ieee_front_matter(0),
        research_paper(1),
    ]
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": lambda *_args, **_kwargs: sample,
            },
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )
    client = TestClient(
        create_app(job_manager=manager, static_dir=tmp_path / "static")
    )
    try:
        created = client.post(
            "/api/search",
            json={
                "topic": "computer",
                "start_year": 2021,
                "end_year": 2024,
                "sources": ["crossref"],
                "limit_per_source": 2,
                "timeout_seconds": 2,
            },
        )
        assert created.status_code == 202
        job_id = created.json()["job_id"]
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            status = client.get(f"/api/jobs/{job_id}").json()
            if status["status"] in {
                "completed",
                "partial",
                "failed",
                "timed_out",
            }:
                break
            time.sleep(0.01)
        assert status["status"] == "completed"
        source_progress = status["sources"][0]
        assert source_progress["fetched_count"] == 2
        assert source_progress["quality_retained_count"] == 1
        assert source_progress["deduplicated_count"] == 1
        assert source_progress["filtered_count"] == 1
        assert source_progress["elapsed_ms"] > 0
        assert source_progress["retryable"] is False

        result_response = client.get(f"/api/jobs/{job_id}/result")
        assert result_response.status_code == 200
        result = result_response.json()
        assert result["quality_report"]["total_filtered_count"] == 1
        assert result["quality_report"]["sources"][0]["filtered_count"] == 1
        assert result["sources"][0]["elapsed_ms"] > 0
        assert result["papers"][0]["authors_available"] is True
        assert result["papers"][0]["metadata_completeness"]["authors"] is True
    finally:
        manager.shutdown()


def test_web_runner_allows_semantic_scholar_one_retry(tmp_path):
    calls: dict[str, float] = {}

    def semantic_scholar_fetcher(
        *_args,
        max_retries: int = 0,
        retry_delay: float = 0,
        **_kwargs,
    ):
        calls["max_retries"] = max_retries
        calls["retry_delay"] = retry_delay
        return [research_paper(1)]

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={"semantic_scholar": semantic_scholar_fetcher},
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )
    try:
        created = manager.create_search(
            SearchRequest(
                topic="computer",
                start_year=2021,
                end_year=2024,
                sources=["semantic_scholar"],
                limit_per_source=1,
                timeout_seconds=2,
            )
        )
        job = manager.wait(created.job_id, timeout=3)
        assert job.status == "completed"
        assert calls["max_retries"] == 1
        assert calls["retry_delay"] > 0
    finally:
        manager.shutdown()


def test_legacy_result_payload_receives_quality_defaults():
    legacy = {
        "job_id": "legacy",
        "status": "completed",
        "papers": [
            {
                "paper_id": "paper-1",
                "doi": None,
                "title": "Computers and Artificial Intelligence",
                "year": 2022,
                "venue": "WORLD SCIENTIFIC eBooks",
                "authors": [],
                "keywords": ["artificial intelligence"],
                "abstract": None,
                "citation_count": 138,
                "source": ["openalex"],
                "merged_paper_ids": [],
            }
        ],
        "keywords": [],
        "summary": {"unique_count": 1},
        "sources": [
            {
                "source": "openalex",
                "status": "success",
                "paper_count": 1,
                "error": None,
            }
        ],
        "limits": {"papers": 500, "keywords": 200},
    }

    normalized = normalize_result_payload(legacy)

    assert normalized["quality_report"]["total_filtered_count"] == 0
    assert normalized["papers"][0]["authors_available"] is False
    assert normalized["papers"][0]["metadata_completeness"]["authors"] is False
    assert normalized["sources"][0]["filtered_count"] == 0
    assert normalized["sources"][0]["retryable"] is False
