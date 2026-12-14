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
  meetsMinimumTarget,
} from "./acceptanceChecks.mjs";

const BASE_URL = (
  process.env.WENMAI_PRODUCTION_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_A4_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "14",
    "01a27351-6c86-7042-ad14-2abaad8945fd",
    "a4",
  );

const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  jobId: null,
  totalPapers: 0,
  checks: {},
  screenshots: [],
  consoleErrors: [],
};

async function main() {
  const health = await fetchJson("/api/health");
  assert.deepEqual(health, {
    status: "ok",
    service: "wenmai-api",
    version: "batch-32",
    runtime: "production",
  });

  const configuredJobId =
    process.env.WENMAI_A4_JOB_ID?.trim() ?? "";
  const selectedJob = configuredJobId
    ? { job_id: configuredJobId }
    : await fetchJson("/api/demo", { method: "POST" });
  report.jobId = selectedJob.job_id;
  assert.match(report.jobId, /^[a-f0-9]{32}$/);
  const initialResult = await fetchJson(
    `/api/jobs/${report.jobId}/result`,
  );
  report.totalPapers = initialResult.papers.length;
  assert.ok(
    report.totalPapers > 20,
    "A4 acceptance requires a result with more than one page of papers.",
  );
  await mkdir(OUTPUT_DIR, { recursive: true });

  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  try {
    const desktopContext = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      acceptDownloads: true,
    });
    await desktopContext.grantPermissions(
      ["clipboard-read", "clipboard-write"],
      { origin: BASE_URL },
    );
    const desktopPage = await desktopContext.newPage();
    watchPageErrors(desktopPage);
    await openPapers(desktopPage);

    report.checks.bibtex = await verifyBibTeX(desktopPage);
    report.checks.citation = await verifyCitationCopy(desktopPage);
    report.checks.desktopLayout = await verifyTouchTargetsAndLayout(
      desktopPage,
      "1440x900",
    );
    await desktopContext.close();

    const mobileContext = await browser.newContext({
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
      deviceScaleFactor: 1,
      acceptDownloads: true,
    });
    await mobileContext.grantPermissions(
      ["clipboard-read", "clipboard-write"],
      { origin: BASE_URL },
    );
    const mobilePage = await mobileContext.newPage();
    watchPageErrors(mobilePage);
    await openPapers(mobilePage);
    const client = await mobileContext.newCDPSession(mobilePage);

    report.checks.mobileLayout = await verifyTouchTargetsAndLayout(
      mobilePage,
      "390x844",
    );
    report.checks.mobileAutoLoad = await verifyMobileAutoLoad(
      mobilePage,
    );
    await capture(
      mobilePage,
      "a4-390-auto-load.png",
      false,
    );
    report.checks.pullRefresh = await verifyPullRefresh(
      mobilePage,
      client,
      report.jobId,
    );
    await capture(
      mobilePage,
      "a4-390-pull-refresh.png",
      false,
    );
    report.checks.drawerAndTodo = await verifyDrawerAndTodo(
      mobilePage,
    );
    await mobileContext.close();

    const fallbackContext = await browser.newContext({
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
      deviceScaleFactor: 1,
    });
    await fallbackContext.addInitScript(() => {
      Object.defineProperty(window, "IntersectionObserver", {
        configurable: true,
        value: undefined,
      });
    });
    const fallbackPage = await fallbackContext.newPage();
    watchPageErrors(fallbackPage);
    await openPapers(fallbackPage);
    report.checks.observerFallback = await verifyManualFallback(
      fallbackPage,
    );
    await capture(
      fallbackPage,
      "a4-390-observer-fallback.png",
      false,
    );
    await fallbackContext.close();

    assert.deepEqual(report.consoleErrors, []);
    report.completedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "a4-acceptance-report.json"),
      JSON.stringify(report, null, 2),
      "utf8",
    );
    console.log(
      `A4 acceptance passed: ${report.screenshots.length} screenshots`,
    );
  } finally {
    await browser.close();
  }
}

async function verifyBibTeX(page) {
  const selectAll = page.getByRole("checkbox", {
    name: "选择本页可见论文",
  });
  const visibleCount = await page
    .locator("[data-paper-list] > li")
    .count();
  assert.equal(visibleCount, 20);
  await selectAll.check();
  await page.getByText(
    `已选择 ${visibleCount} 篇`,
    { exact: true },
  ).waitFor();
  const exportButton = page.getByRole("button", {
    name: "导出 BibTeX",
    exact: true,
  });
  assert.equal(await exportButton.isEnabled(), true);
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    exportButton.click(),
  ]);
  const filename = await download.suggestedFilename();
  assert.match(filename, /^wenmai-selected-[a-f0-9]{32}\.bib$/);
  const downloadPath = await download.path();
  assert.ok(downloadPath);
  const content = await readFile(downloadPath, "utf8");
  const entries = [...content.matchAll(/^@\w+\{([^,]+),$/gm)];
  assert.equal(entries.length, visibleCount);
  assert.equal(
    new Set(entries.map((entry) => entry[1])).size,
    visibleCount,
  );
  assert.ok(entries.every((entry) =>
    /^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(entry[1]),
  ));
  assert.match(content, /title = \{/);
  assert.doesNotMatch(content, /publisher|volume|number|pages/);

  await selectAll.uncheck();
  await page.getByText("已选择 0 篇", { exact: true }).waitFor();
  assert.equal(await exportButton.isDisabled(), true);
  await selectAll.focus();
  await page.keyboard.press("Space");
  await page.getByText(
    `已选择 ${visibleCount} 篇`,
    { exact: true },
  ).waitFor();
  await page.getByRole("button", {
    name: "清空选择",
    exact: true,
  }).click();
  await page.getByText("已选择 0 篇", { exact: true }).waitFor();

  return {
    filename,
    entries: entries.length,
    uniqueKeys: visibleCount,
    emptySelectionDisabled: true,
    keyboardSelection: true,
    bytes: Buffer.byteLength(content),
  };
}

async function verifyCitationCopy(page) {
  const firstPaperButton = page
    .locator("[data-paper-list] > li button")
    .first();
  await firstPaperButton.click();
  const dialog = page.locator(
    '[role="dialog"][aria-labelledby="paper-detail-title"]',
  );
  await dialog.waitFor();
  const copy = dialog.getByRole("button", {
    name: "复制引用",
    exact: true,
  });
  await copy.click();
  await dialog.getByText("引用已复制", { exact: true }).waitFor();
  const clipboard = await page.evaluate(() =>
    navigator.clipboard.readText(),
  );
  assert.match(clipboard, /^\[1\] /);
  assert.match(clipboard, /\[\w\/?\]|\[EB\/OL\]/);
  assert.ok(clipboard.length > 20);
  await capture(page, "a4-1440-citation-copy.png", false);
  await dialog.getByRole("button", {
    name: "关闭论文详情",
    exact: true,
  }).click();
  await dialog.waitFor({ state: "hidden" });
  return {
    clipboard,
    statusVisible: true,
    sequence: 1,
  };
}

async function verifyMobileAutoLoad(page) {
  const initial = await page
    .locator("[data-paper-list] > li")
    .count();
  assert.equal(initial, 20);
  await page.evaluate(() =>
    window.scrollTo(0, document.documentElement.scrollHeight),
  );
  await page.waitForFunction(
    (count) =>
      document.querySelectorAll("[data-paper-list] > li").length >
      count,
    initial,
  );
  const count = await page.locator("[data-paper-list] > li").count();
  assert.ok(count > initial);
  return {
    initial,
    afterIntersection: count,
    mode: "IntersectionObserver",
  };
}

async function verifyPullRefresh(page, client, jobId) {
  const resultPattern = `**/api/jobs/${jobId}/result`;
  let resultRequests = 0;
  let failNext = true;
  await page.route(resultPattern, async (route) => {
    resultRequests += 1;
    await delay(350);
    if (failNext) {
      failNext = false;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: "{invalid refresh payload",
      });
      return;
    }
    await route.continue();
  });

  const before = await page
    .locator("[data-paper-list] > li")
    .count();
  await performPullGesture(page, client);
  await page.getByText(
    "刷新失败，已保留当前结果",
    { exact: true },
  ).waitFor();
  assert.equal(
    await page.locator("[data-paper-list] > li").count(),
    before,
  );
  assert.equal(resultRequests, 1);

  await performPullGesture(page, client);
  await page.waitForFunction(
    () =>
      document.querySelector("[data-pull-refresh-state]")
        ?.getAttribute("data-pull-refresh-state") === "refreshing",
  );
  await performPullGesture(page, client);
  await page.getByText("结果已刷新", { exact: true }).waitFor();
  assert.equal(resultRequests, 2);
  assert.equal(
    await page.locator("[data-paper-list] > li").count(),
    before,
  );
  await page.unroute(resultPattern);
  return {
    failurePreservedRows: before,
    duplicateRequestsBlocked: true,
    requests: resultRequests,
  };
}

async function verifyDrawerAndTodo(page) {
  const firstPaperButton = page
    .locator("[data-paper-list] > li button")
    .first();
  await firstPaperButton.click();
  let dialog = page.locator(
    '[role="dialog"][aria-labelledby="paper-detail-title"]',
  );
  await dialog.waitFor();
  const dialogBox = await dialog.boundingBox();
  assert.ok(dialogBox);
  assert.ok(dialogBox.width <= 390);
  await dialog.getByRole("button", {
    name: "关闭论文详情",
    exact: true,
  }).click();
  await dialog.waitFor({ state: "hidden" });

  await page
    .locator('button[aria-label="打开方向待办"]:visible')
    .first()
    .click();
  dialog = page.getByRole("dialog", { name: "方向待办" });
  await dialog.waitFor();
  await delay(250);
  const todoBox = await dialog.boundingBox();
  assert.ok(todoBox);
  assert.ok(
    todoBox.x >= -1,
    `direction todo left=${todoBox.x} width=${todoBox.width}`,
  );
  assert.ok(
    todoBox.x + todoBox.width <= 391,
    `direction todo right=${todoBox.x + todoBox.width} width=${todoBox.width}`,
  );
  await page.keyboard.press("Escape");
  await dialog.waitFor({ state: "hidden" });
  return {
    drawerWidth: dialogBox.width,
    todoWidth: todoBox.width,
    conflictFree: true,
  };
}

async function verifyManualFallback(page) {
  const more = page.getByRole("button", {
    name: /加载更多 20 条/,
  });
  await more.waitFor();
  const initial = await page
    .locator("[data-paper-list] > li")
    .count();
  assert.equal(initial, 20);
  await more.click();
  await page.waitForFunction(
    (count) =>
      document.querySelectorAll("[data-paper-list] > li").length >
      count,
    initial,
  );
  return {
    manualButtonVisible: true,
    afterClick: await page
      .locator("[data-paper-list] > li")
      .count(),
  };
}

async function verifyTouchTargetsAndLayout(page, viewportId) {
  const layout = await page.evaluate(() => {
    const selector =
      "button, a[href], select, label:has(input[type=checkbox])";
    const controls = Array.from(document.querySelectorAll(selector))
      .filter((element) => {
        const box = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        return (
          box.width > 1 &&
          box.height > 1 &&
          style.display !== "none" &&
          style.visibility !== "hidden"
        );
      })
      .map((element) => {
        const box = element.getBoundingClientRect();
        return {
          label: (
            element.getAttribute("aria-label") ||
            element.textContent ||
            ""
          ).trim().slice(0, 80),
          width: box.width,
          height: box.height,
        };
      });
    return {
      viewportWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
      controls,
    };
  });
  assert.ok(
    layout.scrollWidth <= layout.viewportWidth + 1,
    `${viewportId}: horizontal overflow`,
  );
  const undersized = layout.controls.filter(
    (item) => !meetsMinimumTarget(item.width, item.height),
  );
  assert.deepEqual(undersized, []);
  return {
    viewportId,
    viewportWidth: layout.viewportWidth,
    scrollWidth: layout.scrollWidth,
    undersized: undersized.length,
    minimumWidth: Math.min(
      ...layout.controls.map((item) => item.width),
    ),
    minimumHeight: Math.min(
      ...layout.controls.map((item) => item.height),
    ),
  };
}

async function performPullGesture(page, client) {
  await page.evaluate(() => window.scrollTo(0, 0));
  const box = await page.locator("[data-pull-refresh-state]")
    .boundingBox();
  assert.ok(box);
  const x = Math.round(box.x + box.width / 2);
  const startY = Math.max(Math.round(box.y + 80), 120);
  await client.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x, y: startY }],
  });
  for (const delta of [45, 95, 150, 205]) {
    await delay(35);
    await client.send("Input.dispatchTouchEvent", {
      type: "touchMove",
      touchPoints: [{ x, y: startY + delta }],
    });
  }
  await client.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
}

async function openPapers(page) {
  await page.goto(workspaceUrl(report.jobId, "papers"), {
    waitUntil: "networkidle",
  });
  await page.getByRole("tab", {
    name: "论文",
    exact: true,
  }).waitFor();
  await page.locator("[data-paper-list] > li").first().waitFor();
}

async function capture(page, filename, fullPage) {
  const filePath = path.join(OUTPUT_DIR, filename);
  await page.screenshot({ path: filePath, fullPage });
  const fileStat = await stat(filePath);
  assert.ok(fileStat.size > 10_000);
  const header = await readFile(filePath);
  assert.equal(header.subarray(1, 4).toString("ascii"), "PNG");
  report.screenshots.push({
    filename,
    bytes: fileStat.size,
  });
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

async function fetchJson(pathname, options) {
  const response = await fetch(`${BASE_URL}${pathname}`, options);
  assert.ok(response.ok, `${pathname}: HTTP ${response.status}`);
  return response.json();
}

function workspaceUrl(jobId, view) {
  const url = new URL(BASE_URL);
  url.searchParams.set("job", jobId);
  url.searchParams.set("view", view);
  return url.toString();
}

function delay(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

await main();
