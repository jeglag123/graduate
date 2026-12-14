import assert from "node:assert/strict";
import {
  mkdir,
  readFile,
  stat,
  writeFile,
} from "node:fs/promises";
import path from "node:path";

import { chromium } from "playwright-core";


const BASE_URL = (
  process.env.WENMAI_LIVE_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");
const JOB_ID = process.env.WENMAI_A3_LIVE_JOB_ID ?? "";
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_A3_LIVE_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "14",
    "01a27333-bfe0-7391-ad14-c8b7d6f09037",
    "a3-live-success",
  );


async function main() {
  assert.match(JOB_ID, /^[a-f0-9]{32}$/);
  const health = await fetchJson("/api/health");
  assert.deepEqual(health, {
    status: "ok",
    service: "wenmai-api",
    version: "batch-32",
    runtime: "production",
  });
  const job = await fetchJson(`/api/jobs/${JOB_ID}`);
  const result = await fetchJson(`/api/jobs/${JOB_ID}/result`);
  assert.equal(job.status, "completed");
  assert.deepEqual(
    job.retry_sources,
    ["arxiv"],
  );
  assert.deepEqual(
    [...new Set(result.sources.map((source) => source.source))].sort(),
    ["arxiv", "crossref", "openalex"],
  );
  assert.ok(result.sources.every((source) => source.status === "success"));
  assert.equal(result.query.topic, "software testing");
  assert.equal(result.query.start_year, 2021);
  assert.equal(result.query.end_year, 2026);
  assert.equal(result.summary.fetched_count, 60);
  assert.equal(result.summary.unique_count, 48);
  assert.ok(result.direction_recommendations.length > 0);

  await mkdir(OUTPUT_DIR, { recursive: true });
  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  await context.grantPermissions(
    ["clipboard-read", "clipboard-write"],
    { origin: BASE_URL },
  );
  const page = await context.newPage();
  const consoleErrors = [];
  page.on("console", (message) => {
    if (message.type() === "error") {
      consoleErrors.push(message.text());
    }
  });
  page.on("pageerror", (error) => consoleErrors.push(error.message));

  try {
    await page.goto(workspaceUrl("overview"), {
      waitUntil: "networkidle",
    });
    await page.getByText("检索完成", { exact: true }).waitFor();
    await page.getByText("去重论文", { exact: true }).waitFor();
    await capture(page, "real-three-source-completed-1440x900.png");

    await page.getByRole("tab", { name: "论文", exact: true }).click();
    await page.getByText("论文清单", { exact: true }).waitFor();
    const initial = await visiblePaperCount(page);
    assert.equal(initial, 20);
    await page.getByRole("button", {
      name: "加载更多 20 条",
      exact: true,
    }).click();
    await page.waitForFunction(
      () => {
        const text = document.querySelector(
          'section[aria-labelledby="papers-view-heading"]',
        )?.textContent ?? "";
        return /当前显示\s*40\s*\/\s*共\s*48/.test(text);
      },
    );
    const pageSize = page
      .locator("label")
      .filter({ hasText: "显示条数" })
      .locator("select");
    await pageSize.selectOption("50");
    await page.waitForFunction(
      () => {
        const text = document.querySelector(
          'section[aria-labelledby="papers-view-heading"]',
        )?.textContent ?? "";
        return /当前显示\s*48\s*\/\s*共\s*48/.test(text);
      },
    );
    await capture(page, "real-three-source-pagination-1440x900.png");

    await page.getByRole("tab", { name: "选题", exact: true }).click();
    await page.getByText("方向发现", { exact: true }).waitFor();
    const directionGroups = await page
      .locator("[data-direction-type]")
      .count();
    assert.equal(directionGroups, 3);
    const cards = page.locator("[data-direction-type] article");
    const cardCount = await cards.count();
    assert.ok(cardCount > 0);
    await cards.first().getByRole("button", {
      name: "加入待办",
      exact: true,
    }).click();
    await page
      .locator('button[aria-label="打开方向待办"]:visible')
      .first()
      .click();
    const todo = page.getByRole("dialog", { name: "方向待办" });
    await todo.waitFor();
    await todo.getByRole("link", {
      name: "打开原分析",
      exact: true,
    }).first().waitFor();
    await capture(page, "real-three-source-direction-todo-1440x900.png");
    await page.keyboard.press("Escape");
    await todo.waitFor({ state: "hidden" });

    await page.getByRole("button", {
      name: "复制分析链接",
      exact: true,
    }).click();
    const sharedUrl = await page.evaluate(
      () => navigator.clipboard.readText(),
    );
    assert.equal(new URL(sharedUrl).searchParams.get("job"), JOB_ID);
    assert.equal(new URL(sharedUrl).searchParams.get("view"), "topics");
    const shared = await context.newPage();
    await shared.goto(sharedUrl, { waitUntil: "networkidle" });
    await shared.getByRole("tab", {
      name: "选题",
      exact: true,
    }).waitFor();
    assert.equal(
      await shared.getByRole("tab", {
        name: "选题",
        exact: true,
      }).getAttribute("aria-selected"),
      "true",
    );
    await shared.close();
    assert.deepEqual(consoleErrors, []);

    const report = {
      job,
      query: result.query,
      summary: result.summary,
      sources: result.sources.map((source) => ({
        source: source.source,
        status: source.status,
        fetched_count: source.fetched_count,
        quality_retained_count: source.quality_retained_count,
        deduplicated_count: source.deduplicated_count,
        filtered_count: source.filtered_count,
        elapsed_ms: source.elapsed_ms,
      })),
      directions: {
        count: result.direction_recommendations.length,
        types: [
          ...new Set(
            result.direction_recommendations.map(
              (direction) => direction.direction_type,
            ),
          ),
        ],
        related_paper_count: result.direction_recommendations.reduce(
          (total, direction) =>
            total + direction.related_papers.length,
          0,
        ),
        group_count: directionGroups,
        card_count: cardCount,
      },
      pagination: {
        initial,
        afterLoadMore: 40,
        pageSize50: 48,
      },
      sharedUrl,
      screenshots: [],
      consoleErrors,
    };
    for (const filename of [
      "real-three-source-completed-1440x900.png",
      "real-three-source-pagination-1440x900.png",
      "real-three-source-direction-todo-1440x900.png",
    ]) {
      const filePath = path.join(OUTPUT_DIR, filename);
      const fileStat = await stat(filePath);
      const header = await readFile(filePath);
      assert.equal(header.subarray(1, 4).toString("ascii"), "PNG");
      report.screenshots.push({
        filename,
        bytes: fileStat.size,
      });
    }
    await writeFile(
      path.join(OUTPUT_DIR, "a3-live-success-report.json"),
      `${JSON.stringify(report, null, 2)}\n`,
      "utf8",
    );
    console.log(
      `A3 real success acceptance passed: ${report.screenshots.length} screenshots`,
    );
    console.log(
      `Report: ${path.join(OUTPUT_DIR, "a3-live-success-report.json")}`,
    );
  } finally {
    await context.close();
    await browser.close();
  }
}


async function visiblePaperCount(page) {
  const text = await page.locator(
    'section[aria-labelledby="papers-view-heading"]',
  ).innerText();
  const match = text.match(/当前显示\s*(\d+)\s*\/\s*共\s*(\d+)/);
  assert.ok(match);
  assert.equal(Number(match[2]), 48);
  return Number(match[1]);
}


function workspaceUrl(view) {
  const url = new URL(BASE_URL);
  url.searchParams.set("job", JOB_ID);
  url.searchParams.set("view", view);
  return url.toString();
}


async function fetchJson(relativeUrl) {
  const response = await fetch(`${BASE_URL}${relativeUrl}`);
  assert.ok(response.ok, `${relativeUrl}: HTTP ${response.status}`);
  return response.json();
}


async function capture(page, filename) {
  await page.screenshot({
    path: path.join(OUTPUT_DIR, filename),
    fullPage: false,
  });
}


main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
