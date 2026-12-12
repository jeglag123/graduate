from __future__ import annotations

import json
import time

import networkx as nx
from fastapi.testclient import TestClient

from src.analysis.direction_recommendation import (
    DirectionRecommendation,
    _citation_edge_support,
)
from src.models import Paper
from src.pipeline import run_pipeline
from src.utils.errors import DeadlineExceededError
from web.app import create_app
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest
from web.serializers import (
    normalize_result_payload,
    serialize_pipeline_result,
    serialize_retry_snapshot,
)


def _paper(
    paper_id: str,
    *,
    citation_count: int = 0,
    source: str = "crossref",
    raw: dict[str, object] | None = None,
    source_records: list[dict[str, object]] | None = None,
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=f"10.1000/{paper_id}",
        title=f"Study {paper_id}",
        year=2024,
        venue="Boundary Journal",
        authors=["Alice Chen"],
        keywords=["software testing", "reliability"],
        abstract="A peer-reviewed software testing study.",
        citation_count=citation_count,
        source=[source],
        raw=raw or {"id": paper_id},
        source_records=source_records or [],
    )


def _direction(
    direction_id: str,
    direction_type: str,
    representative_id: str,
) -> DirectionRecommendation:
    return DirectionRecommendation(
        direction_id=direction_id,
        title=direction_id,
        direction_type=direction_type,
        keywords=("software testing",),
        evidence={"keyword_evidence": []},
        reason="当前样本中的候选阅读线索。",
        representative_paper_ids=(representative_id,),
        related_papers=(),
        confidence=0.5,
        data_gaps=(),
        related_paper_note="当前没有额外相关论文。",
    )


def _wait_for_job(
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


def test_public_venue_average_uses_only_returned_501_paper_window():
    papers = [
        _paper(
            f"paper-{index:04d}",
            citation_count=index,
        )
        for index in range(501)
    ]
    result = run_pipeline(
        "public venue window",
        2024,
        2024,
        papers,
    )

    payload = serialize_pipeline_result(result)

    assert len(payload["papers"]) == 500
    assert len(payload["venues"]) == 1
    venue = payload["venues"][0]
    assert venue["paper_count"] == 500
    assert venue["average_citation_count"] == 249.5


def test_normalized_legacy_result_reapplies_public_venue_and_direction_window():
    papers = [
        _paper("paper-000", citation_count=10),
        _paper("paper-001", citation_count=0),
    ]
    normalized = normalize_result_payload(
        {
            "papers": [paper.to_dict() for paper in papers],
            "sources": [],
            "venues": [
                {
                    "venue_id": "venue:window",
                    "name": "Boundary Journal",
                    "paper_ids": ["paper-000", "paper-001"],
                    "paper_count": 2,
                    "average_citation_count": 5.0,
                    "source": ["crossref"],
                }
            ],
            "keywords": [],
            "summary": {},
            "limits": {"papers": 1, "keywords": 200},
            "quality_report": {},
            "totals": {},
            "suggestions": [],
            "direction_recommendations": [
                {
                    "direction_id": "emerging:keep",
                    "direction_type": "emerging",
                    "representative_paper_ids": ["paper-000"],
                    "related_papers": [],
                },
                {
                    "direction_id": "bridging:drop",
                    "direction_type": "bridging",
                    "representative_paper_ids": ["paper-001"],
                    "related_papers": [],
                },
            ],
            "diagnostics": {
                "direction_readiness_messages": [
                    "已生成 1 个新兴方向、1 个交叉方向和 0 个基础方向。"
                ]
            },
        }
    )

    assert [paper["paper_id"] for paper in normalized["papers"]] == [
        "paper-000"
    ]
    assert normalized["venues"][0]["paper_count"] == 1
    assert normalized["venues"][0]["average_citation_count"] == 10.0
    assert [
        direction["direction_id"]
        for direction in normalized["direction_recommendations"]
    ] == ["emerging:keep"]
    assert any(
        "交叉方向数据不足" in message
        for message in normalized["diagnostics"][
            "direction_readiness_messages"
        ]
    )


def test_public_window_drops_empty_directions_and_rebuilds_readiness():
    papers = [
        _paper("paper-000"),
        _paper("paper-001"),
    ]
    result = run_pipeline(
        "direction window",
        2024,
        2024,
        papers,
    )
    result.papers = papers
    result.direction_recommendations = [
        _direction("emerging:keep", "emerging", "paper-000"),
        _direction("bridging:drop", "bridging", "paper-001"),
        _direction("foundational:keep", "foundational", "paper-000"),
    ]
    result.direction_readiness_messages = [
        "已生成 1 个新兴方向、1 个交叉方向和 1 个基础方向；"
        "均只作为候选阅读线索。"
    ]

    payload = serialize_pipeline_result(result, paper_limit=1)

    assert [
        direction["direction_id"]
        for direction in payload["direction_recommendations"]
    ] == [
        "emerging:keep",
        "foundational:keep",
    ]
    assert all(
        direction["representative_paper_ids"]
        for direction in payload["direction_recommendations"]
    )
    readiness = payload["diagnostics"][
        "direction_readiness_messages"
    ]
    assert any(
        "已生成 1 个新兴方向、0 个交叉方向和 1 个基础方向"
        in message
        for message in readiness
    )
    assert any(
        "交叉方向数据不足" in message
        for message in readiness
    )
    assert any(
        "公开论文窗口" in message
        for message in readiness
    )


def test_direction_citation_edges_require_both_endpoints_to_be_representative():
    graph = nx.DiGraph()
    graph.add_edge("representative-a", "representative-b")
    graph.add_edge("outside-a", "representative-a")
    graph.add_edge("representative-b", "outside-b")

    support = _citation_edge_support(
        graph,
        {
            "representative-a",
            "representative-b",
            "outside-a",
            "outside-b",
        },
        {
            "representative-a",
            "representative-b",
        },
    )

    assert support == 1


def test_one_source_absolute_deadline_keeps_other_successful_results(
    tmp_path,
):
    observed_deadlines: list[float | None] = []

    def crossref_fetcher(*_args, **_kwargs):
        return [
            _paper(
                "successful-crossref",
                source="crossref",
            )
        ]

    def openalex_fetcher(*_args, deadline=None, **_kwargs):
        observed_deadlines.append(deadline)
        raise DeadlineExceededError("absolute deadline reached")

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        runner=PipelineRunner(
            fetchers={
                "crossref": crossref_fetcher,
                "openalex": openalex_fetcher,
            },
            source_start_interval_seconds=0,
        ),
    )
    try:
        created = manager.create_search(
            SearchRequest(
                topic="absolute deadline",
                start_year=2024,
                end_year=2024,
                sources=["crossref", "openalex"],
                limit_per_source=5,
                timeout_seconds=2,
            )
        )
        finished = _wait_for_job(manager, created.job_id)
        payload = manager.get_result(created.job_id)

        assert observed_deadlines
        assert observed_deadlines == [observed_deadlines[0]]
        assert observed_deadlines[0] is not None
        assert observed_deadlines[0] > time.monotonic()
        assert finished.status == "partial"
        assert payload is not None
        assert [paper["paper_id"] for paper in payload["papers"]] == [
            "successful-crossref"
        ]
        assert {
            source["source"]: source["status"]
            for source in payload["sources"]
        } == {
            "crossref": "success",
            "openalex": "timed_out",
        }
        openalex = next(
            source
            for source in payload["sources"]
            if source["source"] == "openalex"
        )
        assert openalex["error_code"] == "deadline_exceeded"
        assert "绝对截止时间" in openalex["error"]
    finally:
        manager.shutdown()


def test_missing_hashed_asset_returns_404_instead_of_spa_html(tmp_path):
    static_dir = tmp_path / "dist"
    assets_dir = static_dir / "assets"
    assets_dir.mkdir(parents=True)
    (static_dir / "index.html").write_text(
        "<div id=\"root\"></div>",
        encoding="utf-8",
    )
    (assets_dir / "present.js").write_text(
        "console.log('present')",
        encoding="utf-8",
    )
    manager = JobManager(data_dir=tmp_path / "jobs")
    client = TestClient(
        create_app(
            job_manager=manager,
            static_dir=static_dir,
        )
    )
    try:
        missing_asset = client.get("/assets/missing-hash.js")
        deep_link = client.get("/workspace/results/example")

        assert missing_asset.status_code == 404
        assert missing_asset.json()["detail"]["code"] == "asset_not_found"
        assert deep_link.status_code == 200
        assert "text/html" in deep_link.headers["content-type"]
    finally:
        manager.shutdown()


def test_retry_snapshot_omits_raw_source_records_and_keeps_analysis_fields():
    secret = "retry-snapshot-raw-secret"
    paper = _paper(
        "compact-snapshot",
        raw={"id": "compact-snapshot", "payload": secret * 1000},
        source_records=[
            {
                "paper_id": "compact-snapshot",
                "source": "crossref",
                "raw": {"payload": secret * 1000},
            }
        ],
    )
    result = run_pipeline(
        "compact retry snapshot",
        2024,
        2024,
        [paper],
    )

    snapshot = serialize_retry_snapshot(result)
    serialized = json.dumps(snapshot, ensure_ascii=False)
    stored_paper = snapshot["papers"][0]

    assert stored_paper["paper_id"] == "compact-snapshot"
    assert stored_paper["authors"] == ["Alice Chen"]
    assert stored_paper["keywords"] == [
        "software testing",
        "reliability",
    ]
    assert "raw" not in stored_paper
    assert "source_records" not in stored_paper
    assert secret not in serialized
    assert len(serialized) < 10_000
