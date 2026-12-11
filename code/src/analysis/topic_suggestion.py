"""Explainable topic clues derived from trends, graphs, and papers."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import math
import re
from typing import Any, Mapping

import networkx as nx

from src.analysis.graph_metrics import compute_graph_metrics
from src.analysis.keywords import (
    calculate_growth_rate,
    normalize_keyword_term,
)
from src.analysis.trends import TrendReport
from src.models import Paper


@dataclass(frozen=True)
class TopicSuggestion:
    """A deterministic topic clue with traceable supporting metrics."""

    title: str
    keywords: list[str]
    representative_paper_ids: list[str]
    trend_evidence: str
    reason: str
    confidence: float
    score_components: dict[str, float] = field(default_factory=dict)
    score_weights: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class _TrendRecord:
    term: str
    frequency_by_year: dict[int, int]
    growth_rate: float | None
    total_frequency: int
    comparison_window: tuple[int, int]
    is_emerging: bool = False


@dataclass(frozen=True)
class _GraphRecord:
    nodes: tuple[Any, ...]
    paper_ids: frozenset[str]
    centrality: float


@dataclass(frozen=True)
class _Candidate:
    term: str
    frequency_by_year: dict[int, int]
    growth_rate: float | None
    growth_signal: float
    total_frequency: int
    centrality: float
    citation_support: int
    representative_paper_ids: tuple[str, ...]
    comparison_window: tuple[int, int]
    is_emerging: bool = False


@dataclass(frozen=True)
class _PreparedInputs:
    candidates: tuple[_Candidate, ...]
    messages: tuple[str, ...]
    is_ready: bool = False


_SCORE_WEIGHTS = {
    "frequency": 0.35,
    "growth": 0.25,
    "centrality": 0.20,
    "citation": 0.20,
}


def recommend_topics(
    trend_report: TrendReport,
    keyword_graph: nx.Graph,
    citation_graph: nx.DiGraph,
    papers: list[Paper],
    top_n: int = 5,
) -> list[TopicSuggestion]:
    """Return ranked topic clues backed only by observed metrics.

    The result is a set of trend clues rather than a claim that the corpus
    contains an unexplored area. Missing or malformed data returns an empty
    list; :func:`explain_suggestion_readiness` describes the missing
    conditions.
    """
    prepared = _prepare_inputs(
        trend_report,
        keyword_graph,
        citation_graph,
        papers,
        top_n,
    )
    if not _valid_top_n(top_n) or not prepared.is_ready:
        return []

    candidates = prepared.candidates
    max_frequency = max(candidate.total_frequency for candidate in candidates)
    max_centrality = max(candidate.centrality for candidate in candidates)
    max_citations = max(candidate.citation_support for candidate in candidates)

    ranked: list[tuple[TopicSuggestion, _Candidate]] = []
    for candidate in candidates:
        frequency_signal = _normalize_signal(
            candidate.total_frequency,
            max_frequency,
        )
        growth_signal = candidate.growth_signal
        centrality_signal = _normalize_signal(
            candidate.centrality,
            max_centrality,
        )
        citation_signal = _normalize_signal(
            candidate.citation_support,
            max_citations,
        )
        score_components = {
            "frequency": frequency_signal,
            "growth": growth_signal,
            "centrality": centrality_signal,
            "citation": citation_signal,
        }
        score_weights = dict(_SCORE_WEIGHTS)
        confidence = round(
            min(
                1.0,
                max(
                    0.0,
                    sum(
                        score_components[name] * score_weights[name]
                        for name in score_weights
                    ),
                ),
            ),
            6,
        )
        evidence = "，".join(
            f"{year}:{count}"
            for year, count in sorted(
                candidate.frequency_by_year.items()
            )
        )
        representative_ids = "、".join(
            candidate.representative_paper_ids
        )
        window_text = (
            f"{candidate.comparison_window[0]}-"
            f"{candidate.comparison_window[1]}"
        )
        if candidate.is_emerging:
            trend_evidence = (
                f"关键词频次 {evidence}；比较窗口 {window_text}，"
                "零基期新兴，有限增长率不适用。"
            )
            growth_reason = (
                "零基期新兴信号=1.000（有限增长率不适用）"
            )
        else:
            trend_evidence = (
                f"关键词频次 {evidence}；比较窗口 {window_text}，"
                f"CAGR 为 {candidate.growth_rate:.2%}。"
            )
            growth_reason = (
                f"CAGR={candidate.growth_rate:.2%}"
            )
        suggestion = TopicSuggestion(
            title=f"{candidate.term} 相关选题线索",
            keywords=[candidate.term],
            representative_paper_ids=list(
                candidate.representative_paper_ids
            ),
            trend_evidence=trend_evidence,
            reason=(
                f"频次信号={frequency_signal:.3f}，"
                f"{growth_reason}，"
                f"图度中心性原值={candidate.centrality:.6f}"
                f"（信号={centrality_signal:.3f}），"
                f"引用支持={candidate.citation_support}；"
                f"代表论文（{representative_ids}）。"
                "线索强度=0.35×频次信号+0.25×增长率信号"
                "+0.20×中心性信号+0.20×引用信号，"
                f"当前为 {confidence:.3f}；该结果仅作为趋势线索，"
                "不替代人工文献判断。"
            ),
            confidence=confidence,
            score_components=score_components,
            score_weights=score_weights,
        )
        ranked.append((suggestion, candidate))

    ranked.sort(
        key=lambda item: (
            -item[0].confidence,
            -item[1].total_frequency,
            -(
                item[1].growth_rate
                if item[1].growth_rate is not None
                else -1.0
            ),
            -item[1].centrality,
            -item[1].citation_support,
            _stable_key(item[1].term),
        )
    )
    return [suggestion for suggestion, _candidate in ranked[:top_n]]


def explain_suggestion_readiness(
    trend_report: TrendReport,
    keyword_graph: nx.Graph,
    citation_graph: nx.DiGraph,
    papers: list[Paper],
    top_n: int = 5,
) -> list[str]:
    """Explain whether the inputs can support traceable topic clues."""
    return list(
        _prepare_inputs(
            trend_report,
            keyword_graph,
            citation_graph,
            papers,
            top_n,
        ).messages
    )


def _prepare_inputs(
    trend_report: Any,
    keyword_graph: Any,
    citation_graph: Any,
    papers: Any,
    top_n: Any,
) -> _PreparedInputs:
    messages: list[str] = []
    critical_error = False

    if not _valid_top_n(top_n):
        messages.append(
            f"top_n 无法解析：必须是正整数，当前为 {top_n!r}。"
        )

    if not isinstance(trend_report, TrendReport):
        messages.append(
            "趋势报告无法解析：trend_report 必须是 TrendReport。"
        )
        critical_error = True

    if not isinstance(keyword_graph, nx.Graph) or keyword_graph.is_directed():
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
        not isinstance(paper, Paper)
        for paper in papers
    ):
        messages.append(
            "论文数据无法解析：papers 必须是 Paper 列表。"
        )
        critical_error = True

    if critical_error:
        return _PreparedInputs((), tuple(_deduplicate_messages(messages)))

    paper_index = _build_paper_index(papers)
    known_years = {
        paper_id: year
        for paper_id, paper in paper_index.items()
        if (year := _coerce_year(paper.year)) is not None
    }
    if len(paper_index) < 3:
        messages.append(
            "论文数据不足：至少需要 3 篇具有有效 paper_id 的去重论文，"
            f"当前为 {len(paper_index)} 篇。"
        )
    if len(known_years) < 2 or len(set(known_years.values())) < 2:
        messages.append(
            "年份数据不足：至少需要 2 篇具有有效年份的论文且覆盖至少 "
            f"2 个年份，当前有 {len(known_years)} 篇、"
            f"{len(set(known_years.values()))} 个年份。"
        )
    elif len(known_years) < len(paper_index):
        messages.append(
            "年份数据提示："
            f"{len(paper_index) - len(known_years)} 篇论文缺少有效年份，"
            "不会把缺失年份当作 0 年。"
        )

    if keyword_graph.number_of_nodes() == 0:
        messages.append(
            "关键词图不可用：图为空，无法提供共现或中心性依据。"
        )

    trend_records, rejected_trends = _build_trend_records(
        trend_report,
        set(known_years.values()),
    )
    if rejected_trends:
        messages.append(
            "趋势数据不可解释："
            f"{rejected_trends} 个关键词的观测年份、基期频次或增长率"
            "与输入论文不一致，已排除。"
        )
    if not trend_records:
        messages.append(
            "趋势数据不足：没有关键词具备两个可比较观测年份的频次。"
        )

    graph_records = _build_graph_records(
        keyword_graph,
        paper_index,
    )
    if keyword_graph.number_of_nodes() > 0 and not graph_records:
        messages.append(
            "关键词图不可用：图节点缺少可解释的关键词 term。"
        )

    citation_support = _build_citation_support(
        paper_index,
        citation_graph,
        messages,
    )

    candidates: list[_Candidate] = []
    missing_representatives = 0
    for term, trend_record in trend_records.items():
        graph_record = graph_records.get(term)
        if graph_record is None:
            continue
        representative_pool = graph_record.paper_ids.intersection(
            paper_index
        )
        if not representative_pool:
            missing_representatives += 1
            continue
        representative_ids = tuple(
            sorted(
                representative_pool,
                key=lambda paper_id: (
                    _representative_sort_key(
                        paper_index[paper_id],
                        citation_support.get(paper_id, 0),
                        paper_id,
                    )
                ),
            )[:3]
        )
        candidates.append(
            _Candidate(
                term=term,
                frequency_by_year=dict(
                    trend_record.frequency_by_year
                ),
                growth_rate=trend_record.growth_rate,
                growth_signal=(
                    1.0
                    if trend_record.is_emerging
                    else min(
                        1.0,
                        max(
                            0.0,
                            (trend_record.growth_rate + 1.0) / 2.0,
                        ),
                    )
                ),
                total_frequency=trend_record.total_frequency,
                centrality=graph_record.centrality,
                citation_support=max(
                    citation_support.get(paper_id, 0)
                    for paper_id in representative_ids
                ),
                representative_paper_ids=representative_ids,
                comparison_window=trend_record.comparison_window,
                is_emerging=trend_record.is_emerging,
            )
        )

    if missing_representatives:
        messages.append(
            "代表论文缺失："
            f"{missing_representatives} 个关键词节点无法匹配输入论文中"
            "具有有效 paper_id 的代表论文。"
        )

    candidates.sort(
        key=lambda candidate: _stable_key(candidate.term)
    )
    fundamental_data_ready = (
        len(paper_index) >= 3
        and len(known_years) >= 2
        and len(set(known_years.values())) >= 2
        and keyword_graph.number_of_nodes() > 0
    )
    if not fundamental_data_ready:
        if len(candidates) >= 3:
            messages.append(
                "基础数据未达到返回门槛：候选虽可计算，但论文数量、"
                "年份覆盖或关键词图条件仍不完整。"
            )
        else:
            messages.append(
                "可解释候选不足：当前有 "
                f"{len(candidates)} 个关键词同时具备趋势、关键词图节点和"
                "代表论文，至少需要 3 个。"
            )
    elif len(candidates) < 3:
        messages.append(
            "可解释候选不足：当前有 "
            f"{len(candidates)} 个关键词同时具备趋势、关键词图节点和"
            "代表论文，至少需要 3 个。"
        )
    elif not _valid_top_n(top_n):
        messages.append(
            "输出被阻止：top_n 无效，候选数据虽存在但不会生成建议。"
        )
    else:
        messages.append(
            "数据满足选题线索生成条件："
            f"发现 {len(candidates)} 个可解释关键词候选。"
        )
        if _valid_top_n(top_n):
            messages.append(
                f"top_n={top_n} 将输出 "
                f"{min(int(top_n), len(candidates))} 条建议。"
            )

    return _PreparedInputs(
        tuple(candidates),
        tuple(_deduplicate_messages(messages)),
        is_ready=(
            fundamental_data_ready
            and len(candidates) >= 3
            and _valid_top_n(top_n)
        ),
    )


def _valid_top_n(value: Any) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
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
) -> tuple[int, int, str, str, tuple[str, ...]]:
    year = _coerce_year(paper.year)
    return (
        1 if year is not None else 0,
        _coerce_non_negative_int(paper.citation_count),
        str(paper.title).casefold(),
        str(paper.title),
        tuple(sorted(_paper_terms(paper))),
    )


def _build_trend_records(
    trend_report: TrendReport,
    allowed_years: set[int],
) -> tuple[dict[str, _TrendRecord], int]:
    frequency_by_term: dict[str, dict[int, int]] = {}
    raw_frequency_mapping = getattr(
        trend_report,
        "keyword_frequency_by_year",
        {},
    )
    if not isinstance(raw_frequency_mapping, Mapping):
        raw_frequency_mapping = {}
    for raw_term, raw_frequency in raw_frequency_mapping.items():
        term = _normalize_term(raw_term)
        if term is None or not isinstance(raw_frequency, Mapping):
            continue
        frequency = _normalize_frequency(raw_frequency)
        existing = frequency_by_term.get(term)
        if existing is None or _frequency_rank(
            frequency
        ) > _frequency_rank(existing):
            frequency_by_term[term] = frequency

    growth_by_term: dict[str, list[float | None]] = {}
    raw_growth_mapping = getattr(trend_report, "growth_rates", {})
    if not isinstance(raw_growth_mapping, Mapping):
        raw_growth_mapping = {}
    for raw_term, raw_growth in raw_growth_mapping.items():
        term = _normalize_term(raw_term)
        if term is None:
            continue
        growth = _coerce_growth(raw_growth)
        growth_by_term.setdefault(term, []).append(growth)

    raw_declining = getattr(trend_report, "declining_keywords", [])
    if not isinstance(raw_declining, (list, tuple, set, frozenset)):
        raw_declining = []
    declining = {
        term
        for raw_term in raw_declining
        if (term := _normalize_term(raw_term)) is not None
    }
    raw_emerging = getattr(trend_report, "emerging_keywords", [])
    if not isinstance(raw_emerging, (list, tuple, set, frozenset)):
        raw_emerging = []
    emerging = {
        term
        for raw_term in raw_emerging
        if (term := _normalize_term(raw_term)) is not None
    }
    raw_windows = getattr(trend_report, "comparison_windows", {})
    if not isinstance(raw_windows, Mapping):
        raw_windows = {}
    comparison_windows: dict[str, tuple[int, int]] = {}
    for raw_term, raw_window in raw_windows.items():
        term = _normalize_term(raw_term)
        window = _coerce_window(raw_window)
        if term is not None and window is not None:
            comparison_windows[term] = window
    thresholds = getattr(trend_report, "thresholds", None)
    stable_band = _coerce_stable_band(
        getattr(thresholds, "stable_band", 0.10)
    )

    records: dict[str, _TrendRecord] = {}
    rejected = 0
    for term in sorted(frequency_by_term):
        frequency = frequency_by_term[term]
        if len(frequency) < 2 or not set(frequency).issubset(allowed_years):
            rejected += 1
            continue
        derived_growth = calculate_growth_rate(frequency)
        is_emerging = term in emerging
        if derived_growth is None and not is_emerging:
            rejected += 1
            continue
        explicit_growth = growth_by_term.get(term)
        if explicit_growth is not None and not is_emerging:
            if any(
                growth is None
                or not math.isclose(
                    growth,
                    derived_growth,
                    rel_tol=1e-9,
                    abs_tol=1e-12,
                )
                for growth in explicit_growth
            ):
                rejected += 1
                continue
        growth = None if is_emerging else derived_growth
        if term in declining or (
            growth is not None and growth < -stable_band
        ):
            continue
        years = sorted(frequency)
        window = comparison_windows.get(
            term,
            (years[-2], years[-1]),
        )
        records[term] = _TrendRecord(
            term=term,
            frequency_by_year=frequency,
            growth_rate=growth,
            total_frequency=sum(frequency.values()),
            comparison_window=window,
            is_emerging=is_emerging,
        )
    return records, rejected


def _build_graph_records(
    graph: nx.Graph,
    paper_index: dict[str, Paper],
) -> dict[str, _GraphRecord]:
    metrics = compute_graph_metrics(graph)
    nodes_by_term: dict[str, list[Any]] = defaultdict(list)
    for node, attributes in graph.nodes(data=True):
        term = _normalize_term(
            attributes.get("term", node)
        )
        if term is not None:
            nodes_by_term[term].append(node)

    records: dict[str, _GraphRecord] = {}
    for term, nodes in nodes_by_term.items():
        nodes = sorted(nodes, key=_node_stable_key)
        paper_ids: set[str] = set()
        for node in nodes:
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
        records[term] = _GraphRecord(
            nodes=tuple(nodes),
            paper_ids=frozenset(paper_ids),
            centrality=max(
                (
                    _finite_non_negative(
                        metrics.degree_centrality.get(node, 0.0)
                    )
                    for node in nodes
                ),
                default=0.0,
            ),
        )
    return records


def _build_citation_support(
    paper_index: dict[str, Paper],
    citation_graph: nx.DiGraph,
    messages: list[str],
) -> dict[str, int]:
    graph_links: dict[str, int] = {}
    for paper_id in paper_index:
        if paper_id not in citation_graph:
            graph_links[paper_id] = 0
            continue
        try:
            degree = citation_graph.in_degree(paper_id)
        except (KeyError, TypeError, nx.NetworkXError):
            degree = 0
        graph_links[paper_id] = _coerce_non_negative_int(degree)
    if citation_graph.number_of_nodes() == 0:
        messages.append(
            "引用图为空：引用支持指标按 0 计算，不影响其他明示指标。"
        )

    return {
        paper_id: max(
            _coerce_non_negative_int(paper.citation_count),
            graph_links.get(paper_id, 0),
        )
        for paper_id, paper in paper_index.items()
    }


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


def _normalize_ids(values: Any) -> set[str]:
    if values is None:
        return set()
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set, frozenset)):
        return set()
    return {
        cleaned
        for value in values
        if (cleaned := _clean_id(value)) is not None
    }


def _normalize_frequency(
    frequency_by_year: Mapping[Any, Any],
) -> dict[int, int]:
    frequency: dict[int, int] = {}
    for raw_year, raw_count in frequency_by_year.items():
        year = _coerce_year(raw_year)
        count = _coerce_non_negative_count(raw_count)
        if year is None or count is None:
            continue
        frequency[year] = max(frequency.get(year, 0), count)
    return {
        year: frequency[year]
        for year in sorted(frequency)
    }


def _frequency_rank(
    frequency: dict[int, int],
) -> tuple[int, int, tuple[tuple[int, int], ...]]:
    return (
        len(frequency),
        sum(frequency.values()),
        tuple(sorted(frequency.items())),
    )


def _coerce_growth(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        growth = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(growth):
        return None
    return growth


def _coerce_stable_band(value: Any) -> float:
    growth = _coerce_growth(value)
    if growth is None or growth < 0:
        return 0.10
    return growth


def _coerce_window(value: Any) -> tuple[int, int] | None:
    if (
        not isinstance(value, (list, tuple))
        or len(value) != 2
    ):
        return None
    start, end = value
    if (
        isinstance(start, bool)
        or isinstance(end, bool)
        or not isinstance(start, int)
        or not isinstance(end, int)
        or not 1 <= start <= end <= 9999
    ):
        return None
    return start, end


def _normalize_term(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return normalize_keyword_term(value)
    except (TypeError, ValueError, AttributeError):
        return None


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


def _finite_non_negative(value: Any) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(numeric) or numeric < 0:
        return 0.0
    return numeric


def _normalize_signal(value: float, maximum: float) -> float:
    if maximum <= 0:
        return 0.0
    return min(1.0, max(0.0, value / maximum))


def _clean_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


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
    return list(dict.fromkeys(messages))
