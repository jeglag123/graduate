"""Unified paper model."""

from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(init=False)
class Paper:
    """A normalized publication returned by any supported academic API."""

    paper_id: str
    doi: str | None
    title: str
    year: int | None
    venue: str | None
    authors: list[str]
    keywords: list[str]
    abstract: str | None
    citation_count: int
    source: list[str]
    raw: dict[str, Any]
    merged_paper_ids: list[str]
    source_records: list[dict[str, Any]]

    def __init__(
        self,
        paper_id: str,
        doi: str | None,
        title: str,
        year: int | None = None,
        venue: str | None = None,
        authors: list[str] | None = None,
        keywords: list[str] | None = None,
        abstract: str | None = None,
        citation_count: int = 0,
        source: list[str] | None = None,
        raw: dict[str, Any] | None = None,
        merged_paper_ids: list[str] | None = None,
        source_records: list[dict[str, Any]] | None = None,
    ) -> None:
        self.paper_id = paper_id
        self.doi = doi
        self.title = title
        self.year = year
        self.venue = venue
        self.authors = [] if authors is None else list(authors)
        self.keywords = [] if keywords is None else list(keywords)
        self.abstract = abstract
        self.citation_count = citation_count
        self.source = [] if source is None else list(source)
        self.raw = {} if raw is None else dict(raw)
        self.merged_paper_ids = (
            [] if merged_paper_ids is None else list(merged_paper_ids)
        )
        self.source_records = (
            []
            if source_records is None
            else deepcopy(source_records)
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Paper":
        """Build a paper from its serialized form."""
        return cls(
            paper_id=data["paper_id"],
            doi=data.get("doi"),
            title=data["title"],
            year=data.get("year"),
            venue=data.get("venue"),
            authors=data.get("authors", []),
            keywords=data.get("keywords", []),
            abstract=data.get("abstract"),
            citation_count=0 if data.get("citation_count") is None else data["citation_count"],
            source=data.get("source", []),
            raw=data.get("raw", {}),
            merged_paper_ids=data.get("merged_paper_ids", []),
            source_records=data.get("source_records", []),
        )
