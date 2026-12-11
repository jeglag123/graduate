from copy import deepcopy
from types import SimpleNamespace

import networkx as nx
import plotly.graph_objects as go

from src.analysis import TrendReport
from src.apis.aggregator import SourceFetchResult
from src.models import Paper
from src.visualization.charts import (
    create_citation_network_chart,
    create_keyword_network_chart,
    create_source_coverage_chart,
    create_yearly_trend_chart,
)


def make_paper(paper_id, title, *, year=2024):
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=title,
        year=year,
        source=["crossref"],
        raw={"id": paper_id},
    )


def test_source_coverage_chart_has_readable_axes_and_status_legend():
    statuses = [
        SourceFetchResult(
            source="crossref",
            status="success",
            paper_count=8,
        ),
        SourceFetchResult(
            source="openalex",
            status="empty",
            paper_count=0,
        ),
        SourceFetchResult(
            source="arxiv",
            status="failed",
            paper_count=0,
            error_type="ApiTimeoutError",
            error_message="timed out",
        ),
    ]

    figure = create_source_coverage_chart(statuses)

    assert isinstance(figure, go.Figure)
    assert figure.layout.title.text == "来源覆盖与返回数量"
    assert figure.layout.xaxis.title.text == "返回论文数（篇）"
    assert figure.layout.yaxis.title.text == "数据源"
    assert figure.layout.yaxis.automargin is True
    assert figure.layout.legend.title.text == "来源状态"
    assert {trace.name for trace in figure.data} == {
        "成功",
        "空结果",
        "失败",
    }
    assert all(
        trace.orientation == "h"
        for trace in figure.data
    )


def test_source_coverage_chart_explains_empty_input():
    figure = create_source_coverage_chart([])

    assert isinstance(figure, go.Figure)
    assert figure.layout.title.text == "来源覆盖与返回数量"
    assert any(
        "尚未检索" in (annotation.text or "")
        for annotation in figure.layout.annotations
    )


def test_source_coverage_chart_accepts_equivalent_standardized_statuses():
    statuses = [
        SimpleNamespace(
            source="crossref",
            status="success",
            paper_count=2,
            error_type=None,
            error_message=None,
        )
    ]

    figure = create_source_coverage_chart(statuses)

    assert figure.layout.title.text == "来源覆盖与返回数量"
    assert list(figure.data[0].x) == [2]


def test_yearly_trend_chart_uses_observed_years_and_clear_labels():
    report = TrendReport(
        papers_by_year={2019: 2, 2020: 4, 2022: 7},
        keyword_frequency_by_year={},
        rising_keywords=[],
        stable_keywords=[],
        declining_keywords=[],
    )

    figure = create_yearly_trend_chart(report)

    assert figure.layout.title.text == "去重后论文年度分布"
    assert figure.layout.xaxis.title.text == "年份"
    assert figure.layout.yaxis.title.text == "论文数（篇）"
    assert figure.layout.legend.title.text == "统计口径"
    trace = figure.data[0]
    assert trace.name == "去重后论文数"
    assert list(trace.x) == [2019, 2020, 2022]
    assert list(trace.y) == [2, 4, 7]
    assert 2021 not in list(trace.x)


def test_yearly_trend_chart_does_not_fabricate_zero_for_missing_years():
    report = TrendReport(
        papers_by_year={},
        keyword_frequency_by_year={},
        rising_keywords=[],
        stable_keywords=[],
        declining_keywords=[],
    )

    figure = create_yearly_trend_chart(report)

    assert list(figure.data) == []
    assert any(
        "缺少有效年份" in (annotation.text or "")
        for annotation in figure.layout.annotations
    )


def test_keyword_network_chart_limits_nodes_and_preserves_graph():
    graph = nx.Graph()
    graph.add_node(
        "kw-a",
        term="alpha",
        paper_count=5,
        growth_rate=0.4,
    )
    graph.add_node(
        "kw-b",
        term="beta",
        paper_count=3,
        growth_rate=0.1,
    )
    graph.add_node(
        "kw-c",
        term="gamma",
        paper_count=1,
        growth_rate=-0.2,
    )
    graph.add_edge("kw-a", "kw-b", weight=3)
    graph.add_edge("kw-b", "kw-c", weight=1)
    original = deepcopy(graph)

    figure = create_keyword_network_chart(graph, max_nodes=2)

    assert figure.layout.title.text == "关键词共现网络"
    assert figure.layout.xaxis.title.text == "网络布局（位置不表示距离）"
    assert figure.layout.yaxis.title.text == "网络布局（位置不表示距离）"
    assert figure.layout.legend.title.text == "图元素"
    node_trace = next(trace for trace in figure.data if trace.name == "关键词")
    edge_trace = next(trace for trace in figure.data if trace.name == "共现关系")
    assert len(node_trace.x) == 2
    assert set(node_trace.text) == {"alpha", "beta"}
    assert len(edge_trace.x) == 3
    assert nx.utils.graphs_equal(graph, original)


def test_keyword_network_chart_handles_empty_and_single_node_graphs():
    empty_figure = create_keyword_network_chart(nx.Graph())
    single = nx.Graph()
    single.add_node("kw-a", term="alpha", paper_count=1)
    single_figure = create_keyword_network_chart(single)

    assert any(
        "没有可展示的关键词" in (annotation.text or "")
        for annotation in empty_figure.layout.annotations
    )
    node_trace = next(
        trace
        for trace in single_figure.data
        if trace.name == "关键词"
    )
    assert len(node_trace.x) == 1
    assert list(node_trace.text) == ["alpha"]


def test_keyword_network_chart_limits_visible_labels_without_dropping_nodes():
    graph = nx.Graph()
    for index, (term, paper_count) in enumerate(
        [
            ("alpha", 4),
            ("beta", 3),
            ("gamma", 2),
            ("delta", 1),
        ]
    ):
        graph.add_node(
            f"kw-{index}",
            term=term,
            paper_count=paper_count,
        )

    figure = create_keyword_network_chart(
        graph,
        max_nodes=4,
        label_nodes=2,
    )

    node_trace = next(trace for trace in figure.data if trace.name == "关键词")
    assert len(node_trace.x) == 4
    assert [text for text in node_trace.text if text] == ["alpha", "beta"]
    assert all(row[1] for row in node_trace.customdata)


def test_citation_network_chart_shows_direction_and_paper_labels():
    citing = make_paper("paper-citing", "A sufficiently long citing paper title")
    cited = make_paper("paper-cited", "A sufficiently long cited paper title")
    graph = nx.DiGraph()
    graph.add_node("paper-citing", incident_citation_count=1)
    graph.add_node("paper-cited", incident_citation_count=1)
    graph.add_edge(
        "paper-citing",
        "paper-cited",
        weight=2,
        sources=["openalex"],
    )

    figure = create_citation_network_chart(graph, [citing, cited])

    assert figure.layout.title.text == "论文引用网络"
    assert figure.layout.xaxis.title.text == (
        "网络布局（箭头从引用论文指向被引论文）"
    )
    assert figure.layout.yaxis.title.text == "位置不表示引用强度"
    node_trace = next(trace for trace in figure.data if trace.name == "论文")
    edge_trace = next(trace for trace in figure.data if trace.name == "引用关系")
    assert {row[0] for row in node_trace.customdata} == {
        "paper-citing",
        "paper-cited",
    }
    assert len(edge_trace.x) == 3
    assert "A sufficiently long" in " ".join(
        text for text in node_trace.text if text
    )
    assert figure.layout.legend.title.text == "图元素"


def test_citation_network_chart_explains_empty_graph():
    figure = create_citation_network_chart(nx.DiGraph(), [])

    assert isinstance(figure, go.Figure)
    assert any(
        "没有可展示的引用关系" in (annotation.text or "")
        for annotation in figure.layout.annotations
    )


def test_citation_network_chart_draws_a_directed_arrow_for_each_edge():
    graph = nx.DiGraph()
    graph.add_edge("paper-citing", "paper-cited", weight=1)

    figure = create_citation_network_chart(
        graph,
        {
            "paper-citing": "Citing paper",
            "paper-cited": "Cited paper",
        },
    )

    arrow_annotations = [
        annotation
        for annotation in figure.layout.annotations
        if annotation.arrowhead
    ]
    assert len(arrow_annotations) == 1
    assert arrow_annotations[0].arrowhead == 2
    assert arrow_annotations[0].ax != 0


def test_citation_network_chart_handles_unknown_labels_and_node_limit():
    graph = nx.DiGraph()
    for index in range(5):
        graph.add_node(f"paper-{index}", incident_citation_count=index)
    graph.add_edge("paper-1", "paper-0")
    graph.add_edge("paper-2", "paper-0")
    graph.add_edge("paper-3", "paper-2")
    graph.add_edge("paper-4", "paper-3")

    figure = create_citation_network_chart(graph, [], max_nodes=3)

    node_trace = next(trace for trace in figure.data if trace.name == "论文")
    assert len(node_trace.x) == 3
    assert all(
        isinstance(label, str) and label
        for label in node_trace.text
    )
