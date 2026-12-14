from __future__ import annotations

import threading
import time
from pathlib import Path

from fastapi.testclient import TestClient

from src.models import Paper
from web.app import create_app
from web.jobs import JobManager, PipelineRunner


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def make_paper(paper_id: str, *, year: int = 2024) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=f"Paper {paper_id}",
        year=year,
        venue="Journal of Reliable Systems",
        authors=["Alice Chen"],
        keywords=["reliability", "testing"],
        abstract="Reliable service testing.",
        citation_count=3,
        source=["crossref"],
        raw={"id": paper_id},
    )


def successful_fetcher(*_args, **_kwargs):
    return [
        make_paper("paper-1", year=2023),
        make_paper("paper-2", year=2024),
        make_paper("paper-3", year=2024),
    ]


def failing_fetcher(*_args, **_kwargs):
    raise RuntimeError("source unavailable")


def restricted_network_fetcher(*_args, **_kwargs):
    raise RuntimeError(
        "NewConnectionError('[WinError 10013] access permissions denied')"
    )


def build_client(tmp_path: Path, fetchers: dict, *, static_dir: Path | None = None):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers=fetchers,
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )
    app = create_app(
        job_manager=manager,
        static_dir=static_dir or tmp_path / "static",
    )
    return TestClient(app), manager


def wait_for_terminal(client: TestClient, job_id: str, timeout: float = 3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(f"/api/jobs/{job_id}")
        assert response.status_code == 200
        payload = response.json()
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


def search_payload(**overrides):
    payload = {
        "topic": "reliable services",
        "start_year": 2023,
        "end_year": 2024,
        "sources": ["crossref"],
        "limit_per_source": 3,
        "timeout_seconds": 2,
    }
    payload.update(overrides)
    return payload


def test_health_endpoint_is_stable(tmp_path):
    client, manager = build_client(tmp_path, {})
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "wenmai-api"
    assert response.json()["version"] == "batch-32"
    assert response.json()["runtime"] == "production"
    manager.shutdown()


def test_validation_errors_are_chinese_and_do_not_echo_the_api_key(tmp_path):
    client, manager = build_client(tmp_path, {})
    secret = "sk-never-echo"
    response = client.post(
        "/api/search",
        json={
            "topic": " ",
            "start_year": 2024,
            "end_year": 2023,
            "sources": ["not-a-source"],
            "limit_per_source": 0,
            "semantic_scholar_api_key": secret,
        },
    )

    assert response.status_code == 422
    body = response.text
    assert secret not in body
    payload = response.json()
    assert payload["detail"]["code"] == "validation_error"
    assert "校验" in payload["detail"]["message"]
    assert any("主题" in item["message"] for item in payload["detail"]["errors"])
    manager.shutdown()


def test_missing_fields_and_wrong_types_return_chinese_errors(tmp_path):
    client, manager = build_client(tmp_path, {})
    response = client.post(
        "/api/search",
        json={
            "sources": "crossref",
            "start_year": "not-a-year",
            "end_year": 2024,
            "limit_per_source": 1,
        },
    )

    assert response.status_code == 422
    errors = {
        item["field"]: item["message"]
        for item in response.json()["detail"]["errors"]
    }
    assert errors["topic"] == "字段不能为空"
    assert errors["sources"] == "必须是列表"
    assert errors["start_year"] == "必须是整数"
    manager.shutdown()


def test_search_api_returns_pollable_job_and_serialized_result(tmp_path):
    client, manager = build_client(
        tmp_path,
        {"crossref": successful_fetcher},
    )
    response = client.post("/api/search", json=search_payload())

    assert response.status_code == 202
    created = response.json()
    assert created["status"] == "queued"
    job_id = created["job_id"]

    finished = wait_for_terminal(client, job_id)
    assert finished["status"] == "completed"
    assert finished["is_demo"] is False
    assert finished["sources"][0]["status"] == "success"

    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    payload = result.json()
    assert payload["query"]["topic"] == "reliable services"
    assert payload["papers"][0]["title"].startswith("Paper ")
    assert payload["authors"]
    assert payload["venues"]
    assert payload["trend"]["papers_by_year"]
    assert "nodes" in payload["graphs"]["keywords"]
    assert "edges" in payload["graphs"]["citations"]
    assert "keyword_graph" not in payload
    assert "citation_graph" not in payload
    assert payload["limits"] == {
        "papers": 500,
        "keywords": 200,
        "citations": 1000,
        "authors": 500,
        "venues": 200,
        "keyword_graph_nodes": 200,
        "citation_graph_nodes": 500,
        "graph_edges": 1000,
    }
    assert payload["totals"]["papers"] == payload["summary"]["unique_count"]
    assert isinstance(payload["suggestions"], list)
    assert "raw" not in payload["papers"][0]
    manager.shutdown()


def test_search_api_exposes_partial_failure_and_keeps_result(tmp_path):
    client, manager = build_client(
        tmp_path,
        {
            "crossref": successful_fetcher,
            "openalex": failing_fetcher,
        },
    )
    response = client.post(
        "/api/search",
        json=search_payload(sources=["crossref", "openalex"]),
    )
    job_id = response.json()["job_id"]

    finished = wait_for_terminal(client, job_id)
    assert finished["status"] == "partial"
    statuses = {source["source"]: source["status"] for source in finished["sources"]}
    assert statuses == {"crossref": "success", "openalex": "failed"}

    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    assert result.json()["sources"][1]["status"] == "failed"
    manager.shutdown()


def test_search_api_returns_conflict_when_all_sources_fail(tmp_path):
    client, manager = build_client(
        tmp_path,
        {
            "crossref": failing_fetcher,
            "openalex": failing_fetcher,
        },
    )
    response = client.post(
        "/api/search",
        json=search_payload(sources=["crossref", "openalex"]),
    )
    job_id = response.json()["job_id"]

    finished = wait_for_terminal(client, job_id)
    assert finished["status"] == "failed"
    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 409
    assert "未成功" in result.json()["detail"]["message"]
    report = client.get(f"/api/jobs/{job_id}/report?format=md")
    assert report.status_code == 409
    assert report.json()["detail"]["code"] == "report_unavailable"
    manager.shutdown()


def test_search_api_exposes_structured_restricted_network_error(tmp_path):
    client, manager = build_client(
        tmp_path,
        {"crossref": restricted_network_fetcher},
    )
    response = client.post("/api/search", json=search_payload())
    job_id = response.json()["job_id"]

    finished = wait_for_terminal(client, job_id)

    assert finished["status"] == "failed"
    assert finished["errors"][-1]["code"] == "network_restricted"
    assert "WinError" not in finished["errors"][-1]["message"]
    assert finished["sources"][0]["error_code"] == "network_restricted"
    assert "WinError" not in (finished["sources"][0]["error"] or "")
    manager.shutdown()


def test_cancel_api_is_idempotent_and_does_not_accept_late_results(tmp_path):
    started = threading.Event()
    release = threading.Event()

    def blocking_fetcher(*_args, **_kwargs):
        started.set()
        release.wait(timeout=2)
        return [make_paper("late-paper")]

    client, manager = build_client(
        tmp_path,
        {"crossref": blocking_fetcher},
    )
    response = client.post(
        "/api/search",
        json=search_payload(timeout_seconds=5),
    )
    job_id = response.json()["job_id"]
    assert started.wait(timeout=1)

    cancelled = client.post(f"/api/jobs/{job_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    again = client.post(f"/api/jobs/{job_id}/cancel")
    assert again.status_code == 200
    assert again.json()["status"] == "cancelled"

    release.set()
    time.sleep(0.15)
    assert client.get(f"/api/jobs/{job_id}").json()["status"] == "cancelled"
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409
    report = client.get(f"/api/jobs/{job_id}/report?format=csv")
    assert report.status_code == 409
    assert "未成功" in report.json()["detail"]["message"]
    manager.shutdown()


def test_result_recovers_after_app_restart(tmp_path):
    first_client, first_manager = build_client(
        tmp_path,
        {"crossref": successful_fetcher},
    )
    response = first_client.post("/api/search", json=search_payload())
    job_id = response.json()["job_id"]
    wait_for_terminal(first_client, job_id)
    first_manager.shutdown()

    second_client, second_manager = build_client(
        tmp_path,
        {"crossref": successful_fetcher},
    )
    job = second_client.get(f"/api/jobs/{job_id}")
    result = second_client.get(f"/api/jobs/{job_id}/result")

    assert job.status_code == 200
    assert job.json()["status"] == "completed"
    assert result.status_code == 200
    assert result.json()["summary"]["unique_count"] == 3
    report = second_client.get(f"/api/jobs/{job_id}/report?format=md")
    assert report.status_code == 200
    assert "文献趋势分析报告" in report.text
    second_manager.shutdown()


def test_demo_runs_offline_pipeline_and_downloads_markdown_and_csv(tmp_path):
    client, manager = build_client(tmp_path, {})
    response = client.post("/api/demo")

    assert response.status_code == 202
    job_id = response.json()["job_id"]
    finished = wait_for_terminal(client, job_id)
    assert finished["status"] == "completed"
    assert finished["is_demo"] is True

    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    payload = result.json()
    assert payload["is_demo"] is True
    assert payload["papers"]
    assert payload["graphs"]["keywords"]["nodes"]
    assert payload["suggestions"]
    assert all(
        set(suggestion["score_components"])
        == {"frequency", "growth", "centrality", "citation"}
        for suggestion in payload["suggestions"]
    )
    assert all(
        set(suggestion["score_weights"])
        == {"frequency", "growth", "centrality", "citation"}
        for suggestion in payload["suggestions"]
    )

    markdown = client.get(f"/api/jobs/{job_id}/report?format=md")
    csv_response = client.get(f"/api/jobs/{job_id}/report?format=csv")
    assert markdown.status_code == 200
    assert "text/markdown" in markdown.headers["content-type"]
    assert "文献趋势分析报告" in markdown.text
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]
    assert "section,item,value,details" in csv_response.text
    manager.shutdown()


def test_report_rejects_unknown_format_with_chinese_error(tmp_path):
    client, manager = build_client(tmp_path, {})
    response = client.post("/api/demo")
    job_id = response.json()["job_id"]
    wait_for_terminal(client, job_id)

    report = client.get(f"/api/jobs/{job_id}/report?format=pdf")
    assert report.status_code == 422
    assert "md" in report.text and "csv" in report.text
    manager.shutdown()


def test_spa_fallback_serves_index_for_non_api_routes(tmp_path):
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text(
        "<html><body>Research Atlas</body></html>",
        encoding="utf-8",
    )
    client, manager = build_client(tmp_path, {}, static_dir=static_dir)

    response = client.get("/workspace/results")
    assert response.status_code == 200
    assert "Research Atlas" in response.text

    missing_api = client.get("/api/not-found")
    assert missing_api.status_code == 404
    manager.shutdown()
