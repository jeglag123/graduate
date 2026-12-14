from src.models import Paper
from src.processing import deduplicate_papers
from src.processing.normalize import normalize_paper
from web.serializers import serialize_paper


def test_a4_arxiv_identifier_survives_normalization_and_public_serialization():
    paper = normalize_paper(
        {
            "id": "https://arxiv.org/abs/2401.00001v3",
            "doi": "10.1000/Journal.Example",
            "title": "Stable preprint identity",
            "authors": [{"name": "Ada Lovelace"}],
            "published": "2024-01-02T00:00:00Z",
            "journal_ref": "Journal of Stable Tests",
        },
        "arxiv",
    )

    assert paper.arxiv_id == "2401.00001"
    assert serialize_paper(paper)["arxiv_id"] == "2401.00001"
    assert paper.to_dict()["arxiv_id"] == "2401.00001"


def test_a4_legacy_papers_without_arxiv_identifiers_serialize_as_null():
    paper = normalize_paper(
        {
            "DOI": "10.1000/legacy",
            "title": "Legacy journal record",
            "author": [{"given": "Grace", "family": "Hopper"}],
            "issued": {"date-parts": [[2023, 1, 1]]},
        },
        "crossref",
    )

    assert paper.arxiv_id is None
    assert serialize_paper(paper)["arxiv_id"] is None


def test_a4_deduplication_and_round_trip_preserve_the_real_arxiv_identifier():
    arxiv_paper = Paper(
        paper_id="arxiv:10.1000/shared",
        doi="10.1000/shared",
        arxiv_id="2401.00001",
        title="Shared preprint and journal record",
        year=2024,
        authors=["Ada Lovelace"],
        source=["arxiv"],
    )
    journal_paper = Paper(
        paper_id="crossref:10.1000/shared",
        doi="10.1000/shared",
        title="Shared preprint and journal record",
        year=2024,
        authors=["Ada Lovelace"],
        source=["crossref"],
    )

    merged = deduplicate_papers([arxiv_paper, journal_paper]).unique_papers[0]
    restored = Paper.from_dict(merged.to_dict())

    assert merged.arxiv_id == "2401.00001"
    assert restored.arxiv_id == "2401.00001"
