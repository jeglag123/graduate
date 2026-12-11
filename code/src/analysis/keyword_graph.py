"""Build a bounded, deterministic keyword co-occurrence graph."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from typing import Any

import networkx as nx

from src.analysis.keywords import extract_keywords
from src.models import Keyword, Paper
from src.utils.errors import ValidationError


DEFAULT_MIN_EDGE_SUPPORT = 2
DEFAULT_MAX_KEYWORDS_PER_PAPER = 10


def build_keyword_graph(
    papers: list[Paper],
    *,
    keywords: list[Keyword] | None = None,
    min_edge_support: int = DEFAULT_MIN_EDGE_SUPPORT,
    max_keywords_per_paper: int = DEFAULT_MAX_KEYWORDS_PER_PAPER,
) -> nx.Graph:
    """Build a deterministic graph with bounded per-paper combinations.

    ``keywords`` allows a pipeline caller to reuse one keyword extraction.
    Edges supported by fewer than ``min_edge_support`` papers are omitted, and
    each paper contributes at most ``max_keywords_per_paper`` terms.
    """
    _validate_inputs(
        papers,
        keywords,
        min_edge_support,
        max_keywords_per_paper,
    )
    extracted = (
        extract_keywords(papers, top_n=None)
        if keywords is None
        else list(keywords)
    )
    ordered_keywords = sorted(
        extracted,
        key=_keyword_priority,
    )
    keywords_by_id = {
        str(keyword.keyword_id): keyword
        for keyword in ordered_keywords
    }

    graph = nx.Graph(
        graph_type="keyword_cooccurrence",
        directed=False,
        min_edge_support=min_edge_support,
        max_keywords_per_paper=max_keywords_per_paper,
        keyword_extraction_reused=keywords is not None,
    )
    for keyword in ordered_keywords:
        keyword_id = str(keyword.keyword_id)
        paper_ids = _sorted_ids(keyword.paper_ids)
        graph.add_node(
            keyword_id,
            node_type="keyword",
            keyword_id=keyword_id,
            term=keyword.term,
            label=keyword.term,
            paper_ids=paper_ids,
            paper_count=len(paper_ids),
            frequency_by_year=dict(keyword.frequency_by_year),
            growth_rate=keyword.growth_rate,
        )

    keyword_ids_by_paper: dict[str, set[str]] = defaultdict(set)
    priority_by_id = {
        str(keyword.keyword_id): index
        for index, keyword in enumerate(ordered_keywords)
    }
    for keyword in ordered_keywords:
        keyword_id = str(keyword.keyword_id)
        for paper_id in _sorted_ids(keyword.paper_ids):
            keyword_ids_by_paper[paper_id].add(keyword_id)

    truncated_paper_count = 0
    truncated_keyword_assignment_count = 0
    candidate_pair_count = 0
    shared_papers: dict[tuple[str, str], list[str]] = defaultdict(list)
    for paper_id in sorted(
        keyword_ids_by_paper,
        key=lambda value: (value.casefold(), value),
    ):
        paper_keyword_ids = sorted(
            keyword_ids_by_paper[paper_id],
            key=lambda keyword_id: (
                priority_by_id[keyword_id],
                keywords_by_id[keyword_id].term.casefold(),
                keywords_by_id[keyword_id].term,
                keyword_id,
            ),
        )
        if len(paper_keyword_ids) > max_keywords_per_paper:
            truncated_paper_count += 1
            truncated_keyword_assignment_count += (
                len(paper_keyword_ids) - max_keywords_per_paper
            )
            paper_keyword_ids = paper_keyword_ids[:max_keywords_per_paper]
        candidate_pair_count += len(paper_keyword_ids) * (
            len(paper_keyword_ids) - 1
        ) // 2
        for left_id, right_id in combinations(paper_keyword_ids, 2):
            shared_papers[(left_id, right_id)].append(paper_id)

    added_edge_count = 0
    for (left_id, right_id), paper_ids in sorted(
        shared_papers.items(),
        key=lambda item: (
            keywords_by_id[item[0][0]].term.casefold(),
            keywords_by_id[item[0][0]].term,
            keywords_by_id[item[0][1]].term.casefold(),
            keywords_by_id[item[0][1]].term,
        ),
    ):
        if len(paper_ids) < min_edge_support:
            continue
        graph.add_edge(
            left_id,
            right_id,
            relation="co_occurs",
            weight=len(paper_ids),
            paper_ids=paper_ids,
            keyword_ids=[left_id, right_id],
        )
        added_edge_count += 1

    graph.graph.update(
        {
            "paper_count": len(papers),
            "keyword_count": len(ordered_keywords),
            "node_count": graph.number_of_nodes(),
            "edge_count": graph.number_of_edges(),
            "candidate_edge_count": len(shared_papers),
            "candidate_pair_count": candidate_pair_count,
            "skipped_low_support_edge_count": (
                len(shared_papers) - added_edge_count
            ),
            "truncated_paper_count": truncated_paper_count,
            "truncated_keyword_assignment_count": (
                truncated_keyword_assignment_count
            ),
        }
    )
    return graph


def _validate_inputs(
    papers: Any,
    keywords: Any,
    min_edge_support: Any,
    max_keywords_per_paper: Any,
) -> None:
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")
    if keywords is not None:
        if not isinstance(keywords, list):
            raise ValidationError("keywords must be a list or None")
        if any(not isinstance(keyword, Keyword) for keyword in keywords):
            raise ValidationError("keywords must contain Keyword instances")
    if not _is_positive_int(min_edge_support):
        raise ValidationError(
            "min_edge_support must be a positive integer"
        )
    if not _is_positive_int(max_keywords_per_paper):
        raise ValidationError(
            "max_keywords_per_paper must be a positive integer"
        )


def _is_positive_int(value: Any) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
    )


def _keyword_priority(keyword: Keyword) -> tuple[Any, ...]:
    return (
        -sum(keyword.frequency_by_year.values()),
        -len(set(keyword.paper_ids)),
        keyword.term.casefold(),
        keyword.term,
        str(keyword.keyword_id),
    )


def _sorted_ids(values: Any) -> list[str]:
    return sorted(
        {
            str(value)
            for value in values
            if value is not None and str(value)
        },
        key=lambda value: (value.casefold(), value),
    )
