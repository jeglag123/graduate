from copy import deepcopy

import pytest

from src.analysis import TrendReport, analyze_trends, extract_keywords
from src.models import Keyword, Paper
from src.utils.errors import ValidationError


def make_paper(paper_id, year):
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=f"Paper {paper_id}",
        year=year,
        source=["crossref"],
        raw={"id": paper_id},
    )


def make_keyword(term, frequency_by_year, paper_ids=None):
    return Keyword(
        keyword_id=f"keyword:{term}",
        term=term,
        paper_ids=[] if paper_ids is None else paper_ids,
        frequency_by_year=frequency_by_year,
    )


def test_empty_inputs_return_an_empty_report():
    report = analyze_trends([], [])

    assert isinstance(report, TrendReport)
    assert report.papers_by_year == {}
    assert report.keyword_frequency_by_year == {}
    assert report.rising_keywords == []
    assert report.stable_keywords == []
    assert report.declining_keywords == []
    assert report.emerging_keywords == []
    assert report.insufficient_data_keywords == []
    assert report.growth_rates == {}
    assert report.comparison_windows == {}


def test_trend_report_preserves_the_original_positional_field_order():
    thresholds = report_thresholds = TrendReport.__dataclass_fields__[
        "thresholds"
    ].default_factory()

    report = TrendReport(
        {},
        {},
        [],
        [],
        [],
        ["old-insufficient"],
        {"old-insufficient": None},
        thresholds,
    )

    assert report.insufficient_data_keywords == ["old-insufficient"]
    assert report.growth_rates == {"old-insufficient": None}
    assert report.thresholds is thresholds
    assert report.emerging_keywords == []
    assert report.comparison_windows == {}
    assert report_thresholds is thresholds


def test_counts_papers_by_known_year_and_ignores_missing_years():
    papers = [
        make_paper("paper-1", 2023),
        make_paper("paper-2", 2023),
        make_paper("paper-3", 2024),
        make_paper("paper-4", None),
    ]

    report = analyze_trends(papers, [])

    assert report.papers_by_year == {2023: 2, 2024: 1}
    assert 0 not in report.papers_by_year


def test_duplicate_paper_records_are_counted_once():
    paper = make_paper("paper-1", 2024)

    report = analyze_trends([paper, deepcopy(paper)], [])

    assert report.papers_by_year == {2024: 1}


def test_classifies_trends_at_exact_ten_percent_boundaries():
    keywords = [
        make_keyword("rising", {2023: 10, 2024: 12}),
        make_keyword("stable_positive", {2023: 10, 2024: 11}),
        make_keyword("stable_flat", {2023: 10, 2024: 10}),
        make_keyword("stable_negative", {2023: 10, 2024: 9}),
        make_keyword("declining", {2023: 10, 2024: 8}),
    ]

    report = analyze_trends([], keywords)

    assert report.rising_keywords == ["rising"]
    assert report.emerging_keywords == []
    assert report.stable_keywords == [
        "stable flat",
        "stable negative",
        "stable positive",
    ]
    assert report.declining_keywords == ["declining"]
    assert report.insufficient_data_keywords == []
    assert report.growth_rates["rising"] == pytest.approx(0.2)
    assert report.growth_rates["stable positive"] == pytest.approx(0.1)
    assert report.growth_rates["stable negative"] == pytest.approx(-0.1)
    assert report.growth_rates["declining"] == pytest.approx(-0.2)
    assert report.thresholds.minimum_observed_years == 2
    assert report.thresholds.stable_band == 0.10
    assert "latest two observed years" in report.thresholds.comparison_rule
    assert "CAGR" in report.thresholds.comparison_rule
    assert report.comparison_windows["rising"] == (2023, 2024)


def test_single_year_keyword_is_insufficient_not_stable():
    report = analyze_trends(
        [],
        [make_keyword("single", {2024: 3})],
    )

    assert report.rising_keywords == []
    assert report.stable_keywords == []
    assert report.declining_keywords == []
    assert report.insufficient_data_keywords == ["single"]
    assert report.growth_rates["single"] is None


def test_zero_baseline_keywords_are_emerging_without_infinite_growth():
    report = analyze_trends(
        [],
        [make_keyword("emerging", {2023: 0, 2024: 3})],
    )

    assert report.rising_keywords == []
    assert report.emerging_keywords == ["emerging"]
    assert report.insufficient_data_keywords == []
    assert report.growth_rates["emerging"] is None
    assert report.comparison_windows["emerging"] == (2023, 2024)


def test_cross_year_gaps_use_annualized_cagr_over_the_actual_window():
    report = analyze_trends(
        [],
        [make_keyword("gap", {2020: 1, 2024: 16})],
    )

    assert report.rising_keywords == ["gap"]
    assert report.growth_rates["gap"] == pytest.approx(1.0)
    assert report.comparison_windows["gap"] == (2020, 2024)
    assert report.thresholds.comparison_rule == (
        "latest two observed years; annualized CAGR over the actual year span"
    )
    assert report.thresholds.zero_baseline_rule == (
        "single latest-year keyword compared with the preceding "
        "corpus-observed year at zero"
    )


def test_first_observed_keyword_in_the_latest_corpus_year_is_emerging():
    papers = [
        make_paper("paper-2023", 2023),
        make_paper("paper-2024", 2024),
    ]
    papers[0].title = "Established methods"
    papers[1].title = "Established methods novel"
    keywords = extract_keywords(papers, top_n=None)

    report = analyze_trends(papers, keywords)

    assert report.keyword_frequency_by_year["novel"] == {
        2023: 0,
        2024: 1,
    }
    assert report.emerging_keywords == ["novel"]
    assert report.comparison_windows["novel"] == (2023, 2024)


@pytest.mark.parametrize(
    "frequency",
    [
        {},
        {2024: 3},
        {2023: -1, 2024: 3},
        {"not-a-year": 2, 2024: 3},
    ],
)
def test_uninterpretable_frequency_data_is_reported_without_crashing(frequency):
    report = analyze_trends(
        [],
        [make_keyword("uncertain", frequency)],
    )

    assert report.insufficient_data_keywords == ["uncertain"]
    assert report.growth_rates["uncertain"] is None


def test_keyword_frequency_mapping_is_sorted_and_missing_years_are_omitted():
    keyword = make_keyword(
        "trend",
        {2025: 2, None: 9, 2023: 1},
    )

    report = analyze_trends([], [keyword])

    assert report.keyword_frequency_by_year == {
        "trend": {2023: 1, 2025: 2}
    }
    assert list(report.keyword_frequency_by_year["trend"]) == [2023, 2025]


def test_duplicate_keyword_records_do_not_double_annual_frequency():
    keywords = [
        make_keyword("trend", {2023: 1, 2024: 2}, ["paper-1", "paper-2"]),
        make_keyword("trend", {2023: 1, 2024: 2}, ["paper-1", "paper-2"]),
    ]

    report = analyze_trends([], keywords)

    assert report.keyword_frequency_by_year == {
        "trend": {2023: 1, 2024: 2}
    }
    assert report.growth_rates["trend"] == pytest.approx(1.0)


def test_disjoint_keyword_records_are_summed_when_years_cannot_be_derived():
    keywords = [
        make_keyword("merged", {2023: 100, 2024: 90}, ["paper-1"]),
        make_keyword("merged", {2023: 10, 2024: 50}, ["paper-2"]),
    ]

    report = analyze_trends([], keywords)

    assert report.keyword_frequency_by_year == {
        "merged": {2023: 110, 2024: 140}
    }
    assert report.rising_keywords == ["merged"]
    assert report.growth_rates["merged"] == pytest.approx(30 / 110)


def test_overlapping_keyword_records_use_paper_identity_once():
    papers = [
        make_paper("paper-1", 2023),
        make_paper("paper-2", 2023),
        make_paper("paper-3", 2024),
    ]
    keywords = [
        make_keyword(
            "overlap",
            {2023: 2},
            ["paper-1", "paper-2"],
        ),
        make_keyword(
            "overlap",
            {2023: 1, 2024: 1},
            ["paper-2", "paper-3"],
        ),
    ]

    report = analyze_trends(papers, keywords)

    assert report.keyword_frequency_by_year == {
        "overlap": {2023: 2, 2024: 1}
    }


@pytest.mark.parametrize("term", ["!!!", "the"])
def test_unusable_keyword_terms_are_ignored(term):
    report = analyze_trends(
        [],
        [make_keyword(term, {2023: 1, 2024: 2})],
    )

    assert report.keyword_frequency_by_year == {}
    assert report.rising_keywords == []
    assert report.insufficient_data_keywords == []


def test_output_order_is_stable_and_inputs_are_not_mutated():
    keywords = [
        make_keyword("beta", {2023: 1, 2024: 2}),
        make_keyword("alpha", {2023: 1, 2024: 2}),
        make_keyword("gamma", {2023: 1, 2024: 2}),
    ]
    original = deepcopy(keywords)

    forward = analyze_trends([], keywords)
    reverse = analyze_trends([], list(reversed(keywords)))

    assert forward == reverse
    assert keywords == original
    assert forward.rising_keywords == ["alpha", "beta", "gamma"]


@pytest.mark.parametrize(
    ("papers", "keywords", "message"),
    [
        (None, [], "papers"),
        ((make_paper("paper-1", 2024),), [], "papers"),
        ([], None, "keywords"),
        ([], (make_keyword("topic", {2023: 1, 2024: 2}),), "keywords"),
        ([], [{"term": "topic"}], "Keyword"),
    ],
)
def test_rejects_invalid_inputs(papers, keywords, message):
    with pytest.raises(ValidationError, match=message):
        analyze_trends(papers, keywords)
