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
