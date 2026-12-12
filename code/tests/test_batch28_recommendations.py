from __future__ import annotations

from copy import deepcopy
import time

import networkx as nx
from fastapi.testclient import TestClient

from src.analysis import (
    analyze_trends,
    build_citation_graph,
    build_keyword_graph,
    extract_keywords,
)
from src.analysis.trends import TrendReport
from src.models import Citation, Paper
from web.app import create_app
from web.jobs import JobManager, PipelineRunner
from web.schemas import SearchRequest


def _paper(
    paper_id: str,
    year: int,
    keywords: list[str],
    *,
    citation_count: int = 0,
    doi: str | None = None,
) -> Paper:
    return Paper(
        paper_id=paper_id,
        doi=doi or f"10.1000/{paper_id}",
        title=f"Study {paper_id}",
        year=year,
        venue="Research Journal",
        authors=["Alice Example"],
        keywords=keywords,
        abstract=f"Abstract for {paper_id}.",
        citation_count=citation_count,
        source=["crossref"],
        raw={"id": paper_id},
    )


def _direction_inputs():
    papers = [
        _paper(
            "p1",
            2023,
            ["stable-core", "bridge-a", "legacy-topic"],
            citation_count=3,
        ),
        _paper(
            "p2",
            2023,
            ["stable-core", "bridge-b", "legacy-topic"],
            citation_count=2,
        ),
        _paper(
            "p3",
            2023,
            ["bridge-a", "bridge-b", "legacy-topic"],
            citation_count=1,
        ),
        _paper(
            "p4",
            2023,
            ["stable-core", "bridge-a"],
        ),
        _paper(
            "p5",
            2024,
            ["stable-core", "bridge-a", "emerging-x"],
            citation_count=4,
        ),
        _paper(
            "p6",
            2024,
            ["stable-core", "bridge-b", "emerging-x"],
            citation_count=3,
        ),
        _paper(
            "p7",
            2024,
            ["emerging-x", "bridge-a"],
            citation_count=2,
        ),
        _paper(
            "p8",
            2024,
            [
                "stable-core",
                "bridge-b",
                "bridge-a",
                "emerging-x",
            ],
            citation_count=5,
        ),
    ]
    keywords = extract_keywords(papers, top_n=None)
    trend = analyze_trends(papers, keywords)
    graph = build_keyword_graph(papers, keywords=keywords)
    citation_graph = build_citation_graph(
        [
            Citation(
                citation_id="c1",
                source_paper_id="p1",
                target_paper_id="p8",
                source="crossref",
            ),
            Citation(
                citation_id="c2",
                source_paper_id="p5",
                target_paper_id="p8",
                source="crossref",
            ),
        ]
    )
    return trend, graph, citation_graph, papers


def _wait_for_job(manager: JobManager, job_id: str):
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        job = manager.get_job(job_id)
        if job.is_terminal:
            return job
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def test_direction_recommendations_cover_three_types_with_traceable_evidence():
    from src.analysis.direction_recommendation import (
        DirectionRecommendation,
        recommend_directions,
    )

    trend, graph, citation_graph, papers = _direction_inputs()

    directions = recommend_directions(
        trend,
        graph,
        citation_graph,
        papers,
        top_per_type=1,
        related_limit=4,
    )

    assert all(
        isinstance(direction, DirectionRecommendation)
        for direction in directions
    )
    assert {
        direction.direction_type for direction in directions
    } == {"emerging", "bridging", "foundational"}
    paper_ids = {paper.paper_id for paper in papers}
    for direction in directions:
        assert direction.title
        assert direction.keywords
        assert direction.reason
        assert direction.representative_paper_ids
        assert set(direction.representative_paper_ids) <= paper_ids
        assert 0.0 <= direction.confidence <= 1.0
        assert direction.evidence["keyword_evidence"]
        assert direction.evidence["citation_support"] >= 0
        assert direction.evidence["signal_components"]
        assert "研究空白" not in direction.reason
        assert "线索" in direction.reason
        assert direction.related_papers
        assert all(
            recommendation.paper_id
            not in direction.representative_paper_ids
            for recommendation in direction.related_papers
        )


def test_related_papers_are_ranked_deduplicated_and_explain_matching():
    from src.analysis.direction_recommendation import (
        recommend_directions,
    )

    trend, graph, citation_graph, papers = _direction_inputs()
    duplicate = deepcopy(next(p for p in papers if p.paper_id == "p5"))
    duplicate.paper_id = "p5-doi-duplicate"
    duplicate.title = "Duplicate DOI record"
    expanded = papers + [duplicate]

    directions = recommend_directions(
        trend,
        graph,
        citation_graph,
        expanded,
        top_per_type=1,
        related_limit=8,
    )
    assert directions

    for direction in directions:
        scores = [
            recommendation.score
            for recommendation in direction.related_papers
        ]
        assert scores == sorted(scores, reverse=True)
        related_ids = [
            recommendation.paper_id
            for recommendation in direction.related_papers
        ]
        assert len(related_ids) == len(set(related_ids))
        dois = [
            recommendation.doi.casefold()
            for recommendation in direction.related_papers
            if recommendation.doi
        ]
        assert len(dois) == len(set(dois))
        assert all(
            "关键词" in recommendation.match_reason
            or "图邻接" in recommendation.match_reason
            or "引用" in recommendation.match_reason
            for recommendation in direction.related_papers
        )
        assert all(
            recommendation.evidence["metadata_completeness"] > 0
            for recommendation in direction.related_papers
        )


def test_direction_output_is_stable_and_inputs_are_not_mutated():
    from src.analysis.direction_recommendation import (
        recommend_directions,
    )

    trend, graph, citation_graph, papers = _direction_inputs()
    original = deepcopy((trend, graph, citation_graph, papers))
    reordered_graph = nx.Graph()
    reordered_graph.graph.update(graph.graph)
    for node, attributes in reversed(list(graph.nodes(data=True))):
        reordered_graph.add_node(node, **deepcopy(attributes))
    for source, target, attributes in reversed(
        list(graph.edges(data=True))
    ):
        reordered_graph.add_edge(
            source,
            target,
            **deepcopy(attributes),
        )

    forward = recommend_directions(
        trend,
        graph,
        citation_graph,
        papers,
        top_per_type=1,
    )
    reordered = recommend_directions(
        trend,
        reordered_graph,
        citation_graph,
        list(reversed(papers)),
        top_per_type=1,
    )

    assert forward == reordered
    assert trend == original[0]
    assert nx.utils.graphs_equal(graph, original[1])
    assert nx.utils.graphs_equal(citation_graph, original[2])
    assert papers == original[3]


def test_insufficient_data_returns_empty_directions_with_reasons():
    from src.analysis.direction_recommendation import (
        explain_direction_readiness,
        recommend_directions,
    )

    report = TrendReport(
        papers_by_year={},
        keyword_frequency_by_year={},
        rising_keywords=[],
        stable_keywords=[],
        declining_keywords=[],
    )

    assert recommend_directions(
        report,
        nx.Graph(),
        nx.DiGraph(),
        [],
    ) == []
    messages = explain_direction_readiness(
        report,
        nx.Graph(),
        nx.DiGraph(),
        [],
    )
    assert messages
    assert any("论文数据不足" in message for message in messages)
    assert any("关键词图" in message for message in messages)


def test_empty_citation_graph_is_explicit_and_does_not_block_directions():
    from src.analysis.direction_recommendation import (
        recommend_directions,
    )

    trend, graph, _citation_graph, papers = _direction_inputs()
    directions = recommend_directions(
        trend,
        graph,
        nx.DiGraph(),
        papers,
        top_per_type=1,
    )

    assert directions
    assert any(
        "引用图" in gap
        for direction in directions
        for gap in direction.data_gaps
    )


def test_result_api_exposes_typed_direction_recommendations_without_raw_data(
    tmp_path,
):
    _trend, _graph, _citation_graph, papers = _direction_inputs()
    papers[0].raw["sentinel_secret"] = "super-secret-value"

    manager = JobManager(
        data_dir=tmp_path / "jobs",
        retention_days=None,
        runner=PipelineRunner(
            fetchers={"crossref": lambda *_args, **_kwargs: papers},
            source_start_interval_seconds=0,
        ),
    )
    created = manager.create_search(
        SearchRequest(
            topic="direction discovery",
            start_year=2023,
            end_year=2024,
            sources=["crossref"],
            limit_per_source=20,
            timeout_seconds=3,
            include_references=False,
        )
    )
    try:
        job = _wait_for_job(manager, created.job_id)
        assert job.status in {"completed", "partial"}

        client = TestClient(
            create_app(
                job_manager=manager,
                static_dir=tmp_path / "static",
            )
        )
        response = client.get(f"/api/jobs/{created.job_id}/result")

        assert response.status_code == 200
        payload = response.json()
        assert isinstance(payload["direction_recommendations"], list)
        assert payload["direction_recommendations"]
        assert {
            direction["direction_type"]
            for direction in payload["direction_recommendations"]
        } == {"emerging", "bridging", "foundational"}
        assert payload["diagnostics"]["direction_readiness_messages"]
        assert "super-secret-value" not in response.text
        assert '"raw"' not in response.text
    finally:
        manager.shutdown()
