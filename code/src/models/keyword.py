"""Unified keyword model."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(init=False)
class Keyword:
    """A normalized keyword and its annual frequency."""

    keyword_id: str
    term: str
    paper_ids: list[str]
    frequency_by_year: dict[int, int]
    growth_rate: float | None

    def __init__(
        self,
        keyword_id: str,
        term: str,
        paper_ids: list[str] | None = None,
        frequency_by_year: dict[int, int] | None = None,
        growth_rate: float | None = None,
    ) -> None:
        self.keyword_id = keyword_id
        self.term = term
        self.paper_ids = [] if paper_ids is None else list(paper_ids)
        self.frequency_by_year = (
            {} if frequency_by_year is None else dict(frequency_by_year)
        )
        self.growth_rate = growth_rate

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Keyword":
        """Build a keyword from its serialized form."""
        frequency = data.get("frequency_by_year", {})
        return cls(
            keyword_id=data["keyword_id"],
            term=data["term"],
            paper_ids=data.get("paper_ids", []),
            frequency_by_year={
                int(year): count for year, count in frequency.items()
            },
            growth_rate=data.get("growth_rate"),
        )
