from copy import deepcopy
import math

import networkx as nx

import pytest

from src.analysis.citation_graph import build_citation_graph
from src.analysis.graph_metrics import (
    GraphMetrics,
    compute_graph_metrics,
    graph_to_edge_table,
    graph_to_node_table,
)
from src.analysis.keyword_graph import build_keyword_graph
from src.models import Citation, Paper
from src.utils.errors import ValidationError


def make_paper(paper_id, *, keywords=None, year=2024, title=""):
    return Paper(
        paper_id=paper_id,
        doi=None,
        title=title,
        year=year,
        keywords=[] if keywords is None else keywords,
        source=["test"],
        raw={"id": paper_id},
    )


def keyword_nodes(graph):
    return {
        attributes["term"]: node
        for node, attributes in graph.nodes(data=True)
    }


def test_empty_papers_return_empty_undirected_graph():
    graph = build_keyword_graph([])

    assert isinstance(graph, nx.Graph)
    assert not graph.is_directed()
    assert graph.number_of_nodes() == 0
    assert graph.number_of_edges() == 0


def test_keyword_graph_aggregates_cooccurrence_weights_and_keeps_isolates():
    papers = [
        make_paper("paper-1", keywords=["alpha", "beta"]),
        make_paper("paper-2", keywords=["alpha", "beta", "gamma"]),
        make_paper("paper-3", keywords=["delta"]),
        make_paper("paper-4", keywords=["alpha"]),
    ]

    graph = build_keyword_graph(papers)
    nodes = keyword_nodes(graph)

    assert set(nodes) == {"alpha", "beta", "delta", "gamma"}
    assert graph.number_of_edges() == 1
    assert graph[nodes["alpha"]][nodes["beta"]]["weight"] == 2
    assert graph[nodes["alpha"]][nodes["beta"]]["paper_ids"] == [
        "paper-1",
        "paper-2",
    ]
    assert not graph.has_edge(nodes["alpha"], nodes["gamma"])
    assert not graph.has_edge(nodes["beta"], nodes["gamma"])
    assert graph.graph["skipped_low_support_edge_count"] == 2
    assert graph.degree(nodes["delta"]) == 0
    assert graph.nodes[nodes["alpha"]]["paper_count"] == 3
    assert graph.nodes[nodes["alpha"]]["paper_ids"] == [
        "paper-1",
        "paper-2",
        "paper-4",
    ]
    assert graph.nodes[nodes["alpha"]]["frequency_by_year"] == {2024: 3}
    assert graph.nodes[nodes["alpha"]]["keyword_id"]


def test_keyword_graph_order_is_independent_of_paper_input_order():
    papers = [
        make_paper("paper-b", keywords=["beta", "alpha"]),
        make_paper("paper-a", keywords=["alpha", "gamma"]),
        make_paper("paper-c", keywords=["delta"]),
    ]

    forward = build_keyword_graph(papers)
    reverse = build_keyword_graph(list(reversed(papers)))

    assert list(forward.nodes()) == list(reverse.nodes())
    assert list(forward.edges(data=True)) == list(reverse.edges(data=True))


def test_keyword_graph_does_not_silently_cap_keywords_at_fifty():
    terms = [
        f"topic{chr(97 + index // 26)}{chr(97 + index % 26)}"
        for index in range(60)
    ]
    graph = build_keyword_graph(
        [make_paper("paper-1", keywords=terms)]
    )

    assert graph.number_of_nodes() == 60
    assert set(keyword_nodes(graph)) == {term.casefold() for term in terms}


def make_citation(
    citation_id,
    source_paper_id,
    target_paper_id,
    source="openalex",
):
    return Citation(
        citation_id=citation_id,
        source_paper_id=source_paper_id,
        target_paper_id=target_paper_id,
        source=source,
    )


def test_empty_citations_return_empty_directed_graph():
    graph = build_citation_graph([])

    assert isinstance(graph, nx.DiGraph)
    assert graph.is_directed()
    assert graph.number_of_nodes() == 0
    assert graph.number_of_edges() == 0


def test_citation_graph_preserves_direction_and_aggregates_duplicate_edges():
    citations = [
        make_citation("citation-1", "paper-a", "paper-b", "openalex"),
        make_citation("citation-2", "paper-a", "paper-b", "crossref"),
        make_citation("citation-3", "paper-b", "paper-b"),
        make_citation("citation-4", "paper-c", "paper-d", "semantic_scholar"),
    ]

    graph = build_citation_graph(citations)

    assert list(graph.nodes()) == ["paper-a", "paper-b", "paper-c", "paper-d"]
    assert list(graph.edges()) == [
        ("paper-b", "paper-a"),
        ("paper-b", "paper-b"),
        ("paper-d", "paper-c"),
    ]
    assert graph.has_edge("paper-b", "paper-a")
    assert not graph.has_edge("paper-a", "paper-b")
    assert graph["paper-b"]["paper-a"]["weight"] == 2
    assert graph["paper-b"]["paper-a"]["relation"] == "cites"
    assert graph["paper-b"]["paper-a"]["source_paper_id"] == "paper-a"
    assert graph["paper-b"]["paper-a"]["target_paper_id"] == "paper-b"
    assert graph["paper-b"]["paper-a"]["citation_ids"] == [
        "citation-1",
        "citation-2",
    ]
    assert graph["paper-b"]["paper-a"]["sources"] == ["crossref", "openalex"]
    assert graph.has_edge("paper-b", "paper-b")
    assert graph["paper-b"]["paper-b"]["weight"] == 1
    assert graph.nodes["paper-a"]["node_type"] == "paper"
    assert graph.nodes["paper-a"]["label"] == "paper-a"
    assert graph["paper-d"]["paper-c"]["citation_ids"] == ["citation-4"]


def test_citation_graph_skips_missing_endpoint_ids_and_missing_citation_ids():
    citations = [
        make_citation(None, "paper-a", "paper-b"),
        make_citation("missing-source", None, "paper-x"),
        make_citation("blank-source", " ", "paper-y"),
        make_citation("missing-target", "paper-z", None),
        make_citation("blank-target", "paper-z", ""),
    ]

    graph = build_citation_graph(citations)

    assert list(graph.nodes()) == ["paper-a", "paper-b"]
    assert list(graph.edges()) == [("paper-b", "paper-a")]
    assert graph["paper-b"]["paper-a"]["citation_ids"] == []
    assert graph["paper-b"]["paper-a"]["sources"] == ["openalex"]


def test_citation_pagerank_ranks_a_cited_authority_above_all_citers():
    citations = [
        make_citation(
            f"citation-{index}",
            "authority-paper",
            f"citer-{index}",
        )
        for index in range(10)
    ]

    graph = build_citation_graph(citations)
    metrics = compute_graph_metrics(graph)

    assert graph.has_edge("citer-0", "authority-paper")
    assert metrics.pagerank["authority-paper"] > max(
        metrics.pagerank[f"citer-{index}"]
        for index in range(10)
    )


def test_citation_graph_order_is_independent_of_input_order():
    citations = [
        make_citation("citation-b", "paper-b", "paper-c"),
        make_citation("citation-a", "paper-a", "paper-c"),
        make_citation("citation-self", "paper-b", "paper-b"),
    ]

    forward = build_citation_graph(citations)
    reverse = build_citation_graph(list(reversed(citations)))

    assert list(forward.nodes()) == list(reverse.nodes())
    assert list(forward.edges(data=True)) == list(reverse.edges(data=True))


@pytest.mark.parametrize("citations", [None, (), [{"source": "paper-a"}]])
def test_citation_graph_rejects_invalid_inputs(citations):
    with pytest.raises(ValidationError, match="citations"):
        build_citation_graph(citations)


def test_citation_graph_rejects_missing_source_provenance():
    citation = make_citation("citation-1", "paper-a", "paper-b")
    citation.source = ""

    with pytest.raises(ValidationError, match="source"):
        build_citation_graph([citation])


def test_empty_graph_returns_empty_metrics():
    metrics = compute_graph_metrics(nx.Graph())

    assert isinstance(metrics, GraphMetrics)
    assert metrics.node_count == 0
    assert metrics.edge_count == 0
    assert metrics.degree_centrality == {}
    assert metrics.pagerank == {}


def test_single_node_and_isolated_nodes_produce_finite_metrics():
    graph = nx.Graph()
    graph.add_nodes_from(["isolated", "connected-a", "connected-b"])
    graph.add_edge("connected-a", "connected-b")

    metrics = compute_graph_metrics(graph)

    assert metrics.degree_centrality["isolated"] == 0
    assert metrics.degree_centrality["connected-a"] == 0.5
    assert metrics.degree_centrality["connected-b"] == 0.5
    assert 0 < metrics.pagerank["isolated"] < 1
    assert sum(metrics.pagerank.values()) == pytest.approx(1)

    single = compute_graph_metrics(nx.Graph([("only", "only")]))
    assert single.degree_centrality == {"only": 1.0}
    assert single.pagerank == {"only": 1.0}


def test_directed_metrics_use_edge_direction_and_pagerank_order():
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "b"), ("b", "c")])

    metrics = compute_graph_metrics(graph)

    assert metrics.is_directed
    assert metrics.degree_centrality == {
        "a": pytest.approx(0.5),
        "b": pytest.approx(1.0),
        "c": pytest.approx(0.5),
    }
    assert list(metrics.pagerank) == ["a", "b", "c"]
    assert metrics.pagerank["c"] > metrics.pagerank["b"] > metrics.pagerank["a"]
    assert sum(metrics.pagerank.values()) == pytest.approx(1)


def test_valid_positive_weights_are_used_for_pagerank():
    graph = nx.Graph()
    graph.add_edge("a", "b", weight=9)
    graph.add_edge("b", "c", weight=1)

    metrics = compute_graph_metrics(graph)

    assert not metrics.used_unweighted_pagerank
    assert metrics.pagerank["b"] > metrics.pagerank["a"]
    assert metrics.pagerank["a"] > metrics.pagerank["c"]
    assert sum(metrics.pagerank.values()) == pytest.approx(1)


@pytest.mark.parametrize("weight", [0, -1, float("nan"), float("inf")])
def test_invalid_or_zero_weights_fall_back_to_unweighted_pagerank(weight):
    graph = nx.Graph()
    graph.add_edge("a", "b", weight=weight)
    graph.add_nodes_from(["isolated"])

    metrics = compute_graph_metrics(graph)

    assert metrics.used_unweighted_pagerank
    assert all(math.isfinite(value) for value in metrics.pagerank.values())
    assert sum(metrics.pagerank.values()) == pytest.approx(1)


def test_high_degree_node_remains_finite_and_most_central():
    graph = nx.star_graph(2000)

    metrics = compute_graph_metrics(graph)

    assert metrics.node_count == 2001
    assert metrics.degree_centrality[0] == pytest.approx(1)
    assert metrics.degree_centrality[1] == pytest.approx(1 / 2000)
    assert metrics.pagerank[0] > metrics.pagerank[1]
    assert all(math.isfinite(value) for value in metrics.pagerank.values())


def test_metrics_do_not_mutate_the_input_graph():
    graph = nx.Graph()
    graph.add_node("a", label="A")
    graph.add_edge("a", "b", weight=0)
    original = deepcopy(graph)

    compute_graph_metrics(graph)

    assert nx.utils.graphs_equal(graph, original)


@pytest.mark.parametrize("graph", [None, [("a", "b")], {"a": "b"}])
def test_metric_computation_rejects_non_graph_inputs(graph):
    with pytest.raises(ValidationError, match="graph"):
        compute_graph_metrics(graph)


def test_node_and_edge_tables_are_deterministic_and_include_metrics():
    graph = nx.DiGraph()
    graph.add_node("b", node_type="paper", label="Paper B")
    graph.add_node("a", node_type="paper", label="Paper A")
    graph.add_edge(
        "a",
        "b",
        weight=2,
        relation="citation",
        citation_ids=["citation-1", "citation-2"],
    )

    node_rows = graph_to_node_table(graph)
    edge_rows = graph_to_edge_table(graph)

    assert [row["node_id"] for row in node_rows] == ["a", "b"]
    assert node_rows[0]["label"] == "Paper A"
    assert node_rows[0]["out_degree"] == 1
    assert node_rows[0]["in_degree"] == 0
    assert node_rows[0]["degree_centrality"] == pytest.approx(1)
    assert node_rows[0]["pagerank"] > 0
    assert edge_rows == [
        {
            "source": "a",
            "target": "b",
            "weight": 2,
            "relation": "citation",
            "citation_ids": ["citation-1", "citation-2"],
        }
    ]


def test_empty_graph_tables_are_empty():
    graph = nx.Graph()

    assert graph_to_node_table(graph) == []
    assert graph_to_edge_table(graph) == []


def test_exported_tables_do_not_alias_nested_graph_attributes():
    graph = nx.DiGraph()
    graph.add_node("a", node_type="paper", citation_ids=["citation-1"])
    graph.add_edge(
        "a",
        "b",
        sources=["openalex"],
        citation_ids=["citation-1"],
    )

    node_rows = graph_to_node_table(graph)
    edge_rows = graph_to_edge_table(graph)
    node_rows[0]["citation_ids"].append("node-mutation")
    edge_rows[0]["sources"].append("edge-mutation")

    assert graph.nodes["a"]["citation_ids"] == ["citation-1"]
    assert graph["a"]["b"]["sources"] == ["openalex"]


def test_undirected_edge_table_has_canonical_endpoint_order():
    forward = nx.Graph()
    forward.add_edge("a", "b", weight=1)
    reverse = nx.Graph()
    reverse.add_edge("b", "a", weight=1)

    assert graph_to_edge_table(forward) == graph_to_edge_table(reverse)
    assert graph_to_edge_table(reverse) == [
        {"source": "a", "target": "b", "weight": 1}
    ]


def test_graph_public_functions_are_exported_from_analysis_package():
    from src.analysis import (
        GraphMetrics as ExportedGraphMetrics,
        build_citation_graph as exported_build_citation_graph,
        build_keyword_graph as exported_build_keyword_graph,
        compute_graph_metrics as exported_compute_graph_metrics,
        graph_to_edge_table as exported_graph_to_edge_table,
        graph_to_node_table as exported_graph_to_node_table,
    )

    assert ExportedGraphMetrics is GraphMetrics
    assert exported_build_citation_graph is build_citation_graph
    assert exported_build_keyword_graph is build_keyword_graph
    assert exported_compute_graph_metrics is compute_graph_metrics
    assert exported_graph_to_edge_table is graph_to_edge_table
    assert exported_graph_to_node_table is graph_to_node_table
