from __future__ import annotations

from pathlib import Path
import subprocess
import uuid

from web.job_models import JobRecord, SourceProgressState, utc_now
from web.jobs import JobManager


def _completed_record(job_id: str) -> JobRecord:
    return JobRecord(
        job_id=job_id,
        status="completed",
        progress=100,
        current_stage="completed",
        topic="oversized persisted result",
        start_year=2024,
        end_year=2024,
        sources=[SourceProgressState(source="crossref", status="success")],
        limit_per_source=1,
        timeout_seconds=30,
        force_refresh=False,
        include_references=True,
        include_low_quality=False,
        is_demo=False,
        created_at=utc_now(),
    )


def test_persisted_oversized_result_reapplies_public_collection_windows(
    tmp_path,
):
    manager = JobManager(data_dir=tmp_path / "jobs")
    job_id = uuid.uuid4().hex
    record = _completed_record(job_id)
    papers = [
        {
            "paper_id": f"paper-{index}",
            "title": f"Boundary paper {index}",
            "year": 2024,
            "authors": ["Alice Chen"],
            "keywords": ["reliability"],
            "source": ["crossref"],
            "merged_paper_ids": [],
        }
        for index in range(501)
    ]
    authors = [
        {
            "author_id": f"author-{index}",
            "name": f"Author {index}",
            "paper_ids": ["paper-1"],
            "source": ["crossref"],
        }
        for index in range(501)
    ]
    venues = [
        {
            "venue_id": f"venue-{index}",
            "name": f"Venue {index}",
            "paper_ids": ["paper-1"],
            "paper_count": 1,
            "average_citation_count": 0,
            "source": ["crossref"],
        }
        for index in range(201)
    ]
    keywords = [
        {
            "keyword_id": f"keyword:{index}",
            "term": f"keyword-{index}",
            "paper_ids": ["paper-1"],
            "frequency_by_year": [{"year": 2024, "count": 1}],
            "growth_rate": None,
        }
        for index in range(201)
    ]
    citations = [
        {
            "citation_id": f"citation-{index}",
            "citing_paper_id": "paper-1",
            "cited_paper_id": "paper-1",
            "source": "crossref",
        }
        for index in range(1001)
    ]
    keyword_nodes = [
        {
            "node_id": f"keyword-{index}",
            "term": f"keyword-{index}",
            "paper_ids": ["paper-1"],
        }
        for index in range(201)
    ]
    keyword_edges = [
        {
            "source": "keyword-0",
            "target": "keyword-1",
            "weight": 1,
        }
        for _index in range(1001)
    ]
    citation_edges = [
        {
            "source": "paper-1",
            "target": "paper-1",
            "weight": 1,
        }
        for _index in range(1001)
    ]
    result_path = manager.store.write_result(
        job_id,
        {
            "job_id": job_id,
            "status": "completed",
            "summary": {"unique_count": 501},
            "papers": papers,
            "authors": authors,
            "venues": venues,
            "keywords": keywords,
            "citations": citations,
            "limits": {"papers": 500, "keywords": 200},
            "graphs": {
                "keywords": {
                    "directed": False,
                    "nodes": keyword_nodes,
                    "edges": keyword_edges,
                    "metadata": {},
                },
                "citations": {
                    "directed": True,
                    "nodes": [
                        {
                            "node_id": "paper-1",
                            "label": "Boundary paper",
                        }
                    ],
                    "edges": citation_edges,
                    "metadata": {},
                },
            },
            "quality_report": {},
            "suggestions": [],
            "direction_recommendations": [],
        },
    )
    record.result_file = str(result_path)
    manager.store.save_record(record)

    payload = manager.get_result(job_id)

    assert payload is not None
    assert len(payload["papers"]) == 500
    assert len(payload["authors"]) == 500
    assert len(payload["venues"]) == 200
    assert len(payload["keywords"]) == 200
    assert len(payload["citations"]) == 1000
    assert len(payload["graphs"]["keywords"]["nodes"]) == 200
    assert len(payload["graphs"]["keywords"]["edges"]) == 1000
    assert len(payload["graphs"]["citations"]["nodes"]) == 1
    assert len(payload["graphs"]["citations"]["edges"]) == 1000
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
    manager.shutdown()


def test_dist_gitkeep_restore_matches_tracked_blob():
    code_dir = Path(__file__).resolve().parents[1]
    frontend_dir = code_dir / "frontend"
    script = (
        frontend_dir
        / "scripts"
        / "ensure-dist-gitkeep.mjs"
    )
    repo_root = code_dir.parent
    relative_path = "code/web/static/dist/.gitkeep"
    tracked_content = subprocess.check_output(
        ["git", "show", f"HEAD:{relative_path}"],
        cwd=repo_root,
    )

    subprocess.run(
        ["node", str(script)],
        cwd=frontend_dir,
        check=True,
    )

    restored_content = (
        code_dir
        / "web"
        / "static"
        / "dist"
        / ".gitkeep"
    ).read_bytes()
    assert restored_content == tracked_content
