from copy import deepcopy
from itertools import permutations

import pytest

from src.models import Paper
from src.processing import (
    DeduplicateResult,
    SuspectedDuplicateGroup,
    deduplicate_papers,
)
from src.utils.errors import ValidationError


def make_paper(
    paper_id,
    *,
    doi=None,
    title=None,
    year=2024,
    authors=None,
    source=None,
    raw=None,
    venue=None,
    keywords=None,
    abstract=None,
    citation_count=0,
    merged_paper_ids=None,
    source_records=None,
):
    return Paper(
        paper_id=paper_id,
        doi=doi,
        title=f"Paper {paper_id}" if title is None else title,
        year=year,
        venue=venue,
        authors=[] if authors is None else authors,
        keywords=[] if keywords is None else keywords,
        abstract=abstract,
        citation_count=citation_count,
        source=["crossref"] if source is None else source,
        raw={"id": paper_id} if raw is None else raw,
        merged_paper_ids=merged_paper_ids,
        source_records=source_records,
    )


def test_empty_input_returns_zero_counts():
    result = deduplicate_papers([])

    assert isinstance(result, DeduplicateResult)
    assert result.unique_papers == []
    assert result.duplicate_groups == []
    assert result.total_count == 0
    assert result.unique_count == 0
    assert result.duplicate_count == 0
    assert result.duplicate_rate == 0.0
    assert result.suspected_duplicate_groups == []


def test_single_paper_reports_no_duplicates():
    result = deduplicate_papers(
        [make_paper("paper-1", title="A single unique research paper")]
    )

    assert [paper.paper_id for paper in result.unique_papers] == ["paper-1"]
    assert result.duplicate_groups == []
    assert result.total_count == 1
    assert result.unique_count == 1
    assert result.duplicate_count == 0
    assert result.duplicate_rate == 0.0


def test_exact_doi_match_takes_priority_over_conflicting_metadata():
    first = make_paper(
        "paper-1",
        doi=" 10.1000/ABC ",
        title="One title",
        year=2020,
        source=["crossref"],
        raw={"id": "crossref-1"},
    )
    second = make_paper(
        "paper-2",
        doi="https://doi.org/10.1000/abc",
        title="A different title",
        year=2025,
        authors=["Another Author"],
        source=["openalex"],
        raw={"id": "openalex-2"},
    )

    result = deduplicate_papers([first, second])

    assert result.total_count == 2
    assert result.unique_count == 1
    assert result.duplicate_count == 1
    assert result.duplicate_rate == 0.5
    assert result.duplicate_groups == [["paper-1", "paper-2"]]
    assert result.unique_papers[0].paper_id == "paper-1"
    assert result.unique_papers[0].doi == "10.1000/abc"
    assert result.unique_papers[0].source == ["crossref", "openalex"]
    assert result.unique_papers[0].merged_paper_ids == ["paper-1", "paper-2"]
    assert [
        record["paper_id"]
        for record in result.unique_papers[0].source_records
    ] == ["paper-1", "paper-2"]
    assert [
        record["raw"]["id"]
        for record in result.unique_papers[0].source_records
    ] == ["crossref-1", "openalex-2"]


def test_exact_normalized_title_and_year_merge_records_without_doi():
    first = make_paper(
        "paper-1",
        title="Reliable Micro-Service Systems: A Study",
        year=2024,
        authors=["Alice Smith"],
        source=["crossref"],
    )
    second = make_paper(
        "paper-2",
        title=" reliable micro service systems a study ",
        year=2024,
        authors=["Bob Jones"],
        source=["arxiv"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 1
    assert result.duplicate_groups == [["paper-1", "paper-2"]]
    assert result.unique_papers[0].authors == ["Alice Smith", "Bob Jones"]
    assert result.unique_papers[0].source == ["arxiv", "crossref"]


def test_one_missing_doi_can_merge_by_exact_title_and_year():
    with_doi = make_paper(
        "paper-1",
        doi="10.1000/shared",
        title="Shared exact title",
        year=2024,
        source=["crossref"],
    )
    without_doi = make_paper(
        "paper-2",
        doi=None,
        title="Shared Exact Title",
        year=2024,
        source=["openalex"],
    )

    result = deduplicate_papers([with_doi, without_doi])

    assert result.unique_count == 1
    assert result.duplicate_groups == [["paper-1", "paper-2"]]
    assert result.unique_papers[0].doi == "10.1000/shared"


@pytest.mark.parametrize(
    ("first_year", "second_year"),
    [
        (2024, 2025),
        (2024, None),
        (None, None),
    ],
)
def test_title_match_requires_the_same_known_year(first_year, second_year):
    first = make_paper(
        "paper-1",
        title="Same title across records",
        year=first_year,
    )
    second = make_paper(
        "paper-2",
        title="Same title across records",
        year=second_year,
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


def test_fuzzy_title_merges_highly_similar_records_with_matching_author():
    first = make_paper(
        "paper-1",
        title="Topic modeling for social media analysis",
        year=2024,
        authors=["Alice Smith", "Bob Jones"],
        source=["crossref"],
    )
    second = make_paper(
        "paper-2",
        title="Topic modelling for social media analysis",
        year=2024,
        authors=["alice  smith"],
        source=["openalex"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 1
    assert result.duplicate_groups == [["paper-1", "paper-2"]]


@pytest.mark.parametrize(
    "second_authors",
    [
        ["Robert Jones"],
        [],
    ],
)
def test_fuzzy_title_does_not_merge_without_matching_author(
    second_authors,
):
    first = make_paper(
        "paper-1",
        title="Topic modeling for social media analysis",
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title="Topic modelling for social media analysis",
        year=2024,
        authors=second_authors,
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []
    assert result.suspected_duplicate_groups


def test_fuzzy_title_does_not_merge_similar_but_distinct_papers():
    first = make_paper(
        "paper-1",
        title="Deep learning for image classification",
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title="Deep learning for image clustering",
        year=2024,
        authors=["Alice Smith"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


@pytest.mark.parametrize(
    ("first_title", "second_title"),
    [
        ("Editorial", "Editorial"),
        ("Introduction", "Introduction"),
        ("A study", "A study"),
        ("A Systematic Review", "A Systematic Review"),
    ],
)
def test_generic_short_titles_are_not_merged_without_doi(
    first_title,
    second_title,
):
    first = make_paper(
        "paper-1",
        title=first_title,
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title=second_title,
        year=2024,
        authors=["Bob Jones"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


def test_conflicting_dois_are_never_merged_by_title_or_author():
    first = make_paper(
        "paper-1",
        doi="10.1000/first",
        title="Shared title with distinct DOI records",
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        doi="10.1000/second",
        title="Shared title with distinct DOI records",
        year=2024,
        authors=["Alice Smith"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


def test_missing_doi_does_not_bridge_two_conflicting_doi_records():
    papers = [
        make_paper(
            "paper-a",
            doi="10.1000/a",
            title="A sufficiently specific shared research title",
            year=2024,
        ),
        make_paper(
            "paper-b",
            doi=None,
            title="A sufficiently specific shared research title",
            year=2024,
        ),
        make_paper(
            "paper-c",
            doi="10.1000/c",
            title="A sufficiently specific shared research title",
            year=2024,
        ),
    ]

    forward = deduplicate_papers(papers)
    reverse = deduplicate_papers(list(reversed(papers)))

    assert forward == reverse
    assert forward.unique_count == 3
    assert forward.duplicate_groups == []
    assert len(forward.suspected_duplicate_groups) == 1
    suspected = forward.suspected_duplicate_groups[0]
    assert isinstance(suspected, SuspectedDuplicateGroup)
    assert suspected.paper_ids == ["paper-a", "paper-b", "paper-c"]
    assert "DOI" in suspected.reason


@pytest.mark.parametrize(
    ("first_title", "second_title"),
    [
        ("Machine Learning", "Machine Learning"),
        ("研究", "研究"),
    ],
)
def test_short_exact_titles_require_matching_authors(
    first_title,
    second_title,
):
    first = make_paper(
        "paper-1",
        title=first_title,
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title=second_title,
        year=2024,
        authors=["Bob Jones"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []
    assert result.suspected_duplicate_groups


def test_short_exact_titles_merge_when_an_author_matches():
    first = make_paper(
        "paper-1",
        title="Machine Learning",
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title="Machine Learning",
        year=2024,
        authors=["alice smith"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 1
    assert result.duplicate_groups == [["paper-1", "paper-2"]]


def test_semantic_symbols_keep_distinct_short_titles_separate():
    first = make_paper(
        "paper-1",
        title="C++",
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title="C#",
        year=2024,
        authors=["Alice Smith"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


@pytest.mark.parametrize(
    ("first_title", "second_title"),
    [
        (
            "Reliable distributed systems - Part I",
            "Reliable distributed systems - Part II",
        ),
        (
            "Reliable distributed systems - Volume 1",
            "Reliable distributed systems - Volume 2",
        ),
    ],
)
def test_fuzzy_matching_rejects_series_and_volume_changes(
    first_title,
    second_title,
):
    first = make_paper(
        "paper-1",
        title=first_title,
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title=second_title,
        year=2024,
        authors=["Alice Smith"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


def test_multi_source_duplicates_have_stable_groups_and_output_order():
    papers = [
        make_paper(
            "paper-1",
            title="Repeated topic title",
            year=2024,
            source=["crossref"],
        ),
        make_paper(
            "paper-2",
            title="Unique topic title",
            year=2024,
            source=["openalex"],
        ),
        make_paper(
            "paper-3",
            title="Repeated Topic Title",
            year=2024,
            source=["arxiv"],
        ),
        make_paper(
            "paper-4",
            title="Another repeated title",
            year=2023,
            source=["semantic_scholar"],
        ),
        make_paper(
            "paper-5",
            title="Another Repeated Title",
            year=2023,
            source=["crossref"],
        ),
    ]

    first_result = deduplicate_papers(papers)
    permuted_results = [
        deduplicate_papers(list(order))
        for order in permutations(papers)
    ]

    assert all(result == first_result for result in permuted_results)
    assert [
        paper.paper_id
        for paper in first_result.unique_papers
    ] == ["paper-1", "paper-2", "paper-4"]
    assert first_result.duplicate_groups == [
        ["paper-1", "paper-3"],
        ["paper-4", "paper-5"],
    ]
    assert first_result.total_count == 5
    assert first_result.unique_count == 3
    assert first_result.duplicate_count == 2
    assert first_result.duplicate_rate == 0.4
    assert first_result.unique_papers[0].source == ["arxiv", "crossref"]
    assert first_result.unique_papers[2].source == [
        "crossref",
        "semantic_scholar",
    ]


def test_fuzzy_title_requires_matching_known_year():
    first = make_paper(
        "paper-1",
        title="Topic modeling for social media analysis",
        year=2024,
        authors=["Alice Smith"],
    )
    second = make_paper(
        "paper-2",
        title="Topic modelling for social media analysis",
        year=2025,
        authors=["Alice Smith"],
    )

    result = deduplicate_papers([first, second])

    assert result.unique_count == 2
    assert result.duplicate_groups == []


def test_merging_preserves_available_metadata_and_does_not_mutate_inputs():
    first = make_paper(
        "paper-1",
        doi=None,
        title="Shared quality title",
        year=2024,
        authors=["Alice Smith"],
        keywords=["topic modeling"],
        venue=None,
        abstract=None,
        citation_count=3,
        source=["crossref"],
        raw={"id": "first"},
    )
    second = make_paper(
        "paper-2",
        doi=" 10.1000/QUALITY ",
        title="Shared quality title",
        year=2024,
        authors=["Alice Smith", "Bob Jones"],
        keywords=["topic modeling", "software reliability"],
        venue="Journal of Quality",
        abstract="A merged abstract.",
        citation_count=8,
        source=["openalex"],
        raw={"id": "second"},
    )
    original_first = deepcopy(first)
    original_second = deepcopy(second)

    result = deduplicate_papers([first, second])
    merged = result.unique_papers[0]

    assert first == original_first
    assert second == original_second
    assert merged.paper_id == "paper-2"
    assert merged.doi == "10.1000/quality"
    assert merged.authors == ["Alice Smith", "Bob Jones"]
    assert merged.keywords == ["topic modeling", "software reliability"]
    assert merged.venue == "Journal of Quality"
    assert merged.abstract == "A merged abstract."
    assert merged.citation_count == 8
    assert merged.raw == {"id": "second"}


def test_merge_appends_current_snapshot_when_existing_records_omit_it():
    first = make_paper(
        "paper-1",
        title="A sufficiently specific shared research title",
        source_records=[
            {"paper_id": "older-record", "raw": {"id": "older"}}
        ],
        raw={"id": "current-first"},
    )
    second = make_paper(
        "paper-2",
        title="A sufficiently specific shared research title",
        raw={"id": "current-second"},
    )

    result = deduplicate_papers([first, second])
    records = result.unique_papers[0].source_records

    assert [record["paper_id"] for record in records] == [
        "older-record",
        "paper-1",
        "paper-2",
    ]
    assert records[1]["raw"] == {"id": "current-first"}


def test_model_round_trip_preserves_deduplication_provenance():
    paper = make_paper(
        "paper-merged",
        merged_paper_ids=["paper-merged", "paper-duplicate"],
        source_records=[
            {"paper_id": "paper-merged", "raw": {"id": "first"}},
            {"paper_id": "paper-duplicate", "raw": {"id": "second"}},
        ],
    )

    restored = Paper.from_dict(paper.to_dict())

    assert restored == paper
    assert restored.merged_paper_ids == [
        "paper-merged",
        "paper-duplicate",
    ]
    assert restored.source_records[1]["raw"] == {"id": "second"}


@pytest.mark.parametrize(
    ("papers", "message"),
    [
        (None, "papers must be a list"),
        ((make_paper("paper-1"),), "papers must be a list"),
        ([make_paper("paper-1"), {"paper_id": "paper-2"}], "Paper instances"),
    ],
)
def test_rejects_invalid_inputs(papers, message):
    with pytest.raises(ValidationError, match=message):
        deduplicate_papers(papers)
