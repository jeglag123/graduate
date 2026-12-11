from copy import deepcopy
from pathlib import Path
from threading import Event

import pytest

from src.apis.aggregator import (
    MultiSourceFetchResult,
    SourceFetchResult,
    extract_citations_from_papers,
    fetch_papers,
)
from src.models import Paper
from src.utils.errors import RateLimitError, ValidationError


def make_paper(
    paper_id,
    *,
    doi=None,
    title=None,
    year=2024,
    source=None,
    raw=None,
):
    return Paper(
        paper_id=paper_id,
        doi=doi,
        title=f"Paper {paper_id}" if title is None else title,
        year=year,
        source=["crossref"] if source is None else source,
        raw={"id": paper_id} if raw is None else raw,
    )


def fetch_by_source(**results):
    calls = []

    def build(source):
        def fetcher(topic, start_year, end_year, limit):
            calls.append((source, topic, start_year, end_year, limit))
            result = results[source]
            if isinstance(result, Exception):
                raise result
            return deepcopy(result)

        return fetcher

    return {source: build(source) for source in results}, calls


def test_partial_source_failure_preserves_success_and_deduplicates_results():
    shared_crossref = make_paper(
        "crossref:10.1000/shared",
        doi="10.1000/shared",
        source=["crossref"],
    )
    shared_openalex = make_paper(
        "openalex:10.1000/shared",
        doi="10.1000/shared",
        source=["openalex"],
    )
    fetchers, _calls = fetch_by_source(
        crossref=[shared_crossref],
        openalex=[shared_openalex],
        arxiv=RateLimitError("arxiv rate limit"),
    )

    result = fetch_papers(
        "reliable systems",
        2020,
        2025,
        ["crossref", "openalex", "arxiv"],
        2,
        fetchers=fetchers,
    )

    assert isinstance(result, MultiSourceFetchResult)
    assert [status.source for status in result.source_results] == [
        "crossref",
        "openalex",
        "arxiv",
    ]
    assert [status.status for status in result.source_results] == [
        "success",
        "success",
        "failed",
    ]
    assert result.source_results[2].error_type == "RateLimitError"
    assert "rate limit" in result.source_results[2].error_message
    assert result.total_fetched == 2
    assert result.deduplicate_result.total_count == 2
    assert result.deduplicate_result.unique_count == 1
    assert result.unique_count == 1
    assert result.papers[0].source == ["crossref", "openalex"]
    assert result.failed_source_count == 1
    assert result.successful_source_count == 2
    assert result.partial_failure is True
    assert result.all_failed is False


def test_all_failed_sources_return_a_queryable_result_instead_of_raising():
    fetchers, _calls = fetch_by_source(
        crossref=RuntimeError("crossref unavailable"),
        arxiv=TimeoutError("arxiv timed out"),
    )

    result = fetch_papers(
        "cloud security",
        2022,
        2026,
        ["crossref", "arxiv"],
        5,
        fetchers=fetchers,
    )

    assert result.papers == []
    assert result.citations == []
    assert result.total_fetched == 0
    assert result.failed_source_count == 2
    assert result.successful_source_count == 0
    assert result.all_failed is True
    assert result.partial_failure is False
    assert [status.status for status in result.source_results] == [
        "failed",
        "failed",
    ]


def test_empty_source_is_successful_but_not_reported_as_has_data():
    fetchers, _calls = fetch_by_source(
        openalex=[],
        semantic_scholar=RuntimeError("temporary failure"),
    )

    result = fetch_papers(
        "graph learning",
        2024,
        2024,
        ["openalex", "semantic_scholar"],
        1,
        fetchers=fetchers,
    )

    assert result.source_results[0].status == "empty"
    assert result.source_results[0].paper_count == 0
    assert result.source_results[0].error_type is None
    assert result.source_results[0].error_message is None
    assert result.source_results[1].status == "failed"
    assert result.successful_source_count == 1
    assert result.failed_source_count == 1
    assert result.all_failed is False
    assert result.has_papers is False


def test_force_refresh_is_forwarded_to_default_source_fetchers(monkeypatch):
    from src.apis import aggregator

    calls = []

    def fake_fetcher(
        topic,
        start_year,
        end_year,
        limit,
        *,
        force_refresh=False,
    ):
        calls.append(force_refresh)
        return []

    monkeypatch.setitem(
        aggregator.DEFAULT_SOURCE_FETCHERS,
        "crossref",
        fake_fetcher,
    )

    fetch_papers(
        "refresh test",
        2020,
        2024,
        ["crossref"],
        1,
        force_refresh=True,
    )

    assert calls == [True]


def test_force_refresh_is_forwarded_to_capable_injected_fetchers():
    calls = []

    def fetcher(
        topic,
        start_year,
        end_year,
        limit,
        *,
        force_refresh=False,
    ):
        calls.append(force_refresh)
        return []

    fetch_papers(
        "refresh injection",
        2020,
        2024,
        ["crossref"],
        1,
        fetchers={"crossref": fetcher},
        force_refresh=True,
    )

    assert calls == [True]


def test_force_refresh_fails_clearly_for_legacy_injected_fetchers():
    def legacy_fetcher(topic, start_year, end_year, limit):
        return []

    result = fetch_papers(
        "legacy refresh",
        2020,
        2024,
        ["crossref"],
        1,
        fetchers={"crossref": legacy_fetcher},
        force_refresh=True,
    )

    status = result.source_results[0]
    assert status.status == "failed"
    assert status.error_type == "InvalidSourceResultError"
    assert "force_refresh" in status.error_message


def test_source_results_keep_requested_order_despite_completion_order():
    fast_finished = Event()

    def slow_crossref(topic, start_year, end_year, limit):
        assert fast_finished.wait(timeout=2)
        return [make_paper("crossref:1", source=["crossref"])]

    def fast_openalex(topic, start_year, end_year, limit):
        fast_finished.set()
        return [make_paper("openalex:1", source=["openalex"])]

    result = fetch_papers(
        "ordering",
        2020,
        2024,
        ["crossref", "openalex"],
        1,
        fetchers={
            "crossref": slow_crossref,
            "openalex": fast_openalex,
        },
    )

    assert [status.source for status in result.source_results] == [
        "crossref",
        "openalex",
    ]
    assert result.papers == sorted(
        result.papers,
        key=lambda paper: paper.paper_id,
    )


def test_source_worker_receives_trimmed_query_and_requested_configuration():
    fetchers, calls = fetch_by_source(
        crossref=[make_paper("crossref:1", source=["crossref"])],
    )

    fetch_papers(
        "  software testing  ",
        2019,
        2025,
        ["crossref"],
        7,
        fetchers=fetchers,
    )

    assert calls == [
        ("crossref", "software testing", 2019, 2025, 7)
    ]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (
            {
                "topic": " ",
                "start_year": 2020,
                "end_year": 2024,
                "sources": ["crossref"],
                "limit_per_source": 1,
            },
            "topic",
        ),
        (
            {
                "topic": "test",
                "start_year": True,
                "end_year": 2024,
                "sources": ["crossref"],
                "limit_per_source": 1,
            },
            "start_year",
        ),
        (
            {
                "topic": "test",
                "start_year": 2025,
                "end_year": 2024,
                "sources": ["crossref"],
                "limit_per_source": 1,
            },
            "start_year",
        ),
        (
            {
                "topic": "test",
                "start_year": 2020,
                "end_year": 2024,
                "sources": [],
                "limit_per_source": 1,
            },
            "sources",
        ),
        (
            {
                "topic": "test",
                "start_year": 2020,
                "end_year": 2024,
                "sources": ["unsupported"],
                "limit_per_source": 1,
            },
            "unsupported",
        ),
        (
            {
                "topic": "test",
                "start_year": 2020,
                "end_year": 2024,
                "sources": ["crossref"],
                "limit_per_source": 0,
            },
            "limit_per_source",
        ),
    ],
)
def test_invalid_search_configuration_is_rejected(kwargs, message):
    with pytest.raises(ValidationError, match=message):
        fetch_papers(**kwargs, fetchers={})


def test_duplicate_sources_are_normalized_without_duplicate_requests():
    fetchers, calls = fetch_by_source(
        crossref=[make_paper("crossref:1", source=["crossref"])],
    )

    result = fetch_papers(
        "testing",
        2020,
        2024,
        ["crossref", "crossref"],
        1,
        fetchers=fetchers,
    )

    assert [status.source for status in result.source_results] == ["crossref"]
    assert len(calls) == 1


@pytest.mark.parametrize(
    "returned",
    [
        None,
        "not-a-list",
        [{"paper_id": "bad"}],
        [make_paper("crossref:1"), object()],
    ],
)
def test_malformed_source_result_is_recorded_as_a_failure(returned):
    result = fetch_papers(
        "testing",
        2020,
        2024,
        ["crossref"],
        1,
        fetchers={
            "crossref": lambda topic, start_year, end_year, limit: returned
        },
    )

    status = result.source_results[0]
    assert status.status == "failed"
    assert status.error_type == "InvalidSourceResultError"
    assert "Paper" in status.error_message or "list" in status.error_message
    assert result.papers == []


def test_missing_injected_fetcher_fails_before_any_external_call():
    with pytest.raises(ValidationError, match="fetcher"):
        fetch_papers(
            "testing",
            2020,
            2024,
            ["crossref", "openalex"],
            1,
            fetchers={
                "crossref": lambda topic, start_year, end_year, limit: []
            },
        )


def test_citations_are_extracted_from_crossref_references_between_known_papers():
    cited = make_paper(
        "crossref:10.1000/cited",
        doi="10.1000/cited",
        title="Cited paper",
        source=["crossref"],
    )
    citing = make_paper(
        "crossref:10.1000/citing",
        doi="10.1000/citing",
        title="Citing paper",
        source=["crossref"],
        raw={
            "DOI": "10.1000/citing",
            "reference": [
                {"DOI": "https://doi.org/10.1000/CITED"},
                {"DOI": "10.1000/not-in-result"},
            ],
        },
    )

    citations = extract_citations_from_papers([cited, citing])

    assert len(citations) == 1
    assert citations[0].source_paper_id == "crossref:10.1000/cited"
    assert citations[0].target_paper_id == "crossref:10.1000/citing"
    assert citations[0].source == "crossref"
    assert citations[0].citation_id


def test_citations_are_extracted_from_openalex_referenced_works():
    cited = make_paper(
        "openalex:W1",
        doi=None,
        title="Cited work",
        source=["openalex"],
        raw={
            "id": "https://openalex.org/W1",
            "referenced_works": [],
        },
    )
    citing = make_paper(
        "openalex:W2",
        doi=None,
        title="Citing work",
        source=["openalex"],
        raw={
            "id": "https://openalex.org/W2",
            "referenced_works": [
                "https://openalex.org/W1",
                "https://openalex.org/W999",
            ],
        },
    )

    citations = extract_citations_from_papers([cited, citing])

    assert len(citations) == 1
    assert citations[0].source_paper_id == "openalex:W1"
    assert citations[0].target_paper_id == "openalex:W2"
    assert citations[0].source == "openalex"


def test_citation_extraction_is_stable_and_does_not_mutate_papers():
    cited = make_paper(
        "crossref:10.1000/cited",
        doi="10.1000/cited",
        source=["crossref"],
    )
    citing = make_paper(
        "crossref:10.1000/citing",
        doi="10.1000/citing",
        source=["crossref"],
        raw={
            "reference": [
                {"DOI": "10.1000/cited"},
                {"DOI": "10.1000/cited"},
            ]
        },
    )
    original = deepcopy((cited, citing))

    forward = extract_citations_from_papers([cited, citing])
    reverse = extract_citations_from_papers([citing, cited])

    assert forward == reverse
    assert len(forward) == 1
    assert (cited, citing) == original


def test_citation_extraction_breaks_casefold_ties_by_full_identifier():
    cited = make_paper(
        "crossref:10.1000/cited",
        doi="10.1000/cited",
        source=["crossref"],
    )
    citing_upper = make_paper(
        "crossref:UPPER",
        source=["crossref"],
        raw={"reference": [{"DOI": "10.1000/cited"}]},
    )
    citing_lower = make_paper(
        "crossref:upper",
        source=["crossref"],
        raw={"reference": [{"DOI": "10.1000/cited"}]},
    )
    papers = [cited, citing_upper, citing_lower]

    forward = extract_citations_from_papers(papers)
    reverse = extract_citations_from_papers(list(reversed(papers)))

    assert forward == reverse
    assert [citation.target_paper_id for citation in forward] == [
        "crossref:UPPER",
        "crossref:upper",
    ]


def test_fetch_result_includes_citations_and_source_coverage_helpers():
    cited = make_paper(
        "crossref:10.1000/cited",
        doi="10.1000/cited",
        source=["crossref"],
    )
    citing = make_paper(
        "crossref:10.1000/citing",
        doi="10.1000/citing",
        source=["crossref"],
        raw={"reference": [{"DOI": "10.1000/cited"}]},
    )
    fetchers, _calls = fetch_by_source(
        crossref=[cited, citing],
        arxiv=[],
    )

    result = fetch_papers(
        "citations",
        2020,
        2025,
        ["crossref", "arxiv"],
        10,
        fetchers=fetchers,
    )

    assert isinstance(result.source_results[0], SourceFetchResult)
    assert result.citation_count == 1
    assert result.citations[0].source == "crossref"
    assert result.source_results[0].has_papers is True
    assert result.source_results[1].has_papers is False


def test_aggregator_interfaces_are_exported_from_the_apis_package():
    from src.apis import (
        MultiSourceFetchResult as ExportedResult,
        SourceFetchResult as ExportedStatus,
        fetch_papers as exported_fetch,
    )

    assert ExportedResult is MultiSourceFetchResult
    assert ExportedStatus is SourceFetchResult
    assert exported_fetch is fetch_papers


def test_streamlit_app_starts_as_a_search_workbench_without_network_access():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)

    assert not app.exception
    assert app.title
    assert "文献趋势" in app.title[0].value
    assert {item.label for item in app.text_input} >= {"研究主题"}
    assert {item.label for item in app.number_input} >= {
        "起始年份",
        "结束年份",
        "每源返回上限",
    }
    assert {item.label for item in app.pills} >= {"数据来源"}
    assert {item.label for item in app.toggle} >= {"强制刷新缓存"}
    assert {item.label for item in app.button} >= {"开始分析"}
    assert any(
        "输入研究主题" in item.value
        for item in app.markdown
    )


def test_streamlit_app_renders_partial_source_failure_state(monkeypatch):
    from streamlit.testing.v1 import AppTest

    success = make_paper(
        "crossref:10.1000/app",
        doi="10.1000/app",
        title="Reliable deployment for academic search",
        source=["crossref"],
        raw={"abstract": "reliable deployment search analysis"},
    )
    fetchers, _calls = fetch_by_source(
        crossref=[success],
        arxiv=RateLimitError("arxiv rate limit"),
    )
    ui_result = fetch_papers(
        "academic search",
        2020,
        2026,
        ["crossref", "arxiv"],
        2,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("academic search")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    assert any(
        "部分来源失败" in warning.value
        for warning in app.warning
    )
    assert {metric.label for metric in app.metric} >= {
        "去重后论文",
        "成功来源",
    }
    assert app.segmented_control


def test_source_status_table_only_shows_errors_for_failed_sources(
    monkeypatch,
):
    from streamlit.testing.v1 import AppTest

    success = make_paper(
        "crossref:10.1000/source-status",
        doi="10.1000/source-status",
        title="Reliable source status",
        source=["crossref"],
        raw={"abstract": "reliable source status analysis"},
    )
    fetchers, _calls = fetch_by_source(
        crossref=[success],
        openalex=[],
        arxiv=RateLimitError("arxiv rate limit"),
    )
    ui_result = fetch_papers(
        "source status",
        2020,
        2026,
        ["crossref", "openalex", "arxiv"],
        2,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("source status")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    table = next(
        frame.value
        for frame in app.dataframe
        if "错误" in frame.value.columns
    )
    errors = dict(zip(table["数据源"], table["错误"], strict=True))
    assert errors["Crossref"] == ""
    assert errors["OpenAlex"] == ""
    assert "请求受限" in errors["arXiv"]
    assert "请求失败" not in errors.values()


def test_citation_view_shows_record_edge_and_unmatched_diagnostics(
    monkeypatch,
):
    from streamlit.testing.v1 import AppTest

    paper = make_paper(
        "crossref:10.1000/citation-diagnostics",
        doi="10.1000/citation-diagnostics",
        title="Citation diagnostics paper",
        source=["crossref"],
        raw={
            "DOI": "10.1000/citation-diagnostics",
            "title": ["Citation diagnostics paper"],
            "issued": {"date-parts": [[2024]]},
            "reference": [{"DOI": "10.1000/missing"}],
        },
    )
    fetchers, _calls = fetch_by_source(crossref=[paper])
    ui_result = fetch_papers(
        "citation diagnostics",
        2024,
        2024,
        ["crossref"],
        1,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("citation diagnostics")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["引用记录"] == "0"
    assert metrics["引用图唯一边"] == "0"
    assert metrics["未匹配引用"] == "1"

    app.segmented_control[0].set_value("引用")
    app.run(timeout=10)

    reason_table = next(
        frame.value
        for frame in app.dataframe
        if "未匹配原因" in frame.value.columns
    )
    assert reason_table.to_dict("records") == [
        {
            "未匹配原因": "reference_not_in_result_set",
            "记录数": 1,
        }
    ]


def test_streamlit_app_renders_all_failed_state(monkeypatch):
    from streamlit.testing.v1 import AppTest

    fetchers, _calls = fetch_by_source(
        crossref=RuntimeError(
            "HTTPSConnectionPool(host='api.crossref.org', port=443): "
            "Max retries exceeded with url: /works?query=failed "
            "(Caused by NewConnectionError("
            "'Failed to establish a new connection: "
            "[WinError 10013] access denied'))"
        ),
        arxiv=TimeoutError("arxiv timed out"),
    )
    ui_result = fetch_papers(
        "failed query",
        2020,
        2026,
        ["crossref", "arxiv"],
        2,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("failed query")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    assert any(
        "所有数据源均请求失败" in error.value
        for error in app.error
    )
    assert app.dataframe
    error_column = app.dataframe[0].value["错误"]
    assert max(len(str(value)) for value in error_column) < 200
    assert any(
        "网络连接" in str(value) or "超时" in str(value)
        for value in error_column
    )
    assert not app.segmented_control


def test_streamlit_app_renders_successful_empty_state(monkeypatch):
    from streamlit.testing.v1 import AppTest

    fetchers, _calls = fetch_by_source(
        crossref=[],
        arxiv=[],
    )
    ui_result = fetch_papers(
        "no matching papers",
        2020,
        2026,
        ["crossref", "arxiv"],
        2,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("no matching papers")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    assert any(
        "没有匹配论文" in info.value
        for info in app.info
    )
    assert app.dataframe
    assert not app.segmented_control


def test_streamlit_app_views_and_chart_failures_are_isolated(monkeypatch):
    from streamlit.testing.v1 import AppTest

    first = make_paper(
        "crossref:10.1000/alpha",
        doi="10.1000/alpha",
        title="Alpha methods for reliable software systems",
        year=2024,
        source=["crossref"],
        raw={
            "abstract": (
                "alpha beta reliable software systems testing analysis"
            )
        },
    )
    second = make_paper(
        "openalex:10.1000/beta",
        doi="10.1000/beta",
        title="Beta evidence for reliable software systems",
        year=2025,
        source=["openalex"],
        raw={
            "abstract": (
                "beta gamma reliable software systems evidence analysis"
            ),
            "referenced_works": [
                "https://openalex.org/W123",
            ],
        },
    )
    fetchers, _calls = fetch_by_source(
        crossref=[first],
        openalex=[second],
    )
    ui_result = fetch_papers(
        "reliable software systems",
        2020,
        2026,
        ["crossref", "openalex"],
        5,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("reliable software systems")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert {
        button.label for button in app.download_button
    } >= {"导出 Markdown", "导出 CSV"}

    for view in ("趋势", "关键词", "引用", "建议"):
        app.segmented_control[0].set_value(view)
        app.run(timeout=10)
        assert not app.exception
        assert all(
            "结果不可用" not in error.value
            for error in app.error
        )

    class BrokenYearMapping(dict):
        def items(self):
            raise RuntimeError("chart-only failure")

    app.session_state["analysis_bundle"].trend_report.papers_by_year = (
        BrokenYearMapping()
    )
    app.segmented_control[0].set_value("趋势")
    app.run(timeout=10)

    assert not app.exception
    assert any(
        "年度趋势图暂时无法展示" in error.value
        for error in app.error
    )


def test_streamlit_app_shows_emerging_keywords_and_comparison_window(
    monkeypatch,
):
    from streamlit.testing.v1 import AppTest

    papers = [
        make_paper(
            "paper-2023-a",
            title="Paper 2023 A",
            year=2023,
            source=["crossref"],
            raw={"keywords": ["established"]},
        ),
        make_paper(
            "paper-2023-b",
            title="Paper 2023 B",
            year=2023,
            source=["crossref"],
            raw={"keywords": ["established"]},
        ),
        make_paper(
            "paper-2024-a",
            title="Paper 2024 A",
            year=2024,
            source=["crossref"],
            raw={"keywords": ["established", "novel"]},
        ),
        make_paper(
            "paper-2024-b",
            title="Paper 2024 B",
            year=2024,
            source=["crossref"],
            raw={"keywords": ["established", "novel"]},
        ),
    ]
    for paper in papers:
        paper.keywords = list(paper.raw["keywords"])
    fetchers, _calls = fetch_by_source(crossref=papers)
    ui_result = fetch_papers(
        "emerging keywords",
        2023,
        2024,
        ["crossref"],
        10,
        fetchers=fetchers,
    )

    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("emerging keywords")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["新兴关键词"] == "1"

    app.segmented_control[0].set_value("趋势")
    app.run(timeout=10)
    trend_table = next(
        frame.value
        for frame in app.dataframe
        if "趋势分类" in frame.value.columns
    )
    novel = trend_table.loc[
        trend_table["关键词"] == "novel"
    ].iloc[0]

    assert novel["趋势分类"] == "新兴"
    assert novel["比较窗口"] == "2023-2024"
    assert novel["增长率"] == "零基期新兴"


def test_streamlit_app_hides_export_buttons_when_analysis_is_incomplete(
    monkeypatch,
):
    from streamlit.testing.v1 import AppTest

    papers = [
        make_paper(
            f"crossref:10.1000/partial-{index}",
            doi=f"10.1000/partial-{index}",
            title=f"Reliable systems partial analysis {index}",
            year=2023 + (index % 2),
            source=["crossref"],
            raw={
                "abstract": (
                    "reliable systems partial analysis testing evidence"
                )
            },
        )
        for index in range(4)
    ]
    fetchers, _calls = fetch_by_source(crossref=papers)
    ui_result = fetch_papers(
        "partial analysis",
        2023,
        2024,
        ["crossref"],
        10,
        fetchers=fetchers,
    )
    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )

    def broken_keyword_graph(_papers, **_kwargs):
        raise RuntimeError("keyword graph failed")

    monkeypatch.setattr(
        "src.visualization.app_helpers.build_keyword_graph",
        broken_keyword_graph,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("partial analysis")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    assert not app.download_button
    assert any(
        "部分分析未完成" in info.value
        for info in app.info
    )


def test_streamlit_app_hides_exports_when_bundle_has_errors(monkeypatch):
    from streamlit.testing.v1 import AppTest

    papers = [
        make_paper(
            f"crossref:10.1000/error-{index}",
            doi=f"10.1000/error-{index}",
            title=f"Reliable systems error analysis {index}",
            year=2023 + (index % 2),
            source=["crossref"],
            raw={
                "abstract": (
                    "reliable systems error analysis testing evidence"
                )
            },
        )
        for index in range(4)
    ]
    fetchers, _calls = fetch_by_source(crossref=papers)
    ui_result = fetch_papers(
        "analysis errors",
        2023,
        2024,
        ["crossref"],
        10,
        fetchers=fetchers,
    )
    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("analysis errors")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    app.session_state["analysis_bundle"].errors["suggestions"] = (
        "suggestion generation failed"
    )
    app.run(timeout=10)

    assert not app.exception
    assert not app.download_button
    assert any(
        "部分分析未完成" in info.value
        for info in app.info
    )


def test_streamlit_app_isolates_markdown_and_csv_export_errors(monkeypatch):
    from streamlit.testing.v1 import AppTest

    papers = [
        make_paper(
            f"crossref:10.1000/export-{index}",
            doi=f"10.1000/export-{index}",
            title=f"Reliable systems export analysis {index}",
            year=2023 + (index % 2),
            source=["crossref"],
            raw={
                "abstract": (
                    "reliable systems export analysis testing evidence"
                )
            },
        )
        for index in range(4)
    ]
    fetchers, _calls = fetch_by_source(crossref=papers)
    ui_result = fetch_papers(
        "export failure",
        2023,
        2024,
        ["crossref"],
        10,
        fetchers=fetchers,
    )
    monkeypatch.setattr(
        "src.apis.fetch_papers",
        lambda topic, start_year, end_year, sources, limit, **kwargs: ui_result,
    )
    monkeypatch.setattr(
        "src.utils.export.export_report",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            RuntimeError("export failed")
        ),
    )

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10).run(timeout=10)
    app.text_input[0].set_value("export failure")
    next(
        button
        for button in app.button
        if button.label == "开始分析"
    ).click()
    app.run(timeout=10)

    assert not app.exception
    messages = "\n".join(error.value for error in app.error)
    assert "导出 Markdown 失败" in messages
    assert "导出 CSV 失败" in messages
    assert not app.download_button


def test_analysis_bundle_helper_is_importable_and_reusable():
    from src.visualization.app_helpers import (
        AnalysisBundle,
        build_analysis_bundle,
    )

    papers = [
        make_paper(
            f"crossref:paper-{index}",
            title=f"Reliable systems analysis paper {index}",
            year=2023 + (index % 2),
            source=["crossref"],
            raw={
                "abstract": (
                    "reliable systems analysis testing evidence"
                )
            },
        )
        for index in range(4)
    ]
    fetchers, _calls = fetch_by_source(crossref=papers)
    result = fetch_papers(
        "reliable systems",
        2023,
        2024,
        ["crossref"],
        10,
        fetchers=fetchers,
    )

    bundle = build_analysis_bundle(result)

    assert isinstance(bundle, AnalysisBundle)
    assert bundle.trend_report is not None
    assert bundle.keyword_graph is not None
    assert bundle.citation_graph is not None
    assert bundle.keywords
    assert not bundle.errors


def test_pipeline_result_from_ui_includes_empty_sources_in_source_counts():
    from src.pipeline import PipelineResult
    from src.visualization.app_helpers import (
        build_analysis_bundle,
        build_pipeline_result_from_fetch_result,
    )

    paper = make_paper(
        "crossref:10.1000/source-coverage",
        title="Reliable systems source coverage",
        year=2024,
        source=["crossref"],
        raw={"abstract": "reliable systems source coverage analysis"},
    )
    fetchers, _calls = fetch_by_source(
        crossref=[paper],
        arxiv=[],
    )
    result = fetch_papers(
        "source coverage",
        2024,
        2024,
        ["crossref", "arxiv"],
        1,
        fetchers=fetchers,
    )
    bundle = build_analysis_bundle(result)

    pipeline_result = build_pipeline_result_from_fetch_result(
        result,
        bundle,
    )

    assert isinstance(pipeline_result, PipelineResult)
    assert pipeline_result.source_counts == {
        "crossref": 1,
        "arxiv": 0,
    }


def test_ui_pipeline_path_preserves_cross_source_entities_and_citation_diagnostics(
    tmp_path,
):
    import csv

    from src.models import Paper
    from src.utils.export import export_report
    from src.visualization.app_helpers import (
        build_analysis_bundle,
        build_pipeline_result_from_fetch_result,
    )

    cited = Paper(
        paper_id="crossref:10.1000/cited",
        doi="10.1000/cited",
        title="Cited systems paper",
        year=2023,
        venue="Journal of Reliable Systems",
        authors=["Carol Lee"],
        source=["crossref"],
        raw={
            "DOI": "10.1000/cited",
            "title": ["Cited systems paper"],
            "issued": {"date-parts": [[2023]]},
            "container-title": ["Journal of Reliable Systems"],
            "author": [{"given": "Carol", "family": "Lee"}],
        },
    )
    citing_crossref = Paper(
        paper_id="crossref:10.1000/citing",
        doi="10.1000/citing",
        title="Citing systems paper",
        year=2024,
        venue="Journal of Reliable Systems",
        authors=["Alice Smith"],
        source=["crossref"],
        raw={
            "DOI": "10.1000/citing",
            "title": ["Citing systems paper"],
            "issued": {"date-parts": [[2024]]},
            "container-title": ["Journal of Reliable Systems"],
            "author": [
                {
                    "given": "Alice",
                    "family": "Smith",
                    "affiliation": [{"name": "Cross University"}],
                }
            ],
            "reference": [
                {"DOI": "10.1000/cited"},
                {"DOI": "10.1000/missing"},
            ],
        },
    )
    citing_openalex = Paper(
        paper_id="openalex:10.1000/citing",
        doi="10.1000/citing",
        title="Citing systems paper",
        year=2024,
        venue=None,
        authors=["Bob Jones"],
        source=["openalex"],
        raw={
            "id": "https://openalex.org/W2",
            "doi": "https://doi.org/10.1000/citing",
            "title": "Citing systems paper",
            "publication_year": 2024,
            "authorships": [
                {
                    "author": {"display_name": "Bob Jones"},
                    "institutions": [{"display_name": "Open University"}],
                }
            ],
        },
    )
    fetchers, _calls = fetch_by_source(
        crossref=[cited, citing_crossref],
        openalex=[citing_openalex],
        arxiv=RateLimitError("rate limited"),
    )
    result = fetch_papers(
        "reliable systems",
        2023,
        2024,
        ["crossref", "openalex", "arxiv"],
        5,
        fetchers=fetchers,
    )

    bundle = build_analysis_bundle(result)
    pipeline_result = build_pipeline_result_from_fetch_result(
        result,
        bundle,
    )

    authors = {author.name: author for author in pipeline_result.authors}
    assert set(authors) == {"Alice Smith", "Bob Jones", "Carol Lee"}
    assert authors["Alice Smith"].affiliation == "Cross University"
    assert authors["Alice Smith"].source == ["crossref"]
    assert authors["Bob Jones"].affiliation == "Open University"
    assert authors["Bob Jones"].source == ["openalex"]
    assert all(
        venue.source == ["crossref"]
        for venue in pipeline_result.venues
    )
    assert pipeline_result.candidate_reference_count == 2
    assert pipeline_result.citation_record_count == 1
    assert pipeline_result.citation_edge_count == 1
    assert pipeline_result.unmatched_citation_reasons == {
        "reference_not_in_result_set": 1
    }
    assert pipeline_result.source_statuses == {
        "arxiv": "failed",
        "crossref": "success",
        "openalex": "success",
    }

    csv_path = export_report(
        pipeline_result,
        "csv",
        output_dir=tmp_path,
    )
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    summary = {
        row["item"]: row["value"]
        for row in rows
        if row["section"] == "统计摘要"
    }
    assert summary["候选引用记录"] == "2"
    assert summary["引用记录数"] == "1"
    assert summary["引用图唯一边数"] == "1"
    assert summary["未匹配引用记录"] == "1"
    markdown_path = export_report(
        pipeline_result,
        "markdown",
        output_dir=tmp_path,
    )
    assert "候选引用记录" in markdown_path.read_text(encoding="utf-8")


def test_analysis_bundle_helper_isolates_one_component_failure(monkeypatch):
    from src.visualization import app_helpers

    papers = [
        make_paper(
            f"crossref:paper-{index}",
            title=f"Reliable systems analysis paper {index}",
            year=2023 + (index % 2),
            source=["crossref"],
            raw={
                "abstract": "reliable systems analysis testing"
            },
        )
        for index in range(4)
    ]
    fetchers, _calls = fetch_by_source(crossref=papers)
    result = fetch_papers(
        "reliable systems",
        2023,
        2024,
        ["crossref"],
        10,
        fetchers=fetchers,
    )

    def broken_keyword_graph(_papers, **_kwargs):
        raise RuntimeError("keyword graph failed")

    monkeypatch.setattr(
        app_helpers,
        "build_keyword_graph",
        broken_keyword_graph,
    )
    bundle = app_helpers.build_analysis_bundle(result)

    assert "keyword graph failed" in bundle.errors["keyword_graph"]
    assert bundle.trend_report is not None
    assert bundle.citation_graph is not None
    assert bundle.keyword_graph is None
    assert bundle.suggestions == []
