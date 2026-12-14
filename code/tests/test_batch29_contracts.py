from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.apis.aggregator import DEFAULT_SOURCE_FETCHERS
from src.models import Paper, SUPPORTED_SOURCES
from web.app import API_VERSION, create_app
from web.job_models import (
    JobRecord,
    JobRetryConflictError,
    SourceProgressState,
    utc_now,
)
from web.job_runner import DEFAULT_FETCHERS, PipelineRunner
from web.jobs import JobManager
from web.schemas import SearchRequest
from web.serializers import normalize_result_payload, serialize_source_progress


ACTIVE_SOURCES = ("crossref", "openalex", "arxiv")
CODE_DIR = Path(__file__).resolve().parents[1]


def _paper(source: str, paper_id: str = "paper-1") -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=f"10.1000/{paper_id}",
        title=f"Paper from {source}",
        year=2024,
        venue="Testing Journal",
        authors=["Alice Chen"],
        keywords=["software testing"],
        abstract="A real testing paper.",
        source=[source],
        raw={"id": paper_id},
    )


def _successful_fetcher(*_args, **_kwargs) -> list[Paper]:
    return [_paper("openalex")]


def _parent_job(
    *,
    sources: list[SourceProgressState],
) -> JobRecord:
    return JobRecord(
        job_id="a" * 32,
        status="partial",
        progress=100,
        current_stage="partial",
        topic="software testing",
        start_year=2021,
        end_year=2026,
        sources=sources,
        limit_per_source=5,
        timeout_seconds=30,
        force_refresh=False,
        include_references=False,
        is_demo=False,
        created_at=utc_now(),
        started_at=utc_now(),
        finished_at=utc_now(),
    )


def test_batch29_only_registers_crossref_openalex_and_arxiv():
    assert SUPPORTED_SOURCES == ACTIVE_SOURCES
    assert tuple(DEFAULT_SOURCE_FETCHERS) == ACTIVE_SOURCES
    assert tuple(DEFAULT_FETCHERS) == ACTIVE_SOURCES
    assert not (
        CODE_DIR / "src" / "apis" / "semantic_scholar.py"
    ).exists()
    assert not (
        CODE_DIR / "tests" / "test_semantic_scholar.py"
    ).exists()


def test_batch29_search_rejects_retired_source_and_old_secret_field():
    with pytest.raises(ValidationError, match="不支持的数据来源"):
        SearchRequest(
            topic="software testing",
            start_year=2021,
            end_year=2026,
            sources=["semantic_scholar"],
            limit_per_source=5,
        )

    with pytest.raises(ValidationError, match="semantic_scholar_api_key"):
        SearchRequest(
            topic="software testing",
            start_year=2021,
            end_year=2026,
            sources=["crossref"],
            limit_per_source=5,
            semantic_scholar_api_key="must-not-be-accepted",
        )


def test_batch29_capabilities_and_health_expose_three_source_contract(
    tmp_path,
):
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
        health = client.get("/api/health")
        capabilities = client.get("/api/capabilities")

        assert health.json()["version"] == "batch-32"
        assert API_VERSION == "batch-32"
        assert capabilities.status_code == 200
        assert capabilities.json() == {
            "openalex_mailto_configured": False,
            "sources": list(ACTIVE_SOURCES),
            "source_capabilities": {
                "crossref": True,
                "openalex": True,
                "arxiv": True,
            },
        }
        assert "semantic_scholar" not in capabilities.text
    finally:
        manager.shutdown()


def test_batch29_historical_semantic_scholar_is_display_only():
    progress = SourceProgressState(
        source="semantic_scholar",
        status="failed",
        retryable=True,
        error="Semantic Scholar rate limit",
        error_code="rate_limited",
    )

    serialized = serialize_source_progress(progress)
    legacy_payload = normalize_result_payload(
        {
            "sources": [
                {
                    "source": "semantic_scholar",
                    "status": "failed",
                    "fetched_count": 0,
                    "retryable": True,
                    "error": "Semantic Scholar rate limit",
                    "error_code": "rate_limited",
                }
            ],
            "papers": [],
            "keywords": [],
            "summary": {},
            "limits": {},
            "quality_report": {},
            "totals": {},
            "diagnostics": {},
        }
    )

    assert serialized["retired"] is True
    assert legacy_payload["sources"][0]["retired"] is True
    assert legacy_payload["sources"][0]["source"] == "semantic_scholar"


def test_batch29_retry_rejects_when_only_retired_source_failed(tmp_path):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={"openalex": _successful_fetcher},
            source_start_interval_seconds=0,
        ),
    )
    parent = _parent_job(
        sources=[
            SourceProgressState(
                source="crossref",
                status="success",
                fetched_count=5,
                quality_retained_count=5,
            ),
            SourceProgressState(
                source="semantic_scholar",
                status="failed",
                retryable=True,
                error_code="rate_limited",
            ),
        ]
    )
    manager.store.save_record(parent)

    try:
        with pytest.raises(JobRetryConflictError) as caught:
            manager.retry_failed(parent.job_id)
        assert caught.value.code == "retry_unavailable"
    finally:
        manager.shutdown()


def test_batch29_retry_filters_retired_source_from_mixed_failures(
    tmp_path,
):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "openalex": _successful_fetcher,
            },
            source_start_interval_seconds=0,
        ),
    )
    parent = _parent_job(
        sources=[
            SourceProgressState(
                source="crossref",
                status="success",
                fetched_count=5,
                quality_retained_count=5,
            ),
            SourceProgressState(
                source="openalex",
                status="failed",
                retryable=True,
                error_code="rate_limited",
            ),
            SourceProgressState(
                source="semantic_scholar",
                status="failed",
                retryable=True,
                error_code="rate_limited",
            ),
        ]
    )
    manager.store.save_record(parent)
    manager.store.write_retry_snapshot(
        parent.job_id,
        {
            "papers": [],
            "citations": [],
            "source_results": [],
        },
    )

    try:
        child = manager.retry_failed(parent.job_id)
        assert [source.source for source in child.sources] == [
            "openalex"
        ]
    finally:
        manager.shutdown()


def test_batch29_demo_defaults_and_versions_use_three_sources():
    start_script = (CODE_DIR / "start.ps1").read_text(
        encoding="utf-8"
    )
    package = (CODE_DIR / "frontend" / "package.json").read_text(
        encoding="utf-8"
    )

    assert '$apiVersion = "batch-32"' in start_script
    assert '"version": "0.32.0"' in package
    assert 'semantic_scholar' not in package


def test_batch29_demo_result_and_reports_use_only_three_sources(
    tmp_path,
):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(),
    )
    try:
        created = manager.create_demo()
        finished = manager.wait(created.job_id, timeout=5)
        assert finished.status == "completed"
        assert [source.source for source in finished.sources] == list(
            ACTIVE_SOURCES
        )

        result = manager.get_result(created.job_id)
        assert result is not None
        assert {
            source["source"] for source in result["sources"]
        } == set(ACTIVE_SOURCES)

        for format_name in ("md", "csv"):
            report = manager.get_report(
                created.job_id,
                format_name,
            ).read_text(encoding="utf-8")
            assert "semantic_scholar" not in report
            assert "Semantic Scholar" not in report
    finally:
        manager.shutdown()
