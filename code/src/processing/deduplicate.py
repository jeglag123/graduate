"""Conservative paper deduplication with provenance tracking."""

from __future__ import annotations

import html
import json
import re
import unicodedata
from copy import deepcopy
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any

from src.models import Paper
from src.processing.normalize import _clean_doi
from src.processing.quality import (
    annotate_metadata_completeness,
    complete_paper_authors,
)
from src.utils.errors import ValidationError


_FUZZY_TITLE_THRESHOLD = 0.96
_MIN_FUZZY_TITLE_LENGTH = 20
_GENERIC_TITLES = {
    "a case study",
    "a comprehensive review",
    "a literature review",
    "a study",
    "a systematic literature review",
    "a systematic review",
    "an empirical study",
    "article",
    "back matter",
    "call for papers",
    "comment",
    "corrigendum",
    "editorial",
    "editorial board",
    "erratum",
    "front matter",
    "guest editorial",
    "introduction",
    "letter",
    "overview",
    "paper",
    "preface",
    "research",
    "research paper",
    "review",
    "study",
    "untitled",
}


@dataclass
class SuspectedDuplicateGroup:
    """An unresolved group that needs manual duplicate review."""

    paper_ids: list[str]
    reason: str


@dataclass
class DeduplicateResult:
    """Summary of a conservative paper deduplication pass."""

    unique_papers: list[Paper]
    duplicate_groups: list[list[str]]
    total_count: int
    unique_count: int
    duplicate_count: int
    duplicate_rate: float
    suspected_duplicate_groups: list[SuspectedDuplicateGroup] = field(
        default_factory=list
    )


def deduplicate_papers(papers: list[Paper]) -> DeduplicateResult:
    """Merge confidently duplicated papers and return a quality summary."""
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")
    if not papers:
        return DeduplicateResult(
            unique_papers=[],
            duplicate_groups=[],
            total_count=0,
            unique_count=0,
            duplicate_count=0,
            duplicate_rate=0.0,
            suspected_duplicate_groups=[],
        )

    ordered_papers = [
        complete_paper_authors(paper)
        for paper in sorted(papers, key=_paper_stable_key)
    ]
    normalized_dois = [
        _normalize_doi(paper.doi) for paper in ordered_papers
    ]
    normalized_titles = [
        _normalize_title(paper.title) for paper in ordered_papers
    ]
    years = [_normalize_year(paper.year) for paper in ordered_papers]
    author_keys = [_author_keys(paper.authors) for paper in ordered_papers]
    union_find = _UnionFind(normalized_dois)
    suspected: dict[tuple[str, ...], set[str]] = {}

    _merge_exact_dois(union_find, normalized_dois)
    _merge_exact_title_years(
        union_find,
        ordered_papers,
        normalized_dois,
        normalized_titles,
        years,
        author_keys,
        suspected,
    )
    _merge_fuzzy_titles(
        union_find,
        ordered_papers,
        normalized_dois,
        normalized_titles,
        years,
        author_keys,
        suspected,
    )

    groups = _build_groups(union_find, ordered_papers)
    unique_papers = [
        _merge_group([ordered_papers[index] for index in group])
        for group in groups
    ]
    duplicate_groups = [
        sorted(
            (ordered_papers[index].paper_id for index in group),
            key=str.casefold,
        )
        for group in groups
        if len(group) > 1
    ]
    total_count = len(ordered_papers)
    unique_count = len(groups)
    duplicate_count = total_count - unique_count
    duplicate_rate = duplicate_count / total_count
    return DeduplicateResult(
        unique_papers=unique_papers,
        duplicate_groups=duplicate_groups,
        total_count=total_count,
        unique_count=unique_count,
        duplicate_count=duplicate_count,
        duplicate_rate=duplicate_rate,
        suspected_duplicate_groups=_build_suspected_groups(suspected),
    )


class _UnionFind:
    def __init__(self, dois: list[str | None]) -> None:
        self.parent = list(range(len(dois)))
        self.doi_by_root = list(dois)

    def find(self, index: int) -> int:
        parent = self.parent[index]
        if parent != index:
            self.parent[index] = self.find(parent)
        return self.parent[index]

    def union_related(self, left: int, right: int) -> bool:
        left_root = self.find(left)
        right_root = self.find(right)
        if left_root == right_root:
            return True

        left_doi = self.doi_by_root[left_root]
        right_doi = self.doi_by_root[right_root]
        if (
            left_doi is not None
            and right_doi is not None
            and left_doi != right_doi
        ):
            return False

        root = min(left_root, right_root)
        child = max(left_root, right_root)
        self.parent[child] = root
        self.doi_by_root[root] = left_doi or right_doi
        self.doi_by_root[child] = None
        return True


def _merge_exact_dois(
    union_find: _UnionFind,
    normalized_dois: list[str | None],
) -> None:
    groups: dict[str, list[int]] = {}
    for index, doi in enumerate(normalized_dois):
        if doi is not None:
            groups.setdefault(doi, []).append(index)

    for group in groups.values():
        first = group[0]
        for index in group[1:]:
            union_find.union_related(first, index)


def _merge_exact_title_years(
    union_find: _UnionFind,
    papers: list[Paper],
    normalized_dois: list[str | None],
    titles: list[str],
    years: list[int | None],
    author_keys: list[set[str]],
    suspected: dict[tuple[str, ...], set[str]],
) -> None:
    groups: dict[tuple[str, int], list[int]] = {}
    for index, (title, year) in enumerate(zip(titles, years)):
        if not title or year is None:
            continue
        groups.setdefault((title, year), []).append(index)

    for (title, _year), group in groups.items():
        if len(group) < 2:
            continue
        known_dois = {
            normalized_dois[index]
            for index in group
            if normalized_dois[index] is not None
        }
        if len(known_dois) > 1:
            _add_suspected(
                suspected,
                papers,
                group,
                "same normalized title and year but conflicting DOIs",
            )
            continue

        if _is_short_or_generic_title(title):
            _union_by_author_affinity(
                union_find,
                group,
                author_keys,
            )
            if _root_count(union_find, group) > 1:
                _add_suspected(
                    suspected,
                    papers,
                    group,
                    "short or generic title requires matching authors",
                )
        else:
            _union_indices(union_find, group)


def _merge_fuzzy_titles(
    union_find: _UnionFind,
    papers: list[Paper],
    normalized_dois: list[str | None],
    titles: list[str],
    years: list[int | None],
    author_keys: list[set[str]],
    suspected: dict[tuple[str, ...], set[str]],
) -> None:
    author_index: dict[tuple[int, str], list[int]] = {}
    title_index: dict[tuple[int, str], list[int]] = {}
    candidate_pairs: set[tuple[int, int]] = set()
    for index, (title, year, authors) in enumerate(
        zip(titles, years, author_keys)
    ):
        if year is None or not _is_fuzzy_title_eligible(title):
            continue
        title_block = (year, title.split()[0])
        for candidate_index in title_index.get(title_block, []):
            candidate_pairs.add(tuple(sorted((candidate_index, index))))
        title_index.setdefault(title_block, []).append(index)

        for author in authors:
            for candidate_index in author_index.get((year, author), []):
                candidate_pairs.add(
                    tuple(sorted((candidate_index, index)))
                )
            author_index.setdefault((year, author), []).append(index)

    adjacency: dict[int, set[int]] = {}
    for left, right in sorted(candidate_pairs):
        if not _titles_are_highly_similar(titles[left], titles[right]):
            continue
        if _titles_have_identifier_conflict(titles[left], titles[right]):
            _add_suspected(
                suspected,
                papers,
                [left, right],
                "highly similar title/year differs by sequence identifier",
            )
            continue
        if not author_keys[left].intersection(author_keys[right]):
            _add_suspected(
                suspected,
                papers,
                [left, right],
                "highly similar title/year lacks a matching author",
            )
            continue
        adjacency.setdefault(left, set()).add(right)
        adjacency.setdefault(right, set()).add(left)

    for component in _connected_components(adjacency):
        component_dois = {
            normalized_dois[index]
            for index in component
            if normalized_dois[index] is not None
        }
        root_dois = {
            union_find.doi_by_root[union_find.find(index)]
            for index in component
            if union_find.doi_by_root[union_find.find(index)] is not None
        }
        if len(component_dois) > 1 or len(root_dois) > 1:
            _add_suspected(
                suspected,
                papers,
                component,
                "highly similar title/year has ambiguous DOI identity",
            )
            continue
        _union_indices(union_find, component)


def _build_groups(
    union_find: _UnionFind,
    papers: list[Paper],
) -> list[list[int]]:
    groups_by_root: dict[int, list[int]] = {}
    for index in range(len(papers)):
        root = union_find.find(index)
        groups_by_root.setdefault(root, []).append(index)

    groups = list(groups_by_root.values())
    groups.sort(key=lambda group: _group_sort_key(group, papers))
    return groups


def _group_sort_key(group: list[int], papers: list[Paper]) -> tuple[Any, ...]:
    representative_index = min(
        group,
        key=lambda index: _representative_key(papers[index]),
    )
    return (
        _representative_key(papers[representative_index]),
        tuple(
            sorted(
                (papers[index].paper_id for index in group),
                key=str.casefold,
            )
        ),
    )


def _merge_group(group: list[Paper]) -> Paper:
    if len(group) == 1:
        return complete_paper_authors(group[0])

    group = [complete_paper_authors(paper) for paper in group]
    representative = min(group, key=_representative_key)
    sources = sorted(
        {
            source
            for paper in group
            for source in (
                _normalize_source(value)
                for value in paper.source
            )
            if source is not None
        }
    )
    normalized_dois = [
        doi
        for paper in group
        if (doi := _normalize_doi(paper.doi)) is not None
    ]
    merged = Paper(
        paper_id=representative.paper_id,
        doi=normalized_dois[0] if normalized_dois else None,
        arxiv_id=_first_non_none(paper.arxiv_id for paper in group),
        title=representative.title,
        year=_first_non_none(paper.year for paper in group),
        venue=_first_non_empty(paper.venue for paper in group),
        authors=_ordered_unique(
            author
            for paper in group
            for author in paper.authors
            if isinstance(author, str) and author.strip()
        ),
        keywords=_ordered_unique(
            keyword
            for paper in group
            for keyword in paper.keywords
            if isinstance(keyword, str) and keyword.strip()
        ),
        abstract=_first_non_empty(paper.abstract for paper in group),
        citation_count=max(
            (
                paper.citation_count
                for paper in group
                if isinstance(paper.citation_count, int)
                and not isinstance(paper.citation_count, bool)
                and paper.citation_count >= 0
            ),
            default=0,
        ),
        source=sources,
        raw=deepcopy(representative.raw),
        merged_paper_ids=_merge_trace_ids(group),
        source_records=_merge_source_records(group),
        quality_flags=_ordered_unique(
            flag
            for paper in group
            for flag in paper.quality_flags
        ),
    )
    return annotate_metadata_completeness(merged)


def _merge_trace_ids(group: list[Paper]) -> list[str]:
    merged_ids: set[str] = set()
    for paper in group:
        merged_ids.add(paper.paper_id)
        merged_ids.update(paper.merged_paper_ids)
    return sorted(merged_ids, key=str.casefold)


def _merge_source_records(group: list[Paper]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for paper in group:
        records.extend(deepcopy(paper.source_records))
        if not any(_record_represents_paper(record, paper) for record in records):
            records.append(_snapshot_paper(paper))
    return records


def _record_represents_paper(record: Any, paper: Paper) -> bool:
    return (
        isinstance(record, dict)
        and record.get("paper_id") == paper.paper_id
        and record.get("raw") == paper.raw
    )


def _snapshot_paper(paper: Paper) -> dict[str, Any]:
    snapshot = paper.to_dict()
    snapshot["source_records"] = []
    snapshot["merged_paper_ids"] = list(paper.merged_paper_ids)
    return deepcopy(snapshot)


def _union_by_author_affinity(
    union_find: _UnionFind,
    group: list[int],
    author_keys: list[set[str]],
) -> None:
    for left_index, left in enumerate(group):
        for right in group[left_index + 1 :]:
            if author_keys[left].intersection(author_keys[right]):
                union_find.union_related(left, right)


def _union_indices(union_find: _UnionFind, group: list[int]) -> None:
    if not group:
        return
    first = group[0]
    for index in group[1:]:
        union_find.union_related(first, index)


def _root_count(union_find: _UnionFind, indices: list[int]) -> int:
    return len({union_find.find(index) for index in indices})


def _connected_components(
    adjacency: dict[int, set[int]],
) -> list[list[int]]:
    components: list[list[int]] = []
    visited: set[int] = set()
    for start in sorted(adjacency):
        if start in visited:
            continue
        stack = [start]
        component: list[int] = []
        visited.add(start)
        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor in sorted(adjacency[current], reverse=True):
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        components.append(sorted(component))
    return components


def _add_suspected(
    suspected: dict[tuple[str, ...], set[str]],
    papers: list[Paper],
    indices: list[int],
    reason: str,
) -> None:
    paper_ids = tuple(
        sorted(
            {papers[index].paper_id for index in indices},
            key=str.casefold,
        )
    )
    if len(paper_ids) < 2:
        return
    suspected.setdefault(paper_ids, set()).add(reason)


def _build_suspected_groups(
    suspected: dict[tuple[str, ...], set[str]],
) -> list[SuspectedDuplicateGroup]:
    return [
        SuspectedDuplicateGroup(
            paper_ids=list(paper_ids),
            reason="; ".join(sorted(reasons)),
        )
        for paper_ids, reasons in sorted(suspected.items())
    ]


def _paper_stable_key(paper: Paper) -> tuple[Any, ...]:
    return (
        str(paper.paper_id).casefold(),
        _normalize_title(paper.title),
        _normalize_doi(paper.doi) or "",
        _normalize_year(paper.year) or 0,
        tuple(
            sorted(
                source
                for source in (
                    _normalize_source(value)
                    for value in paper.source
                )
                if source is not None
            )
        ),
        _stable_json(paper.raw),
    )


def _representative_key(paper: Paper) -> tuple[Any, ...]:
    normalized_doi = _normalize_doi(paper.doi)
    return (
        normalized_doi is None,
        normalized_doi or "",
        str(paper.paper_id).casefold(),
        _paper_stable_key(paper),
    )


def _stable_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    except (TypeError, ValueError):
        return repr(value)


def _normalize_doi(value: Any) -> str | None:
    return _clean_doi(value) if isinstance(value, str) else None


def _normalize_title(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = html.unescape(unicodedata.normalize("NFKC", value))
    text = re.sub(r"<[^>]+>", " ", text).casefold()
    text = re.sub(r"[^\w+#]+", " ", text, flags=re.UNICODE)
    text = text.replace("_", " ")
    return " ".join(text.split())


def _normalize_year(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 9999 else None
    if isinstance(value, float) and value.is_integer():
        integer = int(value)
        return integer if 1 <= integer <= 9999 else None
    if isinstance(value, str) and re.fullmatch(r"\d{4}", value.strip()):
        integer = int(value.strip())
        return integer if 1 <= integer <= 9999 else None
    return None


def _author_keys(authors: list[str]) -> set[str]:
    keys: set[str] = set()
    for author in authors:
        if not isinstance(author, str):
            continue
        normalized = _normalize_author_text(author)
        if normalized:
            keys.add(" ".join(sorted(normalized.split())))
    return keys


def _normalize_author_text(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    tokens = re.findall(r"[^\W_]+", text, flags=re.UNICODE)
    return " ".join(tokens)


def _is_generic_title(normalized_title: str) -> bool:
    return (
        normalized_title in _GENERIC_TITLES
        or normalized_title.startswith("untitled ")
    )


def _is_short_or_generic_title(normalized_title: str) -> bool:
    compact_length = len(re.sub(r"\s+", "", normalized_title))
    return (
        _is_generic_title(normalized_title)
        or compact_length < 16
        or len(normalized_title.split()) < 3
    )


def _is_fuzzy_title_eligible(normalized_title: str) -> bool:
    return (
        bool(normalized_title)
        and not _is_short_or_generic_title(normalized_title)
        and len(normalized_title) >= _MIN_FUZZY_TITLE_LENGTH
    )


def _titles_are_highly_similar(left: str, right: str) -> bool:
    if left == right:
        return False
    return (
        SequenceMatcher(None, left, right).ratio()
        >= _FUZZY_TITLE_THRESHOLD
    )


def _titles_have_identifier_conflict(left: str, right: str) -> bool:
    if set(re.findall(r"\d+", left)) != set(re.findall(r"\d+", right)):
        return True
    return _series_markers(left) != _series_markers(right)


def _series_markers(title: str) -> set[tuple[str, str]]:
    return set(
        re.findall(
            r"\b(part|volume|vol|chapter|issue)\s+([ivxlcdm]+|\d+)\b",
            title,
        )
    )


def _normalize_source(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = re.sub(
        r"[\s-]+",
        "_",
        value.strip().casefold(),
    )
    return normalized or None


def _ordered_unique(values: Any) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            continue
        cleaned = " ".join(value.split())
        key = cleaned.casefold()
        if not cleaned or key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
    return result


def _first_non_none(values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def _first_non_empty(values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value.strip():
            return " ".join(value.split())
    return None
