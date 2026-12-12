"""Markdown and CSV report export for pipeline results."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import re
from pathlib import Path
from typing import Any

from src.pipeline import PipelineResult
from src.utils.errors import ValidationError


_DEFAULT_OUTPUT_DIR = Path("data/output")
_CSV_FIELDS = ("section", "item", "value", "details")


def export_report(
    result: PipelineResult,
    format: str,
    *,
    output_dir: Path | str | None = None,
    generated_at: str | None = None,
    cache_status: str | None = None,
    partial_analysis: bool | None = None,
) -> Path:
    """Export a pipeline result as Markdown or CSV and return the file path."""
    if not isinstance(result, PipelineResult):
        raise ValidationError("result must be a PipelineResult")
    if not isinstance(format, str):
        raise ValidationError("format must be a string")

    normalized_format = format.strip().casefold()
    if normalized_format in {"markdown", "md"}:
        extension = ".md"
    elif normalized_format == "csv":
        extension = ".csv"
    else:
        raise ValidationError(
            f"Unsupported report format: {format!r}. "
            "Supported formats: markdown, csv."
        )

    directory = (
        _DEFAULT_OUTPUT_DIR
        if output_dir is None
        else Path(output_dir)
    )
    path = directory / f"{_report_slug(result.topic)}-report{extension}"
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = _report_metadata(
        result,
        generated_at=generated_at,
        cache_status=cache_status,
        partial_analysis=partial_analysis,
    )
    if normalized_format in {"markdown", "md"}:
        _write_markdown(path, result, metadata)
    else:
        _write_csv(path, result, metadata)
    return path


def _write_markdown(
    path: Path,
    result: PipelineResult,
    metadata: dict[str, str],
) -> None:
    report_rows = _report_rows(result, metadata)
    summary = {
        row["item"]: row["value"]
        for row in report_rows
        if row["section"] == "统计摘要"
    }
    source_rows = [
        (
            row["item"],
            row["value"],
            _detail_value(row["details"], "状态") or "未知",
            _detail_value(row["details"], "错误"),
        )
        for row in report_rows
        if row["section"] == "来源覆盖"
    ]
    yearly_rows = [
        (row["item"], row["value"])
        for row in report_rows
        if row["section"] == "年度趋势"
    ]
    keyword_rows = [
        (
            row["item"],
            row["value"],
            _detail_value(row["details"], "趋势分类"),
            _detail_value(row["details"], "比较窗口"),
            _detail_value(row["details"], "增长率"),
            _detail_value(row["details"], "覆盖论文"),
        )
        for row in report_rows
        if row["section"] == "关键词"
    ]
    author_rows = [
        (
            row["item"],
            _detail_value(row["details"], "机构"),
            row["value"],
            _detail_value(row["details"], "来源"),
            _detail_value(row["details"], "疑似同一作者"),
        )
        for row in report_rows
        if row["section"] == "作者与机构"
    ]
    venue_rows = [
        (
            row["item"],
            row["value"],
            _detail_value(row["details"], "平均被引"),
            _detail_value(row["details"], "来源"),
        )
        for row in report_rows
        if row["section"] == "期刊与会议"
    ]
    citation_rows = [
        (
            row["item"],
            row["value"],
            row["details"],
        )
        for row in report_rows
        if row["section"] == "引用覆盖"
    ]
    graph_scale_rows = [
        (row["item"], row["value"])
        for row in report_rows
        if row["section"] == "关键词图规模"
    ]
    suggestion_rows = [
        (
            row["item"],
            _detail_value(row["details"], "关键词"),
            row["value"],
            _detail_value(row["details"], "代表论文"),
            _detail_value(row["details"], "趋势依据"),
            _detail_value(row["details"], "判断依据"),
        )
        for row in report_rows
        if row["section"] == "选题线索"
    ]
    paper_rows = [
        (
            row["item"],
            _detail_value(row["details"], "作者"),
            _detail_value(row["details"], "期刊/年份"),
            _detail_value(row["details"], "来源"),
            _detail_value(row["details"], "DOI"),
            row["value"],
            _detail_value(row["details"], "摘要"),
        )
        for row in report_rows
        if row["section"] == "论文附录"
    ]
    analysis_rows = [
        (row["item"], row["details"])
        for row in report_rows
        if row["section"] == "分析状态"
    ]

    lines = [
        "# 文献趋势分析报告",
        "",
        "## 报告状态",
        "",
        f"- 生成时间：{metadata['generated_at']}",
        f"- 缓存状态：{metadata['cache_status']}",
        f"- 分析完整性：{metadata['analysis_completeness']}",
        "",
        f"研究主题：{result.topic}",
        f"年份范围：{result.start_year}-{result.end_year}",
        "",
        "## 统计摘要",
        "",
        _markdown_table(
            ("指标", "值"),
            [(item, value) for item, value in summary.items()],
        ),
        "## 来源覆盖",
        "",
        _markdown_table(
            ("数据来源", "记录数", "状态", "错误"),
            source_rows,
        ),
        "## 年度趋势",
        "",
        _markdown_table(("年份", "去重后论文数"), yearly_rows),
        "## 关键词",
        "",
        _markdown_table(
            (
                "关键词",
                "年度总频次",
                "趋势分类",
                "比较窗口",
                "增长率",
                "覆盖论文",
            ),
            keyword_rows,
        ),
        "## 作者与机构",
        "",
        _markdown_table(
            (
                "作者",
                "机构",
                "论文数",
                "来源",
                "疑似同一作者",
            ),
            author_rows,
        ),
        "## 期刊与会议",
        "",
        _markdown_table(
            ("名称", "论文数", "平均被引", "来源"),
            venue_rows,
        ),
        "## 引用覆盖",
        "",
        _markdown_table(
            ("指标", "值", "说明"),
            citation_rows,
        ),
        "## 关键词图规模",
        "",
        _markdown_table(("构图指标", "值"), graph_scale_rows),
        "## 选题线索",
        "",
        _markdown_table(
            (
                "选题线索",
                "关键词",
                "线索强度",
                "代表论文",
                "趋势依据",
                "判断依据",
            ),
            suggestion_rows,
        ),
        "## 论文附录",
        "",
        _markdown_table(
            (
                "论文",
                "作者",
                "期刊/年份",
                "来源",
                "DOI",
                "被引",
                "摘要",
            ),
            paper_rows,
        ),
        "## 分析状态",
        "",
        _markdown_table(("分析组件", "错误"), analysis_rows),
        "## 使用边界",
        "",
        "- 选题线索来自当前输入的频次、增长率、图中心性和引用支持，不是自动发现的研究空白。",
        "- 增长率采用最新两个观测年份之间的 CAGR，按实际年份跨度年化；零基期首次出现词标记为新兴。",
        "- 缺失年份不按 0 年补齐；未匹配到去重论文的引用记录不进入引用图。",
        "- 引用记录数与引用图唯一边数分开统计，多条来源记录可折叠为同一条有向边。",
        "- 报告需要结合原文阅读、领域判断和人工文献核验后使用。",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_csv(
    path: Path,
    result: PipelineResult,
    metadata: dict[str, str],
) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_CSV_FIELDS)
        writer.writeheader()
        writer.writerows(
            {
                key: _csv_safe_cell(value)
                for key, value in row.items()
            }
            for row in _report_rows(result, metadata)
        )


def _report_rows(
    result: PipelineResult,
    metadata: dict[str, str],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = [
        _row("报告状态", "生成时间", metadata["generated_at"]),
        _row("报告状态", "缓存状态", metadata["cache_status"]),
        _row(
            "报告状态",
            "分析完整性",
            metadata["analysis_completeness"],
        ),
        _row("统计摘要", "研究主题", result.topic),
        _row(
            "统计摘要",
            "年份范围",
            f"{result.start_year}-{result.end_year}",
        ),
        _row(
            "统计摘要",
            "抓取记录",
            str(result.quality_report.total_fetched_count),
        ),
        _row(
            "统计摘要",
            "质量保留记录",
            str(result.quality_report.total_quality_retained_count),
        ),
        _row("统计摘要", "去重后论文", str(result.unique_count)),
        _row("统计摘要", "重复记录", str(result.duplicate_count)),
        _row(
            "统计摘要",
            "重复率",
            f"{result.duplicate_rate:.1%}",
        ),
        _row(
            "统计摘要",
            "候选引用记录",
            str(result.candidate_reference_count),
        ),
        _row(
            "统计摘要",
            "引用记录数",
            str(result.citation_record_count),
        ),
        _row(
            "统计摘要",
            "引用图唯一边数",
            str(result.citation_edge_count),
        ),
    ]
    if result.unmatched_citation_count:
        rows.append(
            _row(
                "统计摘要",
                "未匹配引用记录",
                str(result.unmatched_citation_count),
            )
        )
    rows.append(
        _row(
            "引用覆盖",
            "候选引用记录",
            str(result.candidate_reference_count),
            "来源响应中的原始引用记录数",
        )
    )
    rows.append(
        _row(
            "引用覆盖",
            "引用记录数",
            str(result.citation_record_count),
            "匹配到去重论文的 Citation 记录",
        )
    )
    rows.append(
        _row(
            "引用覆盖",
            "引用图唯一边数",
            str(result.citation_edge_count),
            "按有向端点折叠后的图边数",
        )
    )
    rows.append(
        _row(
            "引用覆盖",
            "未匹配引用记录",
            str(result.unmatched_citation_count),
            "不进入引用图",
        )
    )
    for reason, count in sorted(
        result.unmatched_citation_reasons.items()
    ):
        rows.append(
            _row(
                "引用覆盖",
                "未匹配原因",
                str(count),
                reason,
            )
        )

    sources = sorted(
        set(result.source_counts)
        | set(result.source_statuses)
        | set(result.source_errors)
    )
    for source in sources:
        count = result.source_counts.get(source, 0)
        source_result = next(
            (
                item
                for item in result.source_results
                if item.source == source
            ),
            None,
        )
        status = result.source_statuses.get(
            source,
            "success" if count > 0 else "empty",
        )
        rows.append(
            _row(
                "来源覆盖",
                source,
                str(count),
                (
                    f"状态={_source_status_label(status)};"
                    "抓取="
                    f"{source_result.fetched_count if source_result else 0};"
                    "质量保留="
                    f"{source_result.quality_retained_count if source_result else 0};"
                    f"去重贡献={count};"
                    "质量过滤="
                    f"{source_result.filtered_count if source_result else 0};"
                    f"错误={result.source_errors.get(source, '')}"
                ),
            )
        )
    for component, message in sorted(result.errors.items()):
        rows.append(
            _row(
                "分析状态",
                component,
                "错误",
                message,
            )
        )
    for author in result.authors:
        rows.append(
            _row(
                "作者与机构",
                author.name,
                str(len(set(author.paper_ids))),
                (
                    f"机构={author.affiliation or ''};"
                    f"来源={'; '.join(author.source)};"
                    "疑似同一作者="
                    f"{'; '.join(author.suspected_author_ids)}"
                ),
            )
        )
    for venue in result.venues:
        rows.append(
            _row(
                "期刊与会议",
                venue.name,
                str(venue.paper_count),
                (
                    f"平均被引={venue.average_citation_count:.2f};"
                    f"来源={'; '.join(venue.source)}"
                ),
            )
        )
    for key, value in sorted(result.keyword_graph_stats.items()):
        if isinstance(value, (str, int, float, bool)):
            rows.append(
                _row("关键词图规模", str(key), str(value))
            )
    for year, count in result.trend_report.papers_by_year.items():
        rows.append(
            _row("年度趋势", str(year), str(count), "去重后论文数")
        )
    for keyword in sorted(
        result.keywords,
        key=lambda item: (
            -sum(item.frequency_by_year.values()),
            item.term.casefold(),
            item.term,
        ),
    ):
        rows.append(
            _row(
                "关键词",
                keyword.term,
                str(sum(keyword.frequency_by_year.values())),
                _keyword_trend_details(result, keyword),
            )
        )
    for suggestion in result.suggestions:
        rows.append(
            _row(
                "选题线索",
                suggestion.title,
                f"{suggestion.confidence:.0%}",
                (
                    f"关键词={'; '.join(suggestion.keywords)};"
                    f"代表论文={'; '.join(suggestion.representative_paper_ids)};"
                    f"趋势依据={suggestion.trend_evidence};"
                    f"判断依据={suggestion.reason}"
                ),
            )
        )
    for paper in sorted(
        result.papers,
        key=lambda item: (
            -(item.citation_count or 0),
            item.title.casefold(),
            item.paper_id,
        ),
    ):
        rows.append(
            _row(
                "论文附录",
                paper.title,
                str(paper.citation_count),
                (
                    f"作者={'; '.join(paper.authors)};"
                    "期刊/年份="
                    f"{paper.venue or '未记录'} / "
                    f"{paper.year if paper.year is not None else '年份缺失'};"
                    f"来源={'; '.join(paper.source)};"
                    f"DOI={paper.doi or '未记录'};"
                    f"摘要={_compact_abstract(paper.abstract)}"
                ),
            )
        )
    return rows


def _keyword_trend_details(result: PipelineResult, keyword: Any) -> str:
    report = result.trend_report
    term = keyword.term
    emerging = term in set(report.emerging_keywords)
    category = "未分类"
    for attribute, label in (
        ("emerging_keywords", "新兴"),
        ("rising_keywords", "上升"),
        ("stable_keywords", "稳定"),
        ("declining_keywords", "下降"),
        ("insufficient_data_keywords", "数据不足"),
    ):
        if term in set(getattr(report, attribute, [])):
            category = label
            break

    frequency = {
        int(year): count
        for year, count in keyword.frequency_by_year.items()
    }
    window = report.comparison_windows.get(term)
    if window is None and len(frequency) >= 2:
        years = sorted(frequency)
        window = (years[-2], years[-1])
    window_text = (
        f"{window[0]}-{window[1]}"
        if window is not None
        else "-"
    )

    if emerging:
        growth_text = "有限增长率不适用"
    elif isinstance(keyword.growth_rate, (int, float)):
        growth_text = f"{float(keyword.growth_rate):.1%}"
    else:
        growth_text = "数据不足"

    return (
        f"趋势分类={category};"
        f"比较窗口={window_text};"
        f"增长率={growth_text};"
        f"覆盖论文={len(set(keyword.paper_ids))}"
    )


def _row(
    section: str,
    item: str,
    value: Any,
    details: str = "",
) -> dict[str, str]:
    return {
        "section": section,
        "item": str(item),
        "value": str(value),
        "details": str(details),
    }


def _csv_safe_cell(value: Any) -> str:
    text = str(value)
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def _markdown_table(headers: tuple[str, ...], rows: list[tuple[str, ...]]) -> str:
    if not rows:
        return "_暂无数据_\n"
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _header in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_markdown_cell(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def _markdown_cell(value: Any) -> str:
    text = str(value).replace("\r\n", "<br>").replace("\n", "<br>")
    return text.replace("|", "\\|")


def _detail_value(details: str, label: str) -> str:
    fields = list(
        re.finditer(r"(?:^|;)([^;=]+)=", details)
    )
    for index, match in enumerate(fields):
        if match.group(1).strip() != label:
            continue
        end = (
            fields[index + 1].start()
            if index + 1 < len(fields)
            else len(details)
        )
        return details[match.end():end].strip()
    return ""


def _source_status_label(status: str) -> str:
    return {
        "success": "成功",
        "empty": "空结果",
        "failed": "失败",
    }.get(status, status)


def _report_metadata(
    result: PipelineResult,
    *,
    generated_at: str | None,
    cache_status: str | None,
    partial_analysis: bool | None,
) -> dict[str, str]:
    inferred_partial = bool(result.errors) or any(
        status == "failed"
        for status in result.source_statuses.values()
    )
    is_partial = inferred_partial if partial_analysis is None else partial_analysis
    return {
        "generated_at": generated_at or _utc_now_iso(),
        "cache_status": cache_status or "未指定",
        "analysis_completeness": "部分" if is_partial else "完整",
    }


def _utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _compact_abstract(abstract: str | None, limit: int = 360) -> str:
    if not abstract:
        return "未记录"
    normalized = " ".join(str(abstract).split())
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 1].rstrip() + "…"


def _report_slug(topic: str) -> str:
    slug = re.sub(
        r"[^\w\u4e00-\u9fff]+",
        "-",
        topic.strip().casefold(),
    ).strip("-")
    return (slug[:60].rstrip("-") or "literature")[:60]
