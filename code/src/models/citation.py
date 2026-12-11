"""Unified citation model."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(init=False)
class Citation:
    """A directed citation relationship between two papers."""

    citation_id: str | None
    source_paper_id: str | None
    target_paper_id: str | None
    source: str

    def __init__(
        self,
        citation_id: str | None,
        source_paper_id: str | None,
        target_paper_id: str | None,
        source: str,
    ) -> None:
        self.citation_id = citation_id
        self.source_paper_id = source_paper_id
        self.target_paper_id = target_paper_id
        self.source = source

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Citation":
        """Build a citation from its serialized form."""
        return cls(
            citation_id=data.get("citation_id"),
            source_paper_id=data.get("source_paper_id"),
            target_paper_id=data.get("target_paper_id"),
            source=data["source"],
        )
