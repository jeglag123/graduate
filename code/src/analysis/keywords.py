"""Extract normalized keyword terms and annual document frequencies."""

from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from collections import defaultdict
from typing import Any

from src.analysis.stopwords import (
    CHINESE_SEGMENTATION_TERMS,
    DEFAULT_STOPWORDS,
)
from src.models import Keyword, Paper
from src.utils.errors import ValidationError


_TOKEN_PATTERN = re.compile(r"[^\W_]+(?:[+#]+)?", flags=re.UNICODE)
_TAG_PATTERN = re.compile(r"<[^>]+>")
_POSSESSIVE_PATTERN = re.compile(r"['\u2019]s\b", flags=re.IGNORECASE)
_HAN_RUN_PATTERN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
_SCRIPT_RUN_PATTERN = re.compile(
    r"([\u3400-\u4dbf\u4e00-\u9fff]+)"
)
_NUMERIC_PATTERN = re.compile(r"^\d+$")

_WORD_FORMS = {
    "analyses": "analysis",
    "analyzed": "analyze",
    "analyzes": "analyze",
    "analyzing": "analyze",
    "analysed": "analyze",
    "analysing": "analyze",
    "approaches": "approach",
    "applications": "application",
    "algorithms": "algorithm",
    "authors": "author",
    "axes": "axis",
    "bases": "basis",
    "behaviors": "behavior",
    "behaviours": "behavior",
    "behaviour": "behavior",
    "bias": "bias",
    "cases": "case",
    "classes": "class",
    "criteria": "criterion",
    "datasets": "dataset",
    "diagnoses": "diagnosis",
    "features": "feature",
    "frameworks": "framework",
    "hypotheses": "hypothesis",
    "indices": "index",
    "libraries": "library",
    "matrices": "matrix",
    "methods": "method",
    "metrics": "metric",
    "modeled": "model",
    "modelled": "model",
    "modeling": "model",
    "modelling": "model",
    "models": "model",
    "networks": "network",
    "news": "news",
    "papers": "paper",
    "phenomena": "phenomenon",
    "processes": "process",
    "results": "result",
    "series": "series",
    "services": "service",
    "species": "species",
    "strategies": "strategy",
    "studies": "study",
    "systems": "system",
    "technologies": "technology",
    "tests": "test",
    "theses": "thesis",
    "trends": "trend",
}

_SPELLING_VARIANTS = {
    "behaviour": "behavior",
    "colour": "color",
    "favour": "favor",
    "labour": "labor",
    "organisation": "organization",
    "organisational": "organizational",
}

_CHINESE_TERMS_BY_LENGTH = tuple(
    sorted(CHINESE_SEGMENTATION_TERMS, key=lambda term: (-len(term), term))
)


def extract_keywords(
    papers: list[Paper],
    top_n: int | None = 50,
) -> list[Keyword]:
    """Extract ranked keywords from paper metadata, titles, and abstracts.

    Frequency is document frequency: each term contributes at most once per
    paper. Missing publication years are retained in ``paper_ids`` but are not
    assigned to a synthetic year. ``top_n=None`` returns every extracted term.
    """
    _validate_inputs(papers, top_n)
    if not papers or top_n == 0:
        return []

    terms_by_paper: dict[str, set[str]] = {}
    years_by_paper: dict[str, int | None] = {}
    for paper_id, records in _group_papers_by_id(papers).items():
        terms: set[str] = set()
        known_years: set[int] = set()
        for paper in records:
            terms.update(_terms_from_paper(paper))
            year = _coerce_year(paper.year)
            if year is not None:
                known_years.add(year)
        terms_by_paper[paper_id] = terms
        years_by_paper[paper_id] = (
            next(iter(known_years)) if len(known_years) == 1 else None
        )

    paper_ids_by_term: dict[str, set[str]] = defaultdict(set)
    frequencies_by_term: dict[str, dict[int, int]] = defaultdict(
        lambda: defaultdict(int)
    )
    for paper_id, terms in terms_by_paper.items():
        year = years_by_paper[paper_id]
        for term in terms:
            paper_ids_by_term[term].add(paper_id)
            if year is not None:
                frequencies_by_term[term][year] += 1

    ranked_terms = sorted(
        paper_ids_by_term,
        key=lambda term: (
            -sum(frequencies_by_term[term].values()),
            -len(paper_ids_by_term[term]),
            term,
        ),
    )
    if top_n is not None:
        ranked_terms = ranked_terms[:top_n]

    return [
        Keyword(
            keyword_id=_keyword_id(term),
            term=term,
            paper_ids=sorted(
                paper_ids_by_term[term],
                key=lambda value: (value.casefold(), value),
            ),
            frequency_by_year={
                year: frequencies_by_term[term][year]
                for year in sorted(frequencies_by_term[term])
            },
            growth_rate=calculate_growth_rate(
                frequencies_by_term[term]
            ),
        )
        for term in ranked_terms
    ]


def normalize_keyword_term(value: str) -> str | None:
    """Normalize a potentially multi-word keyword to its canonical form."""
    tokens = _normalize_tokens(value)
    if not tokens:
        return None
    return " ".join(tokens)


def calculate_growth_rate(
    frequency_by_year: dict[int, int],
) -> float | None:
    """Return annualized CAGR between the latest two observed years."""
    if not isinstance(frequency_by_year, dict):
        return None
    observations: dict[int, int] = {}
    for raw_year, raw_count in frequency_by_year.items():
        year = _coerce_year(raw_year)
        count = _coerce_count(raw_count)
        if year is None or count is None:
            continue
        observations[year] = count

    if len(observations) < 2:
        return None
    years = sorted(observations)
    previous = observations[years[-2]]
    recent = observations[years[-1]]
    if previous <= 0:
        return None
    elapsed_years = years[-1] - years[-2]
    if elapsed_years <= 0:
        return None
    if recent == 0:
        return -1.0
    return (recent / previous) ** (1 / elapsed_years) - 1


def _validate_inputs(papers: Any, top_n: Any) -> None:
    if not isinstance(papers, list):
        raise ValidationError("papers must be a list")
    if any(not isinstance(paper, Paper) for paper in papers):
        raise ValidationError("papers must contain Paper instances")
    if top_n is not None and (
        not isinstance(top_n, int)
        or isinstance(top_n, bool)
        or top_n < 0
    ):
        raise ValidationError(
            "top_n must be a non-negative integer or None"
        )


def _group_papers_by_id(papers: list[Paper]) -> dict[str, list[Paper]]:
    grouped: dict[str, list[Paper]] = {}
    for paper in sorted(papers, key=_paper_sort_key):
        grouped.setdefault(str(paper.paper_id), []).append(paper)
    return grouped


def _paper_sort_key(paper: Paper) -> tuple[Any, ...]:
    return (
        str(paper.paper_id).casefold(),
        str(paper.paper_id),
        _coerce_year(paper.year) or 0,
        str(paper.title).casefold(),
    )


def _terms_from_paper(paper: Paper) -> set[str]:
    terms: set[str] = set()
    for value in paper.keywords:
        term = normalize_keyword_term(value)
        if term is not None:
            terms.add(term)

    terms.update(_normalize_tokens(paper.title))
    if isinstance(paper.abstract, str):
        terms.update(_normalize_tokens(paper.abstract))
    return terms


def _normalize_tokens(value: Any) -> list[str]:
    if not isinstance(value, str):
        return []
    text = html.unescape(unicodedata.normalize("NFKC", value))
    text = _TAG_PATTERN.sub(" ", text)
    text = _POSSESSIVE_PATTERN.sub("", text.casefold())

    tokens: list[str] = []
    for raw_token in _TOKEN_PATTERN.findall(text):
        for script_part in _split_script_runs(raw_token):
            if _HAN_RUN_PATTERN.fullmatch(script_part):
                for han_token in _segment_han_run(script_part):
                    _append_token(tokens, han_token)
            else:
                _append_token(tokens, script_part)
    return tokens


def _split_script_runs(token: str) -> list[str]:
    return [
        part
        for part in _SCRIPT_RUN_PATTERN.split(token)
        if part
    ]


def _segment_han_run(text: str) -> list[str]:
    terms: list[str] = []
    unknown: list[str] = []
    index = 0
    while index < len(text):
        match = next(
            (
                candidate
                for candidate in _CHINESE_TERMS_BY_LENGTH
                if text.startswith(candidate, index)
            ),
            None,
        )
        if match is None:
            unknown.append(text[index])
            index += 1
            continue

        _flush_unknown_han(terms, unknown)
        if match not in DEFAULT_STOPWORDS:
            terms.append(match)
        index += len(match)
    _flush_unknown_han(terms, unknown)
    return terms


def _flush_unknown_han(terms: list[str], unknown: list[str]) -> None:
    if len(unknown) >= 2:
        candidate = "".join(unknown)
        if candidate not in DEFAULT_STOPWORDS:
            terms.append(candidate)
    unknown.clear()


def _append_token(tokens: list[str], raw_token: str) -> None:
    if raw_token in DEFAULT_STOPWORDS:
        return
    token = _normalize_token(raw_token)
    if (
        not token
        or token in DEFAULT_STOPWORDS
        or _NUMERIC_PATTERN.fullmatch(token)
    ):
        return
    tokens.append(token)


def _normalize_token(token: str) -> str:
    token = token.casefold()
    token = _WORD_FORMS.get(token, token)
    return _SPELLING_VARIANTS.get(token, token)


def _keyword_id(term: str) -> str:
    digest = hashlib.sha256(term.encode("utf-8")).hexdigest()
    return f"keyword:{digest}"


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
