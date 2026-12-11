"""Unified citation model."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(init=False)
class Citation:
    """A directed citation relationship between two papers."""

    citation_id: str
    source_paper_id: str
    target_paper_id: str
    source: str

    def __init__(
        self,
        citation_id: str,
        source_paper_id: str,
        target_paper_id: str,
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
            citation_id=data["citation_id"],
            source_paper_id=data["source_paper_id"],
            target_paper_id=data["target_paper_id"],
            source=data["source"],
        )
