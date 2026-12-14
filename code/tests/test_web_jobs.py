from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest
import requests

from src.apis import SourceFetchResult, fetch_openalex_papers
from src.models import Paper
from src.utils.cache import ResponseCache
from src.utils.errors import ApiTimeoutError, RateLimitError
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def make_paper(
    paper_id: str,
    *,
    year: int = 2024,
    title: str = "Reliable service paper",
    authors: list[str] | None = None,
    venue: str = "Journal of Reliable Systems",
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=title,
        year=year,
        venue=venue,
        authors=["Alice Chen"] if authors is None else authors,
        keywords=["reliability", "testing"],
        abstract="Reliable service testing.",
        citation_count=3,
        source=["crossref"],
        raw={"id": paper_id},
    )


def successful_fetcher(*_args, **_kwargs):
    return [
        make_paper("paper-1", year=2023),
        make_paper("paper-2", year=2024, title="Paper 2 reliability"),
        make_paper(
            "paper-3",
            year=2024,
            title="Paper 3 reliability",
            authors=["Bob Diaz"],
        ),
    ]


def failing_fetcher(*_args, **_kwargs):
    raise RuntimeError("source unavailable")


def restricted_network_fetcher(*_args, **_kwargs):
    raise RuntimeError(
        "HTTPSConnectionPool(host='api.crossref.org', port=443): "
        "[WinError 10013] 以一种访问权限不允许的方式做了一个访问套接字的尝试。"
    )


def api_timeout_fetcher(*_args, **_kwargs):
    raise ApiTimeoutError("upstream request timed out after 1 attempt")


def rate_limit_fetcher(*_args, **_kwargs):
    raise RateLimitError("rate limit persisted after 1 attempt")


def build_manager(tmp_path: Path, fetchers: dict, **kwargs) -> JobManager:
    return JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers=fetchers,
            demo_fixture_dir=FIXTURE_DIR,
        ),
        **kwargs,
    )


def wait_for_job(manager: JobManager, job_id: str, timeout: float = 3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = manager.get_job(job_id)
        if job.is_terminal:
            return job
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} did not finish")


def test_search_runs_in_background_and_records_per_source_progress(tmp_path):
    manager = build_manager(
        tmp_path,
        {
            "crossref": successful_fetcher,
            "openalex": successful_fetcher,
        },
    )
    request = SearchRequest(
        topic="reliable services",
        start_year=2023,
        end_year=2024,
        sources=["crossref", "openalex"],
        limit_per_source=3,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    assert created.status == "queued"
    assert created.job_id

    job = wait_for_job(manager, created.job_id)

    assert job.status == "completed"
    assert job.progress == 100
    assert {source.source for source in job.sources} == {
        "crossref",
        "openalex",
    }
    assert all(source.status == "success" for source in job.sources)
    assert all(source.elapsed_seconds >= 0 for source in job.sources)
    assert all(source.paper_count == 3 for source in job.sources)
    assert job.started_at is not None
    assert job.finished_at is not None
    assert job.duration_seconds is not None
    assert manager.get_result(job.job_id)["summary"]["unique_count"] == 3
    manager.shutdown()


def test_partial_failure_is_reported_and_result_remains_available(tmp_path):
    manager = build_manager(
        tmp_path,
        {
            "crossref": successful_fetcher,
            "openalex": failing_fetcher,
        },
    )
    request = SearchRequest(
        topic="partial failure",
        start_year=2023,
        end_year=2024,
        sources=["crossref", "openalex"],
        limit_per_source=3,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id)

    assert job.status == "partial"
    statuses = {source.source: source.status for source in job.sources}
    assert statuses == {"crossref": "success", "openalex": "failed"}
    failed = next(source for source in job.sources if source.source == "openalex")
    assert "source unavailable" in (failed.error or "")
    result = manager.get_result(job.job_id)
    assert result["sources"][1]["status"] == "failed"
    assert result["summary"]["unique_count"] == 3
    manager.shutdown()


def test_all_sources_failed_marks_job_failed_without_a_result(tmp_path):
    manager = build_manager(
        tmp_path,
        {
            "crossref": failing_fetcher,
            "openalex": failing_fetcher,
        },
    )
    request = SearchRequest(
        topic="all failure",
        start_year=2023,
        end_year=2024,
        sources=["crossref", "openalex"],
        limit_per_source=2,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id)

    assert job.status == "failed"
    assert job.errors[-1]["message"] == "全部数据来源请求失败，未生成分析结果"
    assert all(source.status == "failed" for source in job.sources)
    assert manager.get_result(job.job_id) is None
    manager.shutdown()


def test_restricted_network_failure_is_structured_and_user_safe(tmp_path):
    manager = build_manager(
        tmp_path,
        {"crossref": restricted_network_fetcher},
    )
    request = SearchRequest(
        topic="restricted network",
        start_year=2024,
        end_year=2024,
        sources=["crossref"],
        limit_per_source=1,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id)

    assert job.status == "failed"
    assert job.errors[-1]["code"] == "network_restricted"
    assert "WinError" not in job.errors[-1]["message"]
    source = job.sources[0].to_dict()
    assert source["error_code"] == "network_restricted"
    assert "WinError" not in (source["error"] or "")
    manager.shutdown()


def test_all_sources_api_timeout_marks_job_timed_out(tmp_path):
    manager = build_manager(
        tmp_path,
        {"crossref": api_timeout_fetcher},
    )
    request = SearchRequest(
        topic="upstream timeout",
        start_year=2024,
        end_year=2024,
        sources=["crossref"],
        limit_per_source=1,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id)

    assert job.status == "timed_out"
    assert job.sources[0].status == "timed_out"
    source = job.sources[0].to_dict()
    assert source["error_code"] == "api_timeout"
    assert manager.get_result(job.job_id) is None
    manager.shutdown()


def test_mixed_all_source_failures_keep_neutral_top_level_error(tmp_path):
    manager = build_manager(
        tmp_path,
        {
            "crossref": restricted_network_fetcher,
            "openalex": rate_limit_fetcher,
        },
    )
    request = SearchRequest(
        topic="mixed failure",
        start_year=2024,
        end_year=2024,
        sources=["crossref", "openalex"],
        limit_per_source=1,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id)

    assert job.status == "failed"
    assert job.errors[-1]["code"] == "job_failed"
    assert {
        source.source: source.error_code
        for source in job.sources
    } == {
        "crossref": "network_restricted",
        "openalex": "rate_limited",
    }
    manager.shutdown()


def test_openalex_restricted_network_error_keeps_classification_and_redacts_mailto(
    tmp_path,
    monkeypatch,
):
    secret = "private-contact@example.test"
    monkeypatch.setenv("OPENALEX_MAILTO", secret)

    class FailingSession(requests.Session):
        def get(self, url, *, params=None, timeout=None):
            raise requests.ConnectionError(
                f"connection blocked for {url}?mailto={secret} "
                "[WinError 10013] 以一种访问权限不允许的方式做了一个"
                "访问套接字的尝试。"
            )

    def openalex_fetcher(
        topic,
        start_year,
        end_year,
        limit,
        **kwargs,
    ):
        return fetch_openalex_papers(
            topic,
            start_year,
            end_year,
            limit,
            session=FailingSession(),
            cache=ResponseCache(tmp_path / "openalex-cache"),
            **kwargs,
        )

    manager = build_manager(
        tmp_path,
        {"openalex": openalex_fetcher},
    )
    request = SearchRequest(
        topic="restricted openalex",
        start_year=2024,
        end_year=2024,
        sources=["openalex"],
        limit_per_source=1,
        timeout_seconds=2,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id)

    assert job.status == "failed"
    assert job.errors[-1]["code"] == "network_restricted"
    assert secret not in job.errors[-1]["message"]
    source = job.sources[0].to_dict()
    assert source["error_code"] == "network_restricted"
    assert secret not in (source["error"] or "")
    manager.shutdown()


def test_cancel_wins_over_a_late_runner_result(tmp_path):
    started = threading.Event()
    release = threading.Event()

    def blocking_fetcher(*_args, **_kwargs):
        started.set()
        release.wait(timeout=2)
        return [make_paper("late-paper")]

    manager = build_manager(
        tmp_path,
        {"crossref": blocking_fetcher},
        default_timeout_seconds=5,
    )
    request = SearchRequest(
        topic="cancel me",
        start_year=2024,
        end_year=2024,
        sources=["crossref"],
        limit_per_source=1,
        timeout_seconds=5,
    )

    created = manager.create_search(request)
    assert started.wait(timeout=1)
    cancelled = manager.cancel(created.job_id)
    assert cancelled.status == "cancelled"
    assert cancelled.sources[0].status == "cancelled"

    release.set()
    time.sleep(0.15)

    assert manager.get_job(created.job_id).status == "cancelled"
    assert manager.get_result(created.job_id) is None
    manager.shutdown()


def test_total_timeout_marks_unfinished_sources_timed_out(tmp_path):
    release = threading.Event()

    def slow_fetcher(*_args, **_kwargs):
        release.wait(timeout=2)
        return [make_paper("too-late")]

    manager = build_manager(
        tmp_path,
        {"crossref": slow_fetcher},
        default_timeout_seconds=0.1,
    )
    request = SearchRequest(
        topic="timeout",
        start_year=2024,
        end_year=2024,
        sources=["crossref"],
        limit_per_source=1,
        timeout_seconds=0.1,
    )

    created = manager.create_search(request)
    job = wait_for_job(manager, created.job_id, timeout=1)

    assert job.status == "timed_out"
    assert job.sources[0].status == "timed_out"
    assert manager.get_result(created.job_id) is None
    release.set()
    time.sleep(0.15)
    assert manager.get_job(created.job_id).status == "timed_out"
    manager.shutdown()


def test_completed_job_and_result_survive_manager_restart(tmp_path):
    first = build_manager(
        tmp_path,
        {"crossref": successful_fetcher},
    )
    created = first.create_search(
        SearchRequest(
            topic="recoverable",
            start_year=2023,
            end_year=2024,
            sources=["crossref"],
            limit_per_source=3,
            timeout_seconds=2,
        )
    )
    finished = wait_for_job(first, created.job_id)
    first.shutdown()

    second = build_manager(
        tmp_path,
        {"crossref": successful_fetcher},
    )
    recovered = second.get_job(finished.job_id)
    result = second.get_result(finished.job_id)

    assert recovered.status == "completed"
    assert result["summary"]["unique_count"] == 3
    second.shutdown()


def test_retired_api_key_field_is_rejected_without_echo(tmp_path):
    secret = "sk-batch15-secret"
    manager = build_manager(
        tmp_path,
        {"crossref": successful_fetcher},
    )
    try:
        with pytest.raises(ValueError) as caught:
            SearchRequest(
                topic="secret safety",
                start_year=2024,
                end_year=2024,
                sources=["crossref"],
                limit_per_source=1,
                timeout_seconds=2,
                semantic_scholar_api_key=secret,
            )
        assert "semantic_scholar_api_key" in str(caught.value)
    finally:
        manager.shutdown()


def test_demo_runner_uses_local_fixture_and_marks_result_as_demo(tmp_path):
    manager = build_manager(tmp_path, {})
    created = manager.create_demo()
    job = wait_for_job(manager, created.job_id)

    assert job.is_demo is True
    assert job.status == "completed"
    result = manager.get_result(job.job_id)
    assert result["is_demo"] is True
    assert result["papers"]
    assert result["graphs"]["keywords"]["nodes"]
    assert result["suggestions"]
    assert job.reports["md"].exists()
    assert job.reports["csv"].exists()
    manager.shutdown()
