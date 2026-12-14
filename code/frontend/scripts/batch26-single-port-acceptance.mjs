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
  process.env.WENMAI_PRODUCTION_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_BATCH32_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "13",
    "01a26b59-f0d6-74d2-9dca-4bae0286187a",
    "batch32",
  );
const VIEWPORTS = [
  { id: "1440x900", width: 1440, height: 900 },
  { id: "1280x800", width: 1280, height: 800 },
  { id: "1160x800", width: 1160, height: 800 },
  { id: "1024x768", width: 1024, height: 768 },
  { id: "768x1024", width: 768, height: 1024 },
  { id: "390x844", width: 390, height: 844 },
];
const VIEWS = [
  { id: "overview", label: "概览", marker: "去重论文" },
  { id: "trends", label: "趋势", marker: "年度论文趋势" },
  { id: "keywords", label: "关键词", marker: "关键词频次与中心性" },
  { id: "citations", label: "引用", marker: "核心论文引用关系" },
  { id: "topics", label: "选题", marker: "方向发现" },
  { id: "papers", label: "论文", marker: "论文清单" },
];

const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  health: null,
  capabilities: null,
  demoJobId: null,
  checks: [],
  screenshots: [],
  consoleErrors: [],
};


async function main() {
  report.health = await fetchJson("/api/health");
  assert.deepEqual(report.health, {
    status: "ok",
    service: "wenmai-api",
    version: "batch-32",
    runtime: "production",
  });
  report.capabilities = await fetchJson("/api/capabilities");
  assert.deepEqual(report.capabilities.sources, [
    "crossref",
    "openalex",
    "arxiv",
  ]);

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
    const navigation = await page.goto(BASE_URL, {
      waitUntil: "networkidle",
    });
    assert.equal(navigation?.status(), 200);
    await page.getByRole("heading", { name: "检索研究方向" }).waitFor();
    assert.equal(
      await page.getByText("检索失败", { exact: true }).count(),
      0,
    );

    await page.getByRole("button", { name: "打开离线演示" }).click();
    await page.waitForFunction(
      () =>
        /^[a-f0-9]{32}$/.test(
          new URL(window.location.href).searchParams.get("job") ?? "",
        ),
    );
    report.demoJobId = currentJobId(page);
    await waitForDemoResult(page);
    await page.getByText("去重论文", { exact: true }).waitFor();
    await page.getByText("检索完成", { exact: true }).waitFor();
    assert.equal(
      await page.getByText("检索失败", { exact: true }).count(),
      0,
    );

    const singlePortChecks = await verifySinglePortNavigation(
      page,
      report.demoJobId,
    );
    report.checks.push({
      name: "single-port-demo-navigation",
      status: "passed",
      ...singlePortChecks,
    });

    const downloadChecks = await verifyCsvDownload(page, context);
    report.checks.push({
      name: "single-port-csv-download",
      status: "passed",
      ...downloadChecks,
    });

    const directionChecks = await verifyDirectionDiscovery(
      page,
      report.demoJobId,
    );
    report.checks.push({
      name: "direction-discovery",
      status: "passed",
      ...directionChecks,
    });

    const viewportChecks = [];
    for (const viewport of VIEWPORTS) {
      await page.setViewportSize({
        width: viewport.width,
        height: viewport.height,
      });
      const jobUrl = workspaceUrl(
        BASE_URL,
        report.demoJobId,
        "overview",
      );
      await page.goto(jobUrl, { waitUntil: "networkidle" });
      await waitForDemoResult(page);

      for (const view of VIEWS) {
        await selectView(page, view);
        const layout = await checkViewportLayout(page, view.id);
        viewportChecks.push({
          viewport: viewport.id,
          view: view.id,
          ...layout,
        });
      }

      if (viewport.id === "1160x800" || viewport.id === "1024x768") {
        await selectView(page, VIEWS[0]);
        await page.waitForTimeout(200);
        await capture(
          page,
          `${viewport.id}-overview.png`,
          false,
        );
      }
    }
    report.checks.push({
      name: "responsive-matrix",
      status: "passed",
      entries: viewportChecks,
    });
    assert.deepEqual(report.consoleErrors, []);

    report.completedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "batch32-single-port-report.json"),
      JSON.stringify(report, null, 2),
      "utf8",
    );
    console.log(
      `Batch 32 single-port acceptance passed: ` +
        `${report.screenshots.length} screenshots`,
    );
  }
  finally {
    await context.close();
    await browser.close();
  }
}


async function verifyDirectionDiscovery(page, jobId) {
  const topicsView = VIEWS.find((view) => view.id === "topics");
  await selectView(page, topicsView);
  const groups = page.locator("[data-direction-type]");
  await groups.first().waitFor();
  assert.equal(await groups.count(), 3);
  assert.deepEqual(
    await groups.evaluateAll((items) =>
      items.map((item) => item.getAttribute("data-direction-type")),
    ),
    ["emerging", "bridging", "foundational"],
  );

  const cards = page.locator("[data-direction-type] article");
  const cardCount = await cards.count();
  assert.ok(cardCount > 0, "demo must expose at least one direction card");
  const firstCard = cards.first();
  const directionTitle = await firstCard.locator("h3").first().innerText();

  await firstCard
    .getByRole("button", { name: "加入待办", exact: true })
    .click();
  await firstCard
    .getByRole("button", { name: "已加入", exact: true })
    .waitFor();
  const visibleTodoEntry = page
    .locator('button[aria-label="打开方向待办"]:visible')
    .first();
  await visibleTodoEntry.click();
  let todoDialog = page.getByRole("dialog", { name: "方向待办" });
  await todoDialog.waitFor();
  assert.ok(await todoDialog.getByText(directionTitle).count());
  assert.ok(
    await todoDialog.getByText("打开原分析", { exact: true }).count(),
  );
  assert.ok(
    await todoDialog.getByText("查看论文范围", { exact: true }).count(),
  );
  await capture(
    page,
    "1440x900-direction-todo.png",
    true,
  );

  await page.reload({ waitUntil: "networkidle" });
  await waitForDemoResult(page);
  await page
    .locator('button[aria-label="打开方向待办"]:visible')
    .first()
    .click();
  todoDialog = page.getByRole("dialog", { name: "方向待办" });
  await todoDialog.waitFor();
  const todoPersisted =
    (await todoDialog.getByText(directionTitle).count()) > 0;
  assert.equal(todoPersisted, true);
  const analysisLink = todoDialog.getByRole("link", {
    name: "打开原分析",
    exact: true,
  });
  const analysisHref = await analysisLink.getAttribute("href");
  assert.ok(analysisHref);
  const analysisUrl = new URL(analysisHref, BASE_URL);
  assert.equal(analysisUrl.searchParams.get("job"), jobId);
  assert.equal(analysisUrl.searchParams.get("view"), "topics");
  assert.equal(analysisUrl.searchParams.has("direction"), false);
  const anchoredDirectionId = await page.evaluate(
    () => {
      const raw = window.localStorage.getItem(
        "wenmai.direction-todos.v2",
      );
      const state = raw ? JSON.parse(raw) : {};
      const todos =
        state?.version === 2 && Array.isArray(state.todos)
          ? state.todos
          : [];
      return Array.isArray(todos)
        ? todos[0]?.directionId ?? null
        : null;
    },
  );
  const anchorId = decodeURIComponent(analysisUrl.hash.slice(1));
  assert.ok(anchoredDirectionId);
  assert.match(anchorId, /^direction-/);
  await analysisLink.click();
  await page.waitForLoadState("networkidle");
  await waitForDemoResult(page);
  await page.locator(`[id="${anchorId}"]`).waitFor();
  await page.waitForFunction(
    (id) =>
      document
        .getElementById(id)
        ?.querySelector("details")
        ?.hasAttribute("open") ?? false,
    anchorId,
  );
  const detailsOpen = await page
    .locator(`[id="${anchorId}"] details`)
    .first()
    .evaluate((element) => element.open);
  assert.equal(detailsOpen, true);
  assert.ok(
    await firstCard.getByText("相关论文", { exact: true }).count(),
  );
  assert.ok(
    await firstCard.locator('a[href^="https://doi.org/"]').count(),
  );
  assert.ok(
    await firstCard.getByText(/关键词命中|图邻接|引用支持/).count(),
  );

  await firstCard
    .getByRole("button", { name: "筛选到论文", exact: true })
    .click();
  await page.getByText("当前方向范围", { exact: false }).waitFor();
  assert.equal(
    await page.getByRole("tab", { name: "论文", exact: true })
      .getAttribute("aria-selected"),
    "true",
  );
  assert.ok(
    await page.getByRole("button", {
      name: "清除方向范围",
      exact: true,
    }).count(),
  );
  const directionSort = page
    .locator("label")
    .filter({ hasText: "排序方式" })
    .locator("select");
  assert.equal(await directionSort.inputValue(), "direction_relevance");
  const scopedPaperText = await page.locator("body").innerText();
  assert.match(scopedPaperText, /相对相关度 0\.\d{2}/);
  assert.match(scopedPaperText, /匹配关键词：/);
  assert.match(
    scopedPaperText,
    /关键词命中|图邻接|引用支持|方向内代表/,
  );
  await capture(
    page,
    "1440x900-direction-paper-scope.png",
    true,
  );

  await page.goto(workspaceUrl(BASE_URL, jobId, "topics"), {
    waitUntil: "networkidle",
  });
  await waitForDemoResult(page);
  await page.locator("[data-direction-type] article summary").first().click();
  await capture(
    page,
    "1440x900-direction-discovery.png",
    true,
  );

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(workspaceUrl(BASE_URL, jobId, "topics"), {
    waitUntil: "networkidle",
  });
  await waitForDemoResult(page);
  await page
    .locator('button[aria-label="打开方向待办"]:visible')
    .first()
    .click();
  todoDialog = page.getByRole("dialog", { name: "方向待办" });
  await todoDialog.waitFor();
  const mobileTodoLayout = await page.evaluate(() => {
    const dialog = document.querySelector('[role="dialog"]');
    const box = dialog?.getBoundingClientRect();
    return {
      pageScrollWidth: document.documentElement.scrollWidth,
      viewportWidth: document.documentElement.clientWidth,
      dialogLeft: box?.left ?? null,
      dialogRight: box?.right ?? null,
      dialogHeight: box?.height ?? null,
    };
  });
  assert.ok(
    mobileTodoLayout.pageScrollWidth <= mobileTodoLayout.viewportWidth + 1,
  );
  assert.ok(
    mobileTodoLayout.dialogLeft >= -1 &&
      mobileTodoLayout.dialogRight <= mobileTodoLayout.viewportWidth + 1,
  );
  await capture(
    page,
    "390x844-direction-todo.png",
    false,
  );
  await todoDialog
    .getByRole("button", { name: "关闭方向待办", exact: true })
    .click();
  await page.locator("[data-direction-type] article summary").first().click();
  const mobileLayout = await page.evaluate(() => ({
    pageScrollWidth: document.documentElement.scrollWidth,
    viewportWidth: document.documentElement.clientWidth,
    groupCount: document.querySelectorAll("[data-direction-type]").length,
  }));
  assert.ok(
    mobileLayout.pageScrollWidth <= mobileLayout.viewportWidth + 1,
  );
  assert.equal(mobileLayout.groupCount, 3);
  await capture(
    page,
    "390x844-direction-discovery.png",
    true,
  );

  await page.setViewportSize({ width: 1440, height: 900 });
  const staleDirectionUrl = workspaceUrl(BASE_URL, jobId, "papers");
  const staleUrl = new URL(staleDirectionUrl);
  staleUrl.searchParams.set(
    "direction",
    anchoredDirectionId,
  );
  await page.goto(staleUrl.toString(), {
    waitUntil: "networkidle",
  });
  await waitForDemoResult(page);
  await page.getByText("当前方向范围", { exact: false }).waitFor();
  await page
    .getByRole("button", { name: "新建检索", exact: true })
    .last()
    .click();
  await page.getByRole("heading", {
    name: "检索研究方向",
  }).waitFor();
  await page.waitForFunction(() => {
    const url = new URL(window.location.href);
    return (
      !url.searchParams.has("job") &&
      !url.searchParams.has("view") &&
      !url.searchParams.has("direction")
    );
  });
  const clearedSearchUrl = page.url();
  return {
    cardCount,
    groupTypes: ["emerging", "bridging", "foundational"],
    detailsOpen,
    paperScopeVisible: true,
    relatedDoiVisible: true,
    mobileLayout,
    mobileTodoLayout,
    anchorId,
    analysisHref,
    detailsAutoOpenedFromHash: true,
    clearedSearchUrl,
    directionClearedOnNewSearch: true,
    todoPersisted,
    directionSort: "direction_relevance",
    relevanceReasonVisible: true,
  };
}


async function verifySinglePortNavigation(page, jobId) {
  for (const view of VIEWS) {
    await selectView(page, view);
  }
  const citationUrl = workspaceUrl(BASE_URL, jobId, "citations");
  await page.goto(citationUrl, { waitUntil: "networkidle" });
  await waitForDemoResult(page);
  assert.equal(
    await page.getByRole("tab", { name: "引用", exact: true })
      .getAttribute("aria-selected"),
    "true",
  );
  await page.reload({ waitUntil: "networkidle" });
  await waitForDemoResult(page);
  assert.equal(
    await page.getByRole("tab", { name: "引用", exact: true })
      .getAttribute("aria-selected"),
    "true",
  );
  assert.equal(
    new URL(page.url()).searchParams.get("job"),
    jobId,
  );
  assert.equal(
    new URL(page.url()).searchParams.get("view"),
    "citations",
  );
  return {
    views: VIEWS.map((view) => view.id),
    deepLink: page.url(),
  };
}


async function verifyCsvDownload(page, context) {
  await selectView(page, VIEWS[1]);
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByLabel("下载趋势数据 CSV").click(),
  ]);
  const filename = await download.suggestedFilename();
  assert.match(filename, /\.csv$/);
  const downloadPath = await download.path();
  assert.ok(downloadPath);
  const bytes = await readFile(downloadPath);
  assert.ok(bytes.byteLength > 40);
  assert.match(bytes.toString("utf8"), /year,paper_count,status/);
  return {
    filename,
    bytes: bytes.byteLength,
    contextPages: context.pages().length,
  };
}


async function selectView(page, view) {
  const tab = page.getByRole("tab", {
    name: view.label,
    exact: true,
  });
  await tab.click();
  await page.waitForFunction(
    ({ id, marker }) => {
      const panel = document.getElementById(`result-panel-${id}`);
      return Boolean(
        panel &&
        panel.getAttribute("role") === "tabpanel" &&
        panel.textContent?.includes(marker),
      );
    },
    { id: view.id, marker: view.marker },
  );
  assert.equal(await tab.getAttribute("aria-selected"), "true");
}


async function waitForDemoResult(page) {
  await page.getByRole("tab", {
    name: "概览",
    exact: true,
  }).waitFor();
  await page.getByText("检索完成", { exact: true }).waitFor();
}


async function checkViewportLayout(page, viewId) {
  const result = await page.evaluate((activeViewId) => {
    const viewportWidth = document.documentElement.clientWidth;
    const tabs = Array.from(
      document.querySelectorAll('[role="tab"]'),
    );
    const tablist = document.querySelector('[role="tablist"]');
    const tabRects = tabs.map((tab) => {
      const box = tab.getBoundingClientRect();
      return {
        top: box.top,
        height: box.height,
        width: box.width,
        label: (tab.textContent ?? "").trim(),
      };
    });
    const tabTopSpread = tabRects.length
      ? Math.max(...tabRects.map((tab) => tab.top)) -
        Math.min(...tabRects.map((tab) => tab.top))
      : null;
    const sourceSection = Array.from(
      document.querySelectorAll("main section"),
    ).find(
      (section) =>
        section.querySelector("h2")?.textContent?.trim() === "来源健康",
    );
    const sourceBox = sourceSection?.getBoundingClientRect();
    const sourceList = sourceSection?.querySelector(
      ".source-health-list",
    );
    const sourceRows = Array.from(
      sourceSection?.querySelectorAll(".source-health-row") ?? [],
    );
    const header = Array.from(
      document.querySelectorAll("main section"),
    ).find((section) => section.querySelector("h1"));
    const controls = Array.from(
      header?.querySelectorAll("button, a[href]") ?? [],
    ).filter((element) => {
      const box = element.getBoundingClientRect();
      const style = getComputedStyle(element);
      return (
        box.width > 1 &&
        box.height > 1 &&
        style.display !== "none" &&
        style.visibility !== "hidden"
      );
    });
    const overlaps = [];
    for (let leftIndex = 0; leftIndex < controls.length; leftIndex += 1) {
      for (
        let rightIndex = leftIndex + 1;
        rightIndex < controls.length;
        rightIndex += 1
      ) {
        const left = controls[leftIndex].getBoundingClientRect();
        const right = controls[rightIndex].getBoundingClientRect();
        const width = Math.min(left.right, right.right) -
          Math.max(left.left, right.left);
        const height = Math.min(left.bottom, right.bottom) -
          Math.max(left.top, right.top);
        if (width > 2 && height > 2) {
          overlaps.push({
            left: controls[leftIndex].textContent?.trim().slice(0, 60),
            right: controls[rightIndex].textContent?.trim().slice(0, 60),
          });
        }
      }
    }
    const sectionsOutside = Array.from(
      document.querySelectorAll("main section"),
    )
      .filter((section) => {
        const style = getComputedStyle(section);
        return style.display !== "none";
      })
      .map((section) => {
        const box = section.getBoundingClientRect();
        return {
          heading: section.querySelector("h1, h2, h3")?.textContent
            ?.trim().slice(0, 60),
          left: box.left,
          right: box.right,
          clientWidth: section.clientWidth,
          scrollWidth: section.scrollWidth,
        };
      })
      .filter(
        (section) =>
          section.right > viewportWidth + 1 ||
          section.left < -1 ||
          section.scrollWidth > section.clientWidth + 2,
      );
    return {
      activeViewId,
      selectedTab: tablist?.querySelector('[aria-selected="true"]')
        ?.textContent?.trim(),
      tabCount: tabs.length,
      tabTopSpread,
      tabMinWidth: tabRects.length
        ? Math.min(...tabRects.map((tab) => tab.width))
        : null,
      tabMinHeight: tabRects.length
        ? Math.min(...tabRects.map((tab) => tab.height))
        : null,
      tabScrollWidth: tablist?.scrollWidth ?? 0,
      tabClientWidth: tablist?.clientWidth ?? 0,
      sourceHealth: sourceSection
        ? {
            left: sourceBox?.left,
            right: sourceBox?.right,
            clientWidth: sourceList?.clientWidth ?? 0,
            scrollWidth: sourceList?.scrollWidth ?? 0,
            rowCount: sourceRows.length,
            rowsOutside: sourceRows
              .map((row) => row.getBoundingClientRect())
              .filter(
                (box) =>
                  box.left < -1 ||
                  box.right > viewportWidth + 1,
              ).length,
          }
        : null,
      headerOverlaps: overlaps,
      sectionsOutside,
      pageScrollWidth: document.documentElement.scrollWidth,
      viewportWidth,
    };
  }, viewId);

  assert.equal(result.selectedTab, VIEWS.find(
    (view) => view.id === viewId,
  ).label);
  assert.equal(result.tabCount, 6);
  assert.ok(result.tabTopSpread !== null && result.tabTopSpread <= 1);
  assert.ok(result.tabMinWidth >= 84);
  assert.ok(result.tabMinHeight >= 40);
  assert.ok(result.pageScrollWidth <= result.viewportWidth + 1);
  assert.ok(result.sourceHealth);
  assert.ok(result.sourceHealth.rowCount >= 3);
  assert.equal(result.sourceHealth.rowsOutside, 0);
  assert.ok(
    result.sourceHealth.scrollWidth <=
      result.sourceHealth.clientWidth + 2,
  );
  assert.deepEqual(result.headerOverlaps, []);
  assert.deepEqual(result.sectionsOutside, []);
  return result;
}


async function capture(page, filename, fullPage) {
  const filePath = path.join(OUTPUT_DIR, filename);
  await page.screenshot({ path: filePath, fullPage });
  const fileStat = await stat(filePath);
  assert.ok(fileStat.size > 10_000, `${filename} is unexpectedly small`);
  const header = await readFile(filePath);
  assert.equal(header.subarray(1, 4).toString("ascii"), "PNG");
  report.screenshots.push({
    filename,
    bytes: fileStat.size,
  });
}


async function fetchJson(pathname) {
  const response = await fetch(`${BASE_URL}${pathname}`);
  assert.ok(response.ok, `${pathname}: HTTP ${response.status}`);
  return response.json();
}


function currentJobId(page) {
  const jobId = new URL(page.url()).searchParams.get("job");
  assert.match(jobId ?? "", /^[a-f0-9]{32}$/);
  return jobId;
}


function workspaceUrl(baseUrl, jobId, view) {
  const url = new URL(baseUrl);
  url.searchParams.set("job", jobId);
  url.searchParams.set("view", view);
  return url.toString();
}


await main();
