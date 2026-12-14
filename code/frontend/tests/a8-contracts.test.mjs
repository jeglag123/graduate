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

function source(overrides = {}) {
  return {
    source: "crossref",
    status: "success",
    fetched_count: 20,
    quality_retained_count: 10,
    deduplicated_count: 10,
    filtered_count: 10,
    filter_reasons: { placeholder_title: 10 },
    elapsed_seconds: 4.9,
    elapsed_ms: 4900,
    retryable: false,
    error: null,
    error_code: null,
    retired: false,
    ...overrides,
  };
}

test("A8 source health view states fetched, retained, filtered, and dedup counts explicitly", async () => {
  const { buildSourceHealthView } = await loadModule(
    "/src/lib/sourceHealth.ts",
  );
  const view = buildSourceHealthView([
    source(),
    source({
      source: "openalex",
      status: "failed",
      fetched_count: 0,
      quality_retained_count: 0,
      deduplicated_count: 0,
      filtered_count: 0,
      filter_reasons: {},
      elapsed_ms: 724,
      elapsed_seconds: 0.724,
      retryable: true,
      error: "上游学术 API 触发限流，请稍后重试该来源。",
      error_code: "rate_limited",
    }),
  ]);

  assert.equal(
    view.rows[0].metricText,
    "抓取 20 · 质量保留 10 · 质量过滤 10 · 去重贡献 10 · 4.9 秒",
  );
  assert.equal(
    view.rows[0].summaryText,
    "Crossref 成功 · 抓取 20 · 保留 10 · 过滤 10",
  );
  assert.equal(
    view.rows[0].detailText,
    "质量过滤原因：占位题名 10",
  );
  assert.equal(view.rows[1].statusLabel, "上游限流");
  assert.equal(
    view.rows[1].summaryText,
    "OpenAlex 上游限流 · 抓取 0 · 保留 0 · 过滤 0 · 可重试",
  );
  assert.equal(
    view.rows[1].detailText,
    "稍后可重试；当前结果不包含该来源数据。",
  );
  assert.equal(view.counts.completed, 1);
  assert.equal(view.counts.failed, 1);
  assert.equal(view.counts.filtered, 1);
});

test("A8 source health legend keeps success, empty, failed, and filtered visually distinct", async () => {
  const {
    SOURCE_HEALTH_STATE_STYLES,
    sourceHealthLegend,
  } = await loadModule("/src/lib/sourceHealth.ts");
  const states = ["success", "empty", "failed", "filtered"];

  assert.deepEqual(
    sourceHealthLegend.map((item) => item.label),
    ["成功", "空结果", "失败", "质量过滤"],
  );
  assert.equal(
    new Set(states.map((state) => SOURCE_HEALTH_STATE_STYLES[state].color))
      .size,
    4,
  );
  assert.notEqual(
    SOURCE_HEALTH_STATE_STYLES.empty.color,
    SOURCE_HEALTH_STATE_STYLES.filtered.color,
  );
});

test("A8 source health acceptance exercises a real empty-source job", async () => {
  const script = await readFile(
    new URL("../scripts/a8-source-health-acceptance.mjs", import.meta.url),
    "utf8",
  );

  assert.match(script, /WENMAI_A8_EMPTY_JOB_ID/);
  assert.match(
    script,
    /for \(const state of \["demo", "empty", "partial", "filtered"\]\)/,
  );
  assert.match(
    script,
    /report\.jobs\.empty = await fetchJob\(EMPTY_JOB_ID\)/,
  );
  assert.match(
    script,
    /report\.checks\.length,\s*8/,
  );
  assert.match(script, /async function hoverSourceHealthBar/);
  assert.match(script, /filteredIndex/);
  assert.match(script, /占位题名 10/);
  assert.doesNotMatch(
    script,
    /const bar = section\.locator\("\.recharts-rectangle"\)\.first\(\)/,
  );
});

test("A8 source health labels and failure tones share one state vocabulary", async () => {
  const {
    buildSourceHealthView,
    SOURCE_HEALTH_STATE_STYLES,
  } = await loadModule("/src/lib/sourceHealth.ts");
  const view = buildSourceHealthView([
    source({ filtered_count: 0, filter_reasons: {} }),
    source({
      source: "arxiv",
      status: "empty",
      fetched_count: 0,
      quality_retained_count: 0,
      deduplicated_count: 0,
      filtered_count: 0,
      filter_reasons: {},
    }),
    source({
      source: "openalex",
      status: "cancelled",
      fetched_count: 0,
      quality_retained_count: 0,
      deduplicated_count: 0,
      filtered_count: 0,
      filter_reasons: {},
      retryable: false,
    }),
  ]);

  assert.deepEqual(
    view.rows.map((row) => row.statusLabel),
    ["成功", "空结果", "已取消"],
  );
  assert.equal(view.rows[2].statusTone, "danger");
  assert.equal(
    view.rows[2].detailText,
    "任务已取消；当前结果不包含该来源数据。",
  );
  assert.equal(view.counts.failed, 1);
  assert.equal(
    view.rows[0].statusColor,
    SOURCE_HEALTH_STATE_STYLES.success.color,
  );
  assert.equal(
    view.rows[1].statusColor,
    SOURCE_HEALTH_STATE_STYLES.empty.color,
  );
  assert.equal(
    view.rows[2].statusColor,
    SOURCE_HEALTH_STATE_STYLES.failed.color,
  );
});

test("A8 source health chart uses direct state tokens without dead fields", async () => {
  const sourceHealth = await readFile(
    new URL("../src/lib/sourceHealth.ts", import.meta.url),
    "utf8",
  );
  const chart = await readFile(
    new URL("../src/charts/SourceHealthBarChart.tsx", import.meta.url),
    "utf8",
  );

  assert.doesNotMatch(sourceHealth, /filterColor/);
  assert.match(
    sourceHealth,
    /SOURCE_HEALTH_STATE_STYLES\[state\]\.tone/,
  );
  assert.doesNotMatch(chart, /sourceHealthLegend\[3\]/);
  assert.match(chart, /SOURCE_HEALTH_STATE_STYLES\.filtered\.color/);
});

test("A8 source health summary reports 2 completed and 1 failed without inventing empties", async () => {
  const { buildSourceHealthView } = await loadModule(
    "/src/lib/sourceHealth.ts",
  );
  const view = buildSourceHealthView([
    source({ source: "arxiv", filtered_count: 0, filter_reasons: {} }),
    source(),
    source({
      source: "openalex",
      status: "failed",
      fetched_count: 0,
      quality_retained_count: 0,
      deduplicated_count: 0,
      filtered_count: 0,
      filter_reasons: {},
      retryable: true,
      error_code: "network_restricted",
      error: "network restricted",
    }),
  ]);

  assert.equal(
    view.summaryText,
    "2 个来源已完成 · 0 个空结果 · 1 个来源失败",
  );
  assert.equal(view.rows.length, 3);
});

test("A8 source health rows render the shared explicit-count copy", async () => {
  const { SourceHealth } = await loadModule(
    "/src/features/search/SourceHealth.tsx",
  );
  const markup = renderToStaticMarkup(
    React.createElement(SourceHealth, {
      selectedSources: ["crossref", "openalex"],
      progress: [
        source(),
        source({
          source: "openalex",
          status: "empty",
          fetched_count: 0,
          quality_retained_count: 0,
          deduplicated_count: 0,
          filtered_count: 0,
          filter_reasons: {},
          elapsed_ms: 310,
          elapsed_seconds: 0.31,
        }),
      ],
    }),
  );

  assert.match(
    markup,
    /抓取 20 · 质量保留 10 · 质量过滤 10 · 去重贡献 10/,
  );
  assert.match(
    markup,
    /Crossref 成功 · 抓取 20 · 保留 10 · 过滤 10/,
  );
  assert.match(
    markup,
    /OpenAlex 空结果 · 抓取 0 · 保留 0 · 过滤 0/,
  );
  assert.doesNotMatch(markup, /已完成 · 10 \/ 10/);
});

test("A8 overview source statistic uses the same completed-empty-failed summary", async () => {
  const { ResultsOverview } = await loadModule(
    "/src/features/overview/ResultsOverview.tsx",
  );
  const result = {
    job_id: "a".repeat(32),
    status: "partial",
    is_demo: false,
    query: {
      topic: "web only",
      start_year: 2021,
      end_year: 2026,
    },
    summary: {
      fetched_count: 40,
      quality_retained_count: 30,
      deduplicated_count: 30,
      total_count: 40,
      unique_count: 30,
      duplicate_count: 0,
      duplicate_rate: 0,
      citation_record_count: 0,
      citation_edge_count: 0,
      candidate_reference_count: 0,
      unmatched_citation_count: 0,
      source_count: 3,
    },
    sources: [
      source({ source: "crossref" }),
      source({ source: "arxiv", filtered_count: 0, filter_reasons: {} }),
      source({
        source: "openalex",
        status: "failed",
        fetched_count: 0,
        quality_retained_count: 0,
        deduplicated_count: 0,
        filtered_count: 0,
        filter_reasons: {},
      }),
    ],
    papers: [],
    generated_at: "2026-12-14T00:00:00Z",
  };
  const markup = renderToStaticMarkup(
    React.createElement(ResultsOverview, {
      result,
      onSelectView: () => {},
      onSelectPaper: () => {},
    }),
  );

  assert.match(
    markup,
    /2 个来源已完成 · 0 个空结果 · 1 个来源失败/,
  );
});

test("A8 app shell removes the mobile diagnostics entry and keeps named toolbar icons", async () => {
  const { AppShell } = await loadModule(
    "/src/components/layout/AppShell.tsx",
  );
  const markup = renderToStaticMarkup(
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
          checkedAt: "2026-12-14T00:00:00Z",
          refresh: () => {},
        },
        activeView: "overview",
        analysisAvailable: false,
        onSelectView: () => {},
        onNewSearch: () => {},
      },
      React.createElement("div", null, "content"),
    ),
  );

  assert.doesNotMatch(markup, /href="\/mobile"/);
  assert.doesNotMatch(markup, /移动端自检/);
  assert.doesNotMatch(markup, /移动端结果导航/);
  assert.doesNotMatch(markup, /mobile-direction-todo/);
  assert.doesNotMatch(markup, /mobile-nav-item/);
  assert.match(markup, /窄窗口结果导航/);
  assert.match(markup, /data-testid="narrow-direction-todo"/);
  assert.match(markup, /compact-nav-item/);
  assert.match(markup, /aria-label="打开方向待办"/);
  assert.match(markup, /title="方向待办"/);
  assert.match(markup, /aria-label="开始新的检索"/);
  assert.match(markup, /title="开始新的检索"/);
});

test("A8 focusable result headings reserve sticky-header scroll clearance", async () => {
  const { ResultsHeader } = await loadModule(
    "/src/features/results/ResultsHeader.tsx",
  );
  const { JobProgress } = await loadModule(
    "/src/features/jobs/JobProgress.tsx",
  );
  const result = {
    job_id: "b".repeat(32),
    is_demo: true,
    query: {
      topic: "sticky header",
      start_year: 2021,
      end_year: 2026,
    },
    generated_at: "2026-12-14T00:00:00Z",
    sources: [],
  };
  const job = {
    job_id: result.job_id,
    status: "completed",
    progress: 100,
    current_stage: "completed",
    topic: "sticky header",
    is_demo: true,
    created_at: "2026-12-14T00:00:00Z",
    started_at: "2026-12-14T00:00:00Z",
    finished_at: "2026-12-14T00:00:01Z",
    duration_seconds: 1,
    timeout_seconds: 30,
    sources: [],
    errors: [],
    report_formats: [],
  };
  const resultMarkup = renderToStaticMarkup(
    React.createElement(ResultsHeader, {
      result,
      job,
      activeView: "overview",
      onNewSearch: () => {},
      onRetryFailed: () => {},
    }),
  );
  const progressMarkup = renderToStaticMarkup(
    React.createElement(JobProgress, {
      job: {
        ...job,
        status: "running",
        progress: 20,
        current_stage: "fetching_sources",
        finished_at: null,
        duration_seconds: null,
      },
      isCancelling: false,
      pollNotice: null,
      onCancel: () => {},
    }),
  );

  assert.match(
    resultMarkup,
    /<h1[^>]*class="[^"]*app-focus-heading[^"]*"/,
  );
  assert.match(
    progressMarkup,
    /<h1[^>]*class="[^"]*app-focus-heading[^"]*"/,
  );
});
