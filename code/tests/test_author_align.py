from src.models import Paper
from src.processing.author_align import align_authors


def crossref_paper(paper_id, authors, source="crossref"):
    return Paper(
        paper_id=paper_id,
        doi=f"10.1234/{paper_id}",
        title=f"Paper {paper_id}",
        year=2024,
        authors=[
            " ".join(
                part
                for part in (author.get("given"), author.get("family"))
                if part
            )
            for author in authors
        ],
        source=[source],
        raw={"author": authors},
    )


def openalex_paper(paper_id, author_name, affiliation=None):
    authorship = {"author": {"display_name": author_name}}
    if affiliation is not None:
        authorship["institutions"] = [{"display_name": affiliation}]
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=f"Paper {paper_id}",
        year=2024,
        authors=[author_name],
        source=["openalex"],
        raw={"authorships": [authorship]},
    )


def test_merges_only_exact_name_and_matching_affiliation_across_sources():
    first = crossref_paper(
        "paper-1",
        [
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            }
        ],
    )
    second = openalex_paper(
        "paper-2",
        " Alice  Smith ",
        " EXAMPLE UNIVERSITY ",
    )

    authors = align_authors([first, second])

    assert len(authors) == 1
    assert authors[0].name == "Alice Smith"
    assert authors[0].affiliation == "Example University"
    assert authors[0].paper_ids == ["paper-1", "paper-2"]
    assert authors[0].source == ["crossref", "openalex"]
    assert authors[0].aliases == []
    assert authors[0].suspected_author_ids == []


def test_keeps_same_name_with_different_known_affiliations_separate():
    first = crossref_paper(
        "paper-1",
        [
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            }
        ],
    )
    second = crossref_paper(
        "paper-2",
        [
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Different Institute"}],
            }
        ],
    )

    authors = align_authors([first, second])

    assert {author.affiliation for author in authors} == {
        "Example University",
        "Different Institute",
    }
    assert authors[0].suspected_author_ids == [authors[1].author_id]
    assert authors[1].suspected_author_ids == [authors[0].author_id]


def test_marks_same_name_with_missing_affiliation_as_suspected_without_merging():
    first = crossref_paper(
        "paper-1",
        [{"given": "Alice", "family": "Smith"}],
    )
    second = openalex_paper("paper-2", "Alice Smith")

    authors = align_authors([first, second])

    assert len(authors) == 2
    assert all(author.affiliation is None for author in authors)
    assert authors[0].suspected_author_ids == [authors[1].author_id]
    assert authors[1].suspected_author_ids == [authors[0].author_id]


def test_does_not_merge_duplicate_missing_affiliation_entries_within_one_paper():
    paper = crossref_paper(
        "paper-1",
        [
            {"given": "Alice", "family": "Smith"},
            {"given": "Alice", "family": "Smith"},
        ],
    )

    authors = align_authors([paper])

    assert len(authors) == 2
    assert authors[0].author_id != authors[1].author_id
    assert authors[0].suspected_author_ids == [authors[1].author_id]
    assert authors[1].suspected_author_ids == [authors[0].author_id]


def test_marks_name_variants_as_suspected_without_merging():
    first = crossref_paper(
        "paper-1",
        [
            {
                "given": "J.",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            }
        ],
    )
    second = openalex_paper(
        "paper-2",
        "John Smith",
        "Example University",
    )

    authors = align_authors([first, second])

    assert len(authors) == 2
    assert {author.name for author in authors} == {"J. Smith", "John Smith"}
    assert authors[0].suspected_author_ids == [authors[1].author_id]
    assert authors[1].suspected_author_ids == [authors[0].author_id]


def test_marks_reordered_name_variants_as_suspected_without_merging():
    first = openalex_paper(
        "paper-1",
        "Alice Smith",
        "Example University",
    )
    second = openalex_paper(
        "paper-2",
        "Smith, Alice",
        "Example University",
    )

    authors = align_authors([first, second])

    assert len(authors) == 2
    assert authors[0].suspected_author_ids == [authors[1].author_id]
    assert authors[1].suspected_author_ids == [authors[0].author_id]


def test_allow_fuzzy_false_suppresses_suspected_links():
    first = crossref_paper(
        "paper-1",
        [{"given": "J.", "family": "Smith"}],
    )
    second = openalex_paper("paper-2", "John Smith")

    authors = align_authors([first, second], allow_fuzzy=False)

    assert len(authors) == 2
    assert all(author.suspected_author_ids == [] for author in authors)


def test_does_not_link_clearly_different_names():
    first = crossref_paper(
        "paper-1",
        [{"given": "Alice", "family": "Smith"}],
    )
    second = openalex_paper("paper-2", "Robert Jones")

    authors = align_authors([first, second])

    assert len(authors) == 2
    assert all(author.suspected_author_ids == [] for author in authors)


def test_does_not_link_unrelated_single_token_names_with_same_initial():
    first = openalex_paper("paper-1", "Alice")
    second = openalex_paper("paper-2", "Andrew")

    authors = align_authors([first, second])

    assert len(authors) == 2
    assert all(author.suspected_author_ids == [] for author in authors)


def test_skips_malformed_author_entries_and_deduplicates_within_a_paper():
    paper = crossref_paper(
        "paper-1",
        [
            {},
            {"given": " ", "family": " "},
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            },
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            },
        ],
    )

    authors = align_authors([paper])

    assert len(authors) == 1
    assert authors[0].name == "Alice Smith"
    assert authors[0].paper_ids == ["paper-1"]


def test_uses_openalex_raw_affiliation_strings_for_conservative_merge():
    def raw_paper(paper_id):
        return Paper(
            paper_id=paper_id,
            doi=None,
            title=f"Paper {paper_id}",
            authors=["Alice Smith"],
            source=["openalex"],
            raw={
                "authorships": [
                    {
                        "author": {"display_name": "Alice Smith"},
                        "institutions": [],
                        "raw_affiliation_strings": ["Example University"],
                    }
                ]
            },
        )

    authors = align_authors([raw_paper("paper-1"), raw_paper("paper-2")])

    assert len(authors) == 1
    assert authors[0].affiliation == "Example University"
    assert authors[0].paper_ids == ["paper-1", "paper-2"]


def test_author_id_is_stable_when_paper_order_changes():
    first = crossref_paper(
        "paper-1",
        [
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            }
        ],
    )
    second = openalex_paper(
        "paper-2",
        "Alice Smith",
        "Example University",
    )

    forward = align_authors([first, second])
    reverse = align_authors([second, first])

    assert forward == reverse


def test_affiliation_display_is_deterministic_when_paper_order_changes():
    first = openalex_paper(
        "paper-1",
        "Alice Smith",
        "Example University",
    )
    second = openalex_paper(
        "paper-2",
        "Alice Smith",
        "EXAMPLE UNIVERSITY",
    )

    forward = align_authors([first, second])
    reverse = align_authors([second, first])

    assert forward == reverse
    assert forward[0].affiliation == "Example University"


def test_preserves_merged_authors_missing_from_representative_raw_record():
    paper = Paper(
        paper_id="crossref:10.1000/merged",
        doi="10.1000/merged",
        title="Merged multi-source paper",
        year=2024,
        authors=["Alice Smith", "Bob Jones"],
        source=["crossref", "openalex"],
        raw={"author": [{"given": "Alice", "family": "Smith"}]},
        merged_paper_ids=[
            "crossref:10.1000/merged",
            "openalex:W1",
        ],
        source_records=[
            {
                "paper_id": "crossref:10.1000/merged",
                "source": ["crossref"],
                "raw": {
                    "author": [{"given": "Alice", "family": "Smith"}]
                },
            },
            {
                "paper_id": "openalex:W1",
                "source": ["openalex"],
                "raw": {
                    "authorships": [
                        {"author": {"display_name": "Bob Jones"}}
                    ]
                },
            },
        ],
    )

    authors = align_authors([paper])

    assert {author.name for author in authors} == {
        "Alice Smith",
        "Bob Jones",
    }
    assert all(author.paper_ids == [paper.paper_id] for author in authors)
