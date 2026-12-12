import assert from "node:assert/strict";
import { mkdir, readFile, stat, writeFile } from "node:fs/promises";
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
  process.env.WENMAI_ACCEPTANCE_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "12",
    "01a26b06-9486-7681-8c88-482d92535407",
    "batch30-retry",
  );
const VIEWPORTS = [
  { id: "1440x900", width: 1440, height: 900 },
  { id: "768x1024", width: 768, height: 1024 },
  { id: "390x844", width: 390, height: 844 },
];
const RESULT_VIEWS = [
  "overview",
  "trends",
  "keywords",
  "citations",
  "topics",
  "papers",
];

const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  screenshots: [],
  checks: [],
  jobs: {},
};


async function main() {
  await requireAcceptanceTarget(BASE_URL);
  await mkdir(OUTPUT_DIR, { recursive: true });
  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS === "true",
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  await context.grantPermissions(
    ["clipboard-read", "clipboard-write"],
    { origin: BASE_URL },
  );
  const page = await context.newPage();

  try {
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await expectSearchPage(page);
    await capture(page, "1440x900-search");
    await openAdvancedSettings(page, "1440x900-quality-switch");

    await page.getByRole("button", { name: "打开离线演示" }).click();
    await waitForResult(page);
    const demoJobId = await currentJobId(page);
    report.jobs.demo = demoJobId;
    await page.screenshot({
      path: path.join(OUTPUT_DIR, "1440x900-demo-overview.png"),
      fullPage: false,
    });
    await recordScreenshot("1440x900-demo-overview.png");
    await checkPage(page, "1440x900-demo-overview");
    await checkTabKeyboard(page);

    const demoDownloads = await verifyCsvDownloads(page, demoJobId);
    report.checks.push({
      name: "csv-downloads",
      status: "passed",
      ...demoDownloads,
    });
    const downloadRetry = await verifyDownloadRetry(page, demoJobId);
    report.checks.push({
      name: "download-failure-retry",
      status: "passed",
      ...downloadRetry,
    });
    await page.getByRole("button", { name: "新建检索" }).first().click();
    await expectSearchPage(page);
    await configureSources(page, ["crossref", "openalex"]);
    await page.locator('input[name="topic"]').fill("partial retry acceptance");
    await page.getByRole("button", { name: "开始检索" }).click();
    await waitForJobStatus(page, "partial");
    const parentJobId = await currentJobId(page);
    report.jobs.partial = parentJobId;
    await page.getByText("部分来源完成", { exact: true }).waitFor();
    await page.getByText(/上游限流，稍后可重试/).first().waitFor();
    assert.equal(
      await page.getByText("检索失败", { exact: true }).count(),
      0,
    );
    await page.getByRole("button", { name: "重试失败来源" }).waitFor();
    await capture(page, "1440x900-partial-retry");
    await checkPage(page, "1440x900-partial-retry");

    const parentChecks = await verifyPartialAndQualityGate(
      page,
      parentJobId,
    );
    report.checks.push({
      name: "partial-source-failure",
      status: "passed",
      ...parentChecks,
    });

    await page.getByRole("button", { name: "重试失败来源" }).click();
    await waitForJobIdChange(page, parentJobId);
    await waitForJobStatus(page, "completed");
    const retryJobId = await currentJobId(page);
    report.jobs.retry = retryJobId;
    const mergeChecks = await verifyRetryMerge(page, retryJobId);
    report.checks.push({
      name: "retry-failed-merge",
      status: "passed",
      ...mergeChecks,
    });
    await capture(page, "1440x900-retry-completed");
    const pollRetry = await verifyPollingRetry(browser);
    report.checks.push({
      name: "polling-failure-retry",
      status: "passed",
      ...pollRetry,
    });

    const conflictChecks = await verifyRetryConflicts(page);
    report.checks.push({
      name: "retry-conflicts",
      status: "passed",
      ...conflictChecks,
    });

    await page.getByRole("tab", { name: "引用" }).click();
    await page.getByRole("button", { name: "复制分析链接" }).click();
    const copiedUrl = await page.evaluate(() => navigator.clipboard.readText());
    assert.equal(new URL(copiedUrl).searchParams.get("job"), retryJobId);
    assert.equal(new URL(copiedUrl).searchParams.get("view"), "citations");
    const sharedPage = await context.newPage();
    await sharedPage.goto(copiedUrl, { waitUntil: "networkidle" });
    await sharedPage.getByRole("tab", { name: "引用" }).waitFor();
    assert.equal(
      await sharedPage.getByRole("tab", { name: "引用" }).getAttribute(
        "aria-selected",
      ),
      "true",
    );
    assert.equal(await currentJobId(sharedPage), retryJobId);
    await sharedPage.close();
    report.checks.push({
      name: "share-link-restore",
      status: "passed",
      jobId: retryJobId,
      view: "citations",
    });
    const restoreRetry = await verifyRestoreRetry(
      browser,
      retryJobId,
    );
    report.checks.push({
      name: "restore-failure-retry",
      status: "passed",
      ...restoreRetry,
    });
    const resultRetry = await verifyResultRetry(
      browser,
      retryJobId,
    );
    report.checks.push({
      name: "result-load-retry",
      status: "passed",
      ...resultRetry,
    });

    await openLowQualitySearch(page);
    await page
      .locator('input[name="includeLowQuality"]')
      .check();
    await page.locator('input[name="topic"]').fill("low quality acceptance");
    await page.getByRole("button", { name: "开始检索" }).click();
    await waitForJobStatus(page, "completed");
    const lowQualityJobId = await currentJobId(page);
    report.jobs.lowQuality = lowQualityJobId;
    await page.getByRole("tab", { name: "论文" }).click();
    await page.getByText("IEEE Computer Society", { exact: true }).waitFor();
    await page.getByText("低质量记录", { exact: true }).first().waitFor();
    await page.getByText("IEEE 前页", { exact: true }).first().waitFor();
    await capture(page, "1440x900-low-quality-flags", {
      fullPage: true,
    });
    report.checks.push({
      name: "low-quality-opt-in",
      status: "passed",
      jobId: lowQualityJobId,
      visibleTitle: "IEEE Computer Society",
      qualityFlags: ["低质量记录", "IEEE 前页"],
    });

    for (const viewport of VIEWPORTS) {
      await runResponsiveMatrix(
        browser,
        viewport,
        demoJobId,
        parentJobId,
      );
    }

    report.finishedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "acceptance-report.json"),
      `${JSON.stringify(report, null, 2)}\n`,
      "utf8",
    );
    console.log(
      `Batch 30 acceptance passed: ${report.screenshots.length} screenshots`,
    );
    console.log(`Report: ${path.join(OUTPUT_DIR, "acceptance-report.json")}`);
  } finally {
    await context.close();
    await browser.close();
  }
}


async function expectSearchPage(page) {
  await page.getByRole("heading", { name: "检索研究方向" }).waitFor();
  await page.locator('form').waitFor();
}


async function openAdvancedSettings(page, screenshotName) {
  const summary = page.locator("summary").filter({ hasText: "高级设置" });
  const expanded = await summary.evaluate(
    (element) => element.parentElement?.open ?? false,
  );
  if (!expanded) {
    await summary.click();
  }
  await page.getByText("包含低质量记录", { exact: true }).waitFor();
  await page.getByText("包含低质量记录", { exact: true }).scrollIntoViewIfNeeded();
  await capture(page, screenshotName);
}


async function openLowQualitySearch(page) {
  await page.getByRole("button", { name: "新建检索" }).first().click();
  await expectSearchPage(page);
  await configureSources(page, ["crossref"]);
  await page.locator("summary").filter({ hasText: "高级设置" }).click();
  await page.getByText("包含低质量记录", { exact: true }).waitFor();
}


async function configureSources(page, selected) {
  for (const source of [
    "crossref",
    "openalex",
    "arxiv",
  ]) {
    const input = page.locator(
      `input[name="sources"][value="${source}"]`,
    );
    if (selected.includes(source)) {
      if (!(await input.isChecked())) {
        await input.locator("..").click();
      }
    } else if (await input.isChecked()) {
      await input.locator("..").click();
    }
  }
}


async function waitForResult(page) {
  await page.getByRole("tab", { name: "概览" }).waitFor({
    state: "visible",
    timeout: 20_000,
  });
  await page.getByRole("tabpanel").waitFor({ state: "visible" });
}


async function waitForJobStatus(page, statusLabel) {
  const labels = {
    completed: "检索完成",
    partial: "部分来源完成",
  };
  await page.getByText(labels[statusLabel] ?? statusLabel, {
    exact: true,
  }).first().waitFor({
    state: "visible",
    timeout: 20_000,
  });
  await page.getByRole("tab", { name: "概览" }).waitFor({
    state: "visible",
    timeout: 20_000,
  });
}


async function waitForJobIdChange(page, previousJobId) {
  await page.waitForFunction(
    (jobId) =>
      new URL(window.location.href).searchParams.get("job") !== jobId,
    previousJobId,
    { timeout: 20_000 },
  );
}


async function currentJobId(page) {
  return page.evaluate(
    () => new URL(window.location.href).searchParams.get("job"),
  );
}


async function verifyPartialAndQualityGate(page, jobId) {
  const payload = await fetchJson(
    page,
    `/api/jobs/${jobId}/result`,
  );
  const statuses = Object.fromEntries(
    payload.sources.map((source) => [source.source, source.status]),
  );
  assert.deepEqual(statuses, {
    crossref: "success",
    openalex: "failed",
  });
  const titles = payload.papers.map((paper) => paper.title);
  assert.ok(titles.includes("Stable crossref evidence for reliable recovery"));
  assert.ok(!titles.includes("IEEE Computer Society"));
  return {
    sourceStatuses: statuses,
    paperCount: payload.papers.length,
    lowQualityFiltered: true,
  };
}


async function verifyRetryMerge(page, jobId) {
  const payload = await fetchJson(
    page,
    `/api/jobs/${jobId}/result`,
  );
  const titles = payload.papers.map((paper) => paper.title);
  assert.ok(titles.includes("Stable crossref evidence for reliable recovery"));
  assert.ok(titles.includes("Recovered OpenAlex evidence after manual retry"));
  const statuses = Object.fromEntries(
    payload.sources.map((source) => [source.source, source.status]),
  );
  assert.deepEqual(statuses, {
    crossref: "success",
    openalex: "success",
  });
  await page.getByText("合并后的结果来源", { exact: true }).waitFor();
  await page.getByText(/本次仅重试 OpenAlex/).waitFor();
  const sourceHealth = page
    .getByRole("heading", { name: "来源健康" })
    .first()
    .locator("xpath=ancestor::section[1]");
  await sourceHealth
    .getByText("Crossref", { exact: true })
    .first()
    .waitFor();
  await sourceHealth
    .getByText("OpenAlex", { exact: true })
    .first()
    .waitFor();
  const [sourceFile] = await Promise.all([
    page.waitForEvent("download"),
    sourceHealth.getByLabel("下载来源数据 CSV").click(),
  ]);
  const sourcePath = path.join(
    OUTPUT_DIR,
    await sourceFile.suggestedFilename(),
  );
  await sourceFile.saveAs(sourcePath);
  const sourceContent = await readFile(sourcePath, "utf8");
  assert.match(sourceContent, /^crossref,/m);
  assert.match(sourceContent, /^openalex,/m);
  return {
    sourceStatuses: statuses,
    mergedSourceHealth: ["crossref", "openalex"],
    retryScopeCopy: "本次仅重试 OpenAlex",
    sourceCsvMerged: true,
    mergedTitles: [
      "Stable crossref evidence for reliable recovery",
      "Recovered OpenAlex evidence after manual retry",
    ],
  };
}


async function verifyRetryConflicts(page) {
  const retryJobId = await currentJobId(page);
  const unavailable = await requestJson(
    page,
    `/api/jobs/${retryJobId}/retry-failed`,
    { method: "POST" },
  );
  assert.equal(unavailable.status, 409);
  assert.equal(unavailable.payload.detail.code, "retry_unavailable");

  const created = await requestJson(page, "/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      topic: "blocked retry acceptance",
      start_year: 2024,
      end_year: 2024,
      sources: ["openalex"],
      limit_per_source: 5,
      timeout_seconds: 5,
    }),
  });
  assert.equal(created.status, 202);
  const runningId = created.payload.job_id;
  const running = await requestJson(
    page,
    `/api/jobs/${runningId}/retry-failed`,
    { method: "POST" },
  );
  assert.equal(running.status, 409);
  assert.equal(running.payload.detail.code, "parent_not_terminal");
  await fetchJson(page, `/api/jobs/${runningId}/cancel`, {
    method: "POST",
  });
  return {
    retryUnavailable: "409 retry_unavailable",
    parentNotTerminal: "409 parent_not_terminal",
  };
}


async function verifyCsvDownloads(page, jobId) {
  await page.getByRole("tab", { name: "引用" }).click();
  const citationDownload = page.getByLabel("下载引用数据 CSV");
  const [citationFile] = await Promise.all([
    page.waitForEvent("download"),
    citationDownload.click(),
  ]);
  const citationPath = path.join(
    OUTPUT_DIR,
    await citationFile.suggestedFilename(),
  );
  await citationFile.saveAs(citationPath);
  const citationContent = await readFile(citationPath, "utf8");
  assert.match(citationCsvHeader(citationContent), /citing_paper_id,citing_title/);

  const [reportFile] = await Promise.all([
    page.waitForEvent("download"),
    page.getByTitle("下载 CSV 报告").click(),
  ]);
  const reportPath = path.join(
    OUTPUT_DIR,
    await reportFile.suggestedFilename(),
  );
  await reportFile.saveAs(reportPath);
  const reportContent = await readFile(reportPath, "utf8");
  assert.match(reportContent, /section,item,value,details/);
  assert.ok((await stat(reportPath)).size > 100);
  return {
    jobId,
    citationCsvBytes: (await stat(citationPath)).size,
    reportCsvBytes: (await stat(reportPath)).size,
  };
}


async function verifyDownloadRetry(page, jobId) {
  let failed = false;
  const pattern = `**/api/jobs/${jobId}/report*`;
  await page.route(pattern, async (route) => {
    if (!failed) {
      failed = true;
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({
          detail: {
            code: "report_temporarily_unavailable",
            message: "temporary report failure",
          },
        }),
      });
      return;
    }
    await route.continue();
  });
  await page.getByTitle("下载 CSV 报告").click();
  await page.getByText("重试下载", { exact: true }).waitFor();
  await capture(page, "1440x900-download-retry");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByText("重试下载", { exact: true }).click(),
  ]);
  assert.match(await download.suggestedFilename(), /\.csv$/);
  await page.unroute(pattern);
  return {
    jobId,
    retried: true,
  };
}


async function verifyPollingRetry(browser) {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await context.newPage();
  let failures = 0;
  try {
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await expectSearchPage(page);
    await configureSources(page, ["openalex"]);
    await page
      .locator('input[name="topic"]')
      .fill("blocked retry polling recovery");
    await page.route("**/api/jobs/*", async (route) => {
      const request = route.request();
      const path = new URL(request.url()).pathname;
      if (
        request.method() === "GET" &&
        /^\/api\/jobs\/[a-f0-9]{32}$/.test(path) &&
        failures < 3
      ) {
        failures += 1;
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({
            detail: {
              code: "poll_temporarily_unavailable",
              message: "temporary polling failure",
            },
          }),
        });
        return;
      }
      await route.continue();
    });
    await page.getByRole("button", { name: "开始检索" }).click();
    await page.waitForFunction(
      () =>
        /^[a-f0-9]{32}$/.test(
          new URL(window.location.href).searchParams.get("job") ?? "",
        ),
      undefined,
      { timeout: 10_000 },
    );
    const jobId = await currentJobId(page);
    assert.ok(jobId);
    await page.getByText("任务进度暂时无法更新", {
      exact: true,
    }).waitFor({ timeout: 15_000 });
    await capture(page, "1440x900-poll-retry");
    assert.equal(await currentJobId(page), jobId);
    assert.equal(
      new URL(page.url()).searchParams.get("view"),
      "overview",
    );
    await page.getByRole("button", { name: "重试" }).click();
    await waitForJobStatus(page, "completed");
    assert.equal(await currentJobId(page), jobId);
    return {
      jobId,
      failures,
    };
  } finally {
    await page.unroute("**/api/jobs/*");
    await context.close();
  }
}


async function verifyRestoreRetry(browser, jobId) {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await context.newPage();
  let failed = false;
  const pattern = `**/api/jobs/${jobId}`;
  try {
    await page.route(pattern, async (route) => {
      if (route.request().method() === "GET" && !failed) {
        failed = true;
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({
            detail: {
              code: "restore_temporarily_unavailable",
              message: "temporary restore failure",
            },
          }),
        });
        return;
      }
      await route.continue();
    });
    await page.goto(workspaceUrl(jobId, "citations"), {
      waitUntil: "domcontentloaded",
    });
    await page.getByText("上次任务恢复失败", {
      exact: true,
    }).waitFor();
    await capture(page, "1440x900-restore-retry");
    assert.equal(await currentJobId(page), jobId);
    assert.equal(
      new URL(page.url()).searchParams.get("view"),
      "citations",
    );
    await page.getByRole("button", { name: "重试" }).click();
    await waitForResult(page);
    assert.equal(await currentJobId(page), jobId);
    assert.equal(
      await page.getByRole("tab", { name: "引用" }).getAttribute(
        "aria-selected",
      ),
      "true",
    );
    return {
      jobId,
      urlPreserved: true,
    };
  } finally {
    await page.unroute(pattern);
    await context.close();
  }
}


async function verifyResultRetry(browser, jobId) {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await context.newPage();
  let failed = false;
  const pattern = `**/api/jobs/${jobId}/result`;
  try {
    await page.route(pattern, async (route) => {
      if (!failed) {
        failed = true;
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({
            detail: {
              code: "result_temporarily_unavailable",
              message: "temporary result failure",
            },
          }),
        });
        return;
      }
      await route.continue();
    });
    await page.goto(workspaceUrl(jobId, "citations"), {
      waitUntil: "domcontentloaded",
    });
    await page.getByText("结果读取失败", {
      exact: true,
    }).waitFor();
    await capture(page, "1440x900-result-retry");
    assert.equal(await currentJobId(page), jobId);
    await page.getByRole("button", { name: "重试" }).click();
    await waitForResult(page);
    assert.equal(await currentJobId(page), jobId);
    assert.equal(
      await page.getByRole("tab", { name: "引用" }).getAttribute(
        "aria-selected",
      ),
      "true",
    );
    return {
      jobId,
      workspaceRetained: true,
    };
  } finally {
    await page.unroute(pattern);
    await context.close();
  }
}


function citationCsvHeader(content) {
  return content.replace(/^\uFEFF/, "").split(/\r?\n/, 1)[0];
}


async function runResponsiveMatrix(
  browser,
  viewport,
  demoJobId,
  partialJobId,
) {
  const context = await browser.newContext({
    viewport: { width: viewport.width, height: viewport.height },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  try {
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await expectSearchPage(page);
    await capture(page, `${viewport.id}-search`, { fullPage: true });
    await checkPage(page, `${viewport.id}-search`);
    await openAdvancedSettings(
      page,
      `${viewport.id}-quality-switch`,
    );
    await checkPage(page, `${viewport.id}-quality-switch`);

    await page.goto(
      workspaceUrl(demoJobId, "overview"),
      { waitUntil: "networkidle" },
    );
    await waitForResult(page);
    for (const view of RESULT_VIEWS) {
      await selectView(page, view);
      await capture(page, `${viewport.id}-${view}`, {
        fullPage: true,
      });
      await checkPage(page, `${viewport.id}-${view}`);
    }

    await selectView(page, "papers");
    await page
      .getByRole("button", {
        name: /Observability for resilient service security/,
      })
      .first()
      .click();
    await page.getByRole("dialog").waitFor();
    await capture(page, `${viewport.id}-paper-detail`);
    await checkPage(page, `${viewport.id}-paper-detail`);
    await checkDrawerAccessibility(page);

    await page.goto(
      workspaceUrl(partialJobId, "overview"),
      { waitUntil: "networkidle" },
    );
    await waitForJobStatus(page, "部分来源完成");
    await page.getByRole("button", { name: "重试失败来源" }).waitFor();
    await capture(page, `${viewport.id}-partial-overview`, {
      fullPage: true,
    });
    await checkPage(page, `${viewport.id}-partial-overview`);
  } finally {
    await context.close();
  }
}


async function selectView(page, view) {
  const labels = {
    overview: "概览",
    trends: "趋势",
    keywords: "关键词",
    citations: "引用",
    topics: "选题",
    papers: "论文",
  };
  const tab = page.getByRole("tab", { name: labels[view] });
  if ((await tab.getAttribute("aria-selected")) !== "true") {
    await tab.click();
  }
  await page.getByRole("tabpanel").waitFor();
  const markers = {
    overview: "去重论文",
    trends: "年度论文趋势",
    keywords: "关键词频次与中心性",
    citations: "核心论文引用关系",
    topics: "方向发现",
    papers: "论文清单",
  };
  await page.getByText(markers[view], { exact: true }).first().waitFor();
}


async function checkTabKeyboard(page) {
  const overview = page.getByRole("tab", { name: "概览" });
  await overview.focus();
  await page.keyboard.press("ArrowRight");
  const trends = page.getByRole("tab", { name: "趋势" });
  await page.waitForFunction(
    () =>
      document.activeElement?.getAttribute("role") === "tab" &&
      document.activeElement?.textContent?.includes("趋势"),
  );
  assert.equal(await trends.getAttribute("aria-selected"), "true");
  await page.getByText("年度论文趋势", { exact: true }).waitFor();
  await page.keyboard.press("Home");
  assert.equal(await overview.getAttribute("aria-selected"), "true");
  await page.getByText("去重论文", { exact: true }).waitFor();
  report.checks.push({
    name: "tab-keyboard",
    status: "passed",
    keys: ["ArrowRight", "Home"],
  });
}


async function checkDrawerAccessibility(page) {
  const close = page.getByRole("button", { name: "关闭论文详情" }).last();
  assert.equal(
    await close.evaluate((element) => element === document.activeElement),
    true,
  );
  assert.equal(
    await page.locator("#root").evaluate((element) => element.inert),
    true,
  );
  await page.keyboard.press("Escape");
  await page.getByRole("dialog").waitFor({ state: "hidden" });
  report.checks.push({
    name: "paper-drawer-accessibility",
    status: "passed",
    viewport: page.viewportSize(),
  });
}


async function checkPage(page, label) {
  const result = await page.evaluate(() => {
    const viewportWidth = document.documentElement.clientWidth;
    const appRoot = document.getElementById("root");
    const appIsInert = Boolean(appRoot?.inert);
    const interactiveSelector =
      "button, [role='button'], a[href], select, summary, " +
      "input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not(.sr-only), " +
      "label:has(input[type=checkbox])";
    const interactive = Array.from(
      document.querySelectorAll(interactiveSelector),
    );
    const textNodes = Array.from(
      document.querySelectorAll("h1, h2, h3, h4, button, summary"),
    );
    const baseVisible = (element) => {
      const style = getComputedStyle(element);
      const box = element.getBoundingClientRect();
      const closedDetails = element.closest("details:not([open])");
      const modalBackdrop =
        element.tagName === "BUTTON" &&
        element.getAttribute("aria-label") === "关闭论文详情" &&
        box.width >= window.innerWidth * 0.9 &&
        box.height >= window.innerHeight * 0.8;
      return (
        style.display !== "none" &&
        style.visibility !== "hidden" &&
        Number(style.opacity) !== 0 &&
        box.width > 1 &&
        box.height > 1 &&
        (!closedDetails || element.tagName.toLowerCase() === "summary") &&
        !(appIsInert && appRoot?.contains(element)) &&
        !modalBackdrop
      );
    };
    const baseInteractives = interactive.filter(baseVisible);
    const roleButtonSizes = baseInteractives
      .filter((element) => element.getAttribute("role") === "button")
      .map((element) => {
        const box = element.getBoundingClientRect();
        return {
          width: box.width,
          height: box.height,
        };
      });
    const undersized = baseInteractives
      .map((element) => {
        const box = element.getBoundingClientRect();
        return {
          tag: element.tagName.toLowerCase(),
          text: (element.getAttribute("aria-label") ||
            element.textContent ||
            "").trim().slice(0, 80),
          width: Math.round(box.width),
          height: Math.round(box.height),
        };
      })
      .filter((item) => item.width < 40 || item.height < 40);

    const outside = baseInteractives
      .map((element) => {
        const box = element.getBoundingClientRect();
        const scrollContainer = element.closest(".result-view-tabs");
        const inHorizontalTabScroller =
          scrollContainer !== null &&
          ["auto", "scroll"].includes(
            getComputedStyle(scrollContainer).overflowX,
          );
        return {
          tag: element.tagName.toLowerCase(),
          text: (element.getAttribute("aria-label") ||
            element.textContent ||
            "").trim().slice(0, 80),
          left: Math.round(box.left),
          right: Math.round(box.right),
          inHorizontalTabScroller,
        };
      })
      .filter(
        (item) =>
          !item.inHorizontalTabScroller &&
          (item.right > viewportWidth + 1 || item.left < -1),
      );

    const clippedText = textNodes
      .filter(baseVisible)
      .filter(
        (element) =>
          element.scrollWidth > element.clientWidth + 2 &&
          ["hidden", "clip"].includes(
            getComputedStyle(element).overflowX,
          ),
      )
      .map((element) => ({
        tag: element.tagName.toLowerCase(),
        text: (element.textContent || "").trim().slice(0, 100),
        clientWidth: element.clientWidth,
        scrollWidth: element.scrollWidth,
      }));

    const originalScrollY = window.scrollY;
    const overlapCandidates = [];
    const seenOverlaps = new Set();
    const maximumScroll = Math.max(
      0,
      document.documentElement.scrollHeight - window.innerHeight,
    );
    const step = Math.max(320, Math.round(window.innerHeight * 0.72));
    for (let scrollY = 0; scrollY <= maximumScroll; scrollY += step) {
      window.scrollTo(0, scrollY);
      const visible = baseInteractives.filter((element) => {
        const box = element.getBoundingClientRect();
        if (
          box.bottom <= 0 ||
          box.top >= window.innerHeight ||
          box.right <= 0 ||
          box.left >= window.innerWidth
        ) {
          return false;
        }
        const centerX = Math.max(
          0,
          Math.min(window.innerWidth - 1, box.left + box.width / 2),
        );
        const centerY = Math.max(
          0,
          Math.min(window.innerHeight - 1, box.top + box.height / 2),
        );
        const topElement = document.elementFromPoint(centerX, centerY);
        return (
          topElement !== null &&
          (topElement === element || element.contains(topElement))
        );
      });
      for (let leftIndex = 0; leftIndex < visible.length; leftIndex += 1) {
        const left = visible[leftIndex];
        const leftBox = left.getBoundingClientRect();
        for (
          let rightIndex = leftIndex + 1;
          rightIndex < visible.length;
          rightIndex += 1
        ) {
          const right = visible[rightIndex];
          if (left.contains(right) || right.contains(left)) {
            continue;
          }
          const rightBox = right.getBoundingClientRect();
          const width = Math.min(leftBox.right, rightBox.right) -
            Math.max(leftBox.left, rightBox.left);
          const height = Math.min(leftBox.bottom, rightBox.bottom) -
            Math.max(leftBox.top, rightBox.top);
          if (width <= 2 || height <= 2) {
            continue;
          }
          const leftIndexValue = interactive.indexOf(left);
          const rightIndexValue = interactive.indexOf(right);
          const key = `${Math.min(leftIndexValue, rightIndexValue)}:` +
            `${Math.max(leftIndexValue, rightIndexValue)}`;
          if (seenOverlaps.has(key)) {
            continue;
          }
          seenOverlaps.add(key);
          overlapCandidates.push({
            leftTag: left.tagName.toLowerCase(),
            rightTag: right.tagName.toLowerCase(),
            left: (left.getAttribute("aria-label") || left.textContent || "")
              .trim().slice(0, 60),
            right: (right.getAttribute("aria-label") || right.textContent || "")
              .trim().slice(0, 60),
            leftName: left.getAttribute("name"),
            rightName: right.getAttribute("name"),
            leftBox: {
              left: Math.round(leftBox.left),
              top: Math.round(leftBox.top),
              right: Math.round(leftBox.right),
              bottom: Math.round(leftBox.bottom),
            },
            rightBox: {
              left: Math.round(rightBox.left),
              top: Math.round(rightBox.top),
              right: Math.round(rightBox.right),
              bottom: Math.round(rightBox.bottom),
            },
            width: Math.round(width),
            height: Math.round(height),
          });
        }
      }
    }
    window.scrollTo(0, originalScrollY);

    return {
      viewportWidth,
      scrollWidth: document.documentElement.scrollWidth,
      scrollHeight: document.documentElement.scrollHeight,
      undersized,
      outside,
      clippedText,
      overlapCandidates,
      roleButtonCount: roleButtonSizes.length,
      roleButtonMinWidth: roleButtonSizes.length
        ? Math.min(...roleButtonSizes.map((item) => item.width))
        : null,
      roleButtonMinHeight: roleButtonSizes.length
        ? Math.min(...roleButtonSizes.map((item) => item.height))
        : null,
    };
  });
  assert.ok(
    result.scrollWidth <= result.viewportWidth + 1,
    `${label}: horizontal overflow ${result.scrollWidth}/${result.viewportWidth}`,
  );
  assert.deepEqual(result.undersized, [], `${label}: undersized controls`);
  assert.deepEqual(result.outside, [], `${label}: controls outside viewport`);
  assert.deepEqual(result.clippedText, [], `${label}: clipped text`);
  assert.deepEqual(
    result.overlapCandidates,
    [],
    `${label}: overlapping controls`,
  );
  report.checks.push({
    name: "responsive-dom",
    status: "passed",
    label,
    ...result,
  });
}


async function capture(page, name, { fullPage = false } = {}) {
  const filename = `${name}.png`;
  await page.screenshot({
    path: path.join(OUTPUT_DIR, filename),
    fullPage,
  });
  await recordScreenshot(filename);
}


async function recordScreenshot(filename) {
  const filePath = path.join(OUTPUT_DIR, filename);
  const fileStat = await stat(filePath);
  const header = await readFile(filePath);
  assert.ok(fileStat.size > 4_000, `${filename} is unexpectedly small`);
  assert.equal(header.subarray(1, 4).toString("ascii"), "PNG");
  report.screenshots.push({
    filename,
    bytes: fileStat.size,
  });
}


async function fetchJson(page, url, init) {
  const response = await requestJson(page, url, init);
  assert.ok(
    response.status >= 200 && response.status < 300,
    `${url}: HTTP ${response.status}`,
  );
  return response.payload;
}


async function requestJson(page, url, init = {}) {
  const result = await page.evaluate(
    async ({ requestUrl, requestInit }) => {
      const response = await fetch(requestUrl, requestInit);
      const payload = await response.json();
      return { status: response.status, payload };
    },
    { requestUrl: url, requestInit: init },
  );
  return result;
}


function workspaceUrl(jobId, view) {
  const url = new URL(BASE_URL);
  url.searchParams.set("job", jobId);
  url.searchParams.set("view", view);
  return url.toString();
}


main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
