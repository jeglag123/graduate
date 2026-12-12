"""Explainable emerging, bridging, and foundational direction clues."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math
import re
from typing import Any, Literal, Mapping

import networkx as nx

from src.analysis.graph_metrics import compute_graph_metrics
from src.analysis.keywords import (
    calculate_growth_rate,
    normalize_keyword_term,
)
from src.analysis.trends import TrendReport
from src.models import Paper


DirectionType = Literal["emerging", "bridging", "foundational"]


@dataclass(frozen=True)
class DirectionKeywordEvidence:
    """One keyword's traceable contribution to a direction."""

    term: str
    trend_category: str
    frequency_by_year: dict[int, int]
    growth_rate: float | None
    degree: int
    degree_centrality: float
    citation_support: int
    paper_count: int


@dataclass(frozen=True)
class RelatedPaperRecommendation:
    """A related paper with a compact, auditable match explanation."""

    paper_id: str
    title: str
    doi: str | None
    year: int | None
    source: tuple[str, ...]
    score: float
    match_reason: str
    evidence: dict[str, Any]


@dataclass(frozen=True)
class DirectionRecommendation:
    """A candidate reading direction backed by current retrieval evidence."""

    direction_id: str
    title: str
    direction_type: DirectionType
    keywords: tuple[str, ...]
    evidence: dict[str, Any]
    reason: str
    representative_paper_ids: tuple[str, ...]
    related_papers: tuple[RelatedPaperRecommendation, ...]
    confidence: float
    data_gaps: tuple[str, ...]
    related_paper_note: str


@dataclass(frozen=True)
class _TrendTerm:
    term: str
    category: str
    frequency_by_year: dict[int, int]
    growth_rate: float | None
    total_frequency: int


@dataclass(frozen=True)
class _GraphTerm:
    term: str
    paper_ids: frozenset[str]
    degree: int
    centrality: float


@dataclass(frozen=True)
class _TermEdge:
    left: str
    right: str
    support: int
    paper_ids: frozenset[str]


@dataclass(frozen=True)
class _Candidate:
    term: str
    category: str
    frequency_by_year: dict[int, int]
    growth_rate: float | None
    total_frequency: int
    growth_signal: float
    degree: int
    centrality: float
    citation_support: int
    paper_ids: frozenset[str]


@dataclass(frozen=True)
class _DirectionData:
    paper_index: dict[str, Paper]
    candidates: dict[str, _Candidate]
    edges: tuple[_TermEdge, ...]
    citation_graph: nx.DiGraph
    max_frequency: float
    max_centrality: float
    max_citation: float
    max_cooccurrence: float
    max_year: int | None


@dataclass(frozen=True)
class _PreparedDirections:
    directions: tuple[DirectionRecommendation, ...]
    messages: tuple[str, ...]


_DIRECTION_WEIGHTS: dict[DirectionType, dict[str, float]] = {
    "emerging": {
        "growth": 0.38,
        "frequency": 0.18,
        "centrality": 0.18,
        "citation": 0.16,
        "coverage": 0.10,
    },
    "bridging": {
        "centrality": 0.34,
        "cooccurrence": 0.26,
        "citation": 0.18,
        "frequency": 0.10,
        "coverage": 0.12,
    },
    "foundational": {
        "centrality": 0.28,
        "frequency": 0.26,
        "citation": 0.24,
        "coverage": 0.12,
        "stability": 0.10,
    },
}

_COMPONENT_LABELS = {
    "growth": "增长",
    "frequency": "覆盖",
    "centrality": "中心性",
    "citation": "引用",
    "cooccurrence": "共现",
    "coverage": "代表论文",
    "stability": "稳定性",
}


def recommend_directions(
    trend_report: TrendReport,
    keyword_graph: nx.Graph,
    citation_graph: nx.DiGraph,
    papers: list[Paper],
    *,
    top_per_type: int = 2,
    related_limit: int = 5,
) -> list[DirectionRecommendation]:
    """Return deterministic direction clues, never claims of research gaps."""
    return list(
        _prepare_directions(
            trend_report,
            keyword_graph,
            citation_graph,
            papers,
            top_per_type,
            related_limit,
        ).directions
    )


def explain_direction_readiness(
    trend_report: TrendReport,
    keyword_graph: nx.Graph,
    citation_graph: nx.DiGraph,
    papers: list[Paper],
    *,
    top_per_type: int = 2,
    related_limit: int = 5,
) -> list[str]:
    """Explain why direction cards were generated or withheld."""
    return list(
        _prepare_directions(
            trend_report,
            keyword_graph,
            citation_graph,
            papers,
            top_per_type,
            related_limit,
        ).messages
    )


def _prepare_directions(
    trend_report: Any,
    keyword_graph: Any,
    citation_graph: Any,
    papers: Any,
    top_per_type: Any,
    related_limit: Any,
) -> _PreparedDirections:
    messages: list[str] = []
    critical_error = False

    if not _is_positive_int(top_per_type):
        messages.append(
            "每类方向数量无法解析：top_per_type 必须是正整数。"
        )
        critical_error = True
    if not _is_positive_int(related_limit):
        messages.append(
            "相关论文数量无法解析：related_limit 必须是正整数。"
        )
        critical_error = True
    if not isinstance(trend_report, TrendReport):
        messages.append(
            "趋势报告无法解析：trend_report 必须是 TrendReport。"
        )
        critical_error = True
    if (
        not isinstance(keyword_graph, nx.Graph)
        or keyword_graph.is_directed()
    ):
        messages.append(
            "关键词图无法解析：keyword_graph 必须是无向 NetworkX Graph。"
        )
        critical_error = True
    if not isinstance(citation_graph, nx.DiGraph):
        messages.append(
            "引用图无法解析：citation_graph 必须是 NetworkX DiGraph；"
            "空 DiGraph 可表示无引用数据。"
        )
        critical_error = True
    if not isinstance(papers, list) or any(
        not isinstance(paper, Paper) for paper in papers
    ):
        messages.append(
            "论文数据无法解析：papers 必须是 Paper 列表。"
        )
        critical_error = True

    if critical_error:
        return _PreparedDirections((), tuple(_deduplicate_messages(messages)))

    paper_index = _build_paper_index(papers)
    if len(paper_index) < 3:
        messages.append(
            "论文数据不足：至少需要 3 篇具有有效 paper_id 的去重论文，"
            f"当前为 {len(paper_index)} 篇。"
        )

    known_years = {
        paper_id: year
        for paper_id, paper in paper_index.items()
        if (year := _coerce_year(paper.year)) is not None
    }
    if len(known_years) < 2 or len(set(known_years.values())) < 2:
        messages.append(
            "年份数据不足：至少需要 2 篇具有有效年份的论文且覆盖至少 "
            f"2 个年份，当前有 {len(known_years)} 篇、"
            f"{len(set(known_years.values()))} 个年份。"
        )

    if keyword_graph.number_of_nodes() == 0:
        messages.append(
            "关键词图不可用：图为空，无法提供共现或中心性依据。"
        )

    allowed_years = set(known_years.values())
    trend_terms, rejected_trends = _build_trend_terms(
        trend_report,
        allowed_years,
    )
    if rejected_trends:
        messages.append(
            "趋势数据不可解释："
            f"{rejected_trends} 个关键词的观测年份或增长率与当前论文不一致，"
            "已排除。"
        )
    graph_terms = _build_graph_terms(keyword_graph, paper_index)
    if keyword_graph.number_of_nodes() > 0 and not graph_terms:
        messages.append(
            "关键词图不可用：图节点缺少可解释的关键词 term。"
        )

    citation_support = _build_citation_support(
        paper_index,
        citation_graph,
    )
    candidates = _build_candidates(
        trend_terms,
        graph_terms,
        paper_index,
        citation_support,
    )
    edges = _build_term_edges(keyword_graph, graph_terms)

    fundamental_ready = (
        len(paper_index) >= 3
        and len(known_years) >= 2
        and len(set(known_years.values())) >= 2
        and bool(candidates)
    )
    if not fundamental_ready:
        if candidates:
            messages.append(
                "方向生成被阻止：论文数量、年份覆盖或关键词图证据不足。"
            )
        else:
            messages.append(
                "可解释候选不足：没有关键词同时具备趋势、关键词图节点"
                "和当前结果集内的代表论文。"
            )
        if citation_graph.number_of_nodes() == 0:
            messages.append(
                "引用图为空：引用信号按论文被引元数据或 0 计算。"
            )
        return _PreparedDirections(
            (),
            tuple(_deduplicate_messages(messages)),
        )

    data = _DirectionData(
        paper_index=paper_index,
        candidates=candidates,
        edges=edges,
        citation_graph=citation_graph,
        max_frequency=max(
            candidate.total_frequency
            for candidate in candidates.values()
        ),
        max_centrality=max(
            candidate.centrality
            for candidate in candidates.values()
        ),
        max_citation=max(
            candidate.citation_support
            for candidate in candidates.values()
        ),
        max_cooccurrence=max(
            (edge.support for edge in edges),
            default=0,
        ),
        max_year=max(known_years.values(), default=None),
    )
    directions = _generate_directions(
        data,
        int(top_per_type),
        int(related_limit),
    )

    if citation_graph.number_of_nodes() == 0:
        messages.append(
            "引用图为空：引用信号按论文被引元数据或 0 计算。"
        )
    generated_types = {
        direction.direction_type for direction in directions
    }
    for direction_type, label in (
        ("emerging", "新兴方向"),
        ("bridging", "交叉方向"),
        ("foundational", "基础方向"),
    ):
        if direction_type not in generated_types:
            messages.append(
                f"{label}数据不足：没有同时满足该类趋势、图、引用或"
                "代表论文条件的候选。"
            )
    if directions:
        messages.append(
            "已生成 "
            f"{sum(item.direction_type == 'emerging' for item in directions)} "
            "个新兴方向、"
            f"{sum(item.direction_type == 'bridging' for item in directions)} "
            "个交叉方向和"
            f"{sum(item.direction_type == 'foundational' for item in directions)} "
            "个基础方向；均只作为候选阅读线索。"
        )
    else:
        messages.append(
            "方向卡片为空：当前数据没有形成可解释的候选方向。"
        )
    return _PreparedDirections(
        tuple(directions),
        tuple(_deduplicate_messages(messages)),
    )


def _generate_directions(
    data: _DirectionData,
    top_per_type: int,
    related_limit: int,
) -> list[DirectionRecommendation]:
    directions: list[DirectionRecommendation] = []
    directions.extend(
        _build_emerging_directions(data, top_per_type, related_limit)
    )
    directions.extend(
        _build_bridging_directions(data, top_per_type, related_limit)
    )
    directions.extend(
        _build_foundational_directions(
            data,
            top_per_type,
            related_limit,
        )
    )
    return directions


def _build_emerging_directions(
    data: _DirectionData,
    top_per_type: int,
    related_limit: int,
) -> list[DirectionRecommendation]:
    pool = sorted(
        (
            candidate
            for candidate in data.candidates.values()
            if candidate.category in {"emerging", "rising"}
        ),
        key=lambda candidate: (
            -candidate.growth_signal,
            -candidate.centrality,
            -candidate.total_frequency,
            -candidate.citation_support,
            _stable_key(candidate.term),
        ),
    )
    edges_by_term = _edges_by_term(data.edges)
    selected: list[DirectionRecommendation] = []
    seen: set[tuple[str, ...]] = set()
    for anchor in pool:
        partner = _best_partner(
            anchor,
            data.candidates,
            edges_by_term,
            preferred_categories={"emerging", "rising"},
        )
        terms = tuple(sorted((anchor.term, partner.term), key=_stable_key)) if partner else (anchor.term,)
        if terms in seen:
            continue
        seen.add(terms)
        direction = _make_direction(
            "emerging",
            terms,
            _find_edge(data.edges, *terms) if len(terms) == 2 else None,
            data,
            related_limit,
        )
        if direction is not None:
            selected.append(direction)
        if len(selected) >= top_per_type:
            break
    return selected


def _build_bridging_directions(
    data: _DirectionData,
    top_per_type: int,
    related_limit: int,
) -> list[DirectionRecommendation]:
    if not data.edges:
        return []
    centrality_floor = data.max_centrality * 0.60
    eligible = [
        edge
        for edge in data.edges
        if edge.left in data.candidates
        and edge.right in data.candidates
        and data.candidates[edge.left].centrality >= centrality_floor
        and data.candidates[edge.right].centrality >= centrality_floor
    ]
    eligible.sort(
        key=lambda edge: (
            -min(
                data.candidates[edge.left].centrality,
                data.candidates[edge.right].centrality,
            ),
            -(
                data.candidates[edge.left].centrality
                + data.candidates[edge.right].centrality
            ),
            -edge.support,
            _stable_key(edge.left),
            _stable_key(edge.right),
        )
    )
    selected: list[DirectionRecommendation] = []
    for edge in eligible:
        direction = _make_direction(
            "bridging",
            (edge.left, edge.right),
            edge,
            data,
            related_limit,
        )
        if direction is not None:
            selected.append(direction)
        if len(selected) >= top_per_type:
            break
    return selected


def _build_foundational_directions(
    data: _DirectionData,
    top_per_type: int,
    related_limit: int,
) -> list[DirectionRecommendation]:
    pool = sorted(
        (
            candidate
            for candidate in data.candidates.values()
            if candidate.category == "stable"
        ),
        key=lambda candidate: (
            -candidate.total_frequency,
            -candidate.centrality,
            -candidate.citation_support,
            _stable_key(candidate.term),
        ),
    )
    edges_by_term = _edges_by_term(data.edges)
    selected: list[DirectionRecommendation] = []
    seen: set[tuple[str, ...]] = set()
    for anchor in pool:
        partner = _best_partner(
            anchor,
            data.candidates,
            edges_by_term,
            preferred_categories={"stable"},
        )
        terms = tuple(sorted((anchor.term, partner.term), key=_stable_key)) if partner else (anchor.term,)
        if terms in seen:
            continue
        seen.add(terms)
        direction = _make_direction(
            "foundational",
            terms,
            _find_edge(data.edges, *terms) if len(terms) == 2 else None,
            data,
            related_limit,
        )
        if direction is not None:
            selected.append(direction)
        if len(selected) >= top_per_type:
            break
    return selected


def _best_partner(
    anchor: _Candidate,
    candidates: dict[str, _Candidate],
    edges_by_term: dict[str, tuple[_TermEdge, ...]],
    *,
    preferred_categories: set[str],
) -> _Candidate | None:
    partners = [
        (
            edge,
            candidates[edge.right if edge.left == anchor.term else edge.left],
        )
        for edge in edges_by_term.get(anchor.term, ())
        if (
            edge.right if edge.left == anchor.term else edge.left
        ) in candidates
    ]
    if not partners:
        return None
    partners.sort(
        key=lambda item: (
            0 if item[1].category in preferred_categories else 1,
            -item[0].support,
            -item[1].growth_signal,
            -item[1].centrality,
            -item[1].total_frequency,
            _stable_key(item[1].term),
        )
    )
    return partners[0][1]


def _make_direction(
    direction_type: DirectionType,
    keywords: tuple[str, ...],
    edge: _TermEdge | None,
    data: _DirectionData,
    related_limit: int,
) -> DirectionRecommendation | None:
    ordered_keywords = tuple(sorted(set(keywords), key=_stable_key))
    candidates = [
        data.candidates[term]
        for term in ordered_keywords
        if term in data.candidates
    ]
    if not candidates:
        return None

    paper_ids: set[str] = set()
    for candidate in candidates:
        paper_ids.update(candidate.paper_ids)
    if edge is not None:
        paper_ids.update(edge.paper_ids)
    paper_ids.intersection_update(data.paper_index)
    representative_ids = tuple(
        sorted(
            paper_ids,
            key=lambda paper_id: _representative_sort_key(
                data.paper_index[paper_id],
                _paper_citation_support(
                    data.paper_index[paper_id],
                    data.citation_graph,
                ),
                paper_id,
            ),
        )[:3]
    )
    if not representative_ids:
        return None

    citation_support = max(
        _paper_citation_support(
            data.paper_index[paper_id],
            data.citation_graph,
        )
        for paper_id in representative_ids
    )
    citation_edge_support = _citation_edge_support(
        data.citation_graph,
        set(data.paper_index),
        set(representative_ids),
    )
    components = {
        "growth": _average(
            candidate.growth_signal for candidate in candidates
        ),
        "frequency": _average(
            _normalize(candidate.total_frequency, data.max_frequency)
            for candidate in candidates
        ),
        "centrality": _average(
            _normalize(candidate.centrality, data.max_centrality)
            for candidate in candidates
        ),
        "citation": _normalize(citation_support, data.max_citation),
        "cooccurrence": _normalize(
            edge.support if edge is not None else 0,
            data.max_cooccurrence,
        ),
        "coverage": min(1.0, len(representative_ids) / 3.0),
        "stability": _average(
            _stability_signal(candidate.growth_rate)
            for candidate in candidates
        ),
    }
    weights = dict(_DIRECTION_WEIGHTS[direction_type])
    components = {
        key: round(min(1.0, max(0.0, components[key])), 6)
        for key in weights
    }
    confidence = round(
        min(
            1.0,
            max(
                0.0,
                sum(
                    components[key] * weights[key]
                    for key in weights
                ),
            ),
        ),
        6,
    )

    keyword_evidence = tuple(
        DirectionKeywordEvidence(
            term=candidate.term,
            trend_category=candidate.category,
            frequency_by_year=dict(candidate.frequency_by_year),
            growth_rate=candidate.growth_rate,
            degree=candidate.degree,
            degree_centrality=candidate.centrality,
            citation_support=candidate.citation_support,
            paper_count=len(candidate.paper_ids),
        )
        for candidate in candidates
    )
    related_papers, related_note = _recommend_related_papers(
        ordered_keywords,
        representative_ids,
        data,
        related_limit,
    )
    data_gaps = _direction_data_gaps(
        direction_type,
        data,
        representative_ids,
        related_papers,
    )
    summary = _evidence_summary(
        direction_type,
        keyword_evidence,
        edge,
        citation_support,
        citation_edge_support,
    )
    breakdown = " + ".join(
        f"{_COMPONENT_LABELS[key]} {components[key]:.3f}×{weights[key]:.2f}"
        for key in weights
    )
    generated_title = _direction_title(
        direction_type,
        ordered_keywords,
    )
    reason = (
        f"{summary}；线索强度={confidence:.3f}，由 {breakdown} 组合。"
        "该结果基于当前检索样本，仅作为可阅读候选方向线索，"
        "不是对未研究领域的判断，也不替代全文阅读与领域判断。"
    )
    evidence = {
        "keyword_evidence": [
            _serialize_keyword_evidence(item)
            for item in keyword_evidence
        ],
        "cooccurrence_support": edge.support if edge is not None else 0,
        "cooccurrence_pairs": (
            [
                {
                    "source": edge.left,
                    "target": edge.right,
                    "support": edge.support,
                    "paper_count": len(edge.paper_ids),
                }
            ]
            if edge is not None
            else []
        ),
        "citation_support": citation_support,
        "citation_edge_support": citation_edge_support,
        "signal_components": components,
        "signal_weights": weights,
        "summary": summary,
    }
    return DirectionRecommendation(
        direction_id=(
            f"{direction_type}:"
            + "+".join(ordered_keywords)
        ),
        title=generated_title,
        direction_type=direction_type,
        keywords=ordered_keywords,
        evidence=evidence,
        reason=reason,
        representative_paper_ids=representative_ids,
        related_papers=related_papers,
        confidence=confidence,
        data_gaps=data_gaps,
        related_paper_note=related_note,
    )


def _direction_title(
    direction_type: DirectionType,
    keywords: tuple[str, ...],
) -> str:
    joined = " × ".join(keywords)
    if direction_type == "emerging":
        if len(keywords) == 1:
            return f"{joined}：新兴方向线索"
        return f"{joined}：新兴交叉线索"
    if direction_type == "bridging":
        return f"{joined}：跨主题连接"
    if len(keywords) == 1:
        return f"{joined}：基础支撑方向"
    return f"{joined}：基础支撑方向"


def _evidence_summary(
    direction_type: DirectionType,
    keyword_evidence: tuple[DirectionKeywordEvidence, ...],
    edge: _TermEdge | None,
    citation_support: int,
    citation_edge_support: int,
) -> str:
    frequencies = "；".join(
        f"{item.term} "
        + ",".join(
            f"{year}:{count}"
            for year, count in sorted(item.frequency_by_year.items())
        )
        for item in keyword_evidence
    )
    centralities = "、".join(
        f"{item.term}={item.degree_centrality:.3f}"
        for item in keyword_evidence
    )
    if direction_type == "emerging":
        lead = "增长趋势与关键词覆盖"
    elif direction_type == "bridging":
        lead = (
            f"两词共现 {edge.support} 篇"
            if edge is not None
            else "跨关键词连接"
        )
    else:
        lead = "稳定频次、中心性与引用覆盖"
    return (
        f"{lead}；频次 {frequencies}；中心性 {centralities}；"
        f"论文被引或图入度支持={citation_support}，"
        f"代表论文间引用边={citation_edge_support}"
    )


def _direction_data_gaps(
    direction_type: DirectionType,
    data: _DirectionData,
    representative_ids: tuple[str, ...],
    related_papers: tuple[RelatedPaperRecommendation, ...],
) -> tuple[str, ...]:
    gaps: list[str] = []
    if data.citation_graph.number_of_nodes() == 0:
        gaps.append(
            "引用图为空：引用信号按论文被引元数据或 0 计算，"
            "不能据此判断研究影响。"
        )
    missing_years = sum(
        _coerce_year(data.paper_index[paper_id].year) is None
        for paper_id in representative_ids
    )
    if missing_years:
        gaps.append(
            f"代表论文中有 {missing_years} 篇缺少有效年份。"
        )
    missing_dois = sum(
        _canonical_doi(data.paper_index[paper_id].doi) is None
        for paper_id in representative_ids
    )
    if missing_dois:
        gaps.append(
            f"代表论文中有 {missing_dois} 篇缺少 DOI，阅读入口需人工核查。"
        )
    if not related_papers:
        gaps.append(
            "除代表论文外，当前结果集没有形成可解释的相关论文推荐。"
        )
    if direction_type == "bridging":
        gaps.append(
            "交叉方向只说明当前样本中的共现与中心性线索，"
            "不代表两个主题在全部文献中必然连通。"
        )
    else:
        gaps.append(
            "当前结果未覆盖全文质量、研究设计差异和反例文献。"
        )
    return tuple(_deduplicate_messages(gaps))


def _recommend_related_papers(
    direction_keywords: tuple[str, ...],
    representative_ids: tuple[str, ...],
    data: _DirectionData,
    limit: int,
) -> tuple[tuple[RelatedPaperRecommendation, ...], str]:
    representative_set = set(representative_ids)
    representative_dois = {
        doi
        for paper_id in representative_ids
        if (
            doi := _canonical_doi(
                data.paper_index[paper_id].doi
            )
        )
        is not None
    }
    representative_aliases = {
        paper_id
        for paper_id in representative_ids
        for paper_id in (
            paper_id,
            *data.paper_index[paper_id].merged_paper_ids,
        )
    }
    unique_candidates = _deduplicate_related_candidates(data.paper_index)
    direction_terms = set(direction_keywords)
    neighbors = _neighbor_terms(data.edges)
    max_citation = max(
        (
            _paper_citation_support(
                paper,
                data.citation_graph,
            )
            for paper in unique_candidates
        ),
        default=0,
    )
    scored: list[tuple[float, RelatedPaperRecommendation]] = []
    for paper in unique_candidates:
        if paper.paper_id in representative_set:
            continue
        if set(paper.merged_paper_ids).intersection(representative_aliases):
            continue
        paper_doi = _canonical_doi(paper.doi)
        if paper_doi is not None and paper_doi in representative_dois:
            continue

        paper_terms = _paper_terms(paper)
        matched_terms = sorted(
            paper_terms.intersection(direction_terms),
            key=_stable_key,
        )
        adjacency_pairs: list[tuple[str, str]] = []
        for paper_term in sorted(paper_terms, key=_stable_key):
            for direction_term in sorted(direction_terms, key=_stable_key):
                if paper_term == direction_term:
                    continue
                if paper_term in neighbors.get(direction_term, set()):
                    adjacency_pairs.append((paper_term, direction_term))
        direct_links = _direct_citation_links(
            data.citation_graph,
            paper.paper_id,
            representative_set,
        )
        if not matched_terms and not adjacency_pairs and not direct_links:
            continue

        overlap_signal = min(
            1.0,
            len(matched_terms) / max(1, len(direction_terms)),
        )
        adjacency_signal = min(
            1.0,
            len(adjacency_pairs) / max(1, len(direction_terms)),
        )
        citation_support = _paper_citation_support(
            paper,
            data.citation_graph,
        )
        citation_signal = _normalize(citation_support, max_citation)
        year_recency = _year_recency(paper.year, data.max_year)
        metadata_signal = _metadata_completeness(paper)
        score = round(
            0.38 * overlap_signal
            + 0.22 * adjacency_signal
            + 0.16 * citation_signal
            + 0.12 * year_recency
            + 0.12 * metadata_signal,
            6,
        )
        evidence = {
            "keyword_overlap": round(overlap_signal, 6),
            "keyword_matches": matched_terms,
            "graph_adjacency": round(adjacency_signal, 6),
            "adjacent_terms": [
                f"{paper_term}->{direction_term}"
                for paper_term, direction_term in adjacency_pairs
            ],
            "citation_support": citation_support,
            "direct_citation_links": direct_links,
            "year_recency": round(year_recency, 6),
            "metadata_completeness": round(metadata_signal, 6),
        }
        reason = _related_reason(
            matched_terms,
            adjacency_pairs,
            direct_links,
            citation_support,
            paper.year,
            paper,
        )
        recommendation = RelatedPaperRecommendation(
            paper_id=paper.paper_id,
            title=str(paper.title or "").strip() or paper.paper_id,
            doi=paper.doi,
            year=_coerce_year(paper.year),
            source=tuple(_normalized_sources(paper.source)),
            score=score,
            match_reason=reason,
            evidence=evidence,
        )
        scored.append((score, recommendation))

    scored.sort(
        key=lambda item: (
            -item[1].score,
            -len(item[1].evidence["keyword_matches"]),
            -float(item[1].evidence["graph_adjacency"]),
            -int(item[1].evidence["citation_support"]),
            -(
                item[1].year
                if item[1].year is not None
                else -1
            ),
            -float(item[1].evidence["metadata_completeness"]),
            item[1].paper_id.casefold(),
            item[1].paper_id,
        )
    )
    selected = tuple(
        recommendation
        for _score, recommendation in scored[:limit]
    )
    if not selected:
        note = (
            "当前结果集除代表论文外没有可解释的匹配论文；"
            "返回空列表，不填充无依据推荐。"
        )
    else:
        note = (
            "按方向关键词重叠、关键词图邻接、引用支持、年份和"
            "元数据完整度稳定排序；已排除代表论文、重复 paper_id "
            f"和重复 DOI，显示前 {len(selected)} 篇。"
        )
    return selected, note


def _related_reason(
    matched_terms: list[str],
    adjacency_pairs: list[tuple[str, str]],
    direct_links: int,
    citation_support: int,
    year: Any,
    paper: Paper,
) -> str:
    parts: list[str] = []
    if matched_terms:
        parts.append("关键词命中：" + "、".join(matched_terms))
    if adjacency_pairs:
        parts.append(
            "关键词图邻接："
            + "、".join(
                f"{left}→{right}"
                for left, right in adjacency_pairs[:3]
            )
        )
    if direct_links:
        parts.append(f"直接引用代表论文 {direct_links} 条")
    parts.append(f"引用支持 {citation_support}")
    normalized_year = _coerce_year(year)
    if normalized_year is not None:
        parts.append(f"{normalized_year} 年")
    parts.append(
        f"元数据完整 {round(_metadata_completeness(paper) * 6)}/6"
    )
    return "；".join(parts) + "。"


def _deduplicate_related_candidates(
    paper_index: dict[str, Paper],
) -> list[Paper]:
    selected: dict[str, Paper] = {}
    for paper in sorted(
        paper_index.values(),
        key=lambda item: (
            item.paper_id.casefold(),
            item.paper_id,
        ),
    ):
        key = _canonical_doi(paper.doi) or f"id:{paper.paper_id}"
        existing = selected.get(key)
        if existing is None or _related_duplicate_rank(
            paper
        ) > _related_duplicate_rank(existing):
            selected[key] = paper
    return [
        selected[key]
        for key in sorted(
            selected,
            key=lambda value: (
                value.casefold(),
                value,
            ),
        )
    ]


def _related_duplicate_rank(
    paper: Paper,
) -> tuple[int, int, int, str]:
    year = _coerce_year(paper.year)
    return (
        round(_metadata_completeness(paper) * 6),
        _coerce_non_negative_int(paper.citation_count),
        0 if year is not None else 1,
        paper.paper_id,
    )


def _build_trend_terms(
    trend_report: TrendReport,
    allowed_years: set[int],
) -> tuple[dict[str, _TrendTerm], int]:
    raw_frequency = getattr(
        trend_report,
        "keyword_frequency_by_year",
        {},
    )
    if not isinstance(raw_frequency, Mapping):
        raw_frequency = {}
    frequencies: dict[str, dict[int, int]] = {}
    for raw_term, raw_values in raw_frequency.items():
        term = _normalize_term(raw_term)
        if term is None or not isinstance(raw_values, Mapping):
            continue
        normalized = _normalize_frequency(raw_values)
        existing = frequencies.get(term)
        if existing is None or _frequency_rank(
            normalized
        ) > _frequency_rank(existing):
            frequencies[term] = normalized

    raw_growth = getattr(trend_report, "growth_rates", {})
    if not isinstance(raw_growth, Mapping):
        raw_growth = {}
    growth = {
        term: _coerce_growth(raw_growth.get(raw_term))
        for raw_term in raw_growth
        if (term := _normalize_term(raw_term)) is not None
    }
    categories: dict[str, str] = {}
    for attribute, category in (
        ("emerging_keywords", "emerging"),
        ("rising_keywords", "rising"),
        ("declining_keywords", "declining"),
        ("stable_keywords", "stable"),
    ):
        values = getattr(trend_report, attribute, [])
        if not isinstance(values, (list, tuple, set, frozenset)):
            continue
        for value in values:
            term = _normalize_term(value)
            if term is not None:
                categories.setdefault(term, category)

    thresholds = getattr(trend_report, "thresholds", None)
    stable_band = _coerce_stable_band(
        getattr(thresholds, "stable_band", 0.10)
    )
    records: dict[str, _TrendTerm] = {}
    rejected = 0
    for term in sorted(frequencies):
        frequency = frequencies[term]
        if (
            len(frequency) < 2
            or not set(frequency).issubset(allowed_years)
        ):
            rejected += 1
            continue
        growth_rate = growth.get(term)
        if (
            growth_rate is None
            and calculate_growth_rate(frequency) is not None
        ):
            growth_rate = calculate_growth_rate(frequency)
        category = categories.get(term)
        if category is None:
            if growth_rate is None:
                category = "insufficient"
            elif growth_rate > stable_band:
                category = "rising"
            elif growth_rate < -stable_band:
                category = "declining"
            else:
                category = "stable"
        records[term] = _TrendTerm(
            term=term,
            category=category,
            frequency_by_year=frequency,
            growth_rate=growth_rate,
            total_frequency=sum(frequency.values()),
        )
    return records, rejected


def _build_graph_terms(
    graph: nx.Graph,
    paper_index: dict[str, Paper],
) -> dict[str, _GraphTerm]:
    metrics = compute_graph_metrics(graph)
    nodes_by_term: dict[str, list[Any]] = defaultdict(list)
    for node, attributes in graph.nodes(data=True):
        term = _normalize_term(attributes.get("term", node))
        if term is not None:
            nodes_by_term[term].append(node)

    records: dict[str, _GraphTerm] = {}
    for term, nodes in sorted(
        nodes_by_term.items(),
        key=lambda item: _stable_key(item[0]),
    ):
        paper_ids: set[str] = set()
        degree = 0
        centrality = 0.0
        for node in sorted(nodes, key=_node_stable_key):
            attributes = graph.nodes[node]
            if "paper_ids" in attributes:
                paper_ids.update(
                    _normalize_ids(attributes.get("paper_ids"))
                )
            else:
                paper_ids.update(
                    paper_id
                    for paper_id, paper in paper_index.items()
                    if term in _paper_terms(paper)
                )
            degree = max(degree, _coerce_non_negative_int(graph.degree(node)))
            centrality = max(
                centrality,
                _finite_non_negative(
                    metrics.degree_centrality.get(node, 0.0)
                ),
            )
        paper_ids.intersection_update(paper_index)
        if paper_ids:
            records[term] = _GraphTerm(
                term=term,
                paper_ids=frozenset(paper_ids),
                degree=degree,
                centrality=centrality,
            )
    return records


def _build_term_edges(
    graph: nx.Graph,
    graph_terms: dict[str, _GraphTerm],
) -> tuple[_TermEdge, ...]:
    merged: dict[tuple[str, str], tuple[int, set[str]]] = {}
    for source, target, attributes in graph.edges(data=True):
        left = _normalize_term(
            graph.nodes[source].get("term", source)
        )
        right = _normalize_term(
            graph.nodes[target].get("term", target)
        )
        if (
            left is None
            or right is None
            or left == right
            or left not in graph_terms
            or right not in graph_terms
        ):
            continue
        pair = tuple(sorted((left, right), key=_stable_key))
        paper_ids = _normalize_ids(attributes.get("paper_ids"))
        support = _coerce_positive_int(attributes.get("weight"))
        if support is None:
            support = len(paper_ids)
        support = max(1, support)
        existing = merged.get(pair)
        if existing is None:
            merged[pair] = (support, paper_ids)
        else:
            current_support, current_paper_ids = existing
            merged[pair] = (
                max(current_support, support),
                current_paper_ids | paper_ids,
            )
    return tuple(
        _TermEdge(
            left=pair[0],
            right=pair[1],
            support=values[0],
            paper_ids=frozenset(values[1]),
        )
        for pair, values in sorted(
            merged.items(),
            key=lambda item: (
                _stable_key(item[0][0]),
                _stable_key(item[0][1]),
            ),
        )
    )


def _build_candidates(
    trend_terms: dict[str, _TrendTerm],
    graph_terms: dict[str, _GraphTerm],
    paper_index: dict[str, Paper],
    citation_support: dict[str, int],
) -> dict[str, _Candidate]:
    candidates: dict[str, _Candidate] = {}
    for term in sorted(set(trend_terms) & set(graph_terms)):
        trend = trend_terms[term]
        graph = graph_terms[term]
        if trend.category == "declining":
            continue
        paper_ids = graph.paper_ids.intersection(paper_index)
        if not paper_ids:
            continue
        candidates[term] = _Candidate(
            term=term,
            category=trend.category,
            frequency_by_year=dict(trend.frequency_by_year),
            growth_rate=trend.growth_rate,
            total_frequency=trend.total_frequency,
            growth_signal=_growth_signal(
                trend.category,
                trend.growth_rate,
            ),
            degree=graph.degree,
            centrality=graph.centrality,
            citation_support=max(
                citation_support.get(paper_id, 0)
                for paper_id in paper_ids
            ),
            paper_ids=frozenset(paper_ids),
        )
    return candidates


def _build_citation_support(
    paper_index: dict[str, Paper],
    citation_graph: nx.DiGraph,
) -> dict[str, int]:
    support: dict[str, int] = {}
    for paper_id, paper in paper_index.items():
        in_degree = (
            _coerce_non_negative_int(citation_graph.in_degree(paper_id))
            if paper_id in citation_graph
            else 0
        )
        support[paper_id] = max(
            _coerce_non_negative_int(paper.citation_count),
            in_degree,
        )
    return support


def _paper_citation_support(
    paper: Paper,
    citation_graph: nx.DiGraph,
) -> int:
    degree = 0
    if paper.paper_id in citation_graph:
        degree = max(
            _coerce_non_negative_int(
                citation_graph.in_degree(paper.paper_id)
            ),
            _coerce_non_negative_int(
                citation_graph.out_degree(paper.paper_id)
            ),
        )
    return max(
        _coerce_non_negative_int(paper.citation_count),
        degree,
    )


def _citation_edge_support(
    graph: nx.DiGraph,
    paper_ids: set[str],
    representative_ids: set[str],
) -> int:
    return sum(
        source in paper_ids
        and target in paper_ids
        and (
            source in representative_ids
            or target in representative_ids
        )
        for source, target in graph.edges
    )


def _direct_citation_links(
    graph: nx.DiGraph,
    paper_id: str,
    representative_ids: set[str],
) -> int:
    return sum(
        bool(graph.has_edge(left, right) or graph.has_edge(right, left))
        for left in sorted(representative_ids, key=_stable_key)
        for right in (paper_id,)
    )


def _build_paper_index(papers: list[Paper]) -> dict[str, Paper]:
    records: dict[str, Paper] = {}
    for paper in papers:
        paper_id = _clean_id(paper.paper_id)
        if paper_id is None:
            continue
        existing = records.get(paper_id)
        if existing is None or _paper_quality(paper) > _paper_quality(
            existing
        ):
            records[paper_id] = paper
    return {
        paper_id: records[paper_id]
        for paper_id in sorted(records, key=_stable_key)
    }


def _paper_quality(
    paper: Paper,
) -> tuple[int, int, int, str, str]:
    year = _coerce_year(paper.year)
    return (
        round(_metadata_completeness(paper) * 6),
        _coerce_non_negative_int(paper.citation_count),
        0 if year is not None else 1,
        str(paper.title).casefold(),
        paper.paper_id,
    )


def _representative_sort_key(
    paper: Paper,
    citation_support: int,
    paper_id: str,
) -> tuple[int, int, int, int, str, str]:
    year = _coerce_year(paper.year)
    return (
        0 if year is not None else 1,
        -citation_support,
        -_coerce_non_negative_int(paper.citation_count),
        -(year if year is not None else 0),
        paper_id.casefold(),
        paper_id,
    )


def _paper_terms(paper: Paper) -> set[str]:
    keywords = getattr(paper, "keywords", [])
    if not isinstance(keywords, (list, tuple, set, frozenset)):
        return set()
    return {
        term
        for raw_term in keywords
        if (term := _normalize_term(raw_term)) is not None
    }


def _normalized_sources(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    return sorted(
        {
            str(source).strip()
            for source in value
            if isinstance(source, str) and source.strip()
        },
        key=_stable_key,
    )


def _metadata_completeness(paper: Paper) -> float:
    provided = paper.metadata_completeness
    if isinstance(provided, Mapping):
        values = [
            bool(provided.get(key))
            for key in (
                "authors",
                "abstract",
                "doi",
                "venue",
                "year",
                "keywords",
            )
        ]
        return sum(values) / len(values)
    values = (
        bool(paper.authors),
        bool(paper.abstract and paper.abstract.strip()),
        bool(paper.doi and paper.doi.strip()),
        bool(paper.venue and paper.venue.strip()),
        _coerce_year(paper.year) is not None,
        bool(paper.keywords),
    )
    return sum(values) / len(values)


def _year_recency(value: Any, max_year: int | None) -> float:
    year = _coerce_year(value)
    if year is None or max_year is None:
        return 0.0
    distance = max(0, max_year - year)
    return max(0.0, 1.0 - min(distance, 5) / 5.0)


def _growth_signal(
    category: str,
    growth_rate: float | None,
) -> float:
    if category == "emerging" and growth_rate is None:
        return 1.0
    if growth_rate is None:
        return 0.0
    return min(1.0, max(0.0, growth_rate))


def _stability_signal(growth_rate: float | None) -> float:
    if growth_rate is None:
        return 0.5
    return max(0.0, 1.0 - min(abs(growth_rate), 1.0))


def _normalize(value: float, maximum: float) -> float:
    if not math.isfinite(float(value)) or maximum <= 0:
        return 0.0
    return min(1.0, max(0.0, float(value) / float(maximum)))


def _average(values: Any) -> float:
    items = list(values)
    return sum(items) / len(items) if items else 0.0


def _edges_by_term(
    edges: tuple[_TermEdge, ...],
) -> dict[str, tuple[_TermEdge, ...]]:
    grouped: dict[str, list[_TermEdge]] = defaultdict(list)
    for edge in edges:
        grouped[edge.left].append(edge)
        grouped[edge.right].append(edge)
    return {
        term: tuple(
            sorted(
                items,
                key=lambda edge: (
                    -edge.support,
                    _stable_key(edge.left),
                    _stable_key(edge.right),
                ),
            )
        )
        for term, items in grouped.items()
    }


def _neighbor_terms(
    edges: tuple[_TermEdge, ...],
) -> dict[str, set[str]]:
    result: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        result[edge.left].add(edge.right)
        result[edge.right].add(edge.left)
    return result


def _find_edge(
    edges: tuple[_TermEdge, ...],
    *terms: str,
) -> _TermEdge | None:
    if len(terms) != 2:
        return None
    pair = tuple(sorted(terms, key=_stable_key))
    for edge in edges:
        if (edge.left, edge.right) == pair:
            return edge
    return None


def _serialize_keyword_evidence(
    evidence: DirectionKeywordEvidence,
) -> dict[str, Any]:
    return {
        "term": evidence.term,
        "trend_category": evidence.trend_category,
        "frequency_by_year": [
            {"year": year, "count": count}
            for year, count in sorted(
                evidence.frequency_by_year.items()
            )
        ],
        "growth_rate": evidence.growth_rate,
        "degree": evidence.degree,
        "degree_centrality": evidence.degree_centrality,
        "citation_support": evidence.citation_support,
        "paper_count": evidence.paper_count,
    }


def _normalize_frequency(
    values: Mapping[Any, Any],
) -> dict[int, int]:
    frequency: dict[int, int] = {}
    for raw_year, raw_count in values.items():
        year = _coerce_year(raw_year)
        count = _coerce_non_negative_count(raw_count)
        if year is not None and count is not None:
            frequency[year] = max(frequency.get(year, 0), count)
    return {
        year: frequency[year]
        for year in sorted(frequency)
    }


def _frequency_rank(
    values: dict[int, int],
) -> tuple[int, int, tuple[tuple[int, int], ...]]:
    return (
        len(values),
        sum(values.values()),
        tuple(sorted(values.items())),
    )


def _normalize_ids(values: Any) -> set[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set, frozenset)):
        return set()
    return {
        cleaned
        for value in values
        if (cleaned := _clean_id(value)) is not None
    }


def _normalize_term(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return normalize_keyword_term(value)
    except (TypeError, ValueError, AttributeError):
        return None


def _canonical_doi(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip().casefold()
    for prefix in (
        "https://doi.org/",
        "http://doi.org/",
        "http://dx.doi.org/",
        "https://dx.doi.org/",
        "doi:",
    ):
        if normalized.startswith(prefix):
            normalized = normalized[len(prefix) :]
            break
    return normalized or None


def _coerce_year(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 9999 else None
    if isinstance(value, float) and value.is_integer():
        return _coerce_year(int(value))
    if isinstance(value, str) and re.fullmatch(
        r"\d{4}",
        value.strip(),
    ):
        return _coerce_year(int(value.strip()))
    return None


def _coerce_non_negative_count(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float) and value.is_integer() and value >= 0:
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _coerce_non_negative_int(value: Any) -> int:
    count = _coerce_non_negative_count(value)
    return 0 if count is None else count


def _coerce_positive_int(value: Any) -> int | None:
    count = _coerce_non_negative_count(value)
    return count if count is not None and count > 0 else None


def _coerce_growth(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        growth = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return growth if math.isfinite(growth) else None


def _coerce_stable_band(value: Any) -> float:
    band = _coerce_growth(value)
    return band if band is not None and band >= 0 else 0.10


def _finite_non_negative(value: Any) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return numeric if math.isfinite(numeric) and numeric >= 0 else 0.0


def _clean_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _is_positive_int(value: Any) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
    )


def _node_stable_key(node: Any) -> tuple[str, str, str, str]:
    node_type = type(node)
    return (
        str(node).casefold(),
        str(node),
        f"{node_type.__module__}.{node_type.__qualname__}",
        repr(node),
    )


def _stable_key(value: str) -> tuple[str, str]:
    return (value.casefold(), value)


def _deduplicate_messages(messages: list[str]) -> list[str]:
    return list(dict.fromkeys(message for message in messages if message))
