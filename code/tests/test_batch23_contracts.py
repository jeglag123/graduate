from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from src.models import Paper
from web.app import create_app
from web.jobs import JobManager, PipelineRunner


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def _paper(paper_id: str, source: str) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=f"10.1000/{paper_id}",
        title=f"Acceptance paper {paper_id}",
        year=2024,
        venue="Journal of Reliable Systems",
        authors=["Alice Chen"],
        keywords=["reliability", "recovery"],
        abstract="Reliable recovery acceptance fixture.",
        citation_count=8,
        source=[source],
        raw={"id": paper_id},
    )


def _wait_for_terminal(
    client: TestClient,
    job_id: str,
    timeout: float = 3.0,
) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        payload = client.get(f"/api/jobs/{job_id}").json()
        if payload["status"] in {
            "completed",
            "partial",
            "failed",
            "cancelled",
            "timed_out",
        }:
            return payload
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} did not finish")


def test_partial_result_preserves_structured_source_error_code(tmp_path):
    def crossref_fetcher(*_args, **_kwargs):
        return [_paper("successful-source", "crossref")]

    def openalex_fetcher(*_args, **_kwargs):
        raise RuntimeError(
            "NewConnectionError('[WinError 10013] access permissions denied')"
        )

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": crossref_fetcher,
                "openalex": openalex_fetcher,
            },
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=tmp_path / "static",
        )
    )
    response = client.post(
        "/api/search",
        json={
            "topic": "partial failure contract",
            "start_year": 2024,
            "end_year": 2024,
            "sources": ["crossref", "openalex"],
            "limit_per_source": 5,
            "timeout_seconds": 2,
        },
    )
    job_id = response.json()["job_id"]
    finished = _wait_for_terminal(client, job_id)

    assert finished["status"] == "partial"
    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    failed = next(
        source
        for source in result.json()["sources"]
        if source["source"] == "openalex"
    )
    assert failed["status"] == "failed"
    assert failed["error_code"] == "network_restricted"
    assert "WinError" not in failed["error"]
    manager.shutdown()
