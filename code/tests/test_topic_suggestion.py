import math
from copy import deepcopy
from typing import get_type_hints

import networkx as nx
import pytest

from src.analysis import analyze_trends
from src.analysis.keyword_graph import build_keyword_graph
from src.analysis.keywords import extract_keywords
from src.analysis.trends import TrendReport
from src.models import Citation, Paper


def make_paper(
    paper_id,
    *,
    year,
    keywords,
    citation_count=0,
):
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=" ".join(keywords),
        year=year,
        keywords=keywords,
        citation_count=citation_count,
        source=["test"],
        raw={"id": paper_id},
    )


def sufficient_inputs():
    papers = [
        make_paper(
            "paper-a",
            year=2023,
            keywords=["alpha", "beta", "gamma"],
            citation_count=5,
        ),
        make_paper(
            "paper-b",
            year=2023,
            keywords=["alpha", "beta", "gamma"],
            citation_count=3,
        ),
        make_paper(
            "paper-c",
            year=2024,
            keywords=["alpha", "beta", "gamma"],
            citation_count=2,
        ),
        make_paper(
            "paper-d",
            year=2024,
            keywords=["alpha", "beta", "gamma"],
            citation_count=1,
        ),
    ]
    keywords = extract_keywords(papers, top_n=None)
    trend_report = analyze_trends(papers, keywords)
    keyword_graph = build_keyword_graph(papers)
    citations = [
        Citation(
            citation_id="citation-a",
            source_paper_id="paper-a",
            target_paper_id="paper-c",
            source="test",
        ),
        Citation(
            citation_id="citation-b",
            source_paper_id="paper-a",
            target_paper_id="paper-d",
            source="test",
        ),
    ]
    from src.analysis.citation_graph import build_citation_graph

    citation_graph = build_citation_graph(citations)
    return trend_report, keyword_graph, citation_graph, papers


def symmetric_inputs(terms):
    papers = [
        make_paper(
            f"paper-{year}-{index}",
            year=year,
            keywords=terms,
            citation_count=index,
        )
        for year in (2023, 2024)
        for index in (1, 2)
    ]
    keywords = extract_keywords(papers, top_n=None)
    trend_report = analyze_trends(papers, keywords)
    keyword_graph = build_keyword_graph(papers)
    return trend_report, keyword_graph, nx.DiGraph(), papers


def metric_inputs(
    frequencies,
    growth_rates,
    *,
    citation_counts=None,
    graph=None,
):
    terms = ["alpha", "beta", "gamma"]
    citation_counts = citation_counts or {}
    papers = []
    for term in terms:
        for year in (2023, 2024):
            papers.append(
                make_paper(
                    f"{term}-{year}",
                    year=year,
                    keywords=[term],
                    citation_count=citation_counts.get(term, 0),
                )
            )
    if graph is None:
        graph = nx.Graph()
        for term in terms:
            graph.add_node(
                term,
                term=term,
                paper_ids=[f"{term}-2023", f"{term}-2024"],
            )
    report = TrendReport(
        papers_by_year={2023: 3, 2024: 3},
        keyword_frequency_by_year=frequencies,
        rising_keywords=[],
        stable_keywords=[],
        declining_keywords=[],
        growth_rates=growth_rates,
    )
    return report, graph, nx.DiGraph(), papers


def test_sufficient_data_builds_explainable_suggestions():
    from src.analysis.topic_suggestion import TopicSuggestion, recommend_topics

    trend_report, keyword_graph, citation_graph, papers = sufficient_inputs()

    suggestions = recommend_topics(
        trend_report,
        keyword_graph,
        citation_graph,
        papers,
    )

    assert len(suggestions) >= 3
    assert all(isinstance(item, TopicSuggestion) for item in suggestions)
    assert [item.keywords[0] for item in suggestions] == [
        "alpha",
        "beta",
        "gamma",
    ]
    for suggestion in suggestions:
        assert suggestion.title
        assert suggestion.keywords
        assert suggestion.representative_paper_ids
        assert set(suggestion.representative_paper_ids) <= {
            paper.paper_id for paper in papers
        }
        assert "2023" in suggestion.trend_evidence
        assert "2024" in suggestion.trend_evidence
        assert "频次" in suggestion.reason
        assert "增长率" in suggestion.reason
        assert "中心性" in suggestion.reason
        assert "引用" in suggestion.reason
        assert math.isfinite(suggestion.confidence)
        assert 0.0 <= suggestion.confidence <= 1.0
        assert set(suggestion.score_components) == {
            "frequency",
            "growth",
            "centrality",
            "citation",
        }
        assert set(suggestion.score_weights) == {
            "frequency",
            "growth",
            "centrality",
            "citation",
        }
        weighted_total = sum(
            suggestion.score_components[name]
            * suggestion.score_weights[name]
            for name in suggestion.score_components
        )
        assert weighted_total == pytest.approx(
            suggestion.confidence,
            abs=1e-5,
        )


def test_suggestions_use_trend_clues_without_overclaiming_discovery():
    from src.analysis.topic_suggestion import recommend_topics

    suggestions = recommend_topics(*sufficient_inputs())
    rendered = "\n".join(
        f"{item.title}\n{item.trend_evidence}\n{item.reason}"
        for item in suggestions
    )

    assert "自动发现研究空白" not in rendered
    assert "发现研究空白" not in rendered
    assert "研究空白" not in rendered
    assert "趋势线索" in rendered


@pytest.mark.parametrize(
    "papers",
    [
        [],
        [
            make_paper(
                "single-paper",
                year=2024,
                keywords=["alpha", "beta", "gamma"],
            )
        ],
    ],
)
def test_empty_or_single_paper_data_returns_no_suggestions(papers):
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    keywords = extract_keywords(papers, top_n=None)
    report = analyze_trends(papers, keywords)
    graph = build_keyword_graph(papers)

    assert recommend_topics(report, graph, nx.DiGraph(), papers) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        nx.DiGraph(),
        papers,
    )
    assert messages
    assert any("至少需要 3 篇" in message for message in messages)


def test_missing_keyword_graph_returns_no_suggestions_and_explains_why():
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    report, _graph, citation_graph, papers = sufficient_inputs()
    empty_graph = nx.Graph()

    assert recommend_topics(
        report,
        empty_graph,
        citation_graph,
        papers,
    ) == []
    messages = explain_suggestion_readiness(
        report,
        empty_graph,
        citation_graph,
        papers,
    )
    assert any("关键词图" in message for message in messages)


def test_missing_years_return_no_suggestions_and_explain_why():
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    papers = [
        make_paper(
            f"paper-{index}",
            year=None,
            keywords=["alpha", "beta", "gamma"],
        )
        for index in range(3)
    ]
    keywords = extract_keywords(papers, top_n=None)
    report = analyze_trends(papers, keywords)
    graph = build_keyword_graph(papers)

    assert recommend_topics(report, graph, nx.DiGraph(), papers) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        nx.DiGraph(),
        papers,
    )
    assert any("年份" in message for message in messages)


def test_inconsistent_report_cannot_bypass_missing_paper_years():
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    papers = [
        make_paper(
            f"paper-{index}",
            year=None,
            keywords=["alpha", "beta", "gamma"],
        )
        for index in range(3)
    ]
    graph = nx.Graph()
    for term in ("alpha", "beta", "gamma"):
        graph.add_node(
            term,
            term=term,
            paper_ids=[paper.paper_id for paper in papers],
        )
    report = TrendReport(
        papers_by_year={2023: 2, 2024: 2},
        keyword_frequency_by_year={
            "alpha": {2023: 1, 2024: 2},
            "beta": {2023: 1, 2024: 2},
            "gamma": {2023: 1, 2024: 2},
        },
        rising_keywords=["alpha", "beta", "gamma"],
        stable_keywords=[],
        declining_keywords=[],
        growth_rates={
            "alpha": 1.0,
            "beta": 1.0,
            "gamma": 1.0,
        },
    )

    assert recommend_topics(
        report,
        graph,
        nx.DiGraph(),
        papers,
    ) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        nx.DiGraph(),
        papers,
    )
    assert any("年份数据不足" in message for message in messages)
    assert all("数据满足" not in message for message in messages)


@pytest.mark.parametrize(
    ("frequency_by_year", "growth_rate"),
    [
        ({2024: 2}, 1.0),
        ({2030: 1, 2031: 2}, 1.0),
        ({2023: 2, 2024: 2}, 3.0),
    ],
)
def test_inconsistent_or_single_year_trend_is_not_used_as_evidence(
    frequency_by_year,
    growth_rate,
):
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    papers = [
        make_paper(
            f"paper-{year}-{index}",
            year=year,
            keywords=["alpha", "beta", "gamma"],
        )
        for year in (2023, 2024)
        for index in (1, 2)
    ]
    graph = build_keyword_graph(papers)
    report = TrendReport(
        papers_by_year={2023: 2, 2024: 2},
        keyword_frequency_by_year={
            term: frequency_by_year
            for term in ("alpha", "beta", "gamma")
        },
        rising_keywords=["alpha", "beta", "gamma"],
        stable_keywords=[],
        declining_keywords=[],
        growth_rates={
            term: growth_rate
            for term in ("alpha", "beta", "gamma")
        },
    )

    assert recommend_topics(
        report,
        graph,
        nx.DiGraph(),
        papers,
    ) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        nx.DiGraph(),
        papers,
    )
    assert any("趋势" in message for message in messages)
    assert all("数据满足" not in message for message in messages)


def test_missing_representative_papers_are_not_used_as_evidence():
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    report, graph, citation_graph, papers = sufficient_inputs()
    graph = deepcopy(graph)
    for _node, attributes in graph.nodes(data=True):
        attributes["paper_ids"] = []

    assert recommend_topics(report, graph, citation_graph, papers) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        citation_graph,
        papers,
    )
    assert any("代表论文" in message for message in messages)


def test_top_n_only_truncates_ranked_suggestions():
    from src.analysis.topic_suggestion import recommend_topics

    terms = ["alpha", "beta", "gamma", "delta", "epsilon"]
    inputs = symmetric_inputs(terms)

    suggestions = recommend_topics(*inputs, top_n=2)

    assert len(suggestions) == 2
    assert [item.keywords[0] for item in suggestions] == ["alpha", "beta"]


@pytest.mark.parametrize("top_n", [0, -1, True, 1.5, "2"])
def test_invalid_top_n_returns_no_suggestions_and_explains_why(top_n):
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    inputs = symmetric_inputs(["alpha", "beta", "gamma"])

    assert recommend_topics(*inputs, top_n=top_n) == []
    messages = explain_suggestion_readiness(*inputs, top_n=top_n)
    assert any("top_n" in message for message in messages)
    assert all("数据满足" not in message for message in messages)


def test_equal_scores_are_ordered_by_normalized_keyword():
    from src.analysis.topic_suggestion import recommend_topics

    suggestions = recommend_topics(
        *symmetric_inputs(["gamma", "alpha", "delta", "beta", "epsilon"]),
        top_n=10,
    )

    assert [item.keywords[0] for item in suggestions] == [
        "alpha",
        "beta",
        "delta",
        "epsilon",
        "gamma",
    ]
    assert len({item.confidence for item in suggestions}) == 1


def test_confidence_is_bounded_by_explicit_metrics():
    from src.analysis.topic_suggestion import recommend_topics

    papers = []
    citation_counts = {"alpha": 100, "beta": 10, "gamma": 1}
    for term in ("alpha", "beta", "gamma"):
        citation_count = citation_counts[term]
        papers.extend(
            [
                make_paper(
                    f"{term}-2023",
                    year=2023,
                    keywords=[term],
                    citation_count=citation_count // 2,
                ),
                make_paper(
                    f"{term}-2024",
                    year=2024,
                    keywords=[term],
                    citation_count=citation_count,
                ),
            ]
        )
    graph = nx.Graph()
    for index, term in enumerate(("alpha", "beta", "gamma")):
        graph.add_node(
            term,
            term=term,
            paper_ids=[f"{term}-2023", f"{term}-2024"],
        )
    graph.add_edge("alpha", "beta")
    graph.add_edge("alpha", "gamma")
    report = TrendReport(
        papers_by_year={2023: 3, 2024: 3},
        keyword_frequency_by_year={
            "alpha": {2023: 1, 2024: 4},
            "beta": {2023: 1, 2024: 2},
            "gamma": {2023: 1, 2024: 1},
        },
        rising_keywords=["alpha", "beta"],
        stable_keywords=["gamma"],
        declining_keywords=[],
        growth_rates={
            "alpha": 3.0,
            "beta": 1.0,
            "gamma": 0.0,
        },
    )

    suggestions = recommend_topics(
        report,
        graph,
        nx.DiGraph(),
        papers,
        top_n=3,
    )

    assert suggestions[0].keywords == ["alpha"]
    assert suggestions[0].confidence == pytest.approx(1.0)
    assert all(
        0.0 <= suggestion.confidence <= 1.0
        for suggestion in suggestions
    )


def test_frequency_changes_confidence_when_other_metrics_match():
    from src.analysis.topic_suggestion import recommend_topics

    suggestions = recommend_topics(
        *metric_inputs(
            {
                "alpha": {2023: 1, 2024: 1},
                "beta": {2023: 2, 2024: 2},
                "gamma": {2023: 2, 2024: 2},
            },
            {"alpha": 0.0, "beta": 0.0, "gamma": 0.0},
        )
    )
    by_term = {item.keywords[0]: item for item in suggestions}

    assert by_term["beta"].confidence > by_term["alpha"].confidence


def test_growth_changes_confidence_when_frequency_total_matches():
    from src.analysis.topic_suggestion import recommend_topics

    suggestions = recommend_topics(
        *metric_inputs(
            {
                "alpha": {2023: 1, 2024: 3},
                "beta": {2023: 2, 2024: 2},
                "gamma": {2023: 2, 2024: 2},
            },
            {"alpha": 2.0, "beta": 0.0, "gamma": 0.0},
        )
    )
    by_term = {item.keywords[0]: item for item in suggestions}

    assert by_term["alpha"].confidence > by_term["beta"].confidence


def test_zero_baseline_emerging_keyword_produces_explainable_suggestion():
    from src.analysis.topic_suggestion import recommend_topics

    report, graph, citation_graph, papers = metric_inputs(
        {
            "alpha": {2023: 0, 2024: 2},
            "beta": {2023: 2, 2024: 2},
            "gamma": {2023: 2, 2024: 2},
        },
        {"alpha": None, "beta": 0.0, "gamma": 0.0},
    )
    report.emerging_keywords = ["alpha"]
    report.comparison_windows = {
        "alpha": (2023, 2024),
        "beta": (2023, 2024),
        "gamma": (2023, 2024),
    }

    suggestions = recommend_topics(
        report,
        graph,
        citation_graph,
        papers,
        top_n=3,
    )
    by_term = {item.keywords[0]: item for item in suggestions}

    assert "alpha" in by_term
    assert "零基期" in by_term["alpha"].trend_evidence
    assert "2023-2024" in by_term["alpha"].trend_evidence
    assert "有限增长率不适用" in by_term["alpha"].reason


def test_centrality_changes_confidence_when_other_metrics_match():
    from src.analysis.topic_suggestion import recommend_topics

    graph = nx.Graph()
    for term in ("alpha", "beta", "gamma"):
        graph.add_node(
            term,
            term=term,
            paper_ids=[f"{term}-2023", f"{term}-2024"],
        )
    graph.add_edge("alpha", "beta")
    graph.add_edge("alpha", "gamma")
    suggestions = recommend_topics(
        *metric_inputs(
            {
                "alpha": {2023: 1, 2024: 2},
                "beta": {2023: 1, 2024: 2},
                "gamma": {2023: 1, 2024: 2},
            },
            {"alpha": 1.0, "beta": 1.0, "gamma": 1.0},
            graph=graph,
        )
    )
    by_term = {item.keywords[0]: item for item in suggestions}

    assert by_term["alpha"].confidence > by_term["beta"].confidence


def test_citation_support_changes_confidence_when_other_metrics_match():
    from src.analysis.topic_suggestion import recommend_topics

    suggestions = recommend_topics(
        *metric_inputs(
            {
                "alpha": {2023: 1, 2024: 2},
                "beta": {2023: 1, 2024: 2},
                "gamma": {2023: 1, 2024: 2},
            },
            {"alpha": 1.0, "beta": 1.0, "gamma": 1.0},
            citation_counts={"alpha": 100, "beta": 1, "gamma": 1},
        )
    )
    by_term = {item.keywords[0]: item for item in suggestions}

    assert by_term["alpha"].confidence > by_term["beta"].confidence


def test_extreme_integer_metrics_are_clamped_without_overflow():
    from src.analysis.topic_suggestion import recommend_topics

    huge = 10**400
    suggestions = recommend_topics(
        *metric_inputs(
            {
                "alpha": {2023: huge, 2024: huge * 2},
                "beta": {2023: huge, 2024: huge * 2},
                "gamma": {2023: huge, 2024: huge * 2},
            },
            {"alpha": 1.0, "beta": 1.0, "gamma": 1.0},
        )
    )

    assert len(suggestions) == 3
    assert all(
        math.isfinite(item.confidence)
        and 0.0 <= item.confidence <= 1.0
        for item in suggestions
    )


def test_duplicate_graph_terms_and_papers_do_not_create_duplicate_suggestions():
    from src.analysis.topic_suggestion import recommend_topics

    report, _graph, citation_graph, papers = sufficient_inputs()
    graph = nx.Graph()
    for term in ("alpha", "beta", "gamma"):
        graph.add_node(
            f"{term}-lower",
            term=term,
            paper_ids=["paper-a", "paper-b"],
        )
        graph.add_node(
            f"{term}-upper",
            term=term.upper(),
            paper_ids=["paper-c", "paper-d"],
        )
    duplicate_papers = papers + [deepcopy(papers[0]), deepcopy(papers[1])]

    suggestions = recommend_topics(
        report,
        graph,
        citation_graph,
        duplicate_papers,
        top_n=10,
    )

    assert [item.keywords[0] for item in suggestions] == [
        "alpha",
        "beta",
        "gamma",
    ]
    assert len(suggestions) == 3
    assert all(len(set(item.representative_paper_ids)) == 3 for item in suggestions)


def test_conflicting_duplicate_records_do_not_depend_on_input_order():
    from src.analysis.topic_suggestion import recommend_topics

    report, _graph, citation_graph, papers = sufficient_inputs()
    graph = nx.Graph()
    for term in ("alpha", "beta", "gamma"):
        graph.add_node(term, term=term)
    graph.add_edge("alpha", "beta")
    conflict = deepcopy(papers[0])
    conflict.keywords = ["zeta"]
    forward_papers = papers + [conflict]
    reverse_papers = list(reversed(papers + [conflict]))

    forward = recommend_topics(
        report,
        graph,
        citation_graph,
        forward_papers,
    )
    reverse = recommend_topics(
        report,
        graph,
        citation_graph,
        reverse_papers,
    )

    assert forward == reverse
    assert all(item.representative_paper_ids for item in forward)


@pytest.mark.parametrize(
    ("trend_report", "keyword_graph", "citation_graph", "papers", "top_n"),
    [
        (None, None, None, [], 5),
        ({}, [], "not-a-graph", [{"paper_id": "bad"}], "five"),
        ("uninterpretable", nx.Graph(), nx.DiGraph(), (), 5),
    ],
)
def test_uninterpretable_inputs_return_no_suggestions(
    trend_report,
    keyword_graph,
    citation_graph,
    papers,
    top_n,
):
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    assert recommend_topics(
        trend_report,
        keyword_graph,
        citation_graph,
        papers,
        top_n=top_n,
    ) == []
    messages = explain_suggestion_readiness(
        trend_report,
        keyword_graph,
        citation_graph,
        papers,
        top_n=top_n,
    )
    assert messages
    assert any("无法解析" in message for message in messages)


@pytest.mark.parametrize("citation_graph", [None, {}, nx.Graph()])
def test_malformed_or_undirected_citation_graph_fails_closed(citation_graph):
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    report, graph, _citation_graph, papers = sufficient_inputs()

    assert recommend_topics(
        report,
        graph,
        citation_graph,
        papers,
    ) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        citation_graph,
        papers,
    )
    assert any("引用图" in message for message in messages)
    assert all("数据满足" not in message for message in messages)


def test_malformed_term_metadata_is_uninterpretable_not_a_crash():
    from src.analysis.topic_suggestion import (
        explain_suggestion_readiness,
        recommend_topics,
    )

    papers = [
        Paper(
            paper_id=f"paper-{index}",
            doi=None,
            title="malformed term",
            year=year,
            keywords=[object()],
            source=["test"],
            raw={"id": f"paper-{index}"},
        )
        for index, year in enumerate((2023, 2024, 2024))
    ]
    graph = nx.Graph()
    graph.add_node("bad-node", term=object(), paper_ids=["paper-0"])
    report = TrendReport(
        papers_by_year={2023: 1, 2024: 2},
        keyword_frequency_by_year={object(): {2023: 1, 2024: 2}},
        rising_keywords=["unusable"],
        stable_keywords=[],
        declining_keywords=[],
        growth_rates={"unusable": object()},
    )

    assert recommend_topics(
        report,
        graph,
        nx.DiGraph(),
        papers,
    ) == []
    messages = explain_suggestion_readiness(
        report,
        graph,
        nx.DiGraph(),
        papers,
    )
    assert messages


def test_output_order_is_stable_and_inputs_are_not_mutated():
    from src.analysis.topic_suggestion import recommend_topics

    report, graph, citation_graph, papers = symmetric_inputs(
        ["gamma", "alpha", "beta"]
    )
    original = deepcopy((report, graph, citation_graph, papers))
    reversed_graph = nx.Graph()
    reversed_graph.graph.update(graph.graph)
    for node, attributes in reversed(list(graph.nodes(data=True))):
        reversed_graph.add_node(node, **deepcopy(attributes))
    for source, target, attributes in reversed(
        list(graph.edges(data=True))
    ):
        reversed_graph.add_edge(source, target, **deepcopy(attributes))

    forward = recommend_topics(report, graph, citation_graph, papers)
    reordered = recommend_topics(
        report,
        reversed_graph,
        citation_graph,
        list(reversed(papers)),
    )

    assert forward == reordered
    assert report == original[0]
    assert nx.utils.graphs_equal(graph, original[1])
    assert nx.utils.graphs_equal(citation_graph, original[2])
    assert papers == original[3]


def test_ready_readiness_and_public_exports_are_available():
    from src.analysis import (
        TopicSuggestion as ExportedTopicSuggestion,
        explain_suggestion_readiness as exported_readiness,
        recommend_topics as exported_recommend_topics,
    )
    from src.analysis.topic_suggestion import (
        TopicSuggestion,
        explain_suggestion_readiness,
        recommend_topics,
    )

    inputs = symmetric_inputs(["alpha", "beta", "gamma"])
    messages = explain_suggestion_readiness(*inputs)
    suggestions = recommend_topics(*inputs)
    hints = get_type_hints(recommend_topics)

    assert messages
    assert any("满足" in message for message in messages)
    assert hints["citation_graph"] is nx.DiGraph
    assert all("图度中心性原值=" in item.reason for item in suggestions)
    assert all("引用支持=" in item.reason for item in suggestions)
    assert ExportedTopicSuggestion is TopicSuggestion
    assert exported_readiness is explain_suggestion_readiness
    assert exported_recommend_topics is recommend_topics
