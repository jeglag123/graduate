import json
from copy import deepcopy
from pathlib import Path

import pytest

from src.models import Citation, Paper
from src.pipeline import PipelineResult, run_pipeline
from src.utils.errors import ValidationError


FIXTURE_DIR = Path(__file__).parent / "fixtures"


def load_fixture():
    papers_data = json.loads(
        (FIXTURE_DIR / "sample_papers.json").read_text(encoding="utf-8")
    )
    citations_data = json.loads(
        (FIXTURE_DIR / "sample_citations.json").read_text(encoding="utf-8")
    )
    return (
        [Paper.from_dict(item) for item in papers_data],
        [Citation.from_dict(item) for item in citations_data],
    )


def test_run_pipeline_completes_an_offline_end_to_end_analysis():
    papers, citations = load_fixture()

    result = run_pipeline(
        "observability resilience security",
        2023,
        2024,
        papers,
        citations,
        top_n=5,
    )

    assert isinstance(result, PipelineResult)
    assert result.topic == "observability resilience security"
    assert result.start_year == 2023
    assert result.end_year == 2024
    assert result.source_counts == {
        "arxiv": 1,
        "crossref": 3,
        "openalex": 3,
        "semantic_scholar": 1,
    }
    assert result.deduplicate_result.total_count == 8
    assert result.unique_count == 7
    assert result.duplicate_count == 1
    assert result.duplicate_rate == pytest.approx(1 / 8)
    assert result.trend_report.papers_by_year == {2023: 3, 2024: 4}
    assert result.keyword_graph.number_of_nodes() > 0
    assert result.citation_count == 3
    assert list(result.citation_graph.edges()) == [
        ("paper-04", "paper-01"),
        ("paper-05", "paper-02"),
        ("paper-07", "paper-06"),
    ]
    assert {data["term"] for _, data in result.keyword_graph.nodes(data=True)} >= {
        "observability",
        "resilience",
        "security",
    }
    assert len(result.suggestions) >= 3
    assert all(suggestion.representative_paper_ids for suggestion in result.suggestions)
    assert any("数据满足" in message for message in result.readiness_messages)


def test_run_pipeline_is_deterministic_and_does_not_mutate_inputs():
    papers, citations = load_fixture()
    original_papers = deepcopy(papers)
    original_citations = deepcopy(citations)

    forward = run_pipeline(
        "observability resilience security",
        2023,
        2024,
        papers,
        citations,
    )
    reverse = run_pipeline(
        "observability resilience security",
        2023,
        2024,
        list(reversed(papers)),
        list(reversed(citations)),
    )

    assert [item.title for item in forward.suggestions] == [
        item.title for item in reverse.suggestions
    ]
    assert list(forward.keyword_graph.nodes()) == list(
        reverse.keyword_graph.nodes()
    )
    assert list(forward.keyword_graph.edges()) == list(
        reverse.keyword_graph.edges()
    )
    assert list(forward.citation_graph.edges()) == list(
        reverse.citation_graph.edges()
    )
    assert papers == original_papers
    assert citations == original_citations


def test_run_pipeline_returns_a_reportable_empty_state():
    result = run_pipeline("empty topic", 2020, 2026, [], [])

    assert isinstance(result, PipelineResult)
    assert result.papers == []
    assert result.citations == []
    assert result.keywords == []
    assert result.trend_report.papers_by_year == {}
    assert result.keyword_graph.number_of_nodes() == 0
    assert result.citation_graph.number_of_edges() == 0
    assert result.suggestions == []
    assert result.readiness_messages
    assert any("论文数据不足" in message for message in result.readiness_messages)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (
            {
                "topic": " ",
                "start_year": 2023,
                "end_year": 2024,
                "papers": [],
                "citations": [],
            },
            "topic",
        ),
        (
            {
                "topic": "testing",
                "start_year": 2025,
                "end_year": 2024,
                "papers": [],
                "citations": [],
            },
            "start_year",
        ),
        (
            {
                "topic": "testing",
                "start_year": 2023,
                "end_year": 2024,
                "papers": "not-a-list",
                "citations": [],
            },
            "papers",
        ),
        (
            {
                "topic": "testing",
                "start_year": 2023,
                "end_year": 2024,
                "papers": [],
                "citations": [{"source": "openalex"}],
            },
            "Citation",
        ),
        (
            {
                "topic": "testing",
                "start_year": 2023,
                "end_year": 2024,
                "papers": [],
                "citations": [],
                "top_n": 0,
            },
            "top_n",
        ),
    ],
)
def test_run_pipeline_rejects_invalid_inputs(kwargs, message):
    with pytest.raises(ValidationError, match=message):
        run_pipeline(**kwargs)
