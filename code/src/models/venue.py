"""Unified venue model."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(init=False)
class Venue:
    """A journal, conference, or other publication venue."""

    venue_id: str
    name: str
    paper_ids: list[str]
    paper_count: int
    average_citation_count: float
    source: list[str]

    def __init__(
        self,
        venue_id: str,
        name: str,
        paper_ids: list[str] | None = None,
        paper_count: int = 0,
        average_citation_count: float = 0.0,
        source: list[str] | None = None,
    ) -> None:
        self.venue_id = venue_id
        self.name = name
        self.paper_ids = [] if paper_ids is None else list(paper_ids)
        self.paper_count = paper_count
        self.average_citation_count = average_citation_count
        self.source = [] if source is None else list(source)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Venue":
        """Build a venue from its serialized form."""
        return cls(
            venue_id=data["venue_id"],
            name=data["name"],
            paper_ids=data.get("paper_ids", []),
            paper_count=data["paper_count"],
            average_citation_count=data["average_citation_count"],
            source=data.get("source", []),
        )
