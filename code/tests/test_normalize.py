from copy import deepcopy

import pytest

from src.models import Paper
from src.processing.normalize import normalize_paper
from src.utils.errors import ValidationError


def test_normalizes_crossref_fields_and_preserves_raw_payload():
    raw = {
        "DOI": " 10.1234/Example ",
        "title": [" Reliable Microservices "],
        "issued": {"date-parts": [[2024, 3]]},
        "container-title": [" Journal of Software Systems "],
        "author": [
            {
                "given": "Alice",
                "family": "Smith",
                "affiliation": [{"name": "Example University"}],
            },
            {"name": "Example Research Lab"},
        ],
        "subject": ["Software Engineering", " Reliable Systems "],
        "abstract": " A study of reliable services. ",
        "is-referenced-by-count": 17,
    }
    original = deepcopy(raw)

    paper = normalize_paper(raw, "crossref")

    assert paper == Paper(
        paper_id="crossref:10.1234/example",
        doi="10.1234/example",
        title="Reliable Microservices",
        year=2024,
        venue="Journal of Software Systems",
        authors=["Alice Smith", "Example Research Lab"],
        keywords=["software engineering", "reliable systems"],
        abstract="A study of reliable services.",
        citation_count=17,
        source=["crossref"],
        raw=original,
    )
    assert raw == original


def test_normalizes_openalex_nested_fields_and_doi_url():
    raw = {
        "id": "https://openalex.org/W123",
        "doi": "https://doi.org/10.5555/OpenAlex",
        "title": "Services at Scale",
        "publication_year": "2023",
        "primary_location": {
            "source": {"display_name": " Conference on Reliable Systems "}
        },
        "authorships": [
            {
                "author": {"display_name": " Bob Jones "},
                "institutions": [{"display_name": "Example Institute"}],
            }
        ],
        "keywords": [
            {"keyword": "Reliable Systems", "score": 0.9},
            {"keyword": "   "},
        ],
        "abstract_inverted_index": {"Reliable": [0], "services": [1]},
        "cited_by_count": 8,
    }

    paper = normalize_paper(raw, "openalex")

    assert paper.doi == "10.5555/openalex"
    assert paper.paper_id == "openalex:10.5555/openalex"
    assert paper.title == "Services at Scale"
    assert paper.year == 2023
    assert paper.venue == "Conference on Reliable Systems"
    assert paper.authors == ["Bob Jones"]
    assert paper.keywords == ["reliable systems"]
    assert paper.abstract == "Reliable services"
    assert paper.citation_count == 8
    assert paper.source == ["openalex"]
    assert paper.raw == raw


def test_normalizes_semantic_scholar_camel_case_fields():
    raw = {
        "paperId": "S2-123",
        "externalIds": {"DOI": " 10.7777/SEMANTIC "},
        "title": "Offline Metadata Normalization",
        "year": 2022,
        "venue": " Example Conference ",
        "authors": [{"authorId": "A1", "name": " Carol Lee "}],
        "fieldsOfStudy": ["Computer Science", " Software Engineering "],
        "abstract": " Normalization details. ",
        "citationCount": 31,
    }

    paper = normalize_paper(raw, "semantic_scholar")

    assert paper == Paper(
        paper_id="semantic_scholar:10.7777/semantic",
        doi="10.7777/semantic",
        title="Offline Metadata Normalization",
        year=2022,
        venue="Example Conference",
        authors=["Carol Lee"],
        keywords=["computer science", "software engineering"],
        abstract="Normalization details.",
        citation_count=31,
        source=["semantic_scholar"],
        raw=raw,
    )


def test_normalizes_arxiv_dates_authors_and_categories():
    raw = {
        "id": "https://arxiv.org/abs/2401.00001v2",
        "doi": "10.48550/ARXIV.2401.00001",
        "title": " Preprint Normalization ",
        "published": "2024-01-03T12:30:00Z",
        "authors": [{"name": " Dana Kim "}, " Evan Park "],
        "categories": ["cs.SE", "cs.DL"],
        "summary": " A preprint abstract. ",
        "journal_ref": "Journal of Preprint Studies",
    }

    paper = normalize_paper(raw, "arxiv")

    assert paper.doi == "10.48550/arxiv.2401.00001"
    assert paper.paper_id == "arxiv:10.48550/arxiv.2401.00001"
    assert paper.title == "Preprint Normalization"
    assert paper.year == 2024
    assert paper.venue == "Journal of Preprint Studies"
    assert paper.authors == ["Dana Kim", "Evan Park"]
    assert paper.keywords == ["cs.se", "cs.dl"]
    assert paper.abstract == "A preprint abstract."
    assert paper.citation_count == 0
    assert paper.source == ["arxiv"]
    assert paper.raw == raw


@pytest.mark.parametrize(
    ("raw_year", "expected"),
    [
        (2024, 2024),
        ("2024", 2024),
        (" 2019-05-03 ", 2019),
        (2024.0, 2024),
        (2024.7, None),
        ("2024abc", None),
        ("2024.7", None),
        ("unknown", None),
        ("0", None),
        (0, None),
        (True, None),
        (None, None),
    ],
)
def test_converts_convertible_years_and_keeps_unknown_years_as_none(
    raw_year, expected
):
    raw = {
        "title": "Year normalization",
        "year": raw_year,
        "authors": [],
    }

    paper = normalize_paper(raw, "semantic_scholar")

    assert paper.year == expected


@pytest.mark.parametrize(
    ("source", "raw"),
    [
        (
            "crossref",
            {
                "title": "Shared normalization",
                "issued": {"date-parts": [[0]]},
                "subject": ["Reliable Systems", "RELIABLE SYSTEMS"],
            },
        ),
        (
            "openalex",
            {
                "title": "Shared normalization",
                "publication_year": 0,
                "keywords": [
                    {"keyword": "Reliable Systems"},
                    {"keyword": "RELIABLE SYSTEMS"},
                ],
            },
        ),
        (
            "semantic_scholar",
            {
                "paperId": "S2-SHARED",
                "title": "Shared normalization",
                "year": 0,
                "fieldsOfStudy": [
                    "Reliable Systems",
                    "RELIABLE SYSTEMS",
                ],
            },
        ),
        (
            "arxiv",
            {
                "id": "2401.99999",
                "title": "Shared normalization",
                "published": 0,
                "year": 0,
                "categories": [
                    "Reliable Systems",
                    "RELIABLE SYSTEMS",
                ],
            },
        ),
    ],
)
def test_all_sources_share_year_and_keyword_normalization(source, raw):
    paper = normalize_paper(raw, source)

    assert paper.year is None
    assert paper.keywords == ["reliable systems"]


def test_semantic_scholar_keywords_fall_back_when_primary_list_is_empty():
    raw = {
        "paperId": "S2-KEYWORDS",
        "title": "Keyword fallback",
        "fieldsOfStudy": [],
        "s2FieldsOfStudy": [{"category": "Artificial Intelligence"}],
    }

    paper = normalize_paper(raw, "semantic_scholar")

    assert paper.keywords == ["artificial intelligence"]


def test_arxiv_keywords_fall_back_when_categories_are_empty():
    raw = {
        "id": "2401.00002",
        "title": "Keyword fallback",
        "categories": [],
        "keywords": ["Software Reliability"],
    }

    paper = normalize_paper(raw, "arxiv")

    assert paper.keywords == ["software reliability"]


@pytest.mark.parametrize(
    ("raw_id", "expected"),
    [
        ("2401.00001", "arxiv:2401.00001"),
        ("https://arxiv.org/abs/2401.00001v2", "arxiv:2401.00001"),
        ("https://arxiv.org/abs/hep-th/9901001v2", "arxiv:hep-th/9901001"),
    ],
)
def test_arxiv_without_doi_uses_stable_versionless_identifier(raw_id, expected):
    paper = normalize_paper(
        {"id": raw_id, "title": "Identifier normalization", "authors": []},
        "arxiv",
    )

    assert paper.paper_id == expected


def test_crossref_publisher_is_not_treated_as_a_venue():
    paper = normalize_paper(
        {
            "DOI": "10.1234/book",
            "title": "A book",
            "publisher": "Example Press",
        },
        "crossref",
    )

    assert paper.venue is None
    assert paper.raw["publisher"] == "Example Press"


def test_cleans_anomalous_optional_fields_without_mutating_raw():
    raw = {
        "paperId": "S2-ANOMALY",
        "doi": "   ",
        "title": " Anomalous Metadata ",
        "year": "not-a-year",
        "venue": "   ",
        "authors": [
            None,
            42,
            {"given": " ", "family": " "},
            {"name": "  Alice Smith  "},
            " Alice Smith ",
        ],
        "keywords": [" Topic One ", "", 7, "TOPIC ONE"],
        "abstract": "   ",
        "citationCount": -9,
    }
    original = deepcopy(raw)

    paper = normalize_paper(raw, "Semantic Scholar")

    assert paper.doi is None
    assert paper.year is None
    assert paper.venue is None
    assert paper.authors == ["Alice Smith"]
    assert paper.keywords == ["topic one"]
    assert paper.abstract is None
    assert paper.citation_count == 0
    assert paper.source == ["semantic_scholar"]
    assert paper.raw == original
    assert raw == original


def test_missing_fields_produce_safe_defaults_without_zero_year():
    paper = normalize_paper({}, "openalex")

    assert paper.doi is None
    assert paper.title == "Untitled openalex record"
    assert paper.year is None
    assert paper.venue is None
    assert paper.authors == []
    assert paper.keywords == []
    assert paper.abstract is None
    assert paper.citation_count == 0
    assert paper.source == ["openalex"]
    assert paper.raw == {}


@pytest.mark.parametrize(
    ("raw", "source", "message"),
    [
        (None, "crossref", "raw must be a dictionary"),
        ([], "crossref", "raw must be a dictionary"),
        ({}, None, "source must be a supported API name"),
        ({}, "unsupported", "source must be a supported API name"),
    ],
)
def test_rejects_invalid_normalization_inputs(raw, source, message):
    with pytest.raises(ValidationError, match=message):
        normalize_paper(raw, source)
