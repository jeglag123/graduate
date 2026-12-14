import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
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

function paperFixture(overrides = {}) {
  return {
    paper_id: "paper-1",
    doi: "10.1000/example",
    title: "Reliable service paper",
    year: 2024,
    venue: "Reliable Systems",
    authors: ["Alice Chen"],
    keywords: ["reliability"],
    abstract: "A study of reliable services.",
    citation_count: 10,
    source: ["crossref"],
    merged_paper_ids: [],
    authors_available: true,
    metadata_completeness: {
      authors: true,
      abstract: true,
      doi: true,
      venue: true,
      year: true,
      keywords: true,
    },
    quality_flags: [],
    ...overrides,
  };
}

function authorFixture(overrides = {}) {
  return {
    author_id: "author-1",
    name: "Alice Chen",
    aliases: [],
    affiliation: null,
    paper_ids: ["paper-1"],
    source: ["crossref"],
    suspected_author_ids: [],
    ...overrides,
  };
}

function venueFixture(overrides = {}) {
  return {
    venue_id: "venue-1",
    name: "Reliable Systems",
    paper_ids: ["paper-1"],
    paper_count: 1,
    average_citation_count: 10,
    source: ["crossref"],
    ...overrides,
  };
}

function directionFixture(overrides = {}) {
  return {
    direction_id: "emerging:alpha+beta",
    title: "alpha 与 beta：新兴方向线索",
    direction_type: "emerging",
    keywords: ["alpha", "beta"],
    evidence: {
      keyword_evidence: [
        {
          term: "alpha",
          trend_category: "emerging",
          frequency_by_year: [
            { year: 2023, count: 1 },
            { year: 2024, count: 4 },
          ],
          growth_rate: 1,
          degree: 3,
          degree_centrality: 0.75,
          citation_support: 10,
          paper_count: 4,
        },
      ],
      cooccurrence_support: 3,
      cooccurrence_pairs: [],
      citation_support: 10,
      citation_edge_support: 1,
      signal_components: {
        growth: 1,
        centrality: 0.75,
        citation: 0.8,
      },
      signal_weights: {
        growth: 0.38,
        centrality: 0.18,
        citation: 0.16,
      },
      summary: "增长、中心性与引用证据均可追溯。",
    },
    reason: "该方向由趋势、图与引用线索共同支持，仅作为候选线索。",
    representative_paper_ids: ["paper-1"],
    related_papers: [],
    confidence: 0.84,
    data_gaps: ["当前结果集没有更多引用边。"],
    related_paper_note: "相关论文已排除代表论文和重复 DOI。",
    signal_type: "heuristic",
    ...overrides,
  };
}

function legacyDirectionTodo(overrides = {}) {
  const jobId = "a".repeat(32);
  const direction = directionFixture();
  return {
    id: `${jobId}:${direction.direction_id}`,
    jobId,
    directionId: direction.direction_id,
    title: direction.title,
    directionType: direction.direction_type,
    keywords: ["alpha", "beta"],
    representativePapers: [
      {
        paperId: "paper-1",
        title: "Representative reliability study",
        doi: "10.1000/representative",
        year: 2024,
        source: ["crossref"],
      },
    ],
    paperIds: ["paper-1"],
    addedAt: "2026-12-13T08:30:00.000Z",
    query: {
      topic: "reliability",
      startYear: 2023,
      endYear: 2024,
    },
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

test("search form exposes cache and timeout controls without retired metadata", async () => {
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
    includeLowQuality: false,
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
  assert.doesNotMatch(markup, /引用元数据/);
  assert.doesNotMatch(markup, /Semantic Scholar/);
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

test("optional author formatting returns null instead of placeholder copy", async () => {
  const { formatAuthors } = await loadModule("/src/lib/paperMetadata.ts");

  assert.equal(formatAuthors([]), null);
  assert.equal(formatAuthors([" ", ""]), null);
  assert.equal(formatAuthors(["Alice Chen"]), "Alice Chen");
});

test("paper cards omit missing-author copy and show metadata completeness", async () => {
  const { PapersView } = await loadModule(
    "/src/features/papers/PapersView.tsx",
  );
  const missingAuthors = paperFixture({
    paper_id: "paper-missing",
    title: "Paper without authors",
    authors: [],
    authors_available: false,
    metadata_completeness: {
      authors: false,
      abstract: true,
      doi: true,
      venue: true,
      year: true,
      keywords: true,
    },
  });
  const complete = paperFixture({ paper_id: "paper-complete" });

  const markup = render(
    React.createElement(PapersView, {
      papers: [missingAuthors, complete],
      authors: [authorFixture()],
      venues: [venueFixture()],
      onSelectPaper: () => {},
    }),
  );

  assert.doesNotMatch(markup, /作者信息待补充/);
  assert.match(markup, /元数据部分缺失/);
  assert.match(markup, /元数据完整/);
  assert.match(markup, /Paper without authors/);
});

test("author and venue rankings skip empty values and only use returned entities", async () => {
  const { buildAuthorRankings, buildVenueRankings } = await loadModule(
    "/src/lib/paperCollection.ts",
  );

  assert.equal(typeof buildAuthorRankings, "function");
  assert.equal(typeof buildVenueRankings, "function");

  const papers = [
    paperFixture({ paper_id: "paper-1" }),
    paperFixture({
      paper_id: "paper-2",
      title: "Second paper",
      citation_count: 20,
    }),
  ];
  const authors = [
    authorFixture(),
    authorFixture({
      author_id: "blank-author",
      name: "   ",
      paper_ids: ["paper-2"],
    }),
    authorFixture({
      author_id: "not-in-current-set",
      name: "Outside Entity",
      paper_ids: ["missing-paper"],
    }),
  ];
  const venues = [
    venueFixture({ paper_ids: ["paper-1", "paper-2"] }),
    venueFixture({
      venue_id: "blank-venue",
      name: "",
      paper_ids: ["paper-2"],
    }),
  ];

  const authorRanks = buildAuthorRankings(papers, authors);
  const venueRanks = buildVenueRankings(papers, venues);

  assert.deepEqual(
    authorRanks.map((rank) => [rank.label, rank.paperCount]),
    [["Alice Chen", 1]],
  );
  assert.deepEqual(
    venueRanks.map((rank) => [rank.label, rank.paperCount]),
    [["Reliable Systems", 2]],
  );
});

test("paper filtering and sorting handle empty authors deterministically", async () => {
  const { filterAndSortPapers } = await loadModule(
    "/src/lib/paperCollection.ts",
  );

  assert.equal(typeof filterAndSortPapers, "function");

  const papers = [
    paperFixture({
      paper_id: "paper-old",
      title: "Older partial paper",
      year: 2022,
      authors: [],
      authors_available: false,
      citation_count: 30,
      source: ["arxiv"],
      metadata_completeness: {
        authors: false,
        abstract: true,
        doi: true,
        venue: true,
        year: true,
        keywords: true,
      },
    }),
    paperFixture({
      paper_id: "paper-new",
      title: "New complete paper",
      year: 2024,
      citation_count: 12,
    }),
    paperFixture({
      paper_id: "paper-middle",
      title: "Middle complete paper",
      year: 2023,
      citation_count: 18,
      source: ["openalex"],
    }),
  ];

  const filtered = filterAndSortPapers(papers, {
    query: "complete",
    year: 2024,
    source: "crossref",
    minCitations: 10,
    completeness: "complete",
    sort: "citations_desc",
  });
  const missingAuthorSearch = filterAndSortPapers(papers, {
    query: "paper",
    sort: "completeness_desc",
  });

  assert.deepEqual(filtered.map((paper) => paper.paper_id), ["paper-new"]);
  assert.deepEqual(
    missingAuthorSearch.map((paper) => paper.paper_id),
    ["paper-middle", "paper-new", "paper-old"],
  );
});

test("paper view exposes 40px filters and clickable current-result rankings", async () => {
  const { PapersView } = await loadModule(
    "/src/features/papers/PapersView.tsx",
  );
  const markup = render(
    React.createElement(PapersView, {
      papers: [paperFixture()],
      authors: [authorFixture()],
      venues: [venueFixture()],
      onSelectPaper: () => {},
    }),
  );

  assert.match(markup, /筛选年份/);
  assert.match(markup, /筛选来源/);
  assert.match(markup, /最低被引/);
  assert.match(markup, /筛选元数据/);
  assert.match(markup, /排序方式/);
  assert.match(markup, /作者排行/);
  assert.match(markup, /期刊排行/);
  assert.match(markup, /筛选作者：Alice Chen/);
  assert.match(markup, /筛选期刊：Reliable Systems/);
  assert.ok((markup.match(/min-h-10/g) ?? []).length >= 7);
});

test("paper detail reports missing authors once and lists five checked fields", async () => {
  const { PaperDetailContent } = await loadModule(
    "/src/features/papers/PaperDetailDrawer.tsx",
  );

  assert.equal(typeof PaperDetailContent, "function");

  const paper = paperFixture({
    authors: [],
    authors_available: false,
    abstract: null,
    doi: null,
    venue: null,
    year: null,
    metadata_completeness: {
      authors: false,
      abstract: false,
      doi: false,
      venue: false,
      year: false,
      keywords: false,
    },
  });
  const markup = render(
    React.createElement(PaperDetailContent, { paper }),
  );

  assert.equal(
    (markup.match(/作者字段未收录/g) ?? []).length,
    1,
  );
  assert.match(markup, /元数据完整度/);
  assert.match(markup, /0 \/ 5/);
  assert.match(markup, /摘要/);
  assert.match(markup, /DOI/);
  assert.match(markup, /期刊/);
  assert.match(markup, /年份/);
});

test("topic representative papers omit missing-author copy", async () => {
  const { TopicsView } = await loadModule(
    "/src/features/topics/TopicsView.tsx",
  );
  const paper = paperFixture({
    authors: [],
    authors_available: false,
  });
  const result = baseResult({
    papers: [paper],
    suggestions: [
      {
        title: "Observability reliability",
        keywords: ["reliability"],
        representative_paper_ids: ["paper-1"],
        trend_evidence: "近期论文持续出现。",
        reason: "由当前结果排序。",
        confidence: 0.72,
        score_components: {
          frequency: 0.8,
          growth: 0.6,
          centrality: 0.5,
          citation: 0.7,
        },
        score_weights: {
          frequency: 0.3,
          growth: 0.3,
          centrality: 0.2,
          citation: 0.2,
        },
        signal_type: "heuristic",
      },
    ],
  });

  const markup = render(
    React.createElement(TopicsView, {
      result,
      onSelectPaper: () => {},
    }),
  );

  assert.doesNotMatch(markup, /作者信息待补充/);
  assert.match(markup, /Reliable service paper/);
  assert.match(markup, /2024/);
});

test("URL job state takes priority and restores the selected analysis", async () => {
  const {
    analysisViewFromUrl,
    jobIdFromUrl,
    resolveInitialJobId,
    workspaceUrl,
  } = await loadModule("/src/lib/urlState.ts");
  const urlJobId = "c".repeat(32);
  const storedJobId = "d".repeat(32);
  const location = `https://example.test/?job=${urlJobId}&view=trends`;

  assert.equal(jobIdFromUrl(location), urlJobId);
  assert.equal(analysisViewFromUrl(location), "trends");
  assert.equal(resolveInitialJobId(location, storedJobId), urlJobId);
  assert.equal(
    resolveInitialJobId("https://example.test/", storedJobId),
    storedJobId,
  );
  assert.equal(jobIdFromUrl("https://example.test/?job=invalid"), null);

  const shared = new URL(
    workspaceUrl(location, urlJobId, "citations"),
  );
  assert.equal(shared.searchParams.get("job"), urlJobId);
  assert.equal(shared.searchParams.get("view"), "citations");
});

test("workspace result loading does not overwrite the URL-selected view", async () => {
  const source = await readFile(
    new URL(
      "../src/features/workspace/WorkspacePage.tsx",
      import.meta.url,
    ),
    "utf8",
  );

  assert.doesNotMatch(
    source,
    /useEffect\(\(\)\s*=>\s*\{[\s\S]{0,240}if\s*\(resultJobId\)[\s\S]{0,120}onViewChange\(\s*"overview"\s*\)/,
  );
});

test("visible trend and source CSV data stay identical to rendered inputs", async () => {
  const {
    buildSourceCsv,
    buildTrendCsv,
    csvFileName,
  } = await loadModule("/src/lib/csv.ts");
  const jobId = "e".repeat(32);
  const trend = [
    { year: 2023, paperCount: 2 },
    { year: 2024, paperCount: null },
  ];
  const sources = [
    {
      source: "crossref",
      status: "success",
      fetched_count: 4,
      quality_retained_count: 3,
      deduplicated_count: 2,
      filtered_count: 1,
      filter_reasons: { front_matter: 1 },
      elapsed_seconds: 0.25,
      elapsed_ms: 250,
      retryable: false,
      error: null,
      error_code: null,
    },
  ];

  assert.equal(
    csvFileName(jobId, "microservice reliability", "trends"),
    `wenmai-trends-${jobId}-microservice-reliability.csv`,
  );
  assert.equal(
    buildTrendCsv(trend),
    [
      "\ufeffyear,paper_count,status",
      "2023,2,observed",
      "2024,,missing",
    ].join("\r\n"),
  );
  assert.equal(
    buildSourceCsv(sources),
    [
      "\ufeffsource,status,fetched_count,quality_retained_count,deduplicated_count,filtered_count,elapsed_ms,retryable,error",
      "crossref,success,4,3,2,1,250,false,",
    ].join("\r\n"),
  );
});

test("keyword, citation, and topic CSV rows use the current visible records", async () => {
  const {
    buildCitationCsv,
    buildKeywordCsv,
    buildTopicCsv,
  } = await loadModule("/src/lib/csv.ts");
  const papers = new Map([
    ["citing", paperFixture({ paper_id: "citing", title: "Citing paper" })],
    ["cited", paperFixture({ paper_id: "cited", title: "Cited paper" })],
  ]);

  assert.equal(
    buildKeywordCsv([
      {
        term: "reliability",
        frequency: 8,
        centrality: 0.625,
        degree: 3,
        paperCount: 4,
        category: "rising",
        growthRate: 0.4,
        comparisonWindow: "2023-2024",
      },
    ]),
    [
      "\ufeffterm,frequency,degree,centrality,paper_count,category,growth_rate,comparison_window",
      "reliability,8,3,0.625,4,rising,0.4,2023-2024",
    ].join("\r\n"),
  );
  assert.equal(
    buildCitationCsv(
      [{ source: "citing", target: "cited", weight: 2 }],
      papers,
    ),
    [
      "\ufeffciting_paper_id,citing_title,cited_paper_id,cited_title,weight",
      "citing,Citing paper,cited,Cited paper,2",
    ].join("\r\n"),
  );
  assert.equal(
    buildTopicCsv([
      {
        title: "Observability reliability",
        keywords: ["reliability", "tracing"],
        representative_paper_ids: ["citing"],
        trend_evidence: "近期持续出现。",
        reason: "频次与增长共同支撑。",
        confidence: 0.72,
        score_components: {
          frequency: 0.8,
          growth: 0.6,
          centrality: 0.5,
          citation: 0.7,
        },
        score_weights: {
          frequency: 0.3,
          growth: 0.3,
          centrality: 0.2,
          citation: 0.2,
        },
        signal_type: "heuristic",
      },
    ]),
    [
      "\ufefftitle,keywords,representative_paper_ids,confidence,frequency_signal,growth_signal,centrality_signal,citation_signal,trend_evidence,reason",
      'Observability reliability,"reliability|tracing",citing,0.72,0.8,0.6,0.5,0.7,近期持续出现。,频次与增长共同支撑。',
    ].join("\r\n"),
  );
});

test("advanced settings expose low-quality opt-in and default it off", async () => {
  const { createDefaultSearchDraft } = await loadModule(
    "/src/features/search/searchDefaults.ts",
  );
  const { draftToSearchRequest } = await loadModule(
    "/src/features/search/searchValidation.ts",
  );
  const { SearchForm } = await loadModule(
    "/src/features/search/SearchForm.tsx",
  );
  const draft = createDefaultSearchDraft();

  assert.equal(draft.includeLowQuality, false);
  assert.equal(draftToSearchRequest(draft).include_low_quality, false);

  const markup = render(
    React.createElement(SearchForm, {
      value: draft,
      onChange: () => {},
      onSubmit: () => {},
      isSubmitting: false,
    }),
  );
  assert.match(markup, /高级设置/);
  assert.match(markup, /包含低质量记录/);
  assert.match(markup, /name="includeLowQuality"/);
});

test("active source registry excludes retired semantic scholar", async () => {
  const { SOURCE_IDS } = await loadModule("/src/types/api.ts");
  const {
    SOURCE_DEFINITIONS,
    getSourceDefinition,
  } = await loadModule("/src/lib/sources.ts");
  const { createDefaultSearchDraft } = await loadModule(
    "/src/features/search/searchDefaults.ts",
  );

  assert.deepEqual(SOURCE_IDS, ["crossref", "openalex", "arxiv"]);
  assert.deepEqual(
    SOURCE_DEFINITIONS.map((source) => source.id),
    ["crossref", "openalex", "arxiv"],
  );
  assert.deepEqual(createDefaultSearchDraft().sources, [
    "crossref",
    "openalex",
    "arxiv",
  ]);
  assert.equal(
    getSourceDefinition("semantic_scholar").label,
    "已停用来源（历史记录）",
  );
});

test("search form removes semantic scholar and reference metadata toggle", async () => {
  const { SearchForm } = await loadModule(
    "/src/features/search/SearchForm.tsx",
  );
  const { createDefaultSearchDraft } = await loadModule(
    "/src/features/search/searchDefaults.ts",
  );
  const markup = render(
    React.createElement(SearchForm, {
      value: createDefaultSearchDraft(),
      onChange: () => {},
      onSubmit: () => {},
      isSubmitting: false,
    }),
  );

  assert.doesNotMatch(markup, /Semantic Scholar/);
  assert.doesNotMatch(markup, /S2 Key/);
  assert.doesNotMatch(markup, /引用元数据/);
  assert.doesNotMatch(markup, /value="semantic_scholar"/);
  assert.equal((markup.match(/name="sources"/g) ?? []).length, 3);
  assert.match(markup, /已选 3\/3/);
});

test("historical semantic scholar is display-only and never retryable", async () => {
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const { hasFailedSource } = await loadModule("/src/lib/jobState.ts");
  const markup = render(
    React.createElement(SourceHealth, {
      selectedSources: [],
      progress: [
        {
          source: "semantic_scholar",
          retired: true,
          status: "failed",
          fetched_count: 0,
          quality_retained_count: 0,
          deduplicated_count: 0,
          filtered_count: 0,
          filter_reasons: {},
          elapsed_seconds: 1,
          elapsed_ms: 1000,
          retryable: true,
          error: "Semantic Scholar rate limit",
          error_code: "rate_limited",
        },
      ],
    }),
  );

  assert.match(markup, /已停用来源（历史记录）/);
  assert.match(markup, /仅保留历史记录，不再请求或重试/);
  assert.doesNotMatch(markup, /上游限流/);
  assert.doesNotMatch(markup, /可重试/);
  assert.equal(
    hasFailedSource({
      sources: [
        {
          source: "semantic_scholar",
          retired: true,
          status: "failed",
        },
      ],
    }),
    false,
  );
  assert.equal(
    hasFailedSource({
      sources: [
        {
          source: "openalex",
          retired: false,
          status: "failed",
        },
      ],
    }),
    true,
  );
});

test("completed retry uses merged result sources and states retry scope", async () => {
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const { sourceHealthRows } = await loadModule("/src/lib/jobState.ts");
  const source = (name, status = "success") => ({
    source: name,
    status,
    fetched_count: 5,
    quality_retained_count: 5,
    deduplicated_count: 5,
    filtered_count: 0,
    filter_reasons: {},
    elapsed_seconds: 0.1,
    elapsed_ms: 100,
    retryable: false,
    error: null,
    error_code: null,
    retired: false,
  });
  const job = {
    sources: [source("openalex")],
    retry_sources: ["openalex"],
  };
  const result = {
    sources: [
      source("crossref"),
      source("openalex"),
      source("arxiv"),
    ],
  };

  const rows = sourceHealthRows(job, result);
  const markup = render(
    React.createElement(SourceHealth, {
      selectedSources: ["crossref", "openalex", "arxiv"],
      progress: rows,
      retriedSources: job.retry_sources,
      sourceScope: "merged",
    }),
  );

  assert.deepEqual(
    rows.map((row) => row.source),
    ["crossref", "openalex", "arxiv"],
  );
  assert.match(markup, /Crossref/);
  assert.match(markup, /OpenAlex/);
  assert.match(markup, /arXiv/);
  assert.match(markup, /本次仅重试 OpenAlex/);
  assert.match(markup, /合并后的结果来源/);
});

test("retry header counts completed sources from merged result", async () => {
  const { ResultsHeader } = await loadModule(
    "/src/features/results/ResultsHeader.tsx",
  );
  const { partialCompletionNotice } = await loadModule(
    "/src/lib/jobState.ts",
  );
  const source = (name, status, errorCode = null) => ({
    source: name,
    status,
    fetched_count: status === "success" ? 5 : 0,
    quality_retained_count: status === "success" ? 5 : 0,
    deduplicated_count: status === "success" ? 5 : 0,
    filtered_count: 0,
    filter_reasons: {},
    elapsed_seconds: 0.1,
    elapsed_ms: 100,
    retryable: status !== "success",
    error: status === "success" ? null : "rate limited",
    error_code: errorCode,
    retired: false,
  });
  const completedSource = source("crossref", "success");
  const failedSource = source(
    "openalex",
    "failed",
    "rate_limited",
  );
  const childJob = {
    job_id: "c".repeat(32),
    status: "partial",
    progress: 100,
    current_stage: "partial",
    topic: "reliability",
    is_demo: false,
    created_at: "2026-12-12T00:00:00Z",
    started_at: "2026-12-12T00:00:00Z",
    finished_at: "2026-12-12T00:00:05Z",
    duration_seconds: 5,
    timeout_seconds: 30,
    force_refresh: false,
    include_references: false,
    include_low_quality: false,
    parent_job_id: "d".repeat(32),
    retry_sources: ["openalex"],
    sources: [failedSource],
    errors: [],
    report_formats: ["md", "csv"],
  };
  const result = baseResult({
    job_id: childJob.job_id,
    status: "partial",
    is_demo: false,
    sources: [completedSource, failedSource],
  });

  const markup = render(
    React.createElement(ResultsHeader, {
      result,
      job: childJob,
      activeView: "overview",
      onNewSearch: () => {},
      onRetryFailed: () => {},
    }),
  );

  assert.match(markup, /1 个来源已完成/);
  assert.match(partialCompletionNotice(childJob, result), /1 个来源已完成/);
});

test("retry failed button is visible for any partial failed source", async () => {
  const { ResultsHeader } = await loadModule(
    "/src/features/results/ResultsHeader.tsx",
  );
  const partialJob = {
    job_id: "f".repeat(32),
    status: "partial",
    progress: 100,
    current_stage: "partial",
    topic: "reliability",
    is_demo: false,
    created_at: "2026-12-12T00:00:00Z",
    started_at: "2026-12-12T00:00:00Z",
    finished_at: "2026-12-12T00:00:05Z",
    duration_seconds: 5,
    timeout_seconds: 30,
    force_refresh: false,
    include_references: true,
    include_low_quality: false,
    sources: [
      {
        source: "openalex",
        status: "failed",
        paper_count: 0,
        retained_count: 0,
        filtered_count: 0,
        filter_reasons: {},
        elapsed_seconds: 1,
        elapsed_ms: 1000,
        retryable: true,
        error: "temporary rate limit",
        error_code: null,
      },
    ],
    errors: [],
    report_formats: ["md", "csv"],
  };
  const result = baseResult({ status: "partial" });
  const props = {
    result,
    onNewSearch: () => {},
    activeView: "overview",
    onRetryFailed: () => {},
  };

  const partialMarkup = render(
    React.createElement(ResultsHeader, {
      ...props,
      job: partialJob,
    }),
  );
  assert.match(partialMarkup, /重试失败来源/);
  assert.match(partialMarkup, /复制分析链接/);

  const completedMarkup = render(
    React.createElement(ResultsHeader, {
      ...props,
      job: { ...partialJob, status: "completed" },
    }),
  );
  assert.doesNotMatch(completedMarkup, /重试失败来源/);

  const nonRetryableMarkup = render(
    React.createElement(ResultsHeader, {
      ...props,
      job: {
        ...partialJob,
        sources: [{ ...partialJob.sources[0], retryable: false }],
      },
    }),
  );
  assert.match(nonRetryableMarkup, /重试失败来源/);
});

test("all required analysis views expose current-data CSV downloads", async () => {
  const { TrendsView } = await loadModule(
    "/src/features/trends/TrendsView.tsx",
  );
  const { KeywordsView } = await loadModule(
    "/src/features/keywords/KeywordsView.tsx",
  );
  const { CitationsView } = await loadModule(
    "/src/features/citations/CitationsView.tsx",
  );
  const { TopicsView } = await loadModule(
    "/src/features/topics/TopicsView.tsx",
  );
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const jobId = "a".repeat(32);
  const result = baseResult({
    job_id: jobId,
    keywords: [
      {
        keyword_id: "keyword-reliability",
        term: "reliability",
        paper_ids: ["paper-1"],
        frequency_by_year: [{ year: 2024, count: 1 }],
        growth_rate: 0.1,
      },
    ],
  });
  const sourceRows = [
    {
      source: "crossref",
      status: "success",
      paper_count: 1,
      retained_count: 1,
      filtered_count: 0,
      filter_reasons: {},
      elapsed_seconds: 0.1,
      elapsed_ms: 100,
      retryable: false,
      error: null,
      error_code: null,
    },
  ];

  assert.match(
    render(React.createElement(TrendsView, { result, jobId })),
    /下载趋势数据 CSV/,
  );
  assert.match(
    render(React.createElement(KeywordsView, { result, jobId })),
    /下载关键词数据 CSV/,
  );
  assert.match(
    render(React.createElement(CitationsView, { result, jobId })),
    /下载引用数据 CSV/,
  );
  assert.match(
    render(
      React.createElement(TopicsView, {
        result,
        jobId,
        onSelectPaper: () => {},
      }),
    ),
    /下载选题数据 CSV/,
  );
  assert.match(
    render(
      React.createElement(SourceHealth, {
        selectedSources: ["crossref"],
        progress: sourceRows,
        jobId,
        isDemo: true,
      }),
    ),
    /下载来源数据 CSV/,
  );
});

test("analysis view ids are centralized and URL parsing accepts every view", async () => {
  const {
    ANALYSIS_VIEW_IDS,
    isAnalysisViewId,
  } = await loadModule("/src/lib/analysisViewIds.ts");
  const { analysisViewFromUrl } = await loadModule("/src/lib/urlState.ts");

  assert.deepEqual(ANALYSIS_VIEW_IDS, [
    "overview",
    "trends",
    "keywords",
    "citations",
    "topics",
    "papers",
  ]);
  for (const view of ANALYSIS_VIEW_IDS) {
    assert.equal(isAnalysisViewId(view), true);
    assert.equal(
      analysisViewFromUrl(`https://example.test/?view=${view}`),
      view,
    );
  }
  assert.equal(isAnalysisViewId("unknown"), false);
  assert.equal(
    analysisViewFromUrl("https://example.test/?view=unknown"),
    "overview",
  );
});

test("job status predicates share active, result, and failure semantics", async () => {
  const {
    hasFailedSource,
    isActiveJobStatus,
    isResultJobStatus,
    isTerminalFailureStatus,
  } = await loadModule("/src/lib/jobState.ts");

  assert.equal(isActiveJobStatus("queued"), true);
  assert.equal(isActiveJobStatus("running"), true);
  assert.equal(isActiveJobStatus("partial"), false);
  assert.equal(isResultJobStatus("completed"), true);
  assert.equal(isResultJobStatus("partial"), true);
  assert.equal(isResultJobStatus("failed"), false);
  assert.equal(isTerminalFailureStatus("failed"), true);
  assert.equal(isTerminalFailureStatus("cancelled"), true);
  assert.equal(isTerminalFailureStatus("timed_out"), true);
  assert.equal(isTerminalFailureStatus("completed"), false);
  assert.equal(
    hasFailedSource({
      sources: [{ status: "success" }, { status: "failed" }],
    }),
    true,
  );
  assert.equal(
    hasFailedSource({ sources: [{ status: "success" }] }),
    false,
  );
});

test("workspace errors preserve structured network and timeout recovery", async () => {
  const {
    jobFailureError,
    workspaceErrorFromException,
  } = await loadModule("/src/lib/workspaceErrors.ts");
  const { ApiError } = await loadModule("/src/api/client.ts");
  const baseJob = {
    job_id: "a".repeat(32),
    status: "failed",
    sources: [],
    errors: [],
  };

  const restricted = jobFailureError({
    ...baseJob,
    sources: [
      {
        source: "openalex",
        status: "failed",
        error_code: "network_restricted",
        error: "blocked",
      },
    ],
  });
  assert.equal(restricted.code, "network_restricted");
  assert.equal(restricted.canRetry, false);
  assert.equal(restricted.recoverySteps.length, 2);

  const timedOut = jobFailureError({
    ...baseJob,
    status: "timed_out",
    errors: [{ code: "timeout", message: "budget exhausted" }],
  });
  assert.equal(timedOut.code, "timeout");
  assert.equal(timedOut.canRetry, true);

  const apiError = workspaceErrorFromException(
    new ApiError("local API unavailable", {
      status: 0,
      code: "network_error",
    }),
    "恢复失败",
  );
  assert.equal(apiError.title, "恢复失败");
  assert.equal(apiError.code, "network_error");
  assert.equal(apiError.canRetry, true);
});

test("CSV cells neutralize spreadsheet formulas in every dataset", async () => {
  const {
    buildCitationCsv,
    buildTopicCsv,
  } = await loadModule("/src/lib/csv.ts");
  const papers = new Map([
    [
      "citing",
      paperFixture({
        paper_id: "citing",
        title: "=HYPERLINK(\"https://example.test\")",
      }),
    ],
    [
      "cited",
      paperFixture({
        paper_id: "cited",
        title: "+SUM(1,1)",
      }),
    ],
  ]);

  const citationCsv = buildCitationCsv(
    [{ source: "citing", target: "cited", weight: 1 }],
    papers,
  );
  const topicCsv = buildTopicCsv([
    {
      title: "@malicious",
      keywords: ["=keyword"],
      representative_paper_ids: ["+paper"],
      trend_evidence: "-trend",
      reason: "+reason",
      confidence: 0.5,
      score_components: {
        frequency: 0.5,
        growth: 0.5,
        centrality: 0.5,
        citation: 0.5,
      },
      score_weights: {
        frequency: 0.25,
        growth: 0.25,
        centrality: 0.25,
        citation: 0.25,
      },
      signal_type: "heuristic",
    },
  ]);

  assert.match(citationCsv, /'=HYPERLINK/);
  assert.match(citationCsv, /'\+SUM/);
  assert.match(topicCsv, /'@malicious/);
  assert.match(topicCsv, /'\+reason/);
  for (const line of [
    ...citationCsv.split(/\r?\n/).slice(1),
    ...topicCsv.split(/\r?\n/).slice(1),
  ]) {
    for (const cell of line.match(/"(?:[^"]|"")*"|[^,]+/g) ?? []) {
      const value = cell.replace(/^"|"$/g, "").replaceAll('""', '"');
      assert.doesNotMatch(value, /^[=+\-@]/);
    }
  }
});

test("same-name unresolved authors rank as one uncertain group", async () => {
  const { buildAuthorRankings } = await loadModule(
    "/src/lib/paperCollection.ts",
  );
  const firstPaper = paperFixture({ paper_id: "paper-1" });
  const secondPaper = paperFixture({
    paper_id: "paper-2",
    title: "Second paper",
  });
  const firstAuthor = authorFixture({
    author_id: "author-1",
    name: "Alice Chen",
    affiliation: null,
    paper_ids: ["paper-1"],
    suspected_author_ids: ["author-2"],
  });
  const secondAuthor = authorFixture({
    author_id: "author-2",
    name: "Alice Chen",
    affiliation: null,
    paper_ids: ["paper-2"],
    suspected_author_ids: ["author-1"],
  });

  const ranks = buildAuthorRankings(
    [firstPaper, secondPaper],
    [firstAuthor, secondAuthor],
  );

  assert.equal(ranks.length, 1);
  assert.equal(ranks[0].paperCount, 2);
  assert.equal(ranks[0].uncertain, true);
  assert.match(ranks[0].label, /身份待核验/);
});

test("low-quality paper badges expose backend quality flags", async () => {
  const { PaperMetadataBadge } = await loadModule(
    "/src/features/papers/PaperMetadataBadge.tsx",
  );
  const paper = paperFixture({
    quality_flags: [
      "low_quality_included",
      "index_page",
      "metadata_incomplete",
    ],
  });

  const markup = render(
    React.createElement(PaperMetadataBadge, { paper }),
  );

  assert.match(markup, /低质量记录/);
  assert.match(markup, /索引页/);
});

test("network nodes expose a 48px SVG hit target", async () => {
  const { NetworkGraph } = await loadModule(
    "/src/charts/NetworkGraph.tsx",
  );
  const markup = render(
    React.createElement(NetworkGraph, {
      nodes: [
        {
          node_id: "paper-1",
          label: "Reliable paper",
          degree: 1,
        },
      ],
      edges: [],
      selectedId: null,
      onSelect: () => {},
      directed: true,
      ariaLabel: "touch target graph",
    }),
  );

  assert.match(markup, /data-network-hit-area="true"/);
  assert.match(markup, /r="(?:2[4-9]|[3-9]\d+)"/);
  assert.match(markup, /role="button"/);
});

test("workspace errors carry the retry action instead of reusing new search", async () => {
  const { workspaceErrorFromException } = await loadModule(
    "/src/lib/workspaceErrors.ts",
  );
  const { ApiError } = await loadModule("/src/api/client.ts");

  for (const action of ["poll", "result", "restore"]) {
    const error = workspaceErrorFromException(
      new ApiError("temporary failure", {
        status: 0,
        code: `${action}_failed`,
      }),
      "temporary failure",
      action,
    );
    assert.equal(error.retryAction, action);
  }
});

test("restored job URLs are preserved until recovery settles", async () => {
  const { shouldPreserveRestoredWorkspaceUrl } = await loadModule(
    "/src/lib/urlState.ts",
  );
  const jobId = "a".repeat(32);
  const url = `https://example.test/?job=${jobId}&view=citations`;

  assert.equal(
    shouldPreserveRestoredWorkspaceUrl(url, jobId),
    true,
  );
  assert.equal(
    shouldPreserveRestoredWorkspaceUrl(url, null),
    false,
  );
});

test("overview shows fetched, quality-retained, and deduplicated counts", async () => {
  const { ResultsOverview } = await loadModule(
    "/src/features/overview/ResultsOverview.tsx",
  );
  const result = baseResult({
    summary: {
      ...baseResult().summary,
      fetched_count: 4,
      quality_retained_count: 3,
      deduplicated_count: 2,
    },
  });

  const markup = render(
    React.createElement(ResultsOverview, {
      result,
      onSelectView: () => {},
      onSelectPaper: () => {},
    }),
  );

  assert.match(markup, /抓取 4 篇/);
  assert.match(markup, /质量保留 3 篇/);
});

test("source health translates structured API rate limits", async () => {
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const markup = render(
    React.createElement(SourceHealth, {
      selectedSources: ["openalex"],
      progress: [
        {
          source: "openalex",
          status: "failed",
          fetched_count: 0,
          quality_retained_count: 0,
          deduplicated_count: 0,
          filtered_count: 0,
          filter_reasons: {},
          elapsed_seconds: 0.4,
          elapsed_ms: 400,
          retryable: true,
          error: "OpenAlex rate limit persisted",
          error_code: "rate_limited",
        },
      ],
    }),
  );

  assert.match(markup, />上游限流<\/span>/);
  assert.match(markup, /稍后可重试；当前结果不包含该来源数据。/);
});

test("source health shows compact OpenAlex configuration state only", async () => {
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const baseCapabilities = {
    openalex_mailto_configured: false,
    sources: ["openalex", "arxiv"],
  };
  const missingMarkup = render(
    React.createElement(SourceHealth, {
      selectedSources: ["openalex", "arxiv"],
      progress: [],
      capabilities: baseCapabilities,
    }),
  );

  assert.match(missingMarkup, /来源配置/);
  assert.match(missingMarkup, /OpenAlex mailto 未配置/);
  assert.doesNotMatch(missingMarkup, /S2 Key/);
  assert.doesNotMatch(missingMarkup, /Semantic Scholar/);

  const configuredMarkup = render(
    React.createElement(SourceHealth, {
      selectedSources: ["openalex", "arxiv"],
      progress: [],
      capabilities: {
        ...baseCapabilities,
        openalex_mailto_configured: true,
      },
    }),
  );

  assert.match(configuredMarkup, /OpenAlex mailto 已配置/);
  assert.doesNotMatch(configuredMarkup, /S2 Key/);
});

test("result view tabs stay in one horizontally scrollable row", async () => {
  const { ResultViewTabs } = await loadModule(
    "/src/features/results/ResultViewTabs.tsx",
  );
  const markup = render(
    React.createElement(ResultViewTabs, {
      activeView: "overview",
      onChange: () => {},
    }),
  );

  assert.match(markup, /data-layout="scroll"/);
  assert.match(markup, /result-view-tabs/);
  assert.equal(
    (markup.match(/result-view-tab(?:\s|\")/g) ?? []).length,
    6,
  );
  assert.doesNotMatch(markup, /grid-cols-3/);
  assert.doesNotMatch(markup, /grid-cols-6/);
});

test("source health exposes compact rows without clipping source names", async () => {
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const markup = render(
    React.createElement(SourceHealth, {
      selectedSources: [
        "crossref",
        "openalex",
        "arxiv",
      ],
      progress: [],
    }),
  );

  assert.match(markup, /source-health-list/);
  assert.equal(
    (markup.match(/source-health-row/g) ?? []).length,
    3,
  );
  assert.match(markup, /source-health-status/);
  assert.doesNotMatch(markup, /truncate text-xs font-semibold/);
});

test("partial results use completion copy and retry only failed sources", async () => {
  const { ResultsHeader } = await loadModule(
    "/src/features/results/ResultsHeader.tsx",
  );
  const { stageLabel } = await loadModule("/src/lib/format.ts");
  const { partialCompletionNotice } = await loadModule(
    "/src/lib/jobState.ts",
  );
  const partialJob = {
    job_id: "f".repeat(32),
    status: "partial",
    progress: 100,
    current_stage: "partial",
    topic: "reliability",
    is_demo: false,
    created_at: "2026-12-12T00:00:00Z",
    started_at: "2026-12-12T00:00:00Z",
    finished_at: "2026-12-12T00:00:05Z",
    duration_seconds: 5,
    timeout_seconds: 30,
    force_refresh: false,
    include_references: true,
    include_low_quality: false,
    sources: [
      {
        source: "crossref",
        status: "success",
        fetched_count: 5,
        quality_retained_count: 5,
        deduplicated_count: 5,
        filtered_count: 0,
        filter_reasons: {},
        elapsed_seconds: 0.4,
        elapsed_ms: 400,
        retryable: false,
        error: null,
        error_code: null,
      },
      {
        source: "openalex",
        status: "failed",
        fetched_count: 0,
        quality_retained_count: 0,
        deduplicated_count: 0,
        filtered_count: 0,
        filter_reasons: {},
        elapsed_seconds: 0.4,
        elapsed_ms: 400,
        retryable: true,
        error: "OpenAlex rate limit persisted",
        error_code: "rate_limited",
      },
    ],
    errors: [],
    report_formats: ["md", "csv"],
  };
  const result = baseResult({
    job_id: partialJob.job_id,
    status: "partial",
    is_demo: false,
  });
  const markup = render(
    React.createElement(ResultsHeader, {
      result,
      job: partialJob,
      activeView: "overview",
      onNewSearch: () => {},
      onRetryFailed: () => {},
    }),
  );

  assert.match(markup, /部分来源完成/);
  assert.doesNotMatch(markup, /检索失败/);
  assert.match(markup, /上游限流，稍后可重试/);
  assert.match(markup, /重试失败来源/);
  assert.equal(stageLabel("partial"), "部分来源完成");
  assert.match(
    partialCompletionNotice(partialJob),
    /上游限流，稍后可重试/,
  );

  assert.doesNotMatch(
    render(
      React.createElement(ResultsHeader, {
        result,
        job: {
          ...partialJob,
          sources: [partialJob.sources[0]],
        },
        activeView: "overview",
        onNewSearch: () => {},
        onRetryFailed: () => {},
      }),
    ),
    /重试失败来源/,
  );
});

test("terminal job failure still owns retrieval failure copy", async () => {
  const { jobFailureError } = await loadModule(
    "/src/lib/workspaceErrors.ts",
  );
  const error = jobFailureError({
    job_id: "f".repeat(32),
    status: "failed",
    sources: [],
    errors: [],
  });

  assert.equal(error.title, "检索失败");
});

test("all-source rate limiting is not presented as a generic retrieval failure", async () => {
  const { jobFailureError } = await loadModule(
    "/src/lib/workspaceErrors.ts",
  );
  const error = jobFailureError({
    job_id: "f".repeat(32),
    status: "failed",
    sources: [
      {
        source: "openalex",
        status: "failed",
        fetched_count: 0,
        quality_retained_count: 0,
        deduplicated_count: 0,
        filtered_count: 0,
        filter_reasons: {},
        elapsed_seconds: 1,
        elapsed_ms: 1000,
        retryable: true,
        error: "rate limit persisted",
        error_code: "rate_limited",
      },
      {
        source: "arxiv",
        status: "failed",
        fetched_count: 0,
        quality_retained_count: 0,
        deduplicated_count: 0,
        filtered_count: 0,
        filter_reasons: {},
        elapsed_seconds: 1,
        elapsed_ms: 1000,
        retryable: true,
        error: "rate limit persisted",
        error_code: "rate_limited",
      },
    ],
    errors: [
      {
        code: "rate_limited",
        message: "所有来源均触发上游限流",
      },
    ],
  });

  assert.equal(error.title, "上游限流");
  assert.doesNotMatch(error.title, /检索失败/);
  assert.match(error.message, /稍后重试/);
});

test("result collections default to controlled first-screen counts", async () => {
  const { PapersView } = await loadModule(
    "/src/features/papers/PapersView.tsx",
  );
  const { KeywordTable } = await loadModule(
    "/src/features/keywords/KeywordTable.tsx",
  );
  const { CitationTable } = await loadModule(
    "/src/features/citations/CitationTable.tsx",
  );
  const { CorePaperList } = await loadModule(
    "/src/features/papers/CorePaperList.tsx",
  );

  const papers = Array.from({ length: 25 }, (_, index) =>
    paperFixture({
      paper_id: `paper-${String(index).padStart(2, "0")}`,
      doi: `10.1000/paper-${index}`,
      title: `Paper ${String(index).padStart(2, "0")}`,
      citation_count: 100 - index,
    }),
  );
  const paperMarkup = render(
    React.createElement(PapersView, {
      papers,
      authors: [],
      venues: [],
      onSelectPaper: () => {},
    }),
  );
  assert.match(paperMarkup, /当前显示 20 \/ 共 25/);
  assert.match(paperMarkup, /加载更多 20 条/);
  assert.match(paperMarkup, /显示条数/);
  assert.match(paperMarkup, /Paper 19/);
  assert.doesNotMatch(paperMarkup, /Paper 20/);

  const metrics = Array.from({ length: 35 }, (_, index) => ({
    term: `keyword-${String(index).padStart(2, "0")}`,
    frequency: 35 - index,
    centrality: (35 - index) / 100,
    degree: 35 - index,
    paperCount: 2,
    category: "stable",
    growthRate: 0.1,
    comparisonWindow: "2023-2024",
  }));
  const keywordMarkup = render(
    React.createElement(KeywordTable, { metrics }),
  );
  assert.match(keywordMarkup, /当前显示 30 \/ 共 35/);
  assert.match(keywordMarkup, /加载更多 30 条/);
  assert.match(keywordMarkup, /keyword-29/);
  assert.doesNotMatch(keywordMarkup, /keyword-30/);

  const citationPapers = new Map(
    papers.map((paper) => [paper.paper_id, paper]),
  );
  const edges = Array.from({ length: 18 }, (_, index) => ({
    source: papers[index].paper_id,
    target: "paper-24",
    weight: 101 + index,
  }));
  const citationMarkup = render(
    React.createElement(CitationTable, {
      edges,
      papers: citationPapers,
      totalEdgeCount: 18,
    }),
  );
  assert.match(citationMarkup, /当前显示 12 \/ 共 18/);
  assert.match(citationMarkup, /加载更多 12 条/);
  assert.match(citationMarkup, />112</);
  assert.doesNotMatch(citationMarkup, />113</);

  const coreMarkup = render(
    React.createElement(CorePaperList, {
      papers,
      onSelectPaper: () => {},
      onViewAll: () => {},
    }),
  );
  assert.match(coreMarkup, /当前显示 6 \/ 共 25/);
  assert.match(coreMarkup, /查看更多 6 篇/);
  assert.match(coreMarkup, /Paper 05/);
  assert.doesNotMatch(coreMarkup, /Paper 06/);
});

test("pagination helper advances by the configured page size", async () => {
  const { nextVisibleCount, pageSlice } = await loadModule(
    "/src/lib/pagination.ts",
  );

  assert.equal(nextVisibleCount(20, 55, 20), 40);
  assert.equal(nextVisibleCount(40, 55, 20), 55);
  assert.equal(nextVisibleCount(55, 55, 20), 55);
  assert.deepEqual(pageSlice(["a", "b", "c"], 2), ["a", "b"]);
  assert.deepEqual(pageSlice(["a", "b", "c"], 9), ["a", "b", "c"]);
});

test("direction todos persist, deduplicate, remove, and clear", async () => {
  const values = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
  };

  const {
    buildDirectionTodo,
    clearDirectionTodos,
    loadDirectionTodos,
    removeDirectionTodo,
    saveDirectionTodos,
    upsertDirectionTodo,
  } = await loadModule("/src/lib/directionTodos.ts");
  const direction = directionFixture();
  const paperIndex = new Map([
    [
      "paper-1",
      paperFixture({
        paper_id: "paper-1",
        title: "Representative reliability study",
      }),
    ],
  ]);
  const todo = buildDirectionTodo({
    jobId: "a".repeat(32),
    query: { topic: "reliability", start_year: 2023, end_year: 2024 },
    direction,
    paperIndex,
  });
  const once = upsertDirectionTodo([], todo);
  const twice = upsertDirectionTodo(once, {
    ...todo,
    title: "duplicate should not replace the first record",
  });

  assert.equal(twice.length, 1);
  assert.equal(twice[0].title, todo.title);
  assert.equal(twice[0].jobId, "a".repeat(32));
  assert.deepEqual(twice[0].keywords, direction.keywords);
  assert.deepEqual(
    twice[0].representativePapers.map((paper) => paper.title),
    ["Representative reliability study"],
  );
  assert.equal(twice[0].query.topic, "reliability");
  assert.match(twice[0].addedAt, /^\d{4}-\d{2}-\d{2}T/);

  saveDirectionTodos(twice);
  assert.deepEqual(loadDirectionTodos(), twice);
  saveDirectionTodos(removeDirectionTodo(twice, todo.id));
  assert.deepEqual(loadDirectionTodos(), []);
  saveDirectionTodos(twice);
  clearDirectionTodos();
  assert.deepEqual(loadDirectionTodos(), []);

  delete globalThis.window;
});

test("direction todos migrate schema v1 to v2 without losing items", async () => {
  const values = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
  };

  const {
    DIRECTION_TODO_LEGACY_STORAGE_KEY,
    DIRECTION_TODO_STORAGE_KEY,
    loadDirectionTodosState,
  } = await loadModule("/src/lib/directionTodos.ts");
  const legacy = legacyDirectionTodo();
  values.set(
    DIRECTION_TODO_LEGACY_STORAGE_KEY,
    JSON.stringify([legacy]),
  );

  const result = loadDirectionTodosState();

  assert.equal(result.todos.length, 1);
  assert.equal(result.todos[0].title, legacy.title);
  assert.equal(result.todos[0].status, "unread");
  assert.equal(result.notice?.code, "migrated");
  assert.match(result.notice?.message ?? "", /已.*迁移|已.*升级/);
  const persisted = JSON.parse(values.get(DIRECTION_TODO_STORAGE_KEY));
  assert.equal(persisted.version, 2);
  assert.deepEqual(persisted.todos, result.todos);
  assert.equal(values.has(DIRECTION_TODO_LEGACY_STORAGE_KEY), false);

  delete globalThis.window;
});

test("direction todo storage rejects corrupt and invalid v2 payloads", async () => {
  const values = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
  };
  const {
    DIRECTION_TODO_STORAGE_KEY,
    loadDirectionTodosState,
  } = await loadModule("/src/lib/directionTodos.ts");
  const payloads = [
    "{broken-json",
    JSON.stringify({ version: 99, todos: [legacyDirectionTodo()] }),
    JSON.stringify({ version: 2, todos: "not-an-array" }),
    JSON.stringify({
      version: 2,
      todos: [{ ...legacyDirectionTodo(), status: "unknown" }],
    }),
    JSON.stringify({
      version: 2,
      todos: [
        {
          ...legacyDirectionTodo(),
          status: "unread",
          keywords: "not-an-array",
        },
      ],
    }),
  ];

  for (const payload of payloads) {
    values.set(DIRECTION_TODO_STORAGE_KEY, payload);
    const result = loadDirectionTodosState();
    assert.deepEqual(result.todos, []);
    assert.equal(result.notice?.code, "invalid_data");
    assert.match(result.notice?.message ?? "", /安全回退|空列表/);
  }

  delete globalThis.window;
});

test("direction todo status changes persist in schema v2", async () => {
  const values = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
  };
  const {
    loadDirectionTodos,
    saveDirectionTodos,
    setDirectionTodoStatus,
  } = await loadModule("/src/lib/directionTodos.ts");
  const todo = { ...legacyDirectionTodo(), status: "unread" };
  const changed = setDirectionTodoStatus(
    [todo],
    todo.id,
    "reading",
  );

  assert.equal(changed[0].status, "reading");
  saveDirectionTodos(changed);
  assert.equal(loadDirectionTodos()[0].status, "reading");

  delete globalThis.window;
});

test("direction todo search covers titles, topics, keywords, and papers", async () => {
  const { filterDirectionTodos } = await loadModule(
    "/src/lib/directionTodos.ts",
  );
  const first = {
    ...legacyDirectionTodo(),
    status: "unread",
  };
  const second = {
    ...legacyDirectionTodo({
      id: `${"b".repeat(32)}:bridging:observability`,
      jobId: "b".repeat(32),
      directionId: "bridging:observability",
      title: "Observability 与 tracing",
      directionType: "bridging",
      keywords: ["observability", "tracing"],
      query: {
        topic: "software testing",
        startYear: 2022,
        endYear: 2026,
      },
      representativePapers: [
        {
          paperId: "paper-observability",
          title: "Observability tracing study",
          doi: null,
          year: 2025,
          source: ["openalex"],
        },
      ],
    }),
    status: "reading",
  };

  assert.deepEqual(
    filterDirectionTodos([first, second], "observability").map(
      (todo) => todo.id,
    ),
    [second.id],
  );
  assert.deepEqual(
    filterDirectionTodos([first, second], "software testing").map(
      (todo) => todo.id,
    ),
    [second.id],
  );
  assert.deepEqual(
    filterDirectionTodos([first, second], "representative").map(
      (todo) => todo.id,
    ),
    [first.id],
  );
  assert.equal(filterDirectionTodos([first, second], "   ").length, 2);
});

test("direction todos sort by added time and status deterministically", async () => {
  const { sortDirectionTodos } = await loadModule(
    "/src/lib/directionTodos.ts",
  );
  const oldest = {
    ...legacyDirectionTodo({
      id: `${"a".repeat(32)}:oldest`,
      directionId: "oldest",
      addedAt: "2026-12-11T08:00:00.000Z",
    }),
    status: "completed",
  };
  const newest = {
    ...legacyDirectionTodo({
      id: `${"a".repeat(32)}:newest`,
      directionId: "newest",
      addedAt: "2026-12-13T08:00:00.000Z",
    }),
    status: "reading",
  };
  const middle = {
    ...legacyDirectionTodo({
      id: `${"a".repeat(32)}:middle`,
      directionId: "middle",
      addedAt: "2026-12-12T08:00:00.000Z",
    }),
    status: "unread",
  };

  assert.deepEqual(
    sortDirectionTodos([oldest, newest, middle], "added").map(
      (todo) => todo.directionId,
    ),
    ["newest", "middle", "oldest"],
  );
  assert.deepEqual(
    sortDirectionTodos([middle, oldest, newest], "status").map(
      (todo) => todo.directionId,
    ),
    ["middle", "newest", "oldest"],
  );
});

test("direction todo availability distinguishes expired jobs from network errors", async () => {
  const {
    directionTodoAvailabilityForError,
    directionTodoAvailabilityLabel,
  } = await loadModule("/src/lib/directionTodoAvailability.ts");

  assert.equal(
    directionTodoAvailabilityForError({
      status: 404,
      code: "job_not_found",
    }),
    "invalid",
  );
  assert.equal(
    directionTodoAvailabilityForError({
      status: 409,
      code: "result_unavailable",
    }),
    "invalid",
  );
  assert.equal(
    directionTodoAvailabilityForError({
      status: 0,
      code: "network_error",
    }),
    "unverified",
  );
  assert.equal(
    directionTodoAvailabilityLabel("invalid"),
    "原分析已失效",
  );
});

test("direction todo delete has a five-second undo window", async () => {
  const {
    DIRECTION_TODO_UNDO_WINDOW_MS,
    canUndoDirectionTodo,
    createDirectionTodoUndo,
    restoreDirectionTodo,
  } = await loadModule("/src/lib/directionTodos.ts");
  const todo = {
    ...legacyDirectionTodo(),
    status: "reading",
  };
  const undo = createDirectionTodoUndo(todo, 1_000);
  const remaining = [...restoreDirectionTodo([], todo)];

  assert.equal(DIRECTION_TODO_UNDO_WINDOW_MS, 5_000);
  assert.equal(canUndoDirectionTodo(undo, 5_999), true);
  assert.equal(canUndoDirectionTodo(undo, 6_000), false);
  assert.deepEqual(remaining, [todo]);
});

test("direction todos export Markdown with status, query, keywords, and papers", async () => {
  const { directionTodosToMarkdown } = await loadModule(
    "/src/lib/directionTodos.ts",
  );
  const todo = {
    ...legacyDirectionTodo(),
    status: "completed",
  };
  const markdown = directionTodosToMarkdown(
    [todo],
    "2026-12-14T10:00:00.000Z",
  );

  assert.match(markdown, /^# 方向待办/m);
  assert.match(markdown, /- 状态：已完成/);
  assert.match(markdown, /来源查询：reliability · 2023–2024/);
  assert.match(markdown, /关键词：alpha、beta/);
  assert.match(markdown, /Representative reliability study/);
});

test("direction todo panel exposes search, status, sorting, export, and invalid fallback", async () => {
  const { DirectionTodoPanel } = await loadModule(
    "/src/features/todos/DirectionTodoPanel.tsx",
  );
  const todo = {
    ...legacyDirectionTodo(),
    status: "unread",
  };
  const markup = render(
    React.createElement(DirectionTodoPanel, {
      todos: [todo],
      availabilityByJobId: {
        [todo.jobId]: "invalid",
      },
      storageNotice: {
        code: "invalid_data",
        message: "待办数据格式异常，已安全回退为空列表。",
      },
      currentUrl: "https://example.test/?job=stale&view=overview",
      onClose: () => {},
      onRemove: () => {},
      onRestore: () => {},
      onClear: () => {},
      onStatusChange: () => {},
      onGoToDirections: () => {},
      onRetryAvailability: () => {},
    }),
  );

  assert.match(markup, /搜索待办/);
  assert.match(markup, /加入时间/);
  assert.match(markup, />状态</);
  assert.match(markup, /导出 Markdown/);
  assert.match(markup, /待办数据格式异常/);
  assert.match(markup, /原分析已失效/);
  assert.match(markup, /复制关键词/);
  assert.doesNotMatch(markup, /打开原分析/);
  assert.doesNotMatch(markup, /查看论文范围/);
  assert.match(markup, /role="list"/);
  assert.match(markup, /tabindex="0"/);
});

test("empty direction todo panel routes users to the directions view", async () => {
  const { DirectionTodoPanel } = await loadModule(
    "/src/features/todos/DirectionTodoPanel.tsx",
  );
  const markup = render(
    React.createElement(DirectionTodoPanel, {
      todos: [],
      availabilityByJobId: {},
      currentUrl: "https://example.test/",
      onClose: () => {},
      onRemove: () => {},
      onRestore: () => {},
      onClear: () => {},
      onStatusChange: () => {},
      onGoToDirections: () => {},
      onRetryAvailability: () => {},
    }),
  );

  assert.match(markup, /前往方向页/);
});

test("direction relevance ranks scoped papers and removes duplicate DOIs", async () => {
  const {
    DIRECTION_RELEVANCE_WEIGHTS,
    rankDirectionPapers,
  } = await loadModule("/src/lib/directionRelevance.ts");

  const direction = directionFixture({
    keywords: ["alpha", "beta"],
  });
  const completeMetadata = {
    authors: true,
    abstract: true,
    doi: true,
    venue: true,
    year: true,
    keywords: true,
  };
  const partialMetadata = {
    authors: false,
    abstract: false,
    doi: false,
    venue: false,
    year: true,
    keywords: false,
  };
  const strong = paperFixture({
    paper_id: "paper-strong",
    doi: "10.1000/shared",
    title: "Alpha beta reliability",
    abstract: "Alpha and beta are evaluated together.",
    keywords: ["alpha", "beta", "gamma"],
    year: 2024,
    citation_count: 10,
    metadata_completeness: completeMetadata,
  });
  const weakB = paperFixture({
    paper_id: "paper-weak-b",
    doi: "10.1000/weak-b",
    title: "Unrelated study B",
    abstract: null,
    keywords: [],
    year: 2020,
    citation_count: 0,
    metadata_completeness: partialMetadata,
  });
  const weakA = paperFixture({
    paper_id: "paper-weak-a",
    doi: "10.1000/weak-a",
    title: "Unrelated study A",
    abstract: null,
    keywords: [],
    year: 2020,
    citation_count: 0,
    metadata_completeness: partialMetadata,
  });
  const duplicate = paperFixture({
    ...strong,
    paper_id: "paper-duplicate",
    title: "Duplicate DOI row",
    citation_count: 0,
    metadata_completeness: partialMetadata,
  });

  const ranked = rankDirectionPapers({
    papers: [weakB, duplicate, strong, weakA],
    scope: {
      directionId: direction.direction_id,
      label: direction.title,
      paperIds: [
        strong.paper_id,
        weakB.paper_id,
        weakA.paper_id,
        duplicate.paper_id,
      ],
      keywords: direction.keywords,
    },
    direction,
    query: { topic: "reliability", start_year: 2023, end_year: 2024 },
    keywordGraph: {
      directed: false,
      nodes: [
        { node_id: "alpha", term: "alpha", degree: 2 },
        { node_id: "beta", term: "beta", degree: 2 },
        { node_id: "gamma", term: "gamma", degree: 1 },
      ],
      edges: [{ source: "alpha", target: "gamma", weight: 1 }],
      metadata: {},
    },
    citationGraph: {
      directed: true,
      nodes: [],
      edges: [
        { source: "paper-strong", target: "paper-1", weight: 1 },
      ],
      metadata: {},
    },
  });

  assert.deepEqual(
    Object.values(DIRECTION_RELEVANCE_WEIGHTS),
    [0.3, 0.15, 0.15, 0.15, 0.1, 0.15],
  );
  assert.deepEqual(
    ranked.map((item) => item.paper.paper_id),
    ["paper-strong", "paper-weak-a", "paper-weak-b"],
  );
  assert.equal(ranked[0].score, 0.925);
  assert.deepEqual(ranked[0].matchedKeywords, ["alpha", "beta"]);
  assert.match(ranked[0].reason, /关键词命中/);
  assert.match(ranked[0].reason, /题名\/摘要命中/);
  assert.ok(ranked[0].score >= 0 && ranked[0].score <= 1);
});

test("direction cards expose add-to-todo state", async () => {
  const { DirectionCard } = await loadModule(
    "/src/features/topics/DirectionCard.tsx",
  );
  const direction = directionFixture();
  const markup = render(
    React.createElement(DirectionCard, {
      direction,
      paperIndex: new Map(),
      onSelectPaper: () => {},
      onExploreDirection: () => {},
      todoState: "available",
      onToggleTodo: () => {},
    }),
  );

  assert.match(markup, /加入待办/);
  assert.ok(markup.includes(direction.evidence.summary));
  assert.doesNotMatch(markup, /line-clamp-3/);
  const addedMarkup = render(
    React.createElement(DirectionCard, {
      direction,
      paperIndex: new Map(),
      onSelectPaper: () => {},
      onExploreDirection: () => {},
      todoState: "added",
      onToggleTodo: () => {},
    }),
  );
  assert.match(addedMarkup, /已加入/);
});

test("paper view defaults to explainable direction relevance ordering", async () => {
  const { PapersView } = await loadModule(
    "/src/features/papers/PapersView.tsx",
  );
  const direction = directionFixture();
  const strong = paperFixture({
    paper_id: "paper-strong",
    doi: "10.1000/strong",
    title: "Alpha beta reliability",
    abstract: "Alpha and beta are evaluated together.",
    keywords: ["alpha", "beta", "gamma"],
    citation_count: 12,
  });
  const weak = paperFixture({
    paper_id: "paper-weak",
    doi: "10.1000/weak",
    title: "Unrelated study",
    abstract: null,
    keywords: [],
    year: 2020,
    citation_count: 0,
    metadata_completeness: {
      authors: false,
      abstract: false,
      doi: true,
      venue: false,
      year: true,
      keywords: false,
    },
  });
  const markup = render(
    React.createElement(PapersView, {
      papers: [weak, strong],
      authors: [],
      venues: [],
      onSelectPaper: () => {},
      scope: {
        directionId: direction.direction_id,
        label: direction.title,
        paperIds: [weak.paper_id, strong.paper_id],
        keywords: direction.keywords,
      },
      direction,
      query: { topic: "reliability", start_year: 2023, end_year: 2024 },
      keywordGraph: {
        directed: false,
        nodes: [
          { node_id: "alpha", term: "alpha", degree: 2 },
          { node_id: "beta", term: "beta", degree: 2 },
          { node_id: "gamma", term: "gamma", degree: 1 },
        ],
        edges: [{ source: "alpha", target: "gamma", weight: 1 }],
        metadata: {},
      },
      citationGraph: {
        directed: true,
        nodes: [],
        edges: [],
        metadata: {},
      },
      onClearScope: () => {},
    }),
  );

  assert.match(markup, /与当前方向相关度/);
  assert.match(
    markup,
    /<option value="direction_relevance"[^>]*selected=""/,
  );
  assert.match(markup, /相对相关度 0\./);
  assert.match(markup, /关键词命中：alpha、beta/);
  assert.match(markup, /题名\/摘要命中/);
  assert.ok(
    markup.indexOf("Alpha beta reliability") <
      markup.indexOf("Unrelated study"),
  );

  const withoutScope = render(
    React.createElement(PapersView, {
      papers: [strong, weak],
      authors: [],
      venues: [],
      onSelectPaper: () => {},
    }),
  );
  assert.match(
    withoutScope,
    /<option value="direction_relevance"[^>]*disabled=""/,
  );
  assert.match(withoutScope, /从方向卡片筛选到论文后可用/);
});

test("direction todo panel exposes original-analysis and paper-scope links", async () => {
  const { DirectionTodoPanel } = await loadModule(
    "/src/features/todos/DirectionTodoPanel.tsx",
  );
  const { buildDirectionTodo } = await loadModule(
    "/src/lib/directionTodos.ts",
  );
  const direction = directionFixture();
  const paper = paperFixture({
    paper_id: "paper-1",
    title: "Representative reliability study",
  });
  const todo = buildDirectionTodo({
    jobId: "a".repeat(32),
    query: { topic: "reliability", start_year: 2023, end_year: 2024 },
    direction,
    paperIndex: new Map([[paper.paper_id, paper]]),
  });
  const markup = render(
    React.createElement(DirectionTodoPanel, {
      todos: [todo],
      currentUrl: `https://example.test/?job=${"b".repeat(32)}&view=overview`,
      onClose: () => {},
      onRemove: () => {},
      onClear: () => {},
    }),
  );

  assert.match(markup, /方向待办/);
  assert.match(markup, /Representative reliability study/);
  assert.match(markup, /打开原分析/);
  assert.match(markup, /查看论文范围/);
  assert.match(markup, /移除/);
  assert.match(
    markup,
    new RegExp(`job=${"a".repeat(32)}[^"]*view=topics`),
  );
  assert.match(
    markup,
    new RegExp(
      `job=${"a".repeat(32)}[^"]*view=papers[^"]*direction=`,
    ),
  );
});

test("app shell exposes a persistent direction-todo entry", async () => {
  const { AppShell } = await loadModule(
    "/src/components/layout/AppShell.tsx",
  );
  const markup = render(
    React.createElement(
      AppShell,
      {
        health: {
          status: "online",
          data: {
            status: "ok",
            service: "wenmai-api",
            version: "batch-32",
            runtime: "production",
          },
          refresh: () => {},
        },
        activeView: "overview",
        analysisAvailable: true,
        onSelectView: () => {},
        onNewSearch: () => {},
        todoCount: 2,
        onOpenTodos: () => {},
      },
      React.createElement("div", null, "workspace"),
    ),
  );

  assert.match(markup, /打开方向待办/);
  assert.match(markup, />待办</);
  assert.match(markup, />2</);
});

test("mobile direction todo entry reserves a 40px touch target", async () => {
  const { AppShell } = await loadModule(
    "/src/components/layout/AppShell.tsx",
  );
  const markup = render(
    React.createElement(
      AppShell,
      {
        health: {
          status: "online",
          data: {
            status: "ok",
            service: "wenmai-api",
            version: "batch-32",
            runtime: "production",
          },
          refresh: () => {},
        },
        activeView: "overview",
        analysisAvailable: true,
        onSelectView: () => {},
        onNewSearch: () => {},
        todoCount: 2,
        onOpenTodos: () => {},
      },
      React.createElement("div", null, "workspace"),
    ),
  );

  const mobileTodoButton = markup.match(
    /<button\b[^>]*data-testid="mobile-direction-todo"[^>]*>/,
  );
  assert.ok(mobileTodoButton);
  assert.match(mobileTodoButton[0], /\bmin-w-10\b/);
});

test("mobile brand home link reserves a 40px touch target", async () => {
  const { AppShell } = await loadModule(
    "/src/components/layout/AppShell.tsx",
  );
  const markup = render(
    React.createElement(
      AppShell,
      {
        health: {
          status: "online",
          data: {
            status: "ok",
            service: "wenmai-api",
            version: "batch-32",
            runtime: "production",
          },
          refresh: () => {},
        },
        activeView: "overview",
        analysisAvailable: false,
        onSelectView: () => {},
        onNewSearch: () => {},
      },
      React.createElement("div", null, "workspace"),
    ),
  );

  assert.match(
    markup,
    /class="flex min-h-10 min-w-10[^"]*"[^>]*>文脉/,
  );
});

test("direction scope can be restored from the workspace URL", async () => {
  const {
    directionIdFromUrl,
    setDirectionScopeInUrl,
  } = await loadModule("/src/lib/urlState.ts");
  const directionId = "emerging:alpha+beta";
  const url = setDirectionScopeInUrl(
    `https://example.test/?job=${"a".repeat(32)}&view=papers`,
    directionId,
  );

  assert.equal(
    directionIdFromUrl(url),
    directionId,
  );
});

test("direction scope is isolated to the workspace job", async () => {
  const {
    directionIdForJobFromUrl,
    syncWorkspaceUrl,
    workspaceUrl,
  } = await loadModule("/src/lib/urlState.ts");
  const oldJobId = "a".repeat(32);
  const newJobId = "b".repeat(32);
  const directionId = "emerging:shared-direction";
  const oldUrl =
    `https://example.test/?job=${oldJobId}` +
    `&view=papers&direction=${directionId}`;

  assert.equal(
    directionIdForJobFromUrl(oldUrl, newJobId),
    null,
  );
  assert.equal(
    directionIdForJobFromUrl(oldUrl, oldJobId),
    directionId,
  );
  assert.equal(
    new URL(workspaceUrl(oldUrl, newJobId, "papers")).searchParams.get(
      "direction",
    ),
    null,
  );
  assert.equal(
    new URL(workspaceUrl(oldUrl, oldJobId, "topics")).searchParams.get(
      "direction",
    ),
    directionId,
  );

  const previousWindow = globalThis.window;
  let replacedUrl = "";
  globalThis.window = {
    location: { href: oldUrl },
    history: {
      replaceState: (_state, _title, nextUrl) => {
        replacedUrl = String(nextUrl);
      },
    },
  };
  try {
    syncWorkspaceUrl(null, "overview");
    const cleared = new URL(replacedUrl);
    assert.equal(cleared.searchParams.has("job"), false);
    assert.equal(cleared.searchParams.has("view"), false);
    assert.equal(cleared.searchParams.has("direction"), false);
  } finally {
    globalThis.window = previousWindow;
  }
});

test("direction discovery renders three evidence groups and paper scope", async () => {
  const { TopicsView } = await loadModule(
    "/src/features/topics/TopicsView.tsx",
  );
  const { buildDirectionPaperScope } = await loadModule(
    "/src/lib/directionScope.ts",
  );
  const paper = paperFixture({
    paper_id: "related-paper",
    doi: "10.1000/related",
    title: "Related bridging study",
  });
  const direction = {
    direction_id: "emerging:emerging-x+bridge-a",
    title: "emerging-x 与 bridge-a：新兴交叉线索",
    direction_type: "emerging",
    keywords: ["emerging-x", "bridge-a"],
    evidence: {
      keyword_evidence: [
        {
          term: "emerging-x",
          trend_category: "emerging",
          frequency_by_year: [
            { year: 2023, count: 0 },
            { year: 2024, count: 4 },
          ],
          growth_rate: null,
          degree: 3,
          degree_centrality: 0.75,
          citation_support: 5,
          paper_count: 4,
        },
      ],
      cooccurrence_support: 3,
      citation_support: 5,
      citation_edge_support: 2,
      signal_components: {
        growth: 1,
        centrality: 0.75,
        citation: 0.8,
      },
      summary: "增长、中心性与引用证据均可追溯。",
    },
    reason: "该方向由趋势、图与引用线索共同支持，仅作为候选线索。",
    representative_paper_ids: ["paper-1"],
    related_papers: [
      {
        paper_id: "related-paper",
        title: "Related bridging study",
        doi: "10.1000/related",
        year: 2024,
        source: ["crossref"],
        score: 0.82,
        match_reason:
          "关键词命中：bridge-a；引用支持 5；元数据完整 6/6。",
        evidence: {
          keyword_overlap: 0.5,
          graph_adjacency: 0,
          citation_support: 0.8,
          year_recency: 1,
          metadata_completeness: 1,
        },
      },
    ],
    confidence: 0.84,
    data_gaps: ["当前结果集没有更多引用边。"],
    related_paper_note: "相关论文已排除代表论文和重复 DOI。",
    signal_type: "heuristic",
  };
  const result = baseResult({
    papers: [paper],
    direction_recommendations: [
      direction,
      {
        ...direction,
        direction_id: "bridging:bridge-a+bridge-b",
        title: "bridge-a × bridge-b：跨主题连接",
        direction_type: "bridging",
        keywords: ["bridge-a", "bridge-b"],
        related_papers: [],
      },
      {
        ...direction,
        direction_id: "foundational:stable-core",
        title: "stable-core：基础支撑方向",
        direction_type: "foundational",
        keywords: ["stable-core"],
        related_papers: [],
      },
    ],
    diagnostics: {
      errors: {},
      readiness_messages: [],
      direction_readiness_messages: [],
      unmatched_citation_reasons: {},
    },
  });
  const markup = render(
    React.createElement(TopicsView, {
      result,
      jobId: result.job_id,
      onSelectPaper: () => {},
      onExploreDirection: () => {},
    }),
  );

  assert.match(markup, /方向发现/);
  assert.match(markup, /新兴方向/);
  assert.match(markup, /交叉方向/);
  assert.match(markup, /基础方向/);
  assert.match(markup, /查看证据与论文/);
  assert.match(markup, /关键词命中/);
  assert.match(markup, /10\.1000\/related/);
  assert.match(markup, /筛选到论文/);

  const scope = buildDirectionPaperScope(direction);
  assert.deepEqual(scope.paperIds.sort(), [
    "paper-1",
    "related-paper",
  ]);
  assert.deepEqual(scope.keywords, ["emerging-x", "bridge-a"]);
  assert.equal(scope.directionId, direction.direction_id);
});

test("direction paper scope filters the paper list and shows a clear range", async () => {
  const { PapersView } = await loadModule(
    "/src/features/papers/PapersView.tsx",
  );
  const outside = paperFixture({
    paper_id: "outside-paper",
    title: "Outside direction",
  });
  const inside = paperFixture({
    paper_id: "inside-paper",
    title: "Inside direction",
  });
  const markup = render(
    React.createElement(PapersView, {
      papers: [outside, inside],
      authors: [],
      venues: [],
      onSelectPaper: () => {},
      scope: {
        directionId: "emerging:reliability",
        label: "reliability：新兴方向线索",
        paperIds: ["inside-paper"],
        keywords: ["reliability"],
      },
      onClearScope: () => {},
    }),
  );

  assert.match(markup, /当前方向范围/);
  assert.match(markup, /关键词：reliability/);
  assert.match(markup, /清除方向范围/);
  assert.match(markup, /Inside direction/);
  assert.doesNotMatch(markup, /Outside direction/);
});

test("direction card hash target is expandable at the card root", async () => {
  const {
    DirectionCard,
    shouldOpenDirectionDetails,
  } = await loadModule(
    "/src/features/topics/DirectionCard.tsx",
  );
  const { directionAnchorId } = await loadModule(
    "/src/lib/directionScope.ts",
  );
  const direction = directionFixture();
  const anchorId = directionAnchorId(direction.direction_id);
  const markup = render(
    React.createElement(DirectionCard, {
      direction,
      paperIndex: new Map(),
      onSelectPaper: () => {},
      onExploreDirection: () => {},
    }),
  );

  assert.match(markup, new RegExp(`<article[^>]*id="${anchorId}"`));
  assert.equal(
    shouldOpenDirectionDetails(`#${anchorId}`, anchorId),
    true,
  );
  assert.equal(
    shouldOpenDirectionDetails("#direction-other", anchorId),
    false,
  );
  assert.equal(shouldOpenDirectionDetails("", anchorId), false);
});

test("citation table reports edges outside the selected public graph subset", async () => {
  const { CitationsView } = await loadModule(
    "/src/features/citations/CitationsView.tsx",
  );
  const papers = ["paper-a", "paper-b", "paper-c"].map((paperId) =>
    paperFixture({
      paper_id: paperId,
      title: `Citation ${paperId}`,
    }),
  );
  const result = baseResult({
    papers,
    graphs: {
      keywords: {
        directed: false,
        nodes: [],
        edges: [],
        metadata: {},
      },
      citations: {
        directed: true,
        nodes: [
          { node_id: "paper-a", degree: 2 },
          { node_id: "paper-b", degree: 1 },
          { node_id: "paper-c", degree: 1 },
        ],
        edges: [
          { source: "paper-a", target: "paper-b", weight: 4 },
          { source: "paper-a", target: "paper-c", weight: 3 },
          { source: "outside-a", target: "outside-b", weight: 2 },
          { source: "outside-b", target: "outside-a", weight: 1 },
        ],
        metadata: {},
      },
    },
  });

  const markup = render(
    React.createElement(CitationsView, {
      result,
      jobId: result.job_id,
    }),
  );

  assert.match(
    markup,
    /另有 2 条候选边未进入当前公开图/,
  );
});

test("source health falls back to job sources for legacy empty result rows", async () => {
  const { sourceHealthRows } = await loadModule("/src/lib/jobState.ts");
  const retiredSource = {
    source: "semantic_scholar",
    status: "failed",
    fetched_count: 0,
    quality_retained_count: 0,
    deduplicated_count: 0,
    filtered_count: 0,
    filter_reasons: {},
    elapsed_seconds: 1,
    elapsed_ms: 1000,
    retryable: false,
    error: "retired",
    error_code: "retired_source",
    retired: true,
  };
  const activeSource = {
    ...retiredSource,
    source: "crossref",
    status: "success",
    fetched_count: 3,
    quality_retained_count: 3,
    elapsed_seconds: 0.1,
    elapsed_ms: 100,
    error: null,
    error_code: null,
    retired: false,
  };

  const rows = sourceHealthRows(
    { sources: [activeSource, retiredSource] },
    { sources: [] },
  );

  assert.deepEqual(
    rows.map((row) => row.source),
    ["crossref", "semantic_scholar"],
  );
  assert.equal(rows[1].retired, true);
});
