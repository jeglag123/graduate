"""Plotly chart builders that consume normalized analysis objects."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

import networkx as nx
import plotly.graph_objects as go

from src.analysis import TrendReport
from src.apis.aggregator import SourceFetchResult
from src.models import Paper
from src.utils.errors import ValidationError


_SURFACE = "#FFFFFF"
_TEXT = "#1F2937"
_MUTED = "#64748B"
_GRID = "#E2E8F0"
_BLUE = "#0072B2"
_ORANGE = "#E69F00"
_GREEN = "#009E73"
_VERMILLION = "#D55E00"
_PURPLE = "#CC79A7"
_CHART_STATUS_LABELS = {
    "success": "成功",
    "empty": "空结果",
    "failed": "失败",
}
_SOURCE_LABELS = {
    "crossref": "Crossref",
    "openalex": "OpenAlex",
    "semantic_scholar": "Semantic Scholar",
    "arxiv": "arXiv",
}


def create_source_coverage_chart(
    source_results: list[SourceFetchResult],
) -> go.Figure:
    """Show which configured sources returned data, were empty, or failed."""
    if not isinstance(source_results, list):
        raise ValidationError("source_results must be a list")
    if any(not _is_source_result(result) for result in source_results):
        raise ValidationError(
            "source_results must contain standardized source status objects"
        )

    figure = _base_figure(
        title="来源覆盖与返回数量",
        height=360,
    )
    figure.update_layout(
        barmode="stack",
        xaxis_title="返回论文数（篇）",
        yaxis_title="数据源",
        legend_title_text="来源状态",
    )
    if not source_results:
        _add_empty_annotation(
            figure,
            "尚未检索任何来源",
            "配置来源并提交检索后，这里会显示逐源覆盖情况。",
        )
        return figure

    colors = {
        "success": _BLUE,
        "empty": _ORANGE,
        "failed": _VERMILLION,
    }
    for status in ("success", "empty", "failed"):
        matching = [
            result
            for result in source_results
            if result.status == status
        ]
        if not matching:
            continue
        figure.add_trace(
            go.Bar(
                x=[
                    _coerce_non_negative_int(result.paper_count)
                    for result in matching
                ],
                y=[
                    _SOURCE_LABELS.get(result.source, result.source)
                    for result in matching
                ],
                orientation="h",
                name=_CHART_STATUS_LABELS[status],
                marker_color=colors[status],
                customdata=[
                    [
                        result.source,
                        _coerce_non_negative_int(result.paper_count),
                        result.error_message or "",
                    ]
                    for result in matching
                ],
                hovertemplate=(
                    "来源=%{customdata[0]}<br>"
                    "返回=%{customdata[1]} 篇<br>"
                    "错误=%{customdata[2]}<extra></extra>"
                ),
            )
        )
    figure.update_yaxes(
        categoryorder="array",
        categoryarray=[
            _SOURCE_LABELS.get(result.source, result.source)
            for result in source_results
        ],
        autorange="reversed",
        automargin=True,
    )
    figure.update_xaxes(
        rangemode="tozero",
        gridcolor=_GRID,
        nticks=6,
    )
    return figure


def create_yearly_trend_chart(report: TrendReport) -> go.Figure:
    """Show observed annual paper counts without inventing missing years."""
    if not hasattr(report, "papers_by_year"):
        raise ValidationError("report must provide papers_by_year")

    figure = _base_figure(
        title="去重后论文年度分布",
        height=390,
    )
    figure.update_layout(
        xaxis_title="年份",
        yaxis_title="论文数（篇）",
        legend_title_text="统计口径",
        hovermode="x unified",
    )
    observations = sorted(
        (
            (int(year), int(count))
            for year, count in report.papers_by_year.items()
            if isinstance(year, int)
            and not isinstance(year, bool)
            and isinstance(count, int)
            and not isinstance(count, bool)
            and count >= 0
        ),
        key=lambda item: item[0],
    )
    if not observations:
        _add_empty_annotation(
            figure,
            "缺少有效年份",
            "当前结果没有可用于年度统计的论文年份。",
        )
        return figure

    years = [year for year, _count in observations]
    counts = [count for _year, count in observations]
    figure.add_trace(
        go.Scatter(
            x=years,
            y=counts,
            mode="lines+markers",
            name="去重后论文数",
            line={"color": _BLUE, "width": 3},
            marker={
                "color": _BLUE,
                "size": 8,
                "line": {"color": _SURFACE, "width": 1.5},
            },
            hovertemplate=(
                "年份=%{x}<br>"
                "论文数=%{y} 篇"
                "<extra></extra>"
            ),
        )
    )
    figure.update_xaxes(
        tickmode="array",
        tickvals=years,
        ticktext=[str(year) for year in years],
        nticks=min(10, max(2, len(years))),
        gridcolor=_GRID,
    )
    figure.update_yaxes(rangemode="tozero", gridcolor=_GRID)
    return figure


def create_keyword_network_chart(
    graph: nx.Graph,
    max_nodes: int = 24,
    label_nodes: int | None = None,
) -> go.Figure:
    """Render a bounded, deterministic keyword co-occurrence network."""
    if not isinstance(graph, nx.Graph):
        raise ValidationError("graph must be a NetworkX Graph")
    limit = _validated_node_limit(max_nodes)
    visible_labels = _validated_label_limit(label_nodes, limit)
    figure = _base_figure(
        title="关键词共现网络",
        height=540,
    )
    figure.update_layout(
        xaxis_title="网络布局（位置不表示距离）",
        yaxis_title="网络布局（位置不表示距离）",
        legend_title_text="图元素",
        hovermode="closest",
        margin={"l": 24, "r": 24, "t": 72, "b": 84},
    )
    if graph.number_of_nodes() == 0:
        _add_empty_annotation(
            figure,
            "没有可展示的关键词",
            "当前筛选结果尚未形成关键词节点。",
        )
        return figure

    selected_nodes = _top_graph_nodes(graph, limit, keyword_mode=True)
    subgraph = graph.subgraph(selected_nodes).copy()
    positions = _network_positions(subgraph)
    node_degrees = dict(subgraph.degree())
    max_degree = max(node_degrees.values(), default=0)

    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    edge_hover: list[str] = []
    for left, right, attributes in sorted(
        subgraph.edges(data=True),
        key=lambda edge: _edge_sort_key(edge, graph, keyword_mode=True),
    ):
        left_x, left_y = positions[left]
        right_x, right_y = positions[right]
        edge_x.extend([left_x, right_x, None])
        edge_y.extend([left_y, right_y, None])
        edge_hover.append(
            f"{_keyword_label(graph, left)} ↔ "
            f"{_keyword_label(graph, right)}"
            f"<br>共现论文={_coerce_non_negative_int(attributes.get('weight', 1))}"
        )
    figure.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            name="共现关系",
            line={"color": "#CBD5E1", "width": 0.8},
            hoverinfo="skip",
            showlegend=True,
        )
    )

    node_x = [positions[node][0] for node in selected_nodes]
    node_y = [positions[node][1] for node in selected_nodes]
    full_node_text = [
        _keyword_label(graph, node)
        for node in selected_nodes
    ]
    node_text = [
        _short_label(_keyword_label(graph, node), limit=18)
        if index < visible_labels
        else ""
        for index, node in enumerate(selected_nodes)
    ]
    node_counts = [
        _coerce_non_negative_int(
            graph.nodes[node].get(
                "paper_count",
                len(graph.nodes[node].get("paper_ids", [])),
            )
        )
        for node in selected_nodes
    ]
    node_colors = [
        (node_degrees.get(node, 0) / max_degree)
        if max_degree > 0
        else 0.0
        for node in selected_nodes
    ]
    figure.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            name="关键词",
            text=node_text,
            textposition="middle center",
            textfont={"size": 10, "color": _TEXT},
            marker={
                "size": [
                    18 + min(20, math.sqrt(max(1, count)) * 4)
                    for count in node_counts
                ],
                "color": node_colors,
                "colorscale": [
                    [0.0, "#BFDBFE"],
                    [1.0, _BLUE],
                ],
                "cmin": 0,
                "cmax": 1,
                "colorbar": {
                    "title": "相对度中心性",
                    "thickness": 10,
                    "len": 0.55,
                },
                "line": {"color": _SURFACE, "width": 1.5},
                "showscale": True,
            },
            customdata=[
                [
                    str(node),
                    full_node_text[index],
                    node_counts[index],
                    graph.nodes[node].get("growth_rate"),
                ]
                for index, node in enumerate(selected_nodes)
            ],
            hovertemplate=(
                "关键词=%{customdata[1]}<br>"
                "覆盖论文=%{customdata[2]} 篇<br>"
                "增长率=%{customdata[3]}"
                "<extra></extra>"
            ),
        )
    )
    figure.update_xaxes(showticklabels=False, zeroline=False)
    figure.update_yaxes(showticklabels=False, zeroline=False)
    if graph.number_of_nodes() > len(selected_nodes):
        figure.add_annotation(
            x=0,
            y=1.08,
            xref="paper",
            yref="paper",
            text=(
                f"仅展示覆盖度与连接度最高的 {len(selected_nodes)} 个关键词"
            ),
            showarrow=False,
            font={"color": _MUTED, "size": 11},
            align="left",
        )
    return figure


def create_citation_network_chart(
    graph: nx.DiGraph,
    papers: list[Paper] | Mapping[str, str],
    max_nodes: int = 24,
    label_nodes: int | None = None,
) -> go.Figure:
    """Render a directed citation network with paper-title labels."""
    if not isinstance(graph, nx.DiGraph):
        raise ValidationError("graph must be a NetworkX DiGraph")
    labels = _paper_title_lookup(papers)
    limit = _validated_node_limit(max_nodes)
    visible_labels = _validated_label_limit(label_nodes, limit)
    figure = _base_figure(
        title="论文引用网络",
        height=560,
    )
    figure.update_layout(
        xaxis_title="网络布局（箭头从引用论文指向被引论文）",
        yaxis_title="位置不表示引用强度",
        legend_title_text="图元素",
        hovermode="closest",
        margin={"l": 24, "r": 24, "t": 78, "b": 90},
    )
    if graph.number_of_edges() == 0:
        _add_empty_annotation(
            figure,
            "没有可展示的引用关系",
            "当前来源响应未提供可匹配到结果集的引用边。",
        )
        return figure

    selected_nodes = _top_graph_nodes(graph, limit, keyword_mode=False)
    subgraph = graph.subgraph(selected_nodes).copy()
    positions = _network_positions(subgraph)
    indegree = dict(subgraph.in_degree())
    max_indegree = max(indegree.values(), default=0)

    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    for citing, cited, _attributes in sorted(
        subgraph.edges(data=True),
        key=lambda edge: _edge_sort_key(edge, graph, keyword_mode=False),
    ):
        citing_x, citing_y = positions[citing]
        cited_x, cited_y = positions[cited]
        edge_x.extend([citing_x, cited_x, None])
        edge_y.extend([citing_y, cited_y, None])
        figure.add_annotation(
            x=cited_x,
            y=cited_y,
            ax=citing_x,
            ay=citing_y,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            text="",
            showarrow=True,
            arrowhead=2,
            arrowsize=1.1,
            arrowwidth=1.2,
            arrowcolor="#64748B",
        )
    figure.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            name="引用关系",
            line={
                "color": "#64748B",
                "width": 1.5,
            },
            hoverinfo="skip",
        )
    )

    node_x = [positions[node][0] for node in selected_nodes]
    node_y = [positions[node][1] for node in selected_nodes]
    short_labels = [
        _short_paper_label(labels.get(str(node), str(node)))
        if index < visible_labels
        else ""
        for index, node in enumerate(selected_nodes)
    ]
    incident_counts = [
        _coerce_non_negative_int(
            graph.nodes[node].get("incident_citation_count", 0)
        )
        for node in selected_nodes
    ]
    node_colors = [
        (indegree.get(node, 0) / max_indegree)
        if max_indegree > 0
        else 0.0
        for node in selected_nodes
    ]
    figure.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            name="论文",
            text=short_labels,
            textposition="middle center",
            textfont={"size": 10, "color": _TEXT},
            marker={
                "size": [
                    22 + min(18, math.sqrt(max(1, count)) * 4)
                    for count in incident_counts
                ],
                "color": node_colors,
                "colorscale": [
                    [0.0, "#FED7AA"],
                    [1.0, _VERMILLION],
                ],
                "cmin": 0,
                "cmax": 1,
                "colorbar": {
                    "title": "相对被引度",
                    "thickness": 10,
                    "len": 0.55,
                },
                "line": {"color": _SURFACE, "width": 1.5},
                "showscale": True,
            },
            customdata=[
                [
                    str(node),
                    labels.get(str(node), str(node)),
                    incident_counts[index],
                ]
                for index, node in enumerate(selected_nodes)
            ],
            hovertemplate=(
                "论文=%{customdata[1]}<br>"
                "ID=%{customdata[0]}<br>"
                "引用记录=%{customdata[2]}"
                "<extra></extra>"
            ),
        )
    )
    figure.update_xaxes(showticklabels=False, zeroline=False)
    figure.update_yaxes(showticklabels=False, zeroline=False)
    if graph.number_of_nodes() > len(selected_nodes):
        figure.add_annotation(
            x=0,
            y=1.08,
            xref="paper",
            yref="paper",
            text=f"仅展示连接度最高的 {len(selected_nodes)} 篇论文",
            showarrow=False,
            font={"color": _MUTED, "size": 11},
            align="left",
        )
    return figure


def _base_figure(title: str, height: int) -> go.Figure:
    return go.Figure(
        layout=go.Layout(
            title={
                "text": title,
                "x": 0,
                "xanchor": "left",
                "font": {"size": 20, "color": _TEXT},
            },
            height=height,
            paper_bgcolor=_SURFACE,
            plot_bgcolor=_SURFACE,
            font={
                "family": (
                    "Microsoft YaHei, Noto Sans CJK SC, "
                    "PingFang SC, Arial, sans-serif"
                ),
                "color": _TEXT,
            },
            legend={
                "orientation": "h",
                "yanchor": "top",
                "y": -0.18,
                "xanchor": "center",
                "x": 0.5,
                "font": {"size": 11},
            },
            margin={"l": 56, "r": 30, "t": 70, "b": 92},
            hoverlabel={"font": {"color": _TEXT}},
        )
    )


def _add_empty_annotation(
    figure: go.Figure,
    heading: str,
    detail: str,
) -> None:
    figure.add_annotation(
        x=0.5,
        y=0.52,
        xref="paper",
        yref="paper",
        text=f"<b>{heading}</b><br><span style='font-size:12px'>{detail}</span>",
        showarrow=False,
        align="center",
        font={"color": _MUTED, "size": 15},
        bgcolor="#F8FAFC",
        bordercolor=_GRID,
        borderwidth=1,
        borderpad=16,
    )


def _validated_node_limit(value: Any) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value <= 0
    ):
        raise ValidationError("max_nodes must be a positive integer")
    return value


def _validated_label_limit(value: Any, max_nodes: int) -> int:
    if value is None:
        return max_nodes
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value <= 0
    ):
        raise ValidationError("label_nodes must be a positive integer")
    return min(value, max_nodes)


def _is_source_result(value: Any) -> bool:
    return (
        isinstance(getattr(value, "source", None), str)
        and bool(value.source)
        and getattr(value, "status", None)
        in {"success", "empty", "failed"}
        and hasattr(value, "paper_count")
    )


def _top_graph_nodes(
    graph: nx.Graph,
    limit: int,
    *,
    keyword_mode: bool,
) -> list[Any]:
    sortable = sorted(
        graph.nodes,
        key=lambda node: (
            graph.degree(node),
            _node_weight(graph, node, keyword_mode),
            _stable_node_key(node),
        ),
        reverse=True,
    )
    return sortable[:limit]


def _node_weight(
    graph: nx.Graph,
    node: Any,
    keyword_mode: bool,
) -> int:
    attributes = graph.nodes[node]
    if keyword_mode:
        value = attributes.get(
            "paper_count",
            len(attributes.get("paper_ids", [])),
        )
    else:
        value = attributes.get("incident_citation_count", 0)
    return _coerce_non_negative_int(value)


def _stable_node_key(node: Any) -> str:
    return str(node).casefold()


def _network_positions(graph: nx.Graph) -> dict[Any, tuple[float, float]]:
    if graph.number_of_nodes() <= 1:
        return {
            node: (0.0, 0.0)
            for node in graph.nodes
        }
    return nx.circular_layout(graph)


def _edge_sort_key(
    edge: tuple[Any, Any, dict[str, Any]],
    graph: nx.Graph,
    *,
    keyword_mode: bool,
) -> tuple[Any, ...]:
    left, right, attributes = edge
    return (
        -_coerce_non_negative_int(attributes.get("weight", 1)),
        _stable_node_key(left),
        _stable_node_key(right),
        _node_weight(graph, left, keyword_mode),
        _node_weight(graph, right, keyword_mode),
    )


def _keyword_label(graph: nx.Graph, node: Any) -> str:
    attributes = graph.nodes[node]
    label = attributes.get("term") or attributes.get("label")
    return str(label) if label is not None else str(node)


def _paper_title_lookup(
    papers: list[Paper] | Mapping[str, str],
) -> dict[str, str]:
    if isinstance(papers, Mapping):
        return {
            str(paper_id): str(title)
            for paper_id, title in papers.items()
        }
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list or mapping")
    if any(
        not isinstance(getattr(paper, "paper_id", None), str)
        or not isinstance(getattr(paper, "title", None), str)
        for paper in papers
    ):
        raise ValidationError(
            "papers must contain standardized paper objects"
        )
    return {
        paper.paper_id: paper.title
        for paper in papers
    }


def _short_paper_label(value: str, limit: int = 28) -> str:
    return _short_label(value, limit)


def _short_label(value: str, limit: int) -> str:
    cleaned = " ".join(value.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rstrip() + "…"


def _coerce_non_negative_int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return max(0, value)
    if isinstance(value, float) and value.is_integer():
        return max(0, int(value))
    return 0
