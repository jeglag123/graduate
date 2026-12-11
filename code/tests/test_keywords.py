from itertools import permutations

import pytest

from src.analysis import extract_keywords
from src.models import Paper
from src.utils.errors import ValidationError


def make_paper(
    paper_id,
    *,
    title,
    year=2024,
    keywords=None,
    abstract=None,
):
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=title,
        year=year,
        keywords=[] if keywords is None else keywords,
        abstract=abstract,
        source=["crossref"],
        raw={"id": paper_id},
    )


def keyword_map(papers, top_n=50):
    return {
        keyword.term: keyword
        for keyword in extract_keywords(papers, top_n=top_n)
    }


def test_empty_input_returns_no_keywords():
    assert extract_keywords([]) == []


def test_extracts_from_keywords_title_and_abstract():
    paper = make_paper(
        "paper-1",
        title="Cloud systems for reliable services",
        keywords=["Cloud-Systems", "Reliability"],
        abstract="Reliable service observability.",
    )

    keywords = keyword_map([paper])

    assert set(keywords) == {
        "cloud",
        "cloud system",
        "observability",
        "reliability",
        "reliable",
        "service",
        "system",
    }
    assert keywords["cloud system"].paper_ids == ["paper-1"]
    assert keywords["cloud"].frequency_by_year == {2024: 1}
    assert keywords["reliability"].frequency_by_year == {2024: 1}


def test_repeated_fields_and_paper_records_count_once_per_paper():
    first = make_paper(
        "paper-1",
        title="Cloud services",
        keywords=["Cloud Services", "cloud"],
        abstract="Cloud services, cloud services!",
    )
    duplicate = make_paper(
        "paper-1",
        title="Cloud services",
        keywords=["Cloud Services", "cloud"],
        abstract="Cloud services, cloud services!",
    )

    keywords = keyword_map([first, duplicate])

    assert keywords["cloud"].paper_ids == ["paper-1"]
    assert keywords["cloud"].frequency_by_year == {2024: 1}
    assert keywords["service"].frequency_by_year == {2024: 1}
    assert keywords["cloud service"].frequency_by_year == {2024: 1}


def test_normalizes_english_case_punctuation_and_common_word_forms():
    papers = [
        make_paper(
            "paper-1",
            title="MODELS: Behaviours, Studies, and Analyses!",
            year=2023,
        ),
        make_paper(
            "paper-2",
            title="model behaviour study analysis",
            year=2024,
        ),
    ]

    keywords = keyword_map(papers)

    assert keywords["model"].frequency_by_year == {2023: 1, 2024: 1}
    assert keywords["behavior"].frequency_by_year == {2023: 1, 2024: 1}
    assert keywords["study"].frequency_by_year == {2023: 1, 2024: 1}
    assert keywords["analysis"].frequency_by_year == {2023: 1, 2024: 1}


def test_preserves_invariant_plurals_and_handles_es_endings():
    paper = make_paper(
        "paper-1",
        title="series species classes processes",
    )

    keywords = keyword_map([paper])

    assert set(keywords) == {
        "class",
        "process",
        "series",
        "species",
    }


def test_does_not_corrupt_singular_s_words_or_irregular_plurals():
    paper = make_paper(
        "paper-1",
        title="bias news theses axes",
    )

    keywords = keyword_map([paper])

    assert set(keywords) == {"axis", "bias", "news", "thesis"}


def test_segments_dense_chinese_text_with_maintained_lexicon():
    paper = make_paper(
        "paper-1",
        title="基于机器学习的软件可靠性分析方法",
        abstract="面向云原生微服务系统的性能评估与可解释性优化",
    )

    keywords = keyword_map([paper])

    assert {
        "机器学习",
        "软件可靠性",
        "分析",
        "云原生",
        "微服务",
        "系统",
        "性能",
        "评估",
        "可解释性",
        "优化",
    }.issubset(keywords)
    assert "基于" not in keywords
    assert "方法" not in keywords


def test_normalizes_chinese_punctuation_and_spacing():
    paper = make_paper(
        "paper-1",
        title="软件：可靠性，系统与应用",
        keywords=["软件-可靠性"],
        abstract="软件　可靠性！",
    )

    keywords = keyword_map([paper])

    assert "软件" in keywords
    assert "可靠性" in keywords
    assert "软件 可靠性" in keywords
    assert "系统" in keywords
    assert keywords["软件"].frequency_by_year == {2024: 1}
    assert keywords["可靠性"].frequency_by_year == {2024: 1}


def test_missing_year_is_not_counted_as_year_zero():
    paper = make_paper(
        "paper-1",
        title="Uncertain chronology",
        year=None,
    )

    keyword = keyword_map([paper])["chronology"]

    assert keyword.paper_ids == ["paper-1"]
    assert keyword.frequency_by_year == {}
    assert 0 not in keyword.frequency_by_year


def test_top_n_only_limits_output_and_does_not_change_statistics():
    papers = [
        make_paper("paper-1", title="alpha beta", year=2022),
        make_paper("paper-2", title="alpha beta", year=2023),
        make_paper("paper-3", title="alpha gamma", year=2023),
    ]

    full = keyword_map(papers, top_n=50)
    limited = extract_keywords(papers, top_n=2)

    assert [keyword.term for keyword in limited] == ["alpha", "beta"]
    assert limited[0] == full["alpha"]
    assert limited[1] == full["beta"]
    assert full["alpha"].frequency_by_year == {2022: 1, 2023: 2}


def test_output_has_stable_frequency_and_lexical_tie_order():
    papers = [
        make_paper("paper-b", title="beta alpha", year=2024),
        make_paper("paper-a", title="alpha beta", year=2023),
    ]

    forward = extract_keywords(papers)
    reverse = extract_keywords(list(reversed(papers)))

    assert forward == reverse
    assert [keyword.term for keyword in forward] == ["alpha", "beta"]
    assert forward[0].paper_ids == ["paper-a", "paper-b"]
    assert forward[0].frequency_by_year == {2023: 1, 2024: 1}
    assert forward[0].keyword_id == forward[0].keyword_id.strip()


def test_case_colliding_paper_ids_have_total_order():
    papers = [
        make_paper("A", title="shared"),
        make_paper("a", title="shared"),
    ]

    forward = keyword_map(papers)["shared"]
    reverse = keyword_map(list(reversed(papers)))["shared"]

    assert forward.paper_ids == ["A", "a"]
    assert reverse.paper_ids == ["A", "a"]


def test_keyword_growth_rate_is_none_for_single_year():
    keyword = keyword_map(
        [make_paper("paper-1", title="single trend", year=2024)]
    )["trend"]

    assert keyword.growth_rate is None


def test_keyword_growth_rate_uses_cagr_across_observed_year_gap():
    papers = [
        make_paper("paper-1", title="trend", year=2020),
        make_paper("paper-2", title="trend", year=2024),
        make_paper("paper-3", title="trend", year=2024),
        make_paper("paper-4", title="trend", year=2024),
    ]

    keyword = keyword_map(papers)["trend"]

    assert keyword.frequency_by_year == {2020: 1, 2024: 3}
    assert keyword.growth_rate == pytest.approx(3 ** (1 / 4) - 1)


@pytest.mark.parametrize(
    "papers",
    [
        None,
        (make_paper("paper-1", title="tuple input"),),
        [make_paper("paper-1", title="valid"), {"paper_id": "paper-2"}],
    ],
)
def test_rejects_invalid_papers(papers):
    with pytest.raises(ValidationError, match="papers"):
        extract_keywords(papers)


@pytest.mark.parametrize("top_n", [-1, 1.5, "3", True])
def test_rejects_invalid_top_n(top_n):
    with pytest.raises(ValidationError, match="top_n"):
        extract_keywords([], top_n=top_n)


def test_top_n_zero_returns_empty_list_without_invalid_statistics():
    papers = [make_paper("paper-1", title="alpha")]

    assert extract_keywords(papers, top_n=0) == []
