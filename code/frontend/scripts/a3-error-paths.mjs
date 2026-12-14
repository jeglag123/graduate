import assert from "node:assert/strict";
import {
  mkdir,
  readFile,
  stat,
  writeFile,
} from "node:fs/promises";
import path from "node:path";

import { chromium } from "playwright-core";

import {
  parseAcceptanceBaseUrl,
  requireAcceptanceTarget,
} from "./acceptanceTarget.mjs";


const BASE_URL = parseAcceptanceBaseUrl(
  process.env.WENMAI_ACCEPTANCE_URL ?? "http://127.0.0.1:8043",
);
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_A3_ERROR_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "14",
    "01a27333-bfe0-7391-ad14-c8b7d6f09037",
    "a3-errors",
  );
const SOURCES = ["crossref", "openalex", "arxiv"];
const TERMINAL = new Set([
  "completed",
  "partial",
  "failed",
  "cancelled",
  "timed_out",
]);

const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  health: null,
  cases: {},
  screenshots: [],
  consoleErrors: [],
};


async function main() {
  report.health = await requireAcceptanceTarget(BASE_URL);
  await mkdir(OUTPUT_DIR, { recursive: true });
  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  page.on("console", (message) => {
    if (message.type() === "error") {
      report.consoleErrors.push(message.text());
    }
  });
  page.on("pageerror", (error) => {
    report.consoleErrors.push(error.message);
  });

  try {
    const network = await verifyNetworkRestriction(page);
    report.cases.networkRestricted = network;
    const singleRate = await verifySingleSourceRateLimit(page);
    report.cases.singleSourceRateLimited = singleRate;
    const allRate = await verifyAllSourcesRateLimited(page);
    report.cases.allSourcesRateLimited = allRate;
    const empty = await verifyEmptyResult(page);
    report.cases.emptyResult = empty;
    const timeout = await verifyTimeout(page);
    report.cases.timeout = timeout;
    const cancelled = await verifyCancellation(page);
    report.cases.cancelled = cancelled;
    const staticAssets = await verifyStaticAssetContract();
    report.cases.staticAssets = staticAssets;

    assert.deepEqual(report.consoleErrors, []);
    report.completedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "a3-error-paths-report.json"),
      `${JSON.stringify(report, null, 2)}\n`,
      "utf8",
    );
    console.log(
      `A3 error-path acceptance passed: ${report.screenshots.length} screenshots`,
    );
    console.log(
      `Report: ${path.join(OUTPUT_DIR, "a3-error-paths-report.json")}`,
    );
  } finally {
    await context.close();
    await browser.close();
  }
}


async function verifyNetworkRestriction(page) {
  const { jobId } = await submitSearch(page, {
    topic: "network restriction acceptance",
    sources: SOURCES,
    timeoutSeconds: 5,
  });
  const job = await waitForTerminal(jobId);
  assert.equal(job.status, "failed");
  assert.equal(job.errors.at(-1)?.code, "network_restricted");
  assert.ok(
    job.sources.every(
      (source) => source.error_code === "network_restricted",
    ),
  );
  assert.doesNotMatch(JSON.stringify(job), /WinError|access permissions/);
  await page.getByRole("heading", {
    name: "网络策略限制了外部学术 API",
    exact: true,
  }).waitFor();
  assert.equal(
    await page.getByText("检索失败", { exact: true }).count(),
    0,
  );
  await capture(page, "network-restricted.png");
  return {
    jobId,
    status: job.status,
    errorCode: job.errors.at(-1)?.code,
    sourceErrorCodes: sourceErrorCodes(job),
    genericFailureVisible: false,
    structuredCopyVisible: true,
  };
}


async function verifySingleSourceRateLimit(page) {
  const { jobId } = await submitSearch(page, {
    topic: "single source rate limit acceptance",
    sources: SOURCES,
    timeoutSeconds: 5,
  });
  const parent = await waitForTerminal(jobId);
  assert.equal(parent.status, "partial");
  const parentResult = await fetchJson(`/api/jobs/${jobId}/result`);
  const openalex = parent.sources.find(
    (source) => source.source === "openalex",
  );
  assert.equal(openalex?.error_code, "rate_limited");
  assert.equal(openalex?.retryable, true);
  assert.deepEqual(
    parent.sources
      .filter((source) => source.source !== "openalex")
      .map((source) => source.status),
    ["success", "success"],
  );
  await page.getByText("部分来源完成", {
    exact: true,
  }).waitFor();
  await page.getByText(/上游限流，稍后可重试/).first().waitFor();
  const retry = page.getByRole("button", {
    name: "重试失败来源",
    exact: true,
  });
  await retry.waitFor();
  await capture(page, "single-source-rate-limited.png");

  await retry.click();
  await page.waitForFunction(
    (previous) =>
      new URL(window.location.href).searchParams.get("job") !== previous,
    jobId,
    { timeout: 15_000 },
  );
  const retryJobId = await currentJobId(page);
  const retried = await waitForTerminal(retryJobId);
  assert.equal(retried.status, "completed");
  const retriedResult = await fetchJson(
    `/api/jobs/${retryJobId}/result`,
  );
  assert.deepEqual(
    retriedResult.sources.map((source) => source.status),
    ["success", "success", "success"],
  );
  await page.getByText("检索完成", { exact: true }).waitFor();
  await page.getByText("合并后的结果来源", {
    exact: true,
  }).waitFor();
  await capture(page, "single-source-rate-limit-recovered.png");
  return {
    parentJobId: jobId,
    retryJobId,
    parentStatus: parent.status,
    parentPaperCount: parentResult.papers.length,
    rateLimitedSource: "openalex",
    retryable: openalex.retryable,
    chineseRetryCopyVisible: true,
    retryStatus: retried.status,
    mergedSourceStatuses: retriedResult.sources.map(
      (source) => source.status,
    ),
  };
}


async function verifyAllSourcesRateLimited(page) {
  const { jobId } = await submitSearch(page, {
    topic: "all sources rate limited acceptance",
    sources: SOURCES,
    timeoutSeconds: 5,
  });
  const job = await waitForTerminal(jobId);
  assert.equal(job.status, "failed");
  assert.equal(job.errors.at(-1)?.code, "rate_limited");
  assert.ok(
    job.sources.every(
      (source) =>
        source.error_code === "rate_limited" &&
        source.retryable === true,
    ),
  );
  await page.getByRole("heading", {
    name: "上游限流",
    exact: true,
  }).waitFor();
  assert.equal(
    await page.getByText("检索失败", { exact: true }).count(),
    0,
  );
  await capture(page, "all-sources-rate-limited.png");
  return {
    jobId,
    status: job.status,
    errorCode: job.errors.at(-1)?.code,
    sourceErrorCodes: sourceErrorCodes(job),
    retryableSourceCount: job.sources.filter(
      (source) => source.retryable,
    ).length,
    upstreamRateLimitTitleVisible: true,
    genericFailureVisible: false,
  };
}


async function verifyEmptyResult(page) {
  const { jobId } = await submitSearch(page, {
    topic: "empty result acceptance",
    sources: SOURCES,
    timeoutSeconds: 5,
  });
  const job = await waitForTerminal(jobId);
  assert.equal(job.status, "completed");
  assert.deepEqual(
    job.sources.map((source) => source.status),
    ["empty", "empty", "empty"],
  );
  const result = await fetchJson(`/api/jobs/${jobId}/result`);
  assert.equal(result.papers.length, 0);
  await page.getByRole("tab", { name: "论文", exact: true }).click();
  await page.getByText("当前结果没有论文", {
    exact: true,
  }).waitFor();
  await capture(page, "empty-result.png");
  return {
    jobId,
    status: job.status,
    sourceStatuses: job.sources.map((source) => source.status),
    paperCount: result.papers.length,
    emptyStateVisible: true,
  };
}


async function verifyTimeout(page) {
  const { jobId } = await submitSearch(page, {
    topic: "timeout acceptance",
    sources: ["crossref"],
    timeoutSeconds: 0.2,
  });
  const job = await waitForTerminal(jobId, 10_000);
  assert.equal(job.status, "timed_out");
  assert.equal(job.sources[0]?.status, "timed_out");
  await page.getByRole("heading", {
    name: "任务超过时间预算",
    exact: true,
  }).waitFor();
  await capture(page, "timeout.png");
  return {
    jobId,
    status: job.status,
    sourceStatus: job.sources[0]?.status,
    timeoutCopyVisible: true,
  };
}


async function verifyCancellation(page) {
  const { jobId } = await submitSearch(page, {
    topic: "cancel acceptance",
    sources: ["crossref"],
    timeoutSeconds: 5,
  });
  const cancel = page.getByRole("button", {
    name: "取消任务",
    exact: true,
  });
  await cancel.waitFor({ timeout: 5_000 });
  await cancel.click();
  const job = await waitForTerminal(jobId);
  assert.equal(job.status, "cancelled");
  await page.getByRole("heading", {
    name: "任务已取消",
    exact: true,
  }).waitFor();
  await capture(page, "cancelled.png");
  return {
    jobId,
    status: job.status,
    cancellationCopyVisible: true,
  };
}


async function verifyStaticAssetContract() {
  const missingResponse = await fetch(
    `${BASE_URL}/assets/a3-definitely-missing.js`,
  );
  assert.equal(missingResponse.status, 404);
  const missing = await missingResponse.json();
  assert.equal(missing.detail.code, "asset_not_found");
  const deepLink = await fetch(`${BASE_URL}/workspace/results/a3`);
  assert.equal(deepLink.status, 200);
  assert.match(
    deepLink.headers.get("content-type") ?? "",
    /text\/html/,
  );
  return {
    missingAssetStatus: missingResponse.status,
    missingAssetCode: missing.detail.code,
    deepLinkStatus: deepLink.status,
    deepLinkContentType: deepLink.headers.get("content-type"),
  };
}


async function submitSearch(
  page,
  {
    topic,
    sources,
    timeoutSeconds,
    startYear = 2024,
    endYear = 2024,
    limit = 5,
  },
) {
  await page.goto(BASE_URL, { waitUntil: "networkidle" });
  const heading = page.getByRole("heading", {
    name: "检索研究方向",
  });
  if (!(await heading.isVisible())) {
    await page.getByRole("button", {
      name: /新建检索|开始新的检索/,
    }).first().click();
  }
  await heading.waitFor();
  configureSources(page, sources);
  await page.locator('input[name="topic"]').fill(topic);
  await page.locator('input[name="startYear"]').fill(String(startYear));
  await page.locator('input[name="endYear"]').fill(String(endYear));
  await page.locator('input[name="limitPerSource"]').fill(String(limit));
  const advanced = page.locator("summary").filter({
    hasText: "高级设置",
  });
  if (!(await advanced.evaluate(
    (element) => element.parentElement?.open ?? false,
  ))) {
    await advanced.click();
  }
  await page.locator('input[name="timeoutSeconds"]').fill(
    String(timeoutSeconds),
  );
  await page.getByRole("button", {
    name: "开始检索",
    exact: true,
  }).click();
  await page.waitForFunction(
    () =>
      /^[a-f0-9]{32}$/.test(
        new URL(window.location.href).searchParams.get("job") ?? "",
      ),
    undefined,
    { timeout: 10_000 },
  );
  return { jobId: await currentJobId(page) };
}


async function configureSources(page, selected) {
  for (const source of SOURCES) {
    const input = page.locator(
      `input[name="sources"][value="${source}"]`,
    );
    const checked = await input.isChecked();
    const shouldSelect = selected.includes(source);
    if (checked !== shouldSelect) {
      await input.locator("..").click();
    }
  }
}


async function waitForTerminal(jobId, timeoutMs = 15_000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const job = await fetchJson(`/api/jobs/${jobId}`);
    if (TERMINAL.has(job.status)) {
      return job;
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`job ${jobId} did not reach a terminal state`);
}


async function currentJobId(page) {
  const jobId = await page.evaluate(
    () => new URL(window.location.href).searchParams.get("job"),
  );
  assert.match(jobId ?? "", /^[a-f0-9]{32}$/);
  return jobId;
}


function sourceErrorCodes(job) {
  return Object.fromEntries(
    job.sources.map((source) => [
      source.source,
      source.error_code,
    ]),
  );
}


async function fetchJson(relativeUrl) {
  const response = await fetch(`${BASE_URL}${relativeUrl}`);
  assert.ok(response.ok, `${relativeUrl}: HTTP ${response.status}`);
  return response.json();
}


async function capture(page, filename) {
  const filePath = path.join(OUTPUT_DIR, filename);
  await page.screenshot({ path: filePath, fullPage: false });
  const fileStat = await stat(filePath);
  assert.ok(fileStat.size > 5_000, `${filename} is unexpectedly small`);
  const header = await readFile(filePath);
  assert.equal(header.subarray(1, 4).toString("ascii"), "PNG");
  report.screenshots.push({
    filename,
    bytes: fileStat.size,
  });
}


main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
