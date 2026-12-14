import assert from "node:assert/strict";
import { mkdir, readFile, stat, writeFile } from "node:fs/promises";
import path from "node:path";

import { chromium } from "playwright-core";


const BASE_URL = (
  process.env.WENMAI_PRODUCTION_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_A8_OUTPUT ??
  "C:\\Users\\JJ\\.codex\\visualizations\\2026\\12\\14\\01a273ed-359d-7eb1-9379-0e209f9492d9\\a8-source-health";
const FILTERED_JOB_ID =
  process.env.WENMAI_A8_FILTERED_JOB_ID ??
  "014d80b4084f4ca5a45481c93adb029d";
const PARTIAL_JOB_ID =
  process.env.WENMAI_A8_PARTIAL_JOB_ID ??
  "8a279d0f212449ffb49791661042c735";
const EMPTY_JOB_ID =
  process.env.WENMAI_A8_EMPTY_JOB_ID ??
  "7de29614775c47c9a14d59fe668c4c3b";
const VIEWPORTS = [
  { id: "1440x900", width: 1440, height: 900 },
  { id: "935x900", width: 935, height: 900 },
];

const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  jobs: {},
  checks: [],
  screenshots: [],
  consoleErrors: [],
};


async function main() {
  report.jobs.demo = await createDemoJob();
  report.jobs.empty = await fetchJob(EMPTY_JOB_ID);
  report.jobs.filtered = await fetchJob(FILTERED_JOB_ID);
  report.jobs.partial = await fetchJob(PARTIAL_JOB_ID);
  assert.equal(
    report.jobs.demo.sources.every((source) => source.status === "success"),
    true,
  );
  assert.equal(
    report.jobs.filtered.sources.every(
      (source) => source.status === "success",
    ),
    true,
  );
  assert.ok(
    report.jobs.filtered.sources.some(
      (source) => source.filtered_count > 0,
    ),
  );
  assert.ok(
    report.jobs.empty.sources.some(
      (source) => source.status === "empty",
    ),
  );
  assert.ok(
    report.jobs.partial.sources.some(
      (source) => source.status === "failed",
    ),
  );

  await mkdir(OUTPUT_DIR, { recursive: true });
  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  try {
    for (const state of ["demo", "empty", "partial", "filtered"]) {
      for (const viewport of VIEWPORTS) {
        const context = await browser.newContext({
          viewport: {
            width: viewport.width,
            height: viewport.height,
          },
        });
        const page = await context.newPage();
        watchPageErrors(page);
        try {
          await page.goto(workspaceUrl(report.jobs[state].job_id), {
            waitUntil: "networkidle",
          });
          await page.getByRole("heading", {
            name: report.jobs[state].topic,
            exact: true,
          }).waitFor();
          const check = await verifyState(
            page,
            state,
            report.jobs[state],
            viewport,
          );
          report.checks.push(check);
        } finally {
          await context.close();
        }
      }
    }
  } finally {
    await browser.close();
  }

  assert.deepEqual(report.consoleErrors, []);
  assert.equal(report.checks.length, 8);
  report.completedAt = new Date().toISOString();
  await writeFile(
    path.join(OUTPUT_DIR, "a8-source-health-report.json"),
    JSON.stringify(report, null, 2),
    "utf8",
  );
  console.log(
    `A8 source health acceptance passed: ` +
      `${report.screenshots.length} screenshots`,
  );
}

async function verifyState(page, state, job, viewport) {
  const section = page
    .locator("main section")
    .filter({
      has: page.getByRole("heading", {
        name: "来源健康",
        exact: true,
      }),
    })
    .first();
  await section.locator("[data-source-health-summary]").waitFor();
  await section.locator("[data-source-health-chart]").waitFor();
  const expected = expectedCounts(job.sources);
  const layout = await inspectSourceHealth(section);
  assert.equal(layout.pageScrollWidth, viewport.width);
  assert.equal(layout.rowCount, 3);
  assert.equal(layout.rowOutside, 0);
  assert.deepEqual(layout.rowOverlaps, []);
  assert.deepEqual(
    layout.legend,
    ["成功", "空结果", "失败", "质量过滤"],
  );
  assert.equal(new Set(layout.legendColors).size, 4);
  assert.match(
    layout.summaryText,
    new RegExp(`${expected.completed} 个来源已完成`),
  );
  assert.match(
    layout.summaryText,
    new RegExp(`${expected.empty} 个空结果`),
  );
  assert.match(
    layout.summaryText,
    new RegExp(`${expected.failed} 个来源失败`),
  );
  assert.equal(layout.summaries.length, 3);
  assert.ok(layout.summaries.every((item) => /抓取 \d+/.test(item)));
  assert.ok(layout.summaries.every((item) => /保留 \d+/.test(item)));
  assert.ok(layout.summaries.every((item) => /过滤 \d+/.test(item)));

  if (state === "partial") {
    assert.ok(
      layout.summaries.some(
        (item) => /上游限流|网络受限|失败/.test(item),
      ),
    );
  }
  if (state === "empty") {
    assert.ok(
      layout.summaries.some(
        (item) => /空结果/.test(item),
      ),
    );
  }
  if (state === "filtered") {
    assert.ok(
      layout.summaries.some(
        (item) => !/过滤 0(?:\D|$)/.test(item),
      ),
    );
  }

  const filename =
    `a8-${state}-source-health-${viewport.id}.png`;
  const filePath = path.join(OUTPUT_DIR, filename);
  await section.screenshot({ path: filePath });
  await recordScreenshot(filename, filePath);

  const hoveredSource = await hoverSourceHealthBar(
    section,
    state,
    job,
  );
  await section.locator(".recharts-tooltip-wrapper").waitFor();
  const tooltipText = await section
    .locator(".recharts-tooltip-wrapper")
    .innerText();
  assert.match(tooltipText, /抓取 \d+/);
  assert.match(tooltipText, /质量保留 \d+/);
  assert.match(tooltipText, /质量过滤 \d+/);
  if (state === "filtered") {
    assert.match(tooltipText, /Crossref/);
    assert.match(tooltipText, /质量过滤 10/);
    assert.match(tooltipText, /占位题名 10/);
  }
  const tooltipFilename =
    `a8-${state}-source-health-tooltip-${viewport.id}.png`;
  const tooltipPath = path.join(OUTPUT_DIR, tooltipFilename);
  await section.screenshot({ path: tooltipPath });
  await recordScreenshot(tooltipFilename, tooltipPath);

  const overviewText = await page
    .getByText("数据来源", { exact: true })
    .locator("xpath=../dd[2]")
    .innerText();
  assert.equal(
    overviewText.trim(),
    `${expected.completed} 个来源已完成 · ` +
      `${expected.empty} 个空结果 · ` +
      `${expected.failed} 个来源失败`,
  );

  return {
    state,
    viewport: viewport.id,
    jobId: job.job_id,
    status: "passed",
    expected,
    summaryText: layout.summaryText,
    summaries: layout.summaries,
    legend: layout.legend,
    legendColors: layout.legendColors,
    pageScrollWidth: layout.pageScrollWidth,
    pageScrollHeight: layout.pageScrollHeight,
    rowCount: layout.rowCount,
    screenshot: filename,
    tooltipScreenshot: tooltipFilename,
    tooltipText,
    hoveredSource: hoveredSource.source,
  };
}

async function hoverSourceHealthBar(section, state, job) {
  const activeSources = job.sources.filter(
    (source) =>
      !source.retired
      && !["queued", "running"].includes(source.status),
  );
  const filteredIndex = activeSources.findIndex(
    (source) => source.filtered_count > 0,
  );
  const barIndex = state === "filtered" ? 1 : 0;
  const dataIndex = state === "filtered" ? filteredIndex : 0;
  assert.ok(dataIndex >= 0, `missing ${state} source bar`);
  const bars = section.locator(".recharts-bar");
  assert.equal(await bars.count(), 2);
  const rectangles = bars
    .nth(barIndex)
    .locator(".recharts-rectangle");
  await rectangles.nth(dataIndex).hover();
  return activeSources[dataIndex];
}

async function inspectSourceHealth(section) {
  return section.evaluate((element) => {
    const rows = Array.from(
      element.querySelectorAll(".source-health-row"),
    );
    const rowOverlaps = [];
    rows.forEach((row, index) => {
      const text = Array.from(row.querySelectorAll("p")).map(
        (item) => item.getBoundingClientRect(),
      );
      const badge = row
        .querySelector(".source-health-status")
        ?.getBoundingClientRect();
      const boxes = badge ? [...text, badge] : text;
      for (let left = 0; left < boxes.length; left += 1) {
        for (let right = left + 1; right < boxes.length; right += 1) {
          const width =
            Math.min(boxes[left].right, boxes[right].right) -
            Math.max(boxes[left].left, boxes[right].left);
          const height =
            Math.min(boxes[left].bottom, boxes[right].bottom) -
            Math.max(boxes[left].top, boxes[right].top);
          if (width > 1 && height > 1) {
            rowOverlaps.push({ row: index, left, right });
          }
        }
      }
    });
    const legend = Array.from(
      element.querySelectorAll(
        '[data-source-health-chart] [aria-label="来源状态图例"] li',
      ),
    );
    return {
      pageScrollWidth: document.documentElement.scrollWidth,
      pageScrollHeight: document.documentElement.scrollHeight,
      rowCount: rows.length,
      rowOutside: rows.filter((row) => {
        const box = row.getBoundingClientRect();
        return (
          box.left < -1
          || box.right > document.documentElement.clientWidth + 1
        );
      }).length,
      rowOverlaps,
      legend: legend.map((item) => (item.textContent ?? "").trim()),
      legendColors: legend.map((item) => {
        const swatch = item.querySelector("span");
        return swatch ? getComputedStyle(swatch).backgroundColor : "";
      }),
      summaries: Array.from(
        element.querySelectorAll("[data-source-summary]"),
      ).map((item) => (item.textContent ?? "").trim()),
      summaryText: (
        element.querySelector("[data-source-health-summary] > p")
          ?.textContent ?? ""
      ).trim(),
    };
  });
}

function expectedCounts(sources) {
  return sources.reduce(
    (counts, source) => {
      if (source.status === "success") {
        counts.completed += 1;
      } else if (source.status === "empty") {
        counts.empty += 1;
      } else if (
        ["failed", "timed_out", "cancelled"].includes(source.status)
      ) {
        counts.failed += 1;
      }
      return counts;
    },
    { completed: 0, empty: 0, failed: 0 },
  );
}

async function createDemoJob() {
  const response = await fetch(`${BASE_URL}/api/demo`, {
    method: "POST",
  });
  assert.equal(response.status, 202);
  const created = await response.json();
  for (let attempt = 0; attempt < 80; attempt += 1) {
    const job = await fetchJob(created.job_id);
    if (["completed", "partial"].includes(job.status)) {
      return job;
    }
    if (["failed", "cancelled", "timed_out"].includes(job.status)) {
      throw new Error(`demo job ended as ${job.status}`);
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("demo job did not finish");
}

async function fetchJob(jobId) {
  const response = await fetch(`${BASE_URL}/api/jobs/${jobId}`);
  assert.ok(response.ok, `job ${jobId}: HTTP ${response.status}`);
  return response.json();
}

function workspaceUrl(jobId) {
  const url = new URL(BASE_URL);
  url.searchParams.set("job", jobId);
  url.searchParams.set("view", "overview");
  return url.toString();
}

function watchPageErrors(page) {
  page.on("console", (message) => {
    if (message.type() === "error") {
      report.consoleErrors.push(message.text());
    }
  });
  page.on("pageerror", (error) => {
    report.consoleErrors.push(error.message);
  });
}

async function recordScreenshot(filename, filePath) {
  const fileStat = await stat(filePath);
  assert.ok(fileStat.size > 10_000, `${filename} is unexpectedly small`);
  const header = await readFile(filePath);
  assert.equal(header.subarray(1, 4).toString("ascii"), "PNG");
  report.screenshots.push({
    filename,
    bytes: fileStat.size,
  });
}


await main();
