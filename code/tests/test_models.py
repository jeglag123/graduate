import json

import pytest

from src.models.author import Author
from src.models.citation import Citation
from src.models.keyword import Keyword
from src.models.paper import Paper
from src.models.venue import Venue


def roundtrip_json(value):
    return json.loads(json.dumps(value.to_dict()))


@pytest.mark.parametrize(
    "source",
    ["crossref", "openalex", "semantic_scholar", "arxiv"],
)
def test_paper_preserves_supported_api_source(source):
    paper = Paper(
        paper_id="paper-1",
        doi="10.1234/example",
        title="Example paper",
        year=2026,
        venue="Example venue",
        authors=["Author One"],
        keywords=["topic modeling"],
        abstract="An example abstract.",
        citation_count=3,
        source=[source],
        raw={"id": "external-1"},
    )

    assert paper.source == [source]
    assert Paper.from_dict(roundtrip_json(paper)) == paper


def test_paper_uses_safe_defaults_for_missing_optional_data():
    paper = Paper(
        paper_id="paper-2",
        doi=None,
        title="Paper without optional fields",
        year=None,
        venue=None,
        authors=[],
        keywords=[],
        abstract=None,
        citation_count=0,
        source=[],
        raw={},
    )

    restored = Paper.from_dict(roundtrip_json(paper))

    assert restored == paper
    assert restored.doi is None
    assert restored.year is None
    assert restored.authors == []
    assert restored.keywords == []
    assert restored.citation_count == 0
    assert restored.source == []
    assert restored.raw == {}


def test_author_round_trips_through_json():
    author = Author(
        author_id="author-1",
        name="Author One",
        aliases=["A. One"],
        affiliation="Example University",
        paper_ids=["paper-1"],
        source=["crossref"],
    )

    restored = Author.from_dict(roundtrip_json(author))

    assert restored == author
    assert restored.affiliation is not None


def test_author_defaults_missing_list_fields():
    author = Author(
        author_id="author-2",
        name="Author Two",
        aliases=[],
        affiliation=None,
        paper_ids=[],
        source=[],
    )

    assert Author.from_dict(roundtrip_json(author)) == author


def test_author_round_trips_suspected_author_links():
    author = Author(
        author_id="author-3",
        name="J. Smith",
        affiliation="Example University",
        paper_ids=["paper-3"],
        suspected_author_ids=["author-4"],
    )

    restored = Author.from_dict(roundtrip_json(author))

    assert restored == author
    assert restored.suspected_author_ids == ["author-4"]


def test_author_keeps_legacy_positional_argument_order():
    author = Author(
        "author-4",
        "Author Four",
        ["A. Four"],
        "Example Institute",
        ["paper-4"],
        ["crossref"],
    )

    assert author.aliases == ["A. Four"]
    assert author.affiliation == "Example Institute"
    assert author.paper_ids == ["paper-4"]
    assert author.source == ["crossref"]
    assert author.suspected_author_ids == []


def test_venue_round_trips_through_json():
    venue = Venue(
        venue_id="venue-1",
        name="Example Journal",
        paper_ids=["paper-1", "paper-2"],
        paper_count=2,
        average_citation_count=3.5,
        source=["crossref", "openalex"],
    )

    assert Venue.from_dict(roundtrip_json(venue)) == venue
    assert venue.source == ["crossref", "openalex"]


def test_keyword_round_trips_and_keeps_missing_growth_rate():
    keyword = Keyword(
        keyword_id="keyword-1",
        term="topic modeling",
        paper_ids=["paper-1"],
        frequency_by_year={2024: 1, 2025: 2},
        growth_rate=None,
    )

    restored = Keyword.from_dict(roundtrip_json(keyword))

    assert restored == keyword
    assert restored.frequency_by_year == {2024: 1, 2025: 2}
    assert restored.growth_rate is None


def test_citation_round_trips_through_json():
    citation = Citation(
        citation_id="citation-1",
        source_paper_id="paper-1",
        target_paper_id="paper-2",
        source="openalex",
    )

    assert Citation.from_dict(roundtrip_json(citation)) == citation


def test_citation_from_dict_preserves_missing_reference_ids():
    citation = Citation.from_dict(
        {
            "target_paper_id": "paper-2",
            "source": "openalex",
        }
    )

    assert citation == Citation(
        citation_id=None,
        source_paper_id=None,
        target_paper_id="paper-2",
        source="openalex",
    )
    assert Citation.from_dict(roundtrip_json(citation)) == citation


def test_citation_from_dict_requires_source_provenance():
    with pytest.raises(KeyError, match="source"):
        Citation.from_dict({"target_paper_id": "paper-2"})


def test_from_dict_uses_safe_defaults_for_missing_fields():
    paper = Paper.from_dict(
        {
            "paper_id": "paper-3",
            "title": "Sparse paper",
            "source": ["arxiv"],
            "raw": {"id": "arxiv-3"},
        }
    )

    assert paper == Paper(
        paper_id="paper-3",
        doi=None,
        title="Sparse paper",
        year=None,
        venue=None,
        authors=[],
        keywords=[],
        abstract=None,
        citation_count=0,
        source=["arxiv"],
        raw={"id": "arxiv-3"},
    )


def test_paper_from_dict_converts_null_citation_count_to_zero():
    paper = Paper.from_dict(
        {
            "paper_id": "paper-4",
            "title": "Paper with null citation count",
            "citation_count": None,
        }
    )

    assert paper.citation_count == 0


def test_paper_requires_title():
    with pytest.raises(TypeError):
        Paper(paper_id="paper-5", doi=None)
