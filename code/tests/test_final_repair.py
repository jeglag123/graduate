from __future__ import annotations

import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from src.models import Citation, Keyword, Paper
from src.pipeline import run_pipeline
from src.processing import align_venues
from web.app import create_app
from web.job_models import JobRecord, SourceProgressState, utc_now
from web.job_store import JobStore
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest
from web.serializers import serialize_pipeline_result


CODE_DIR = Path(__file__).resolve().parents[1]
FIXTURE_DIR = Path(__file__).parent / "fixtures"


def make_paper(
    paper_id: str,
    *,
    title: str | None = None,
    citation_count: int | None = 3,
    venue: str = "Journal of Reliable Systems",
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=title or f"Paper {paper_id}",
        year=2024,
        venue=venue,
        authors=["Alice Chen"],
        keywords=["reliability", "testing"],
        abstract="Reliable service testing.",
        citation_count=citation_count,
        source=["crossref"],
        raw={"id": paper_id},
    )


def make_record(
    job_id: str,
    *,
    status: str = "running",
    created_at: str | None = None,
) -> JobRecord:
    return JobRecord(
        job_id=job_id,
        status=status,
        progress=50 if status == "running" else 100,
        current_stage=status,
        topic="repair contract",
        start_year=2024,
        end_year=2024,
        sources=[SourceProgressState(source="crossref")],
        limit_per_source=1,
        timeout_seconds=30,
        force_refresh=False,
        include_references=True,
        is_demo=False,
        created_at=created_at or utc_now(),
    )


def wait_for_job(
    manager: JobManager,
    job_id: str,
    timeout: float = 3.0,
) -> JobRecord:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        record = manager.get_job(job_id)
        if record.is_terminal:
            return record
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} did not finish")


def test_citation_graph_serialization_uses_citing_to_cited_edges():
    citing = make_paper("paper-citing")
    cited = make_paper("paper-cited")
    result = run_pipeline(
        "citation direction",
        2024,
        2024,
        [citing, cited],
        [
            Citation(
                citation_id="crossref:paper-cited->paper-citing",
                source_paper_id="paper-cited",
                target_paper_id="paper-citing",
                source="crossref",
            )
        ],
    )

    payload = serialize_pipeline_result(result)
    edge = payload["graphs"]["citations"]["edges"][0]

    assert edge["source"] == "paper-citing"
    assert edge["target"] == "paper-cited"
    assert edge["source_paper_id"] == "paper-cited"
    assert edge["target_paper_id"] == "paper-citing"
    assert payload["citations"][0]["citing_paper_id"] == "paper-citing"
    assert payload["citations"][0]["cited_paper_id"] == "paper-cited"


def test_importing_web_app_does_not_recover_active_job(tmp_path):
    store = JobStore(tmp_path / "jobs")
    job_id = uuid.uuid4().hex
    store.save_record(make_record(job_id))

    script = "\n".join(
        [
            "from pathlib import Path",
            "import web.job_store as job_store",
            f"job_store.DEFAULT_DATA_DIR = Path({str(store.data_dir)!r})",
            "import web.app",
        ]
    )
    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(CODE_DIR)
    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=CODE_DIR,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert store.load_record(job_id).status == "running"


def test_asgi_lifespan_recovers_active_job(tmp_path):
    manager = JobManager(data_dir=tmp_path / "jobs")
    job_id = uuid.uuid4().hex
    manager.store.save_record(make_record(job_id))
    app = create_app(
        job_manager=manager,
        static_dir=tmp_path / "static",
    )

    with TestClient(app):
        recovered = manager.get_job(job_id)

    assert recovered.status == "failed"
    assert recovered.errors[-1]["code"] == "interrupted"
    manager.shutdown()


def test_pipeline_component_error_marks_job_partial(tmp_path):
    def result_runner(context):
        result = run_pipeline(
            context.topic,
            context.start_year,
            context.end_year,
            [make_paper("paper-1")],
        )
        result.errors["trend"] = "trend analysis failed"
        return result

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=result_runner,
    )
    created = manager.create_search(
        SearchRequest(
            topic="component failure",
            start_year=2024,
            end_year=2024,
            sources=["crossref"],
            limit_per_source=1,
            timeout_seconds=2,
        )
    )
    finished = wait_for_job(manager, created.job_id)

    assert finished.status == "partial"
    result = manager.get_result(created.job_id)
    assert result["status"] == "partial"
    assert result["diagnostics"]["errors"]["trend"] == "trend analysis failed"
    manager.shutdown()


def test_startup_removes_orphan_result_from_completion_crash_window(tmp_path):
    manager = JobManager(data_dir=tmp_path / "jobs")
    job_id = uuid.uuid4().hex
    manager.store.save_record(make_record(job_id))
    result_path = manager.store.write_result(
        job_id,
        {"job_id": job_id, "status": "partial"},
    )

    manager.start()

    recovered = manager.get_job(job_id)
    assert recovered.status == "failed"
    assert recovered.errors[-1]["code"] == "interrupted"
    assert not result_path.exists()
    manager.shutdown()


def test_startup_retention_removes_expired_terminal_job(tmp_path):
    manager = JobManager(
        data_dir=tmp_path / "jobs",
        retention_days=30,
        max_records=100,
    )
    old_id = uuid.uuid4().hex
    recent_id = uuid.uuid4().hex
    manager.store.save_record(
        make_record(
            old_id,
            status="completed",
            created_at="2020-01-01T00:00:00Z",
        )
    )
    manager.store.save_record(make_record(recent_id, status="completed"))

    manager.start()

    assert not (manager.store.data_dir / f"{old_id}.json").exists()
    assert (manager.store.data_dir / f"{recent_id}.json").exists()
    manager.shutdown()


def test_result_contract_has_one_graph_field_and_explicit_limits():
    papers = [
        make_paper(
            f"paper-{index:04d}",
            title=f"Reliability study {index:04d}",
        )
        for index in range(600)
    ]
    result = run_pipeline("bounded result", 2024, 2024, papers)
    result.keywords = [
        Keyword(
            keyword_id=f"keyword:{index}",
            term=f"keyword-{index}",
            paper_ids=["paper-0000"],
        )
        for index in range(250)
    ]

    payload = serialize_pipeline_result(result)

    assert "graphs" in payload
    assert "keyword_graph" not in payload
    assert "citation_graph" not in payload
    assert len(payload["papers"]) == 500
    assert payload["limits"]["papers"] == 500
    assert payload["totals"]["papers"] == 600
    assert len(payload["keywords"]) == 200
    assert payload["limits"]["keywords"] == 200
    assert payload["totals"]["keywords"] == 250


def test_legacy_result_payload_is_upgraded_on_read(tmp_path):
    manager = JobManager(data_dir=tmp_path / "jobs")
    job_id = uuid.uuid4().hex
    record = make_record(job_id, status="completed")
    graph = {
        "directed": True,
        "nodes": [],
        "edges": [],
        "metadata": {},
    }
    result_path = manager.store.write_result(
        job_id,
        {
            "job_id": job_id,
            "status": "completed",
            "summary": {"unique_count": 2},
            "papers": [{"paper_id": "paper-1"}, {"paper_id": "paper-2"}],
            "keywords": [],
            "graphs": {"keywords": graph, "citations": graph},
            "keyword_graph": graph,
            "citation_graph": graph,
        },
    )
    record.result_file = str(result_path)
    manager.store.save_record(record)

    payload = manager.get_result(job_id)

    assert "keyword_graph" not in payload
    assert "citation_graph" not in payload
    assert payload["limits"]["papers"] == 500
    assert payload["totals"]["papers"] == 2
    manager.shutdown()


def test_web_runner_passes_explicit_reference_and_refresh_options(tmp_path):
    calls: dict[str, bool] = {}

    def semantic_scholar_fetcher(
        *_args,
        include_references: bool = False,
        force_refresh: bool = False,
        **_kwargs,
    ):
        calls["include_references"] = include_references
        calls["force_refresh"] = force_refresh
        return [make_paper("paper-s2")]

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={"semantic_scholar": semantic_scholar_fetcher},
            demo_fixture_dir=FIXTURE_DIR,
        ),
    )
    created = manager.create_search(
        SearchRequest(
            topic="reference cost",
            start_year=2024,
            end_year=2024,
            sources=["semantic_scholar"],
            limit_per_source=1,
            timeout_seconds=2,
            force_refresh=True,
            include_references=True,
        )
    )
    wait_for_job(manager, created.job_id)

    assert calls == {
        "include_references": True,
        "force_refresh": True,
    }
    manager.shutdown()


def test_venue_average_citations_uses_known_values_only():
    venues = align_venues(
        [
            make_paper("paper-known", citation_count=10),
            make_paper("paper-missing", citation_count=None),
        ]
    )

    assert len(venues) == 1
    assert venues[0].average_citation_count == 10.0
