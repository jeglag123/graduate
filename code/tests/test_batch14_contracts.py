from __future__ import annotations

import csv
from pathlib import Path

import networkx as nx
import pytest

from src.analysis import extract_keywords
from src.analysis import keyword_graph as keyword_graph_module
from src.apis import aggregator
from src.apis.arxiv import fetch_arxiv_papers
from src.apis.crossref import CROSSREF_ENDPOINT, fetch_crossref_papers
from src.apis.openalex import fetch_openalex_papers
from src.apis.semantic_scholar import (
    SEMANTIC_SCHOLAR_ENDPOINT,
    fetch_semantic_scholar_papers,
)
from src.models import Citation, Paper
from src.pipeline import run_pipeline
from src.processing import (
    align_authors,
    align_venues,
    deduplicate_papers,
)
from src.utils.cache import ResponseCache, build_cache_key
from src.utils.errors import SerializationError, ValidationError
from src.utils.export import export_report


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=None, headers=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text is not None else ""
        self.headers = dict(headers or {})

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(
            {
                "url": url,
                "params": dict(params or {}),
                "headers": dict(headers or {}),
                "timeout": timeout,
            }
        )
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def semantic_item(index, *, citations, year=2024):
    return {
        "paperId": f"S2-{index}",
        "externalIds": {"DOI": f"10.7777/semantic-{index}"},
        "title": f"Reliable Microservices {index}",
        "year": year,
        "venue": "Journal of Software Systems",
        "authors": [{"authorId": f"A-{index}", "name": "Alice Author"}],
        "fieldsOfStudy": ["Software Engineering"],
        "abstract": "A reliable microservice study.",
        "citationCount": citations,
    }


def crossref_item(
    index,
    *,
    year=2024,
    score=None,
    venue="Journal of Software Systems",
    authors=None,
    references=None,
):
    item = {
        "DOI": f"10.5555/crossref-{index}",
        "title": [f"Reliable Microservices {index}"],
        "issued": {"date-parts": [[year, 1, 1]]},
        "container-title": [venue],
        "author": (
            [{"given": "Alice", "family": "Author"}]
            if authors is None
            else authors
        ),
        "subject": ["Software Engineering"],
        "is-referenced-by-count": index,
    }
    if score is not None:
        item["score"] = score
    if references is not None:
        item["reference"] = references
    return item


def crossref_payload(
    items,
    total_results,
    *,
    next_cursor=None,
):
    return {
        "status": "ok",
        "message": {
            "total-results": total_results,
            "next-cursor": next_cursor,
            "items": items,
        },
    }


def openalex_payload(*, year=2024):
    return {
        "meta": {"next_cursor": None},
        "results": [
            {
                "id": "https://openalex.org/W123",
                "doi": "https://doi.org/10.7777/openalex",
                "title": "Reliable Microservices",
                "publication_year": year,
                "keywords": [{"keyword": "Software Engineering"}],
            }
        ],
    }


def arxiv_feed(*, year=2024):
    identifier = f"{year % 100:02d}01.00001v1"
    return f"""\
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/{identifier}</id>
    <title>Reliable Microservices</title>
    <summary>A reliable microservice study.</summary>
    <published>{year}-01-01T00:00:00Z</published>
    <author><name>Alice Author</name></author>
    <category term="cs.SE" />
  </entry>
</feed>
"""


def make_paper(paper_id, *, year=2024, venue=None, authors=None, keywords=None):
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=f"Paper {paper_id}",
        year=year,
        venue=venue,
        authors=[] if authors is None else authors,
        keywords=[] if keywords is None else keywords,
        source=["test"],
        raw={"id": paper_id},
    )


def test_semantic_scholar_uses_relevance_search_then_sorts_within_results(
    tmp_path,
):
    payload = {
        "total": 2,
        "offset": 0,
        "next": None,
        "data": [
            semantic_item("relevant-low", citations=3),
            semantic_item("relevant-high", citations=30),
        ],
    }
    session = FakeSession([FakeResponse(payload=payload)])

    papers = fetch_semantic_scholar_papers(
        "microservice reliability",
        2020,
        2024,
        2,
        session=session,
        cache=ResponseCache(tmp_path),
        sleep=lambda _seconds: None,
    )

    assert [paper.title for paper in papers] == [
        "Reliable Microservices relevant-high",
        "Reliable Microservices relevant-low",
    ]
    assert SEMANTIC_SCHOLAR_ENDPOINT.endswith("/paper/search")
    assert session.calls[0]["params"]["offset"] == 0
    assert "sort" not in session.calls[0]["params"]


def test_semantic_scholar_uses_server_key_and_excludes_optional_references_by_default(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("S2_API_KEY", "server-key")
    payload = {
        "total": 1,
        "offset": 0,
        "next": None,
        "data": [semantic_item("default", citations=1)],
    }
    session = FakeSession([FakeResponse(payload=payload)])

    fetch_semantic_scholar_papers(
        "microservice reliability",
        2020,
        2024,
        1,
        session=session,
        cache=ResponseCache(tmp_path / "default"),
        sleep=lambda _seconds: None,
    )

    default_fields = session.calls[0]["params"]["fields"]
    assert session.calls[0]["headers"] == {"x-api-key": "server-key"}
    assert "references" not in default_fields

    references_payload = {
        "total": 1,
        "offset": 0,
        "next": None,
        "data": [semantic_item("references", citations=1)],
    }
    references_session = FakeSession(
        [FakeResponse(payload=references_payload)]
    )
    fetch_semantic_scholar_papers(
        "microservice reliability",
        2020,
        2024,
        1,
        include_references=True,
        session=references_session,
        cache=ResponseCache(tmp_path / "references"),
        sleep=lambda _seconds: None,
    )

    reference_fields = references_session.calls[0]["params"]["fields"]
    assert "references.title" in reference_fields
    assert "references.year" in reference_fields


def test_semantic_scholar_rejects_limits_above_relevance_cap_before_network(
    tmp_path,
):
    session = FakeSession([])

    with pytest.raises(ValidationError, match="1000"):
        fetch_semantic_scholar_papers(
            "microservice reliability",
            2020,
            2024,
            1001,
            session=session,
            cache=ResponseCache(tmp_path),
        )

    assert session.calls == []


def test_crossref_paginates_each_page_and_replays_from_cache(tmp_path):
    first_items = [crossref_item(index) for index in range(1000)]
    second_items = [
        crossref_item(1000),
        crossref_item(1001),
    ]
    session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload(
                    first_items,
                    1002,
                    next_cursor="cursor-2",
                )
            ),
            FakeResponse(payload=crossref_payload(second_items, 1002)),
        ]
    )
    cache = ResponseCache(tmp_path)

    papers = fetch_crossref_papers(
        "microservice reliability",
        2020,
        2024,
        1002,
        session=session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 1002
    assert len({paper.paper_id for paper in papers}) == 1002
    assert [call["params"]["rows"] for call in session.calls] == [1000, 2]
    assert [call["params"]["cursor"] for call in session.calls] == [
        "*",
        "cursor-2",
    ]

    replay_session = FakeSession([])
    replayed = fetch_crossref_papers(
        "microservice reliability",
        2020,
        2024,
        1002,
        session=replay_session,
        cache=cache,
        sleep=lambda _seconds: None,
    )

    assert replay_session.calls == []
    assert [paper.paper_id for paper in replayed] == [
        paper.paper_id for paper in papers
    ]


def test_crossref_rejects_an_empty_page_before_the_reported_total(tmp_path):
    first_items = [crossref_item(index) for index in range(1000)]
    session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload(
                    first_items,
                    1001,
                    next_cursor="cursor-2",
                )
            ),
            FakeResponse(payload=crossref_payload([], 1001)),
        ]
    )
    cache = ResponseCache(tmp_path)

    with pytest.raises(SerializationError, match="empty page"):
        fetch_crossref_papers(
            "microservice reliability",
            2020,
            2024,
            1001,
            session=session,
            cache=cache,
            sleep=lambda _seconds: None,
        )

    first_key = build_cache_key(
        "crossref",
        CROSSREF_ENDPOINT,
        {
            "query": "microservice reliability",
            "filter": (
                "from-pub-date:2020-01-01,"
                "until-pub-date:2024-12-31"
            ),
            "rows": 1000,
            "cursor": "*",
            "sort": "score",
            "order": "desc",
        },
    )
    failed_key = build_cache_key(
        "crossref",
        CROSSREF_ENDPOINT,
        {
            "query": "microservice reliability",
            "filter": (
                "from-pub-date:2020-01-01,"
                "until-pub-date:2024-12-31"
            ),
            "rows": 1,
            "cursor": "cursor-2",
            "sort": "score",
            "order": "desc",
        },
    )
    assert cache.get(first_key) is not None
    assert cache.get(failed_key) is None


def test_crossref_stops_at_the_reported_total_when_limit_is_larger(
    tmp_path,
):
    first_items = [crossref_item(index) for index in range(1000)]
    second_items = [crossref_item(1000), crossref_item(1001)]
    session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload(
                    first_items,
                    1002,
                    next_cursor="cursor-2",
                )
            ),
            FakeResponse(payload=crossref_payload(second_items, 1002)),
        ]
    )

    papers = fetch_crossref_papers(
        "microservice reliability",
        2020,
        2024,
        5000,
        session=session,
        cache=ResponseCache(tmp_path),
        sleep=lambda _seconds: None,
    )

    assert len(papers) == 1002
    assert [call["params"]["cursor"] for call in session.calls] == [
        "*",
        "cursor-2",
    ]


def test_crossref_rejects_total_changes_between_pages(tmp_path):
    first_items = [crossref_item(index) for index in range(1000)]
    session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload(
                    first_items,
                    1002,
                    next_cursor="cursor-2",
                )
            ),
            FakeResponse(
                payload=crossref_payload(
                    [crossref_item(1000)],
                    1003,
                )
            ),
        ]
    )

    with pytest.raises(
        SerializationError,
        match="total-results changed",
    ):
        fetch_crossref_papers(
            "microservice reliability",
            2020,
            2024,
            1002,
            session=session,
            cache=ResponseCache(tmp_path),
            sleep=lambda _seconds: None,
        )


def test_crossref_uses_cursor_pagination_and_local_stable_score_order(
    tmp_path,
):
    first_items = [
        crossref_item(2, score=0.2),
        crossref_item(1, score=0.9),
    ]
    second_items = [crossref_item(3, score=0.8)]
    session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload(
                    first_items,
                    3,
                    next_cursor="cursor-2",
                )
            ),
            FakeResponse(
                payload=crossref_payload(
                    second_items,
                    3,
                    next_cursor=None,
                )
            ),
        ]
    )

    papers = fetch_crossref_papers(
        "microservice reliability",
        2020,
        2024,
        3,
        session=session,
        cache=ResponseCache(tmp_path),
        sleep=lambda _seconds: None,
    )

    assert [paper.doi for paper in papers] == [
        "10.5555/crossref-1",
        "10.5555/crossref-3",
        "10.5555/crossref-2",
    ]
    assert [call["params"]["cursor"] for call in session.calls] == [
        "*",
        "cursor-2",
    ]
    assert all("offset" not in call["params"] for call in session.calls)
    assert all(
        call["params"]["sort"] == "score"
        and call["params"]["order"] == "desc"
        for call in session.calls
    )


def test_crossref_filtered_records_cannot_hide_an_empty_page_before_total(
    tmp_path,
):
    session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload(
                    [crossref_item(1, year=2019)],
                    2,
                    next_cursor="cursor-2",
                )
            ),
            FakeResponse(
                payload=crossref_payload(
                    [],
                    2,
                    next_cursor=None,
                )
            ),
        ]
    )

    with pytest.raises(SerializationError, match="empty page"):
        fetch_crossref_papers(
            "microservice reliability",
            2020,
            2024,
            1,
            session=session,
            cache=ResponseCache(tmp_path),
            sleep=lambda _seconds: None,
        )


def test_all_adapters_apply_the_same_year_keyword_and_source_contract(
    tmp_path,
):
    crossref_session = FakeSession(
        [
            FakeResponse(
                payload=crossref_payload([crossref_item(1)], 1)
            )
        ]
    )
    openalex_session = FakeSession(
        [FakeResponse(payload=openalex_payload())]
    )
    semantic_payload = {
        "total": 1,
        "offset": 0,
        "next": None,
        "data": [semantic_item("source-contract", citations=1)],
    }
    semantic_session = FakeSession([FakeResponse(payload=semantic_payload)])
    arxiv_session = FakeSession([FakeResponse(text=arxiv_feed())])

    papers = [
        fetch_crossref_papers(
            "topic",
            2020,
            2024,
            1,
            session=crossref_session,
            cache=ResponseCache(tmp_path / "crossref"),
        )[0],
        fetch_openalex_papers(
            "topic",
            2020,
            2024,
            1,
            session=openalex_session,
            cache=ResponseCache(tmp_path / "openalex"),
        )[0],
        fetch_semantic_scholar_papers(
            "topic",
            2020,
            2024,
            1,
            session=semantic_session,
            cache=ResponseCache(tmp_path / "semantic"),
        )[0],
        fetch_arxiv_papers(
            "topic",
            2020,
            2024,
            1,
            session=arxiv_session,
            cache=ResponseCache(tmp_path / "arxiv"),
        )[0],
    ]

    assert [paper.source for paper in papers] == [
        ["crossref"],
        ["openalex"],
        ["semantic_scholar"],
        ["arxiv"],
    ]
    assert all(paper.year == 2024 for paper in papers)
    assert all(paper.keywords == ["software engineering"] for paper in papers[:3])
    assert papers[3].keywords == ["cs.se"]

    for source, session, response, cache_name in [
        (
            "crossref",
            FakeSession(
                [
                    FakeResponse(
                        payload=crossref_payload(
                            [crossref_item(2, year=2019)],
                            1,
                        )
                    )
                ]
            ),
            None,
            "crossref-outside",
        ),
        (
            "openalex",
            FakeSession(
                [FakeResponse(payload=openalex_payload(year=2019))]
            ),
            None,
            "openalex-outside",
        ),
        (
            "semantic_scholar",
            FakeSession(
                [
                    FakeResponse(
                        payload={
                            "total": 1,
                            "offset": 0,
                            "next": None,
                            "data": [
                                semantic_item(
                                    "outside",
                                    citations=1,
                                    year=2019,
                                )
                            ],
                        }
                    )
                ]
            ),
            None,
            "semantic-outside",
        ),
        (
            "arxiv",
            FakeSession([FakeResponse(text=arxiv_feed(year=2019))]),
            None,
            "arxiv-outside",
        ),
    ]:
        fetch = {
            "crossref": fetch_crossref_papers,
            "openalex": fetch_openalex_papers,
            "semantic_scholar": fetch_semantic_scholar_papers,
            "arxiv": fetch_arxiv_papers,
        }[source]
        assert (
            fetch(
                "topic",
                2020,
                2024,
                1,
                session=session,
                cache=ResponseCache(tmp_path / cache_name),
            )
            == []
        )


@pytest.mark.parametrize(
    "fetch",
    [
        fetch_crossref_papers,
        fetch_openalex_papers,
        fetch_semantic_scholar_papers,
        fetch_arxiv_papers,
    ],
)
@pytest.mark.parametrize(
    ("start_year", "end_year"),
    [
        (0, 2024),
        (2020, 10000),
    ],
)
def test_all_adapters_reject_out_of_range_years_before_network(
    fetch,
    start_year,
    end_year,
    tmp_path,
):
    session = FakeSession([])

    with pytest.raises(ValidationError, match="between 1 and 9999"):
        fetch(
            "topic",
            start_year,
            end_year,
            1,
            session=session,
            cache=ResponseCache(tmp_path),
        )

    assert session.calls == []


def test_citation_extraction_reports_unmatched_records_and_reasons():
    cited = Paper(
        paper_id="doi:10.1000/cited",
        doi="10.1000/cited",
        title="Cited paper",
        year=2023,
        source=["openalex"],
        raw={"id": "https://openalex.org/W1"},
    )
    citing = Paper(
        paper_id="doi:10.1000/citing",
        doi="10.1000/citing",
        title="Citing paper",
        year=2024,
        source=["openalex"],
        raw={
            "id": "https://openalex.org/W2",
            "referenced_works": [
                "https://openalex.org/W1",
                "https://openalex.org/W-MISSING",
            ],
        },
    )

    extraction = aggregator.extract_citations_with_diagnostics(
        [cited, citing]
    )

    assert [citation.target_paper_id for citation in extraction.citations] == [
        citing.paper_id
    ]
    assert extraction.candidate_reference_count == 2
    assert extraction.unmatched_citation_count == 1
    assert extraction.unmatched_citation_reasons == {
        "reference_not_in_result_set": 1
    }


def test_self_citation_remains_a_matched_record_and_graph_self_loop(tmp_path):
    paper = Paper(
        paper_id="openalex:W1",
        doi=None,
        title="Self-citing paper",
        year=2024,
        source=["openalex"],
        raw={
            "id": "https://openalex.org/W1",
            "referenced_works": ["https://openalex.org/W1"],
        },
    )

    extraction = aggregator.extract_citations_with_diagnostics([paper])
    result = run_pipeline(
        "self citation",
        2024,
        2024,
        [paper],
        extraction.citations,
        citation_unmatched_reasons=(
            extraction.unmatched_citation_reasons
        ),
    )

    assert len(extraction.citations) == 1
    assert extraction.unmatched_citation_count == 0
    assert extraction.unmatched_citation_reasons == {}
    assert result.citation_record_count == 1
    assert result.citation_edge_count == 1
    assert result.citation_graph.has_edge("openalex:W1", "openalex:W1")

    csv_path = export_report(result, "csv", output_dir=tmp_path)
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    summary = {
        row["item"]: row["value"]
        for row in rows
        if row["section"] == "统计摘要"
    }
    assert summary["引用记录数"] == "1"
    assert summary["引用图唯一边数"] == "1"
    assert "未匹配引用记录" not in summary


def test_deduplicated_author_and_venue_provenance_follow_source_records():
    crossref = Paper(
        paper_id="crossref:10.1000/merged",
        doi="10.1000/merged",
        title="Merged paper",
        year=2024,
        venue="Journal A",
        authors=["Alice Smith"],
        source=["crossref"],
        raw={
            "DOI": "10.1000/merged",
            "title": ["Merged paper"],
            "issued": {"date-parts": [[2024]]},
            "container-title": ["Journal A"],
            "author": [
                {
                    "given": "Alice",
                    "family": "Smith",
                    "affiliation": [{"name": "Cross University"}],
                }
            ],
        },
    )
    openalex = Paper(
        paper_id="openalex:10.1000/merged",
        doi="10.1000/merged",
        title="Merged paper",
        year=2024,
        venue=None,
        authors=["Bob Jones"],
        source=["openalex"],
        raw={
            "id": "https://openalex.org/W1",
            "doi": "https://doi.org/10.1000/merged",
            "title": "Merged paper",
            "publication_year": 2024,
            "authorships": [
                {
                    "author": {"display_name": "Bob Jones"},
                    "institutions": [{"display_name": "Open University"}],
                }
            ],
        },
    )
    merged = deduplicate_papers([crossref, openalex]).unique_papers[0]

    authors = align_authors([merged])
    venues = align_venues([merged])

    authors_by_name = {author.name: author for author in authors}
    assert set(authors_by_name) == {"Alice Smith", "Bob Jones"}
    assert authors_by_name["Alice Smith"].affiliation == "Cross University"
    assert authors_by_name["Alice Smith"].source == ["crossref"]
    assert authors_by_name["Bob Jones"].affiliation == "Open University"
    assert authors_by_name["Bob Jones"].source == ["openalex"]
    assert len(venues) == 1
    assert venues[0].name == "Journal A"
    assert venues[0].source == ["crossref"]


def test_pipeline_preserves_source_status_and_entity_and_citation_diagnostics():
    papers = [
        make_paper(
            "paper-1",
            year=2023,
            venue="Journal of Reliable Systems",
            authors=["Alice Smith"],
        ),
        make_paper(
            "paper-2",
            year=2024,
            venue="Journal of Reliable Systems",
            authors=["Bob Jones"],
        ),
        make_paper(
            "paper-3",
            year=2024,
            venue="Other Venue",
            authors=["Carol Lee"],
        ),
    ]
    source_results = [
        aggregator.SourceFetchResult("crossref", "success", 2),
        aggregator.SourceFetchResult("openalex", "empty", 0),
        aggregator.SourceFetchResult(
            "semantic_scholar",
            "failed",
            0,
            error_type="RateLimitError",
            error_message="rate limited",
        ),
    ]
    citations = [
        Citation("record-1", "paper-1", "paper-2", "openalex"),
        Citation("record-2", "paper-1", "paper-2", "crossref"),
        Citation("record-3", "missing", "paper-3", "openalex"),
    ]

    result = run_pipeline(
        "reliable systems",
        2023,
        2024,
        papers,
        citations,
        source_results=source_results,
    )

    assert result.source_statuses == {
        "crossref": "success",
        "openalex": "empty",
        "semantic_scholar": "failed",
    }
    assert result.source_errors == {
        "semantic_scholar": "rate limited"
    }
    assert result.citation_record_count == 2
    assert result.citation_edge_count == 1
    assert result.citation_count == 2
    assert result.unmatched_citation_count == 1
    assert result.unmatched_citation_reasons == {
        "source_paper_not_found": 1
    }
    assert {author.name for author in result.authors} == {
        "Alice Smith",
        "Bob Jones",
        "Carol Lee",
    }
    assert any(
        venue.name == "Journal of Reliable Systems"
        and venue.paper_ids == ["paper-1", "paper-2"]
        for venue in result.venues
    )


def test_pipeline_captures_analysis_errors_and_returns_partial_result(
    monkeypatch,
):
    import src.pipeline as pipeline_module

    monkeypatch.setattr(
        pipeline_module,
        "extract_keywords",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            RuntimeError("keyword extraction failed")
        ),
    )

    result = run_pipeline(
        "partial failure",
        2023,
        2024,
        [make_paper("paper-1", authors=["Alice Smith"])],
    )

    assert result.errors["keywords"] == "keyword extraction failed"
    assert result.papers[0].paper_id == "paper-1"
    assert result.authors[0].name == "Alice Smith"


def test_keyword_graph_reuses_keywords_limits_pairs_and_records_scale(
    monkeypatch,
):
    papers = [
        make_paper(
            "paper-1",
            keywords=["alpha", "beta", "gamma", "delta"],
        ),
        make_paper("paper-2", keywords=["alpha", "beta", "gamma"]),
        make_paper("paper-3", keywords=["delta"]),
    ]
    keywords = extract_keywords(papers, top_n=None)

    monkeypatch.setattr(
        keyword_graph_module,
        "extract_keywords",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("keyword extraction was repeated")
        ),
    )
    graph = keyword_graph_module.build_keyword_graph(
        papers,
        keywords=keywords,
        min_edge_support=2,
        max_keywords_per_paper=2,
    )

    nodes = {
        attributes["term"]: node
        for node, attributes in graph.nodes(data=True)
    }
    assert graph.has_edge(nodes["alpha"], nodes["beta"])
    assert graph[nodes["alpha"]][nodes["beta"]]["weight"] == 2
    assert graph.number_of_edges() == 1
    assert graph.graph["node_count"] == graph.number_of_nodes()
    assert graph.graph["edge_count"] == graph.number_of_edges()
    assert graph.graph["max_keywords_per_paper"] == 2
    assert graph.graph["min_edge_support"] == 2
    assert graph.graph["candidate_pair_count"] <= 6
    assert graph.graph["truncated_paper_count"] >= 1


def test_export_includes_entities_citation_metrics_and_graph_scale(tmp_path):
    papers = [
        make_paper(
            "paper-1",
            year=2023,
            venue="Journal of Reliable Systems",
            authors=["Alice Smith"],
            keywords=["reliability"],
        ),
        make_paper(
            "paper-2",
            year=2024,
            venue="Journal of Reliable Systems",
            authors=["Bob Jones"],
            keywords=["reliability"],
        ),
        make_paper(
            "paper-3",
            year=2024,
            venue="Other Venue",
            authors=["Carol Lee"],
            keywords=["reliability"],
        ),
    ]
    result = run_pipeline(
        "reliable systems",
        2023,
        2024,
        papers,
        [
            Citation("record-1", "paper-1", "paper-2", "openalex"),
            Citation("record-2", "paper-1", "paper-2", "crossref"),
            Citation("record-3", "missing", "paper-3", "openalex"),
        ],
    )

    csv_path = export_report(result, "csv", output_dir=tmp_path)
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    summary = {
        row["item"]: row["value"]
        for row in rows
        if row["section"] == "统计摘要"
    }
    assert summary["引用记录数"] == "2"
    assert summary["引用图唯一边数"] == "1"
    assert summary["未匹配引用记录"] == "1"
    assert {row["section"] for row in rows} >= {
        "作者与机构",
        "期刊与会议",
        "引用覆盖",
        "关键词图规模",
    }

    markdown_path = export_report(result, "markdown", output_dir=tmp_path)
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "## 作者与机构" in markdown
    assert "## 期刊与会议" in markdown
    assert "## 引用覆盖" in markdown
    assert "## 关键词图规模" in markdown
