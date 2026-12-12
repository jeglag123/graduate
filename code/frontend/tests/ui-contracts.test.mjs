import assert from "node:assert/strict";
import test from "node:test";

import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const vite = await createServer({
  root: process.cwd(),
  appType: "custom",
  logLevel: "silent",
  server: { middlewareMode: true },
});

test.after(async () => {
  await vite.close();
});

async function loadModule(path) {
  return vite.ssrLoadModule(path);
}

function render(element) {
  return renderToStaticMarkup(element);
}

function baseResult(overrides = {}) {
  return {
    job_id: "a".repeat(32),
    status: "completed",
    is_demo: true,
    query: {
      topic: "reliability",
      start_year: 2023,
      end_year: 2024,
    },
    summary: {
      total_count: 2,
      unique_count: 2,
      duplicate_count: 0,
      duplicate_rate: 0,
      citation_record_count: 1,
      citation_edge_count: 1,
      candidate_reference_count: 1,
      unmatched_citation_count: 0,
      source_count: 1,
    },
    sources: [],
    papers: [],
    citations: [],
    authors: [],
    venues: [],
    keywords: [],
    trend: {
      papers_by_year: [
        { year: 2023, count: 1 },
        { year: 2024, count: 1 },
      ],
      keyword_frequency_by_year: [],
      rising_keywords: [],
      stable_keywords: [],
      declining_keywords: ["latency"],
      emerging_keywords: [],
      insufficient_data_keywords: [],
      growth_rates: { latency: -0.3 },
      comparison_windows: [
        { term: "latency", start_year: 2023, end_year: 2024 },
      ],
      thresholds: {},
    },
    graphs: {
      keywords: {
        directed: false,
        nodes: [],
        edges: [],
        metadata: {},
      },
      citations: {
        directed: true,
        nodes: [],
        edges: [],
        metadata: {},
      },
    },
    limits: { papers: 500, keywords: 200 },
    totals: { papers: 2, keywords: 0 },
    suggestions: [],
    diagnostics: {
      errors: {},
      readiness_messages: [],
      unmatched_citation_reasons: {},
    },
    generated_at: "2026-12-12T00:00:00Z",
    ...overrides,
  };
}

test("citation table labels graph source as citing paper", async () => {
  const { CitationTable } = await loadModule(
    "/src/features/citations/CitationsView.tsx",
  );
  const papers = new Map([
    [
      "citing",
      {
        paper_id: "citing",
        doi: null,
        title: "Citing Paper",
        year: 2024,
        venue: null,
        authors: [],
        keywords: [],
        abstract: null,
        citation_count: 1,
        source: [],
        merged_paper_ids: [],
      },
    ],
    [
      "cited",
      {
        paper_id: "cited",
        doi: null,
        title: "Cited Paper",
        year: 2023,
        venue: null,
        authors: [],
        keywords: [],
        abstract: null,
        citation_count: 4,
        source: [],
        merged_paper_ids: [],
      },
    ],
  ]);

  const markup = render(
    React.createElement(CitationTable, {
      edges: [{ source: "citing", target: "cited", weight: 2 }],
      papers,
    }),
  );

  assert.match(markup, />引用论文</);
  assert.match(markup, />被引论文</);
  assert.match(markup, /Citing Paper/);
  assert.match(markup, /Cited Paper/);
  assert.doesNotMatch(markup, />被引论文<\/th><th[^>]*>引用论文/);
});

test("analysis diagnostics render pipeline errors and result limits", async () => {
  const { AnalysisDiagnostics } = await loadModule(
    "/src/features/results/AnalysisDiagnostics.tsx",
  );
  const result = baseResult({
    papers: new Array(500).fill(null),
    limits: { papers: 500, keywords: 200 },
    totals: { papers: 640, keywords: 240 },
    diagnostics: {
      errors: { trend: "trend analysis failed" },
      readiness_messages: ["suggestions skipped"],
      unmatched_citation_reasons: {},
    },
  });

  const markup = render(
    React.createElement(AnalysisDiagnostics, { result }),
  );

  assert.match(markup, /分析组件异常/);
  assert.match(markup, /trend analysis failed/);
  assert.match(markup, /640/);
  assert.match(markup, /240/);
});

test("search form exposes cache, timeout, and reference-cost controls", async () => {
  const { SearchForm } = await loadModule(
    "/src/features/search/SearchForm.tsx",
  );
  const draft = {
    topic: "reliability",
    startYear: "2023",
    endYear: "2026",
    sources: ["crossref"],
    limitPerSource: "20",
    timeoutSeconds: "45",
    forceRefresh: false,
    includeReferences: true,
  };

  const markup = render(
    React.createElement(SearchForm, {
      value: draft,
      onChange: () => {},
      onSubmit: () => {},
      isSubmitting: false,
    }),
  );

  assert.match(markup, /强制刷新/);
  assert.match(markup, /总超时/);
  assert.match(markup, /引用元数据/);
  assert.match(markup, /增加响应体/);
});

test("trend view provides an accessible yearly table and threshold copy", async () => {
  const { TrendsView } = await loadModule(
    "/src/features/trends/TrendsView.tsx",
  );
  const markup = render(
    React.createElement(TrendsView, { result: baseResult() }),
  );

  assert.match(markup, /<table/);
  assert.match(markup, /年度论文数/);
  assert.match(markup, /负增长超过稳定带/);
});

test("inactive tabs do not reference missing panels", async () => {
  const { ResultViewTabs } = await loadModule(
    "/src/features/results/ResultViewTabs.tsx",
  );
  const markup = render(
    React.createElement(ResultViewTabs, {
      activeView: "overview",
      onChange: () => {},
    }),
  );

  assert.match(markup, /aria-controls="result-panel-overview"/);
  assert.doesNotMatch(markup, /aria-controls="result-panel-trends"/);
});

test("core paper actions meet the 40px touch target", async () => {
  const { CorePaperList } = await loadModule(
    "/src/features/papers/CorePaperList.tsx",
  );
  const paper = {
    paper_id: "paper-1",
    doi: "10.1000/example",
    title: "Reliable service paper",
    year: 2024,
    venue: "Reliable Systems",
    authors: ["Alice Chen"],
    keywords: ["reliability"],
    abstract: null,
    citation_count: 10,
    source: ["crossref"],
    merged_paper_ids: [],
  };
  const markup = render(
    React.createElement(CorePaperList, {
      papers: [paper, { ...paper, paper_id: "paper-2" }],
      limit: 1,
      onSelectPaper: () => {},
      onViewAll: () => {},
    }),
  );

  assert.ok((markup.match(/min-h-10/g) ?? []).length >= 3);
});

test("network graph renders a visible self-loop edge", async () => {
  const { NetworkGraph } = await loadModule(
    "/src/charts/NetworkGraph.tsx",
  );
  const markup = render(
    React.createElement(NetworkGraph, {
      nodes: [
        {
          node_id: "paper-1",
          degree: 2,
          in_degree: 1,
          out_degree: 1,
        },
      ],
      edges: [{ source: "paper-1", target: "paper-1", weight: 1 }],
      selectedId: null,
      onSelect: () => {},
      directed: true,
      ariaLabel: "self-loop graph",
    }),
  );

  assert.match(markup, /data-edge-kind="self-loop"/);
});

test("network layout stops at a deterministic fixed position", async () => {
  const { layoutNetwork } = await loadModule(
    "/src/charts/network/networkLayout.ts",
  );
  const nodes = [
    { node_id: "alpha", label: "alpha", degree: 3, degree_centrality: 1 },
    { node_id: "beta", label: "beta", degree: 2, degree_centrality: 0.6 },
    { node_id: "gamma", label: "gamma", degree: 1, degree_centrality: 0.2 },
  ];
  const edges = [
    { source: "alpha", target: "beta", weight: 4 },
    { source: "beta", target: "gamma", weight: 2 },
  ];

  const first = layoutNetwork({
    nodes,
    edges,
    variant: "keyword",
  });
  const second = layoutNetwork({
    nodes,
    edges,
    variant: "keyword",
  });

  assert.deepEqual(first.nodes, second.nodes);
  assert.ok(
    first.nodes.every(
      (node) => Number.isFinite(node.x) && Number.isFinite(node.y),
    ),
  );
});

test("network edge cap keeps the highest weighted stable edges", async () => {
  const { selectNetworkEdges } = await loadModule(
    "/src/charts/network/networkSelection.ts",
  );
  const nodes = ["a", "b", "c", "d"].map((id) => ({
    node_id: id,
    label: id,
  }));
  const edges = [
    { source: "a", target: "b", weight: 2 },
    { source: "b", target: "c", weight: 9 },
    { source: "c", target: "d", weight: 5 },
    { source: "a", target: "d", weight: 7 },
    { source: "d", target: "d", weight: 1 },
  ];

  const selection = selectNetworkEdges(nodes, edges, 3);

  assert.deepEqual(
    selection.edges.map((edge) => edge.weight),
    [9, 7, 5],
  );
  assert.equal(selection.hiddenCount, 2);
});

test("network adjacency helper includes both directions and the selected node", async () => {
  const { adjacentNodeIds } = await loadModule(
    "/src/charts/network/networkSelection.ts",
  );
  const edges = [
    { source: "citing", target: "cited", weight: 1 },
    { source: "other", target: "citing", weight: 1 },
    { source: "self", target: "self", weight: 1 },
  ];

  assert.deepEqual(
    [...adjacentNodeIds("citing", edges)].sort(),
    ["cited", "citing", "other"],
  );
  assert.deepEqual([...adjacentNodeIds("self", edges)], ["self"]);
  assert.deepEqual([...adjacentNodeIds(null, edges)], []);
});

test("network labels avoid overlap at the mobile display size", async () => {
  const { layoutNetwork } = await loadModule(
    "/src/charts/network/networkLayout.ts",
  );
  const nodes = [
    "microservice reliability architecture",
    "observability",
    "fault tolerance",
    "distributed tracing",
    "cloud native security",
  ].map((label, index) => ({
    node_id: `node-${index}`,
    label,
    degree: 5 - index,
    degree_centrality: 1 - index * 0.15,
  }));
  const layout = layoutNetwork({
    nodes,
    edges: [],
    variant: "keyword",
  });

  const boxes = layout.nodes.map((node) => ({
    left: node.labelX - node.labelWidth / 2,
    right: node.labelX + node.labelWidth / 2,
    top: node.labelY - 8,
    bottom: node.labelY + 8,
  }));
  for (let leftIndex = 0; leftIndex < boxes.length; leftIndex += 1) {
    for (
      let rightIndex = leftIndex + 1;
      rightIndex < boxes.length;
      rightIndex += 1
    ) {
      const left = boxes[leftIndex];
      const right = boxes[rightIndex];
      const overlaps =
        left.left < right.right &&
        left.right > right.left &&
        left.top < right.bottom &&
        left.bottom > right.top;
      assert.equal(overlaps, false);
    }
  }
});

test("citation diagnostics translate raw reasons and suggest recovery", async () => {
  const { citationDiagnostic } = await loadModule(
    "/src/lib/diagnostics.ts",
  );

  const missing = citationDiagnostic("reference_not_in_result_set");
  assert.match(missing.title, /不在当前结果集/);
  assert.match(missing.explanation, /参考文献/);
  assert.match(missing.suggestion, /扩大|上限|来源/);
  assert.doesNotMatch(missing.title, /reference_not_in_result_set/);
});

test("empty citation view explains the reason and next step in Chinese", async () => {
  const { CitationsView } = await loadModule(
    "/src/features/citations/CitationsView.tsx",
  );
  const result = baseResult({
    summary: {
      ...baseResult().summary,
      citation_record_count: 0,
      citation_edge_count: 0,
      candidate_reference_count: 2,
      unmatched_citation_count: 2,
    },
    diagnostics: {
      errors: {},
      readiness_messages: [],
      unmatched_citation_reasons: {
        reference_not_in_result_set: 2,
      },
    },
  });

  const markup = render(
    React.createElement(CitationsView, { result }),
  );

  assert.match(markup, /参考文献不在当前结果集/);
  assert.match(markup, /扩大每源返回上限/);
  assert.match(markup, /未匹配原因与恢复建议/);
});

test("job progress leaves room for the sticky mobile header", async () => {
  const { JobProgress } = await loadModule(
    "/src/features/jobs/JobProgress.tsx",
  );
  const markup = render(
    React.createElement(JobProgress, {
      job: {
        job_id: "a".repeat(32),
        status: "running",
        progress: 20,
        current_stage: "loading_demo",
        topic: "demo",
        is_demo: true,
        created_at: "2026-12-12T00:00:00Z",
        started_at: "2026-12-12T00:00:00Z",
        finished_at: null,
        duration_seconds: null,
        timeout_seconds: 30,
        sources: [],
        errors: [],
        report_formats: [],
      },
      isCancelling: false,
      pollNotice: null,
      onCancel: () => {},
    }),
  );

  assert.match(markup, /scroll-mt-/);
});

test("active job storage survives refresh and clears explicitly", async () => {
  const values = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
  };

  const storage = await loadModule("/src/lib/storage.ts");
  const jobId = "b".repeat(32);
  storage.rememberActiveJob(jobId);

  assert.equal(storage.loadActiveJobId(), jobId);
  storage.clearActiveJob();
  assert.equal(storage.loadActiveJobId(), null);

  delete globalThis.window;
});
