"""Unified author model."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(init=False)
class Author:
    """A conservately aligned author record."""

    author_id: str
    name: str
    aliases: list[str]
    affiliation: str | None
    paper_ids: list[str]
    source: list[str]
    suspected_author_ids: list[str]

    def __init__(
        self,
        author_id: str,
        name: str,
        aliases: list[str] | None = None,
        affiliation: str | None = None,
        paper_ids: list[str] | None = None,
        source: list[str] | None = None,
        suspected_author_ids: list[str] | None = None,
    ) -> None:
        self.author_id = author_id
        self.name = name
        self.aliases = [] if aliases is None else list(aliases)
        self.affiliation = affiliation
        self.paper_ids = [] if paper_ids is None else list(paper_ids)
        self.source = [] if source is None else list(source)
        self.suspected_author_ids = (
            [] if suspected_author_ids is None else list(suspected_author_ids)
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Author":
        """Build an author from its serialized form."""
        return cls(
            author_id=data["author_id"],
            name=data["name"],
            aliases=data.get("aliases", []),
            suspected_author_ids=data.get("suspected_author_ids", []),
            affiliation=data.get("affiliation"),
            paper_ids=data.get("paper_ids", []),
            source=data.get("source", []),
        )
