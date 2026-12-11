import csv
import re
from pathlib import Path

import pytest

from src.models import Author, Keyword
from src.pipeline import run_pipeline
from src.utils.errors import ValidationError
from src.utils.export import export_report
from tests.test_pipeline import load_fixture


def build_result():
    papers, citations = load_fixture()
    return run_pipeline(
        "observability resilience security",
        2023,
        2024,
        papers,
        citations,
    )


def parse_markdown_table(section):
    lines = [
        line.strip()
        for line in section.strip().splitlines()
        if line.strip().startswith("|")
    ]
    if len(lines) < 3:
        return []
    rows = []
    for line in lines[2:]:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        rows.append(cells)
    return rows


def test_export_report_writes_rereadable_markdown_with_consistent_statistics(tmp_path):
    result = build_result()

    path = export_report(result, "markdown", output_dir=tmp_path)

    assert path.suffix == ".md"
    text = path.read_text(encoding="utf-8")
    assert "# 文献趋势分析报告" in text
    assert result.topic in text
    assert "2023-2024" in text

    summary_section = text.split("## 统计摘要", 1)[1].split("## ", 1)[0]
    summary = {
        cells[0]: cells[1]
        for cells in parse_markdown_table(summary_section)
    }
    assert summary["原始论文记录"] == "8"
    assert summary["去重后论文"] == "7"
    assert summary["重复记录"] == "1"
    assert summary["引用记录数"] == "3"
    assert summary["引用图唯一边数"] == "3"

    suggestions_section = text.split("## 选题线索", 1)[1].split("## ", 1)[0]
    suggestion_rows = parse_markdown_table(suggestions_section)
    assert len(suggestion_rows) >= 3
    assert all(len(row) == 6 for row in suggestion_rows)


def test_export_report_writes_rereadable_csv_with_consistent_statistics(tmp_path):
    result = build_result()

    path = export_report(result, "csv", output_dir=tmp_path)

    assert path.suffix == ".csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    assert rows
    assert {row["section"] for row in rows} >= {
        "统计摘要",
        "年度趋势",
        "关键词",
        "选题线索",
    }
    summary = {
        row["item"]: row["value"]
        for row in rows
        if row["section"] == "统计摘要"
    }
    assert summary["原始论文记录"] == "8"
    assert summary["去重后论文"] == "7"
    assert summary["重复记录"] == "1"
    assert summary["引用记录数"] == "3"
    assert summary["引用图唯一边数"] == "3"
    keyword_terms = {
        row["item"]
        for row in rows
        if row["section"] == "关键词"
    }
    assert {"observability", "resilience", "security"} <= keyword_terms
    suggestion_count = sum(
        row["section"] == "选题线索" for row in rows
    )
    assert suggestion_count >= 3


def test_export_report_preserves_failed_sources_and_analysis_errors(tmp_path):
    result = build_result()
    result.source_counts["arxiv"] = 0
    result.source_statuses["arxiv"] = "failed"
    result.source_errors["arxiv"] = "rate limit"
    result.errors["suggestions"] = "suggestion generation failed"

    path = export_report(result, "csv", output_dir=tmp_path)

    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    arxiv_row = next(
        row
        for row in rows
        if row["section"] == "来源覆盖" and row["item"] == "arxiv"
    )
    assert arxiv_row["value"] == "0"
    assert "状态=失败" in arxiv_row["details"]
    assert "错误=rate limit" in arxiv_row["details"]
    assert any(
        row["section"] == "分析状态"
        and row["item"] == "suggestions"
        and "suggestion generation failed" in row["details"]
        for row in rows
    )

    markdown_path = export_report(result, "markdown", output_dir=tmp_path)
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "| arxiv | 0 | 失败 | rate limit |" in markdown
    assert "suggestion generation failed" in markdown


def test_export_report_describes_emerging_keywords_and_comparison_windows(
    tmp_path,
):
    result = build_result()
    result.keywords.append(
        Keyword(
            keyword_id="keyword:emerging",
            term="emerging",
            paper_ids=["paper-emerging"],
            frequency_by_year={2023: 0, 2024: 2},
            growth_rate=None,
        )
    )
    result.trend_report.keyword_frequency_by_year["emerging"] = {
        2023: 0,
        2024: 2,
    }
    result.trend_report.emerging_keywords = ["emerging"]
    result.trend_report.comparison_windows["emerging"] = (2023, 2024)

    csv_path = export_report(result, "csv", output_dir=tmp_path)
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    emerging = next(
        row
        for row in rows
        if row["section"] == "关键词" and row["item"] == "emerging"
    )

    assert "趋势分类=新兴" in emerging["details"]
    assert "比较窗口=2023-2024" in emerging["details"]
    assert "有限增长率不适用" in emerging["details"]

    markdown_path = export_report(result, "markdown", output_dir=tmp_path)
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "| 关键词 | 年度总频次 | 趋势分类 | 比较窗口 |" in markdown
    assert "CAGR" in markdown
    assert "零基期" in markdown


def test_markdown_export_preserves_multi_affiliation_authors(tmp_path):
    result = build_result()
    result.authors.append(
        Author(
            author_id="author:multi",
            name="Multi Affiliation Author",
            affiliation="University A; University B",
            paper_ids=["paper-1"],
            source=["crossref", "openalex"],
        )
    )

    markdown_path = export_report(
        result,
        "markdown",
        output_dir=tmp_path,
    )
    markdown = markdown_path.read_text(encoding="utf-8")

    assert "Multi Affiliation Author" in markdown
    assert "University A; University B" in markdown


def test_export_report_rejects_unsupported_formats_with_a_clear_message(tmp_path):
    result = build_result()

    with pytest.raises(
        ValidationError,
        match=re.escape(
            "Unsupported report format: 'pdf'. Supported formats: markdown, csv."
        ),
    ):
        export_report(result, "pdf", output_dir=tmp_path)
