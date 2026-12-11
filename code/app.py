"""Streamlit workbench for multi-source literature trend analysis."""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path
from typing import Any, Callable

import pandas as pd
import streamlit as st

from src.apis import (
    MultiSourceFetchResult,
    fetch_papers,
)
from src.models import Keyword, Paper, SUPPORTED_SOURCES
from src.pipeline import PipelineResult
from src.utils.errors import ValidationError
from src.utils.export import export_report
from src.visualization import (
    AnalysisBundle,
    build_analysis_bundle,
    build_pipeline_result_from_fetch_result,
    create_citation_network_chart,
    create_keyword_network_chart,
    create_source_coverage_chart,
    create_yearly_trend_chart,
)


SOURCE_LABELS = {
    "crossref": "Crossref",
    "openalex": "OpenAlex",
    "semantic_scholar": "Semantic Scholar",
    "arxiv": "arXiv",
}
STATUS_LABELS = {
    "success": "成功",
    "empty": "空结果",
    "failed": "失败",
}
VIEW_OPTIONS = ["概览", "趋势", "关键词", "引用", "建议"]
CURRENT_YEAR = date.today().year


def _render_workbench_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.25rem;
            padding-bottom: 2.5rem;
            max-width: 1440px;
        }
        [data-testid="stForm"] {
            background: #FFFFFF;
            border: 1px solid #D8E0EA;
            border-radius: 8px;
            padding: 1rem;
        }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #D8E0EA;
            border-radius: 8px;
            padding: 0.65rem 0.75rem;
        }
        [data-testid="stMetricLabel"] {
            color: #475569;
            font-size: 0.82rem;
        }
        [data-testid="stMetricValue"] {
            color: #172033;
            font-size: 1.2rem;
            font-weight: 650;
        }
        section[data-testid="stDataFrame"] {
            border: 1px solid #E2E8F0;
            border-radius: 8px;
        }
        @media (max-width: 640px) {
            .block-container {
                padding-top: 0.75rem;
                padding-right: 0.75rem;
                padding-bottom: 2rem;
                padding-left: 0.75rem;
            }
            [data-testid="stForm"] {
                padding: 0.75rem;
            }
            [data-testid="stMetric"] {
                padding: 0.5rem 0.55rem;
            }
            [data-testid="stMetricValue"] {
                font-size: 1.05rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_result_header(result: MultiSourceFetchResult) -> None:
    sources = "、".join(
        SOURCE_LABELS.get(status.source, status.source)
        for status in result.source_results
    )
    st.markdown(
        f"**{result.topic}** · {result.start_year}–{result.end_year} · {sources}"
    )


def _render_metrics(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None = None,
) -> None:
    citation_edge_count = (
        bundle.citation_graph.number_of_edges()
        if _is_analysis_bundle(bundle)
        and bundle.citation_graph is not None
        else 0
    )
    with st.container(horizontal=True, gap="small"):
        st.metric(
            "去重后论文",
            f"{result.unique_count:,}",
            border=True,
        )
        st.metric(
            "重复记录",
            f"{result.duplicate_count:,}",
            border=True,
        )
        st.metric(
            "成功来源",
            f"{result.successful_source_count}/{len(result.source_results)}",
            border=True,
        )
        st.metric(
            "引用记录",
            f"{result.citation_count:,}",
            border=True,
        )
        st.metric(
            "引用图唯一边",
            f"{citation_edge_count:,}",
            border=True,
        )
        st.metric(
            "未匹配引用",
            f"{result.unmatched_citation_count:,}",
            border=True,
        )
    st.caption(
        f"原始记录 {result.total_fetched:,} 篇 · "
        f"去重率 {result.duplicate_rate:.1%} · "
        f"每源上限 {result.requested_limit_per_source} 篇"
    )


def _render_export_buttons(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None,
) -> None:
    if not _is_analysis_bundle(bundle):
        st.info("分析结果不可用，暂不能导出报告。")
        return
    if bundle.errors or any(
        value is None
        for value in (
            bundle.trend_report,
            bundle.keyword_graph,
            bundle.citation_graph,
        )
    ):
        st.info("部分分析未完成，暂不能导出完整报告。")
        return

    pipeline_result = build_pipeline_result_from_fetch_result(
        result,
        bundle,
    )
    with st.container(horizontal=True, gap="small"):
        try:
            filename, payload = _report_download_payload(
                pipeline_result,
                "markdown",
            )
            st.download_button(
                "导出 Markdown",
                data=payload,
                file_name=filename,
                mime="text/markdown; charset=utf-8",
                icon=":material/file_present:",
                width="stretch",
            )
        except Exception as exc:
            st.error(
                f"导出 Markdown 失败：{_error_text(exc)}",
                icon=":material/error:",
            )
        try:
            filename, payload = _report_download_payload(
                pipeline_result,
                "csv",
            )
            st.download_button(
                "导出 CSV",
                data=payload,
                file_name=filename,
                mime="text/csv; charset=utf-8",
                icon=":material/table_chart:",
                width="stretch",
            )
        except Exception as exc:
            st.error(
                f"导出 CSV 失败：{_error_text(exc)}",
                icon=":material/error:",
            )


def _report_download_payload(
    result: PipelineResult,
    report_format: str,
) -> tuple[str, bytes]:
    with tempfile.TemporaryDirectory(
        prefix="literature-report-"
    ) as temporary_directory:
        path = export_report(
            result,
            report_format,
            output_dir=Path(temporary_directory),
        )
        return path.name, path.read_bytes()


def _render_pipeline_errors(bundle: AnalysisBundle | None) -> None:
    if not _is_analysis_bundle(bundle) or not bundle.errors:
        return
    messages = "；".join(
        f"{label}：{message}"
        for label, message in bundle.errors.items()
    )
    st.warning(
        f"部分分析组件未完成，不影响其他结果展示。{messages}",
        icon=":material/warning:",
    )


def _render_overview(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None,
) -> None:
    st.subheader("来源与去重")
    _render_figure(
        "来源覆盖图",
        create_source_coverage_chart,
        result.source_results,
    )
    _render_source_table(result)

    st.subheader("核心论文")
    papers = sorted(
        result.papers,
        key=lambda paper: (
            -_safe_int(paper.citation_count),
            -(_safe_int(paper.year) or 0),
            paper.title.casefold(),
        ),
    )
    rows = [
        {
            "题名": paper.title,
            "年份": paper.year,
            "来源": ", ".join(
                SOURCE_LABELS.get(source, source)
                for source in paper.source
            ),
            "被引": max(0, _safe_int(paper.citation_count)),
            "DOI": paper.doi,
        }
        for paper in papers[:20]
    ]
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        column_config={
            "年份": st.column_config.NumberColumn(format="%d"),
            "被引": st.column_config.NumberColumn(format="%d"),
            "DOI": st.column_config.TextColumn(width="medium"),
        },
        key="core_papers_table",
    )

    if (
        _is_analysis_bundle(bundle)
        and bundle.trend_report is not None
    ):
        report = bundle.trend_report
        with st.container(horizontal=True):
            st.metric(
                "上升关键词",
                len(report.rising_keywords),
                border=True,
            )
            st.metric(
                "稳定关键词",
                len(report.stable_keywords),
                border=True,
            )
            st.metric(
                "下降关键词",
                len(report.declining_keywords),
                border=True,
            )
            st.metric(
                "新兴关键词",
                len(report.emerging_keywords),
                border=True,
            )


def _render_trends(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None,
) -> None:
    st.subheader("年度趋势")
    if not _is_analysis_bundle(bundle):
        st.error("趋势分析结果不可用。")
        return
    if bundle.trend_report is None:
        st.error("趋势分析未完成，请查看上方组件提示。")
        return
    _render_figure(
        "年度趋势图",
        create_yearly_trend_chart,
        bundle.trend_report,
    )
    st.caption(
        "折线仅连接存在观测值的年份；缺失年份不以 0 补齐。"
        "增长率采用实际比较区间上的 CAGR，零基期首次出现词单列为新兴。"
    )
    rows = _keyword_rows(bundle.keywords, bundle.trend_report)
    if rows:
        st.dataframe(
            pd.DataFrame(rows).sort_values(
                by=["年度总频次", "关键词"],
                ascending=[False, True],
            ),
            hide_index=True,
            key="trend_keyword_table",
        )
    else:
        st.info("当前数据未形成可统计的关键词频次。")


def _render_keywords(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None,
) -> None:
    st.subheader("关键词共现")
    if not _is_analysis_bundle(bundle):
        st.error("关键词分析结果不可用。")
        return
    if bundle.keyword_graph is None:
        st.error("关键词图未生成，请查看上方组件提示。")
        return
    _render_figure(
        "关键词共现图",
        create_keyword_network_chart,
        bundle.keyword_graph,
        max_nodes=12,
        label_nodes=8,
    )
    st.caption(
        "节点大小表示覆盖论文数，颜色表示相对连接度；悬停节点查看关键词指标。"
    )
    rows = _keyword_rows(bundle.keywords, bundle.trend_report)
    if rows:
        st.dataframe(
            pd.DataFrame(rows[:20]),
            hide_index=True,
            key="keyword_metric_table",
        )


def _render_citations(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None,
) -> None:
    st.subheader("引用网络")
    if not _is_analysis_bundle(bundle):
        st.error("引用分析结果不可用。")
        return
    if bundle.citation_graph is None:
        st.error("引用图未生成，请查看上方组件提示。")
        return
    edge_count = bundle.citation_graph.number_of_edges()
    st.caption(
        f"候选引用记录 {result.candidate_reference_count:,} · "
        f"匹配引用记录 {result.citation_count:,} · "
        f"引用图唯一边 {edge_count:,} · "
        f"未匹配 {result.unmatched_citation_count:,}"
    )
    if result.unmatched_citation_reasons:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "未匹配原因": reason,
                        "记录数": count,
                    }
                    for reason, count in sorted(
                        result.unmatched_citation_reasons.items()
                    )
                ]
            ),
            hide_index=True,
            key="citation_unmatched_reason_table",
        )
    if edge_count == 0:
        st.info(
            "当前来源响应未提供可匹配到结果集的引用记录。",
            icon=":material/info:",
        )
        return
    _render_figure(
        "引用网络图",
        create_citation_network_chart,
        bundle.citation_graph,
        result.papers,
        max_nodes=12,
        label_nodes=8,
    )
    st.caption(
        "箭头从引用论文指向被引论文；悬停节点查看论文 ID 与引用记录数。"
    )
    rows = [
        {
            "论文": _paper_title(paper.paper_id, result.papers),
            "引用记录数": _safe_int(
                bundle.citation_graph.nodes[paper.paper_id].get(
                    "incident_citation_count",
                    0,
                )
            ),
            "论文 ID": paper.paper_id,
        }
        for paper in result.papers
        if paper.paper_id in bundle.citation_graph
    ]
    if rows:
        st.dataframe(
            pd.DataFrame(rows).sort_values(
                by="引用记录数",
                ascending=False,
            ),
            hide_index=True,
            key="citation_table",
        )


def _render_suggestions(
    result: MultiSourceFetchResult,
    bundle: AnalysisBundle | None,
) -> None:
    st.subheader("选题线索")
    if not _is_analysis_bundle(bundle):
        st.error("选题建议结果不可用。")
        return
    if not bundle.suggestions:
        st.info(
            "当前数据未满足选题建议条件。",
            icon=":material/info:",
        )
        for message in bundle.readiness_messages:
            st.markdown(f"- {message}")
        return

    for suggestion in bundle.suggestions:
        with st.container(border=True):
            st.subheader(suggestion.title)
            st.progress(
                min(1.0, max(0.0, float(suggestion.confidence))),
                text=f"置信度 {float(suggestion.confidence):.0%}",
            )
            st.markdown(f"**趋势依据**  \n{suggestion.trend_evidence}")
            st.markdown(f"**判断依据**  \n{suggestion.reason}")
            representative = [
                f"- {_paper_title(paper_id, result.papers)} (`{paper_id}`)"
                for paper_id in suggestion.representative_paper_ids
            ]
            if representative:
                st.markdown("**代表论文**")
                st.markdown("\n".join(representative))
    st.caption(
        "建议仅表示可追溯的趋势线索，需结合原文阅读和领域判断。"
    )


def _render_source_table(result: MultiSourceFetchResult) -> None:
    rows = [
        {
            "数据源": SOURCE_LABELS.get(status.source, status.source),
            "状态": STATUS_LABELS.get(status.status, status.status),
            "返回数": status.paper_count,
            "错误": _display_source_error(status),
        }
        for status in result.source_results
    ]
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        column_config={
            "返回数": st.column_config.NumberColumn(format="%d"),
            "错误": st.column_config.TextColumn(width="large"),
        },
        key="source_status_table",
    )


def _render_figure(
    label: str,
    factory: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> None:
    try:
        figure = factory(*args, **kwargs)
        st.plotly_chart(
            figure,
            width="stretch",
            theme=None,
            config={
                "displaylogo": False,
                "responsive": True,
                "modeBarButtonsToRemove": [
                    "select2d",
                    "lasso2d",
                ],
            },
        )
    except Exception as exc:
        st.error(
            f"{label}暂时无法展示：{_error_text(exc)}",
            icon=":material/error:",
        )


def _keyword_rows(
    keywords: list[Keyword],
    trend_report: Any | None = None,
) -> list[dict[str, Any]]:
    emerging = set(
        getattr(trend_report, "emerging_keywords", [])
    )
    windows = getattr(trend_report, "comparison_windows", {})
    rows: list[dict[str, Any]] = []
    for keyword in keywords:
        frequency_by_year = {
            int(year): max(0, _safe_int(count))
            for year, count in keyword.frequency_by_year.items()
            if _safe_int(year) is not None
        }
        growth = keyword.growth_rate
        comparison_window = windows.get(keyword.term)
        if comparison_window is None and len(frequency_by_year) >= 2:
            years = sorted(frequency_by_year)
            comparison_window = (years[-2], years[-1])
        is_emerging = keyword.term in emerging
        if is_emerging:
            growth_text = "零基期新兴"
        elif isinstance(growth, (int, float)):
            growth_text = f"{float(growth):.1%}"
        else:
            growth_text = "数据不足"
        rows.append(
            {
                "关键词": keyword.term,
                "年度总频次": sum(frequency_by_year.values()),
                "覆盖论文": len(set(keyword.paper_ids)),
                "趋势分类": _keyword_classification(
                    keyword.term,
                    trend_report,
                    is_emerging,
                ),
                "比较窗口": (
                    f"{comparison_window[0]}-{comparison_window[1]}"
                    if comparison_window is not None
                    else "-"
                ),
                "增长率": growth_text,
                "有效年份": len(frequency_by_year),
            }
        )
    return rows


def _keyword_classification(
    term: str,
    trend_report: Any | None,
    is_emerging: bool,
) -> str:
    if is_emerging:
        return "新兴"
    for attribute, label in (
        ("rising_keywords", "上升"),
        ("stable_keywords", "稳定"),
        ("declining_keywords", "下降"),
        ("insufficient_data_keywords", "数据不足"),
    ):
        if term in set(getattr(trend_report, attribute, [])):
            return label
    return "未分类"


def _paper_title(paper_id: str, papers: list[Paper]) -> str:
    for paper in papers:
        if paper.paper_id == paper_id:
            return paper.title
    return paper_id


def _safe_int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return 0


def _error_text(exc: Exception) -> str:
    return str(exc).strip() or exc.__class__.__name__


def _display_source_error(status: Any) -> str:
    if getattr(status, "status", None) != "failed":
        return ""
    message = status.error_message or ""
    combined = message.casefold()
    if (
        "winerror 10013" in combined
        or "newconnectionerror" in combined
        or "failed to establish a new connection" in combined
        or "max retries exceeded" in combined
    ):
        if "winerror 10013" in combined:
            return "网络连接被运行环境阻止（WinError 10013）"
        return "网络连接无法建立，重试后仍失败"
    if "timeout" in combined or "timed out" in combined:
        return "请求超时，重试后仍失败"
    if "rate limit" in combined or "429" in combined:
        return "请求受限，重试后仍失败"
    if (
        "401" in combined
        or "403" in combined
        or "unauthorized" in combined
        or "forbidden" in combined
    ):
        return "认证或访问权限不足"
    if not message:
        return status.error_type or "请求失败"
    cleaned = " ".join(message.split())
    return cleaned if len(cleaned) <= 120 else cleaned[:117] + "..."


def _is_analysis_bundle(value: Any) -> bool:
    return all(
        hasattr(value, attribute)
        for attribute in (
            "keywords",
            "trend_report",
            "keyword_graph",
            "citation_graph",
            "suggestions",
            "readiness_messages",
            "errors",
        )
    )


st.set_page_config(
    page_title="文献趋势工作台",
    page_icon=":material/query_stats:",
    layout="wide",
)

_render_workbench_styles()

st.session_state.setdefault("analysis_result", None)
st.session_state.setdefault("analysis_bundle", None)
st.session_state.setdefault("search_error", None)

st.title("文献趋势工作台")

with st.form("literature_search", border=True):
    st.subheader("检索配置")
    topic = st.text_input(
        "研究主题",
        placeholder="例如：microservice reliability",
        key="topic_input",
    )
    year_left, year_right = st.columns(2, gap="small")
    with year_left:
        start_year = st.number_input(
            "起始年份",
            min_value=1900,
            max_value=CURRENT_YEAR,
            value=max(2018, CURRENT_YEAR - 8),
            step=1,
            key="start_year_input",
        )
    with year_right:
        end_year = st.number_input(
            "结束年份",
            min_value=1900,
            max_value=CURRENT_YEAR,
            value=CURRENT_YEAR,
            step=1,
            key="end_year_input",
        )
    config_left, config_right = st.columns(2, gap="small")
    with config_left:
        selected_sources = st.pills(
            "数据来源",
            options=list(SUPPORTED_SOURCES),
            default=list(SUPPORTED_SOURCES),
            selection_mode="multi",
            format_func=lambda source: SOURCE_LABELS.get(source, source),
            key="source_input",
        )
    with config_right:
        limit_per_source = st.number_input(
            "每源返回上限",
            min_value=1,
            max_value=200,
            value=20,
            step=1,
            key="limit_input",
        )
    force_refresh = st.toggle(
        "强制刷新缓存",
        value=False,
        help="忽略未过期缓存，重新请求所有选中来源。",
    )
    submitted = st.form_submit_button(
        "开始分析",
        icon=":material/search:",
        type="primary",
        width="stretch",
    )

if submitted:
    st.session_state["analysis_result"] = None
    st.session_state["analysis_bundle"] = None
    st.session_state["search_error"] = None
    try:
        if not selected_sources:
            raise ValidationError("请至少选择一个数据来源")
        with st.status(
            "正在检索并合并来源",
            expanded=True,
        ) as search_status:
            result = fetch_papers(
                topic,
                int(start_year),
                int(end_year),
                list(selected_sources),
                int(limit_per_source),
                force_refresh=force_refresh,
            )
            bundle = build_analysis_bundle(result)
            st.session_state["analysis_result"] = result
            st.session_state["analysis_bundle"] = bundle
            if result.all_failed:
                search_status.update(
                    label="所有数据源均请求失败",
                    state="error",
                )
            elif result.partial_failure:
                search_status.update(
                    label="检索完成，部分来源失败",
                    state="complete",
                )
            elif not result.has_papers:
                search_status.update(
                    label="检索完成，暂无匹配论文",
                    state="complete",
                )
            else:
                search_status.update(
                    label="检索与分析完成",
                    state="complete",
                )
    except Exception as exc:
        st.session_state["search_error"] = _error_text(exc)

search_error = st.session_state.get("search_error")
result = st.session_state.get("analysis_result")
bundle = st.session_state.get("analysis_bundle")

if search_error:
    st.error(f"检索未开始：{search_error}", icon=":material/error:")

if result is None and not search_error:
    with st.container(border=True):
        st.subheader("检索结果")
        st.markdown("**输入研究主题后开始检索。**")
        st.caption(
            "检索完成后将显示来源覆盖、去重统计、趋势、关键词、引用与选题线索。"
        )
else:
    if result is not None:
        _render_result_header(result)
        if result.all_failed:
            st.error(
                "所有数据源均请求失败，未获得可分析记录。",
                icon=":material/error:",
            )
            _render_source_table(result)
        elif result.partial_failure:
            failed_names = "、".join(
                SOURCE_LABELS.get(status.source, status.source)
                for status in result.failed_sources
            )
            st.warning(
                f"部分来源失败：{failed_names}。以下统计仅基于成功返回的数据。",
                icon=":material/warning:",
            )

        if not result.all_failed and not result.has_papers:
            st.info(
                "来源请求已完成，但当前查询没有匹配论文。",
                icon=":material/info:",
            )
            _render_source_table(result)

        if result.has_papers:
            _render_metrics(result, bundle)
            _render_export_buttons(result, bundle)
            _render_pipeline_errors(bundle)
            view = st.segmented_control(
                "分析视图",
                VIEW_OPTIONS,
                default="概览",
                required=True,
                key="analysis_view",
            )
            active_view = view or "概览"
            if active_view == "概览":
                _render_overview(result, bundle)
            elif active_view == "趋势":
                _render_trends(result, bundle)
            elif active_view == "关键词":
                _render_keywords(result, bundle)
            elif active_view == "引用":
                _render_citations(result, bundle)
            else:
                _render_suggestions(result, bundle)
