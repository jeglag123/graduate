from __future__ import annotations

from collections import Counter
from pathlib import Path
import threading
import time

from fastapi.testclient import TestClient
import pytest

from src.models import Paper
from src.utils.errors import RateLimitError
from web.app import create_app
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def make_paper(
    paper_id: str,
    *,
    source: str,
    title: str,
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=f"10.1000/{paper_id}",
        title=title,
        year=2024,
        venue="Journal of Reliable Systems",
        authors=["Alice Chen"],
        keywords=["reliability", "retry"],
        abstract="Reliable service recovery.",
        citation_count=7,
        source=[source],
        raw={"id": paper_id},
    )


def build_manager(
    tmp_path: Path,
    fetchers: dict,
) -> JobManager:
    return JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers=fetchers,
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )


def wait_for_job(
    manager: JobManager,
    job_id: str,
    timeout: float = 3.0,
):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = manager.get_job(job_id)
        if job.is_terminal:
            return job
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} did not finish")


def test_retry_failed_requests_only_failed_sources_and_keeps_successes(tmp_path):
    calls: Counter[str] = Counter()

    def crossref_fetcher(*_args, **_kwargs):
        calls["crossref"] += 1
        return [
            make_paper(
                "paper-success",
                source="crossref",
                title="Successful source paper",
            )
        ]

    def openalex_fetcher(*_args, **_kwargs):
        calls["openalex"] += 1
        if calls["openalex"] == 1:
            raise RateLimitError("OpenAlex is temporarily rate limited")
        return [
            make_paper(
                "paper-retried",
                source="openalex",
                title="Recovered OpenAlex paper",
            )
        ]

    manager = build_manager(
        tmp_path,
        {
            "crossref": crossref_fetcher,
            "openalex": openalex_fetcher,
        },
    )
    parent = manager.create_search(
        SearchRequest(
            topic="retry recovery",
            start_year=2024,
            end_year=2024,
            sources=["crossref", "openalex"],
            limit_per_source=5,
            timeout_seconds=2,
        )
    )
    parent = wait_for_job(manager, parent.job_id)

    assert parent.status == "partial"
    assert manager.get_result(parent.job_id)["papers"][0]["paper_id"] == (
        "paper-success"
    )

    retry = manager.retry_failed(parent.job_id)

    assert retry.parent_job_id == parent.job_id
    assert retry.retry_sources == ["openalex"]
    assert [source.source for source in retry.sources] == ["openalex"]
    finished = wait_for_job(manager, retry.job_id)

    assert finished.status == "completed"
    assert calls == Counter({"crossref": 1, "openalex": 2})
    result = manager.get_result(retry.job_id)
    assert {paper["paper_id"] for paper in result["papers"]} == {
        "paper-success",
        "paper-retried",
    }
    assert {
        source["source"]: source["status"]
        for source in result["sources"]
    } == {
        "crossref": "success",
        "openalex": "success",
    }
    quality = {
        source["source"]: source
        for source in result["quality_report"]["sources"]
    }
    assert quality["crossref"]["retained_count"] == 1
    assert quality["openalex"]["retained_count"] == 1
    manager.shutdown()


def test_retry_failed_conflicts_when_parent_has_no_retryable_sources(tmp_path):
    def successful_fetcher(*_args, **_kwargs):
        return [
            make_paper(
                "paper-success",
                source="crossref",
                title="Successful source paper",
            )
        ]

    manager = build_manager(tmp_path, {"crossref": successful_fetcher})
    app = create_app(
        job_manager=manager,
        static_dir=tmp_path / "static",
    )
    client = TestClient(app)
    parent = manager.create_search(
        SearchRequest(
            topic="nothing to retry",
            start_year=2024,
            end_year=2024,
            sources=["crossref"],
            limit_per_source=5,
            timeout_seconds=2,
        )
    )
    wait_for_job(manager, parent.job_id)

    response = client.post(f"/api/jobs/{parent.job_id}/retry-failed")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "retry_unavailable"
    manager.shutdown()


def test_retry_failed_conflicts_while_parent_is_still_running(tmp_path):
    started = threading.Event()
    release = threading.Event()

    def blocking_fetcher(*_args, **_kwargs):
        started.set()
        release.wait(timeout=2)
        return [
            make_paper(
                "paper-late",
                source="crossref",
                title="Late source paper",
            )
        ]

    manager = build_manager(tmp_path, {"crossref": blocking_fetcher})
    parent = manager.create_search(
        SearchRequest(
            topic="still running",
            start_year=2024,
            end_year=2024,
            sources=["crossref"],
            limit_per_source=5,
            timeout_seconds=5,
        )
    )
    assert started.wait(timeout=1)

    with pytest.raises(Exception) as exc_info:
        manager.retry_failed(parent.job_id)

    assert exc_info.value.code == "parent_not_terminal"
    release.set()
    wait_for_job(manager, parent.job_id)
    manager.shutdown()


def test_include_low_quality_defaults_to_false():
    request = SearchRequest(
        topic="quality defaults",
        start_year=2024,
        end_year=2024,
        sources=["crossref"],
    )

    assert request.include_low_quality is False
