"""Build an undirected keyword co-occurrence graph."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from typing import Any

import networkx as nx

from src.analysis.keywords import extract_keywords
from src.models import Paper
from src.utils.errors import ValidationError


def build_keyword_graph(papers: list[Paper]) -> nx.Graph:
    """Build a deterministic undirected graph of keyword co-occurrences.

    Nodes represent normalized keywords. An edge exists when two keywords
    occur in the same paper, and its weight is the number of distinct papers
    containing both terms.
    """
    _validate_papers(papers)
    graph = nx.Graph(
        graph_type="keyword_cooccurrence",
        directed=False,
    )
    if not papers:
        return graph

    keywords = sorted(
        extract_keywords(papers, top_n=None),
        key=lambda keyword: (
            keyword.term.casefold(),
            keyword.term,
            str(keyword.keyword_id),
        ),
    )
    for keyword in keywords:
        paper_ids = _sorted_ids(keyword.paper_ids)
        graph.add_node(
            str(keyword.keyword_id),
            node_type="keyword",
            keyword_id=str(keyword.keyword_id),
            term=keyword.term,
            label=keyword.term,
            paper_ids=paper_ids,
            paper_count=len(paper_ids),
            frequency_by_year=dict(keyword.frequency_by_year),
            growth_rate=keyword.growth_rate,
        )

    keywords_by_paper: dict[str, set[str]] = defaultdict(set)
    keywords_by_id = {
        str(keyword.keyword_id): keyword
        for keyword in keywords
    }
    for keyword in keywords:
        keyword_id = str(keyword.keyword_id)
        for paper_id in _sorted_ids(keyword.paper_ids):
            keywords_by_paper[paper_id].add(keyword_id)

    shared_papers: dict[tuple[str, str], list[str]] = defaultdict(list)
    for paper_id in sorted(
        keywords_by_paper,
        key=lambda value: (value.casefold(), value),
    ):
        paper_keyword_ids = sorted(
            keywords_by_paper[paper_id],
            key=lambda keyword_id: (
                keywords_by_id[keyword_id].term.casefold(),
                keywords_by_id[keyword_id].term,
                keyword_id,
            ),
        )
        for left_id, right_id in combinations(paper_keyword_ids, 2):
            shared_papers[(left_id, right_id)].append(paper_id)

    for (left_id, right_id), paper_ids in sorted(
        shared_papers.items(),
        key=lambda item: (
            keywords_by_id[item[0][0]].term.casefold(),
            keywords_by_id[item[0][0]].term,
            keywords_by_id[item[0][1]].term.casefold(),
            keywords_by_id[item[0][1]].term,
        ),
    ):
        graph.add_edge(
            left_id,
            right_id,
            relation="co_occurs",
            weight=len(paper_ids),
            paper_ids=paper_ids,
            keyword_ids=[
                left_id,
                right_id,
            ],
        )

    return graph


def _validate_papers(papers: Any) -> None:
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")


def _sorted_ids(values: Any) -> list[str]:
    return sorted(
        {str(value) for value in values if value is not None and str(value)},
        key=lambda value: (value.casefold(), value),
    )
