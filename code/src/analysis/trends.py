"""Annual paper and keyword trend aggregation."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from src.analysis.keywords import (
    calculate_growth_rate,
    normalize_keyword_term,
)
from src.models import Keyword, Paper
from src.utils.errors import ValidationError


@dataclass(frozen=True)
class TrendThresholds:
    """Auditable rules used to classify keyword growth."""

    minimum_observed_years: int = 2
    stable_band: float = 0.10
    comparison_rule: str = (
        "latest two observed years; annualized CAGR over the actual year span"
    )
    zero_baseline_rule: str = (
        "single latest-year keyword compared with the preceding "
        "corpus-observed year at zero"
    )


@dataclass
class TrendReport:
    """Annual publication counts and keyword trend classifications."""

    papers_by_year: dict[int, int]
    keyword_frequency_by_year: dict[str, dict[int, int]]
    rising_keywords: list[str]
    stable_keywords: list[str]
    declining_keywords: list[str]
    insufficient_data_keywords: list[str] = field(default_factory=list)
    growth_rates: dict[str, float | None] = field(default_factory=dict)
    thresholds: TrendThresholds = field(default_factory=TrendThresholds)
    emerging_keywords: list[str] = field(default_factory=list)
    comparison_windows: dict[str, tuple[int, int]] = field(default_factory=dict)


def analyze_trends(
    papers: list[Paper],
    keywords: list[Keyword],
) -> TrendReport:
    """Aggregate annual paper counts and classify keyword trajectories."""
    _validate_inputs(papers, keywords)
    papers_by_year = _count_papers_by_year(papers)
    frequencies, _paper_ids = _aggregate_keyword_frequencies(
        papers,
        keywords,
    )
    corpus_years = set(papers_by_year)
    if not corpus_years:
        corpus_years = {
            year
            for frequency in frequencies.values()
            for year in frequency
        }

    thresholds = TrendThresholds()
    growth_rates: dict[str, float | None] = {}
    comparison_frequencies: dict[str, dict[int, int]] = {}
    comparison_windows: dict[str, tuple[int, int]] = {}
    rising: list[str] = []
    stable: list[str] = []
    declining: list[str] = []
    emerging: list[str] = []
    insufficient: list[str] = []
    for term in sorted(frequencies):
        observations = _with_zero_baseline(
            _growth_observations(frequencies[term]),
            corpus_years,
        )
        comparison_frequencies[term] = observations
        if len(observations) < thresholds.minimum_observed_years:
            growth_rates[term] = None
            insufficient.append(term)
            continue

        years = sorted(observations)
        comparison_windows[term] = (years[-2], years[-1])
        previous = observations[years[-2]]
        recent = observations[years[-1]]
        growth = calculate_growth_rate(observations)
        growth_rates[term] = growth
        if previous == 0:
            if recent > 0:
                emerging.append(term)
            else:
                stable.append(term)
        elif growth is None:
            insufficient.append(term)
        elif (
            growth > thresholds.stable_band
            and not math.isclose(
                growth,
                thresholds.stable_band,
                rel_tol=0.0,
                abs_tol=1e-12,
            )
        ):
            rising.append(term)
        elif (
            growth < -thresholds.stable_band
            and not math.isclose(
                growth,
                -thresholds.stable_band,
                rel_tol=0.0,
                abs_tol=1e-12,
            )
        ):
            declining.append(term)
        else:
            stable.append(term)

    return TrendReport(
        papers_by_year=papers_by_year,
        keyword_frequency_by_year=comparison_frequencies,
        rising_keywords=rising,
        stable_keywords=stable,
        declining_keywords=declining,
        emerging_keywords=emerging,
        insufficient_data_keywords=insufficient,
        growth_rates=growth_rates,
        comparison_windows=comparison_windows,
        thresholds=thresholds,
    )


def _validate_inputs(papers: Any, keywords: Any) -> None:
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")
    if not isinstance(keywords, list):
        raise ValidationError("keywords must be a list")
    if any(not isinstance(keyword, Keyword) for keyword in keywords):
        raise ValidationError("keywords must contain Keyword instances")


def _count_papers_by_year(papers: list[Paper]) -> dict[int, int]:
    years_by_id = _known_years_by_id(papers)
    counts: dict[int, int] = {}
    for years in years_by_id.values():
        if len(years) != 1:
            continue
        year = next(iter(years))
        counts[year] = counts.get(year, 0) + 1
    return {year: counts[year] for year in sorted(counts)}


def _known_years_by_id(papers: list[Paper]) -> dict[str, set[int]]:
    years_by_id: dict[str, set[int]] = {}
    for paper in papers:
        years = years_by_id.setdefault(str(paper.paper_id), set())
        year = _coerce_year(paper.year)
        if year is not None:
            years.add(year)
    return years_by_id


def _aggregate_keyword_frequencies(
    papers: list[Paper],
    keywords: list[Keyword],
) -> tuple[dict[str, dict[int, int]], dict[str, set[str]]]:
    paper_years = {
        paper_id: next(iter(years))
        for paper_id, years in _known_years_by_id(papers).items()
        if len(years) == 1
    }
    records: dict[
        str,
        dict[
            tuple[tuple[str, ...], tuple[tuple[int, int], ...]],
            tuple[set[str], dict[int, int]],
        ],
    ] = {}
    for keyword in keywords:
        term = normalize_keyword_term(keyword.term)
        if term is None:
            continue
        paper_ids = {
            str(paper_id)
            for paper_id in keyword.paper_ids
            if str(paper_id)
        }
        frequency = _normalize_frequency(keyword.frequency_by_year)
        record_key = (
            tuple(sorted(paper_ids, key=lambda value: (value.casefold(), value))),
            tuple(sorted(frequency.items())),
        )
        records.setdefault(term, {})[record_key] = (
            paper_ids,
            frequency,
        )

    frequencies: dict[str, dict[int, int]] = {}
    paper_ids: dict[str, set[str]] = {}
    for term in sorted(records):
        term_records = list(records[term].values())
        all_paper_ids = {
            paper_id
            for record_ids, _frequency in term_records
            for paper_id in record_ids
        }
        if all_paper_ids and all_paper_ids.issubset(paper_years):
            frequency = _frequency_from_paper_years(
                all_paper_ids,
                paper_years,
            )
        else:
            frequency = _merge_record_frequencies(term_records)
        frequencies[term] = frequency
        paper_ids[term] = all_paper_ids

    return (
        {term: frequencies[term] for term in sorted(frequencies)},
        paper_ids,
    )


def _normalize_frequency(
    frequency_by_year: dict[Any, Any],
) -> dict[int, int]:
    frequency: dict[int, int] = {}
    for raw_year, raw_count in frequency_by_year.items():
        year = _coerce_year(raw_year)
        count = _coerce_count(raw_count)
        if year is not None and count is not None:
            frequency[year] = max(frequency.get(year, 0), count)
    return {year: frequency[year] for year in sorted(frequency)}


def _growth_observations(
    frequency_by_year: dict[Any, Any],
) -> dict[int, int]:
    observations: dict[int, int] = {}
    for raw_year, raw_count in frequency_by_year.items():
        year = _coerce_year(raw_year)
        count = _coerce_count(raw_count)
        if year is not None and count is not None:
            observations[year] = count
    return {
        year: observations[year]
        for year in sorted(observations)
    }


def _with_zero_baseline(
    observations: dict[int, int],
    corpus_years: set[int],
) -> dict[int, int]:
    if len(observations) != 1 or not corpus_years:
        return observations
    observed_year, count = next(iter(observations.items()))
    if count <= 0 or observed_year != max(corpus_years):
        return observations
    earlier_years = sorted(
        year for year in corpus_years if year < observed_year
    )
    if not earlier_years:
        return observations
    baseline_year = earlier_years[-1]
    return {
        baseline_year: 0,
        observed_year: count,
    }


def _frequency_from_paper_years(
    paper_ids: set[str],
    paper_years: dict[str, int],
) -> dict[int, int]:
    counts: dict[int, int] = {}
    for paper_id in paper_ids:
        year = paper_years[paper_id]
        counts[year] = counts.get(year, 0) + 1
    return {year: counts[year] for year in sorted(counts)}


def _merge_record_frequencies(
    records: list[tuple[set[str], dict[int, int]]],
) -> dict[int, int]:
    merged: dict[int, int] = {}
    covered_paper_ids: set[str] = set()
    ordered_records = sorted(
        records,
        key=lambda record: (
            tuple(
                sorted(
                    record[0],
                    key=lambda value: (value.casefold(), value),
                )
            ),
            tuple(sorted(record[1].items())),
        ),
    )
    for paper_ids, frequency in ordered_records:
        if not paper_ids or paper_ids.isdisjoint(covered_paper_ids):
            for year, count in frequency.items():
                merged[year] = merged.get(year, 0) + count
            covered_paper_ids.update(paper_ids)
            continue

        for year, count in frequency.items():
            merged[year] = max(merged.get(year, 0), count)
    return {year: merged[year] for year in sorted(merged)}


def _coerce_year(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if 1 <= value <= 9999 else None
    if isinstance(value, float) and value.is_integer():
        return _coerce_year(int(value))
    if isinstance(value, str) and re.fullmatch(r"\d{4}", value.strip()):
        return _coerce_year(int(value.strip()))
    return None


def _coerce_count(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float) and value.is_integer() and value >= 0:
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None
