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
  displayRounded,
  isClippedContent,
  isStrictDomOrder,
  meetsMinimumTarget,
  rectanglesOverlap,
} from "./acceptanceChecks.mjs";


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
    "14",
    "01a273ed-359d-7eb1-9379-0e209f9492d9",
    "a8-matrix",
  );
const VIEWPORTS = [
  { id: "1440x900", width: 1440, height: 900 },
  { id: "1280x800", width: 1280, height: 800 },
  { id: "1160x800", width: 1160, height: 800 },
  { id: "1024x768", width: 1024, height: 768 },
  { id: "935x900", width: 935, height: 900 },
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
  await context.grantPermissions(
    ["clipboard-read", "clipboard-write"],
    { origin: BASE_URL },
  );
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
    const navigation = await page.goto(`${BASE_URL}/mobile`, {
      waitUntil: "networkidle",
    });
    assert.equal(navigation?.status(), 200);
    await page.getByRole("heading", { name: "检索研究方向" }).waitFor();
    assert.equal(
      await page.getByRole("heading", { name: "移动端自检" }).count(),
      0,
    );
    const webOnlySurface = await verifyWebOnlySurface(page);
    report.checks.push({
      name: "web-only-surface",
      status: "passed",
      ...webOnlySurface,
    });
    await page.goto(BASE_URL, {
      waitUntil: "networkidle",
    });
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
    const sourceHealth = await verifySourceHealthSurface(page);
    report.checks.push({
      name: "source-health-surface",
      status: "passed",
      ...sourceHealth,
    });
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

    const exportChecks = await verifyReportDownloadsAndShare(
      page,
      context,
      report.demoJobId,
    );
    report.checks.push({
      name: "single-port-report-and-share",
      status: "passed",
      ...exportChecks,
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
      await page.goto(BASE_URL, { waitUntil: "networkidle" });
      const searchHeading = page.getByRole("heading", {
        name: "检索研究方向",
      });
      if (!(await searchHeading.isVisible())) {
        await page.getByRole("button", {
          name: /新建检索|开始新的检索/,
        }).first().click();
      }
      await searchHeading.waitFor();
      const advanced = page.locator("summary").filter({
        hasText: "高级设置",
      });
      if (!(await advanced.evaluate(
        (element) => element.parentElement?.open ?? false,
      ))) {
        await advanced.click();
      }
      await page.getByText("包含低质量记录", {
        exact: true,
      }).waitFor();
      const advancedLayout = await checkPageLayout(
        page,
        `${viewport.id}-advanced-settings`,
      );
      const advancedKeyboard = await verifyKeyboardOrder(
        page,
        `${viewport.id}-advanced-settings`,
      );
      viewportChecks.push({
        viewport: viewport.id,
        view: "advanced-settings",
        keyboardOrder: advancedKeyboard,
        ...advancedLayout,
      });
      await capture(
        page,
        `${viewport.id}-advanced-settings.png`,
        false,
      );

      const jobUrl = workspaceUrl(
        BASE_URL,
        report.demoJobId,
        "overview",
      );
      await page.goto(jobUrl, { waitUntil: "networkidle" });
      await waitForDemoResult(page);
      const stickyHeader = await verifyStickyHeaderClearance(
        page,
        viewport.id,
      );
      viewportChecks.push({
        viewport: viewport.id,
        view: "sticky-header",
        ...stickyHeader,
      });

      for (const view of VIEWS) {
        await selectView(page, view);
        const layout = await checkViewportLayout(page, view.id);
        const pageLayout = await checkPageLayout(
          page,
          `${viewport.id}-${view.id}`,
        );
        const keyboardOrder = await verifyKeyboardOrder(
          page,
          `${viewport.id}-${view.id}`,
        );
        viewportChecks.push({
          viewport: viewport.id,
          view: view.id,
          keyboardOrder,
          ...layout,
          pageLayout,
        });
        await capture(
          page,
          `${viewport.id}-${view.id}.png`,
          true,
        );
      }

      assert.ok(
        await page.getByTitle("下载 Markdown 报告").isVisible(),
      );
      assert.ok(
        await page.getByTitle("下载 CSV 报告").isVisible(),
      );
      assert.ok(
        await page.getByRole("button", {
          name: "复制分析链接",
          exact: true,
        }).isVisible(),
      );

      await verifyResultTabFocus(page);
      viewportChecks.push({
        viewport: viewport.id,
        view: "tab-focus",
        status: "passed",
      });

      const drawer = await verifyPaperDrawer(
        page,
        viewport.id,
      );
      viewportChecks.push({
        viewport: viewport.id,
        view: "paper-detail",
        ...drawer,
      });

      const todo = await verifyTodoPanel(
        page,
        viewport.id,
      );
      viewportChecks.push({
        viewport: viewport.id,
        view: "direction-todo",
        ...todo,
      });
    }
    report.checks.push({
      name: "responsive-matrix",
      status: "passed",
      entries: viewportChecks,
    });
    const screenshotNames = report.screenshots.map(
      (entry) => entry.filename,
    );
    assert.equal(
      new Set(screenshotNames).size,
      screenshotNames.length,
      "screenshot filenames must be unique",
    );
    assert.deepEqual(report.consoleErrors, []);

    report.completedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "batch32-single-port-report.json"),
      JSON.stringify(report, null, 2),
      "utf8",
    );
    console.log(
      `Web single-port acceptance passed: ` +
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
    "1440x900-direction-todo-context.png",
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
    "390x844-direction-todo-context.png",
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


async function verifyReportDownloadsAndShare(page, context, jobId) {
  const [markdownDownload] = await Promise.all([
    page.waitForEvent("download"),
    page.getByTitle("下载 Markdown 报告").click(),
  ]);
  const markdownFilename = await markdownDownload.suggestedFilename();
  assert.match(markdownFilename, /\.md$/);
  const markdownPath = await markdownDownload.path();
  assert.ok(markdownPath);
  const markdown = await readFile(markdownPath, "utf8");
  assert.ok(markdown.length > 500);
  assert.match(markdown, /observability/i);

  const [reportCsvDownload] = await Promise.all([
    page.waitForEvent("download"),
    page.getByTitle("下载 CSV 报告").click(),
  ]);
  const reportCsvFilename = await reportCsvDownload.suggestedFilename();
  assert.match(reportCsvFilename, /\.csv$/);
  const reportCsvPath = await reportCsvDownload.path();
  assert.ok(reportCsvPath);
  const reportCsv = await readFile(reportCsvPath, "utf8");
  assert.ok(reportCsv.length > 500);
  assert.match(reportCsv, /observability/i);

  await page.getByRole("button", {
    name: "复制分析链接",
    exact: true,
  }).click();
  const sharedUrl = await page.evaluate(
    () => navigator.clipboard.readText(),
  );
  const shared = new URL(sharedUrl);
  assert.equal(shared.searchParams.get("job"), jobId);
  assert.ok(shared.searchParams.get("view"));
  const sharedPage = await context.newPage();
  try {
    await sharedPage.goto(sharedUrl, { waitUntil: "networkidle" });
    await waitForDemoResult(sharedPage);
    assert.equal(
      new URL(sharedPage.url()).searchParams.get("job"),
      jobId,
    );
    assert.equal(
      new URL(sharedPage.url()).searchParams.get("view"),
      shared.searchParams.get("view"),
    );
  } finally {
    await sharedPage.close();
  }
  return {
    markdown: {
      filename: markdownFilename,
      characters: markdown.length,
    },
    csv: {
      filename: reportCsvFilename,
      characters: reportCsv.length,
    },
    sharedUrl,
    shareRoundTrip: true,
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

async function verifyWebOnlySurface(page) {
  const surface = await page.evaluate(() => {
    const actions = document.querySelector(
      "header > div > div:last-child",
    );
    const controls = Array.from(
      actions?.querySelectorAll("button, a[href]") ?? [],
    )
      .filter((element) => {
        const box = element.getBoundingClientRect();
        return box.width > 1 && box.height > 1;
      })
      .map((element) => ({
        tag: element.tagName.toLowerCase(),
        href: element.getAttribute("href"),
        ariaLabel: element.getAttribute("aria-label"),
        title: element.getAttribute("title"),
        text: (element.textContent ?? "").trim(),
        svgCount: element.querySelectorAll("svg").length,
      }));
    return {
      pathname: window.location.pathname,
      mobileLinks: Array.from(
        document.querySelectorAll('a[href="/mobile"]'),
      ).length,
      diagnosticsHeadings: Array.from(
        document.querySelectorAll("h1, h2"),
      ).filter(
        (element) => element.textContent?.trim() === "移动端自检",
      ).length,
      controls,
    };
  });
  assert.equal(surface.mobileLinks, 0);
  assert.equal(surface.diagnosticsHeadings, 0);
  assert.ok(surface.controls.length >= 3);
  assert.deepEqual(
    surface.controls.filter(
      (control) =>
        !control.ariaLabel
        || !control.title
        || (!control.text && control.svgCount === 0),
    ),
    [],
  );
  return {
    pathname: surface.pathname,
    toolbarControls: surface.controls.length,
    namedIconControls: surface.controls.filter(
      (control) => control.svgCount > 0,
    ).length,
    mobileLinks: 0,
    diagnosticsRoute: false,
  };
}

async function verifySourceHealthSurface(page) {
  const surface = await page.evaluate(() => {
    const section = Array.from(
      document.querySelectorAll("main section"),
    ).find(
      (item) => item.querySelector("h2")?.textContent?.trim() === "来源健康",
    );
    const legend = Array.from(
      section?.querySelectorAll(
        '[data-source-health-chart] [aria-label="来源状态图例"] li',
      ) ?? [],
    );
    const colors = Array.from(
      section?.querySelectorAll(
        '[data-source-health-chart] [aria-label="来源状态图例"] li span',
      ) ?? [],
    ).map((item) => getComputedStyle(item).backgroundColor);
    const summaries = Array.from(
      section?.querySelectorAll("[data-source-summary]") ?? [],
    ).map((item) => (item.textContent ?? "").trim());
    const rows = Array.from(
      section?.querySelectorAll(".source-health-row") ?? [],
    );
    return {
      legend: legend.map((item) => (item.textContent ?? "").trim()),
      colors,
      summaries,
      summaryText: (
        section?.querySelector("[data-source-health-summary] > p")
          ?.textContent ?? ""
      ).trim(),
      rowCount: rows.length,
      chartVisible: Boolean(
        section?.querySelector("[data-source-health-chart]"),
      ),
      summaryOutside: rows.filter((row) => {
        const box = row.getBoundingClientRect();
        return (
          box.left < -1
          || box.right > document.documentElement.clientWidth + 1
        );
      }).length,
    };
  });
  assert.deepEqual(
    surface.legend,
    ["成功", "空结果", "失败", "质量过滤"],
  );
  assert.equal(new Set(surface.colors).size, 4);
  assert.equal(surface.rowCount, 3);
  assert.equal(surface.summaries.length, 3);
  assert.equal(surface.chartVisible, true);
  assert.equal(surface.summaryOutside, 0);
  assert.match(surface.summaryText, /3 个来源已完成/);
  assert.match(surface.summaryText, /0 个空结果/);
  assert.match(surface.summaryText, /0 个来源失败/);
  assert.ok(surface.summaries.every((item) => /抓取 \d+/.test(item)));
  assert.ok(surface.summaries.every((item) => /保留 \d+/.test(item)));
  assert.ok(surface.summaries.every((item) => /过滤 \d+/.test(item)));
  return surface;
}

async function verifyStickyHeaderClearance(page, viewportId) {
  await page.evaluate(() => {
    document.documentElement.style.scrollBehavior = "auto";
    window.scrollTo(0, document.documentElement.scrollHeight);
  });
  await page.waitForTimeout(50);
  await page.evaluate(() => {
    document
      .querySelector(".app-focus-heading")
      ?.scrollIntoView({
        behavior: "instant",
        block: "start",
      });
  });
  await page.waitForTimeout(50);
  const clearance = await page.evaluate(() => {
    const header = document.querySelector("header");
    const heading = document.querySelector(".app-focus-heading");
    const headerBox = header?.getBoundingClientRect();
    const headingBox = heading?.getBoundingClientRect();
    return {
      scrollY: window.scrollY,
      headerBottom: headerBox?.bottom ?? null,
      headingTop: headingBox?.top ?? null,
      overlap:
        headerBox && headingBox
          ? Math.max(0, headerBox.bottom - headingBox.top)
          : null,
    };
  });
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    document.documentElement.style.removeProperty("scroll-behavior");
  });
  assert.ok(clearance.headerBottom !== null);
  assert.ok(clearance.headingTop !== null);
  assert.equal(
    clearance.overlap,
    0,
    `${viewportId}: sticky header overlaps focusable heading`,
  );
  return {
    status: "passed",
    ...clearance,
  };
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

async function checkPageLayout(page, label) {
  const raw = await page.evaluate(() => {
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
    const baseVisible = (element) => {
      const style = getComputedStyle(element);
      const box = element.getBoundingClientRect();
      const closedDetails = element.closest("details:not([open])");
      const modalBackdrop =
        element.tagName === "BUTTON" &&
        box.width >= window.innerWidth * 0.9 &&
        box.height >= window.innerHeight * 0.8 &&
        element.nextElementSibling?.getAttribute("role") === "dialog";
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
    const visibleInteractive = interactive.filter(baseVisible);
    const measure = (element, kind) => {
      const box = element.getBoundingClientRect();
      return {
        kind,
        tag: element.tagName.toLowerCase(),
        text: (element.getAttribute("aria-label") ||
          element.textContent ||
          "").trim().slice(0, 100),
        width: box.width,
        height: box.height,
        rect: {
          left: box.left,
          right: box.right,
          top: box.top,
          bottom: box.bottom,
        },
      };
    };
    const interactiveMeasurements = visibleInteractive.map((element) => {
      const item = measure(element, "interactive");
      const scrollContainer = element.closest(".result-view-tabs");
      const inHorizontalTabScroller =
        scrollContainer !== null &&
        ["auto", "scroll"].includes(
          getComputedStyle(scrollContainer).overflowX,
        );
      return {
        ...item,
        inHorizontalTabScroller,
        outsideViewport:
          !inHorizontalTabScroller &&
          (item.rect.right > viewportWidth + 1 ||
            item.rect.left < -1),
      };
    });
    const textCandidates = Array.from(
      document.querySelectorAll(
        "h1, h2, h3, h4, p, li, td, th, label, summary, dt, dd, " +
        "caption, strong, em",
      ),
    )
      .filter(baseVisible)
      .filter((element) =>
        Array.from(element.childNodes).some(
          (node) =>
            node.nodeType === Node.TEXT_NODE &&
            Boolean(node.textContent?.trim()),
        ),
      );
    const clippingCandidates = textCandidates.map((element) => {
      const style = getComputedStyle(element);
      return {
        tag: element.tagName.toLowerCase(),
        text: (element.textContent || "").trim().slice(0, 100),
        clientWidth: element.clientWidth,
        scrollWidth: element.scrollWidth,
        clientHeight: element.clientHeight,
        scrollHeight: element.scrollHeight,
        overflowX: style.overflowX,
        overflowY: style.overflowY,
      };
    });
    const overlapElements = Array.from(
      new Set([...visibleInteractive, ...textCandidates]),
    );
    const hasPinnedAncestor = (element) => {
      let current = element;
      while (current instanceof HTMLElement) {
        if (["sticky", "fixed"].includes(getComputedStyle(current).position)) {
          return true;
        }
        current = current.parentElement;
      }
      return false;
    };
    const overlapBox = (element) => {
      const hitArea = element.querySelector(
        '[data-network-hit-area="true"]',
      );
      return (hitArea ?? element).getBoundingClientRect();
    };

    const overlapCandidates = [];
    const seenOverlaps = new Set();
    const originalScrollY = window.scrollY;
    const originalScrollBehavior =
      document.documentElement.style.scrollBehavior;
    document.documentElement.style.scrollBehavior = "auto";
    const maximumScroll = Math.max(
      0,
      document.documentElement.scrollHeight - window.innerHeight,
    );
    const step = Math.max(320, Math.round(window.innerHeight * 0.72));
    for (let scrollY = 0; scrollY <= maximumScroll; scrollY += step) {
      window.scrollTo(0, scrollY);
      const visible = overlapElements.filter((element) => {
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
        for (
          let rightIndex = leftIndex + 1;
          rightIndex < visible.length;
          rightIndex += 1
        ) {
          const right = visible[rightIndex];
          if (left.contains(right) || right.contains(left)) {
            continue;
          }
          const leftPinned = hasPinnedAncestor(left);
          const rightPinned = hasPinnedAncestor(right);
          if (
            scrollY > 2 &&
            leftPinned !== rightPinned &&
            (leftPinned || rightPinned)
          ) {
            continue;
          }
          const leftBox = overlapBox(left);
          const rightBox = overlapBox(right);
          const width = Math.min(leftBox.right, rightBox.right) -
            Math.max(leftBox.left, rightBox.left);
          const height = Math.min(leftBox.bottom, rightBox.bottom) -
            Math.max(leftBox.top, rightBox.top);
          if (width <= 2 || height <= 2) {
            continue;
          }
          const leftIndexValue = overlapElements.indexOf(left);
          const rightIndexValue = overlapElements.indexOf(right);
          const key = `${Math.min(leftIndexValue, rightIndexValue)}:` +
            `${Math.max(leftIndexValue, rightIndexValue)}`;
          if (seenOverlaps.has(key)) {
            continue;
          }
          seenOverlaps.add(key);
          overlapCandidates.push({
            leftKind: left.matches(interactiveSelector)
              ? "interactive"
              : "text",
            rightKind: right.matches(interactiveSelector)
              ? "interactive"
              : "text",
            leftTag: left.tagName.toLowerCase(),
            rightTag: right.tagName.toLowerCase(),
            left: (left.getAttribute("aria-label") || left.textContent || "")
              .trim().slice(0, 60),
            right: (right.getAttribute("aria-label") || right.textContent || "")
              .trim().slice(0, 60),
            leftRect: {
              left: leftBox.left,
              right: leftBox.right,
              top: leftBox.top,
              bottom: leftBox.bottom,
            },
            rightRect: {
              left: rightBox.left,
              right: rightBox.right,
              top: rightBox.top,
              bottom: rightBox.bottom,
            },
          });
        }
      }
    }
    window.scrollTo(0, originalScrollY);
    document.documentElement.style.scrollBehavior = originalScrollBehavior;

    return {
      viewportWidth,
      scrollWidth: document.documentElement.scrollWidth,
      scrollHeight: document.documentElement.scrollHeight,
      interactiveCount: visibleInteractive.length,
      textCandidateCount: textCandidates.length,
      interactiveMeasurements,
      clippingCandidates,
      overlapCandidates,
    };
  });

  const undersized = raw.interactiveMeasurements
    .filter((item) => !meetsMinimumTarget(item.width, item.height))
    .map((item) => ({
      tag: item.tag,
      text: item.text,
      width: displayRounded(item.width),
      height: displayRounded(item.height),
    }));
  const outside = raw.interactiveMeasurements
    .filter((item) => item.outsideViewport)
    .map((item) => ({
      tag: item.tag,
      text: item.text,
      left: displayRounded(item.rect.left),
      right: displayRounded(item.rect.right),
    }));
  const clippedText = raw.clippingCandidates.filter(isClippedContent);
  const overlapCandidates = raw.overlapCandidates.filter((item) =>
    rectanglesOverlap(item.leftRect, item.rightRect),
  );
  assert.ok(
    raw.scrollWidth <= raw.viewportWidth + 1,
    `${label}: horizontal overflow ${raw.scrollWidth}/${raw.viewportWidth}`,
  );
  assert.deepEqual(undersized, [], `${label}: undersized controls`);
  assert.deepEqual(outside, [], `${label}: controls outside viewport`);
  assert.deepEqual(clippedText, [], `${label}: clipped text`);
  assert.deepEqual(
    overlapCandidates,
    [],
    `${label}: overlapping controls or text`,
  );
  return {
    ...raw,
    undersized,
    outside,
    clippedText,
    overlapCandidates,
  };
}

async function verifyResultTabFocus(page) {
  const tabs = page.locator('[role="tab"]');
  const tabStops = await tabs.evaluateAll((items) =>
    items.map((item) => ({
      label: (item.textContent ?? "").trim(),
      tabIndex: item.tabIndex,
    })),
  );
  assert.equal(
    tabStops.filter((item) => item.tabIndex === 0).length,
    1,
  );
  const selected = page.locator('[role="tab"][aria-selected="true"]');
  await selected.focus();
  await page.keyboard.press("ArrowRight");
  const focusedAfterArrow = await page.evaluate(
    () => (document.activeElement?.textContent ?? "").trim(),
  );
  const selectedAfterArrow = (
    await page.locator('[role="tab"][aria-selected="true"]').innerText()
  ).trim();
  assert.equal(focusedAfterArrow, selectedAfterArrow);
  await page.keyboard.press("Home");
  assert.equal(
    await page.getByRole("tab", { name: "概览", exact: true })
      .getAttribute("aria-selected"),
    "true",
  );
}

async function verifyKeyboardOrder(page, label) {
  const positiveTabIndex = await page.evaluate(() =>
    Array.from(document.querySelectorAll("[tabindex]"))
      .filter((element) => {
        const style = getComputedStyle(element);
        const box = element.getBoundingClientRect();
        return (
          Number(element.getAttribute("tabindex")) > 0 &&
          style.display !== "none" &&
          style.visibility !== "hidden" &&
          box.width > 1 &&
          box.height > 1
        );
      })
      .map((element) => ({
        tag: element.tagName.toLowerCase(),
        label:
          element.getAttribute("aria-label") ??
          element.textContent?.trim().slice(0, 80) ??
          "",
        tabIndex: element.getAttribute("tabindex"),
      })),
  );
  assert.deepEqual(positiveTabIndex, [], `${label}: positive tabindex`);

  await page.evaluate(() => {
    document.activeElement?.blur();
    document.body.tabIndex = -1;
    document.body.focus();
    window.scrollTo(0, 0);
  });
  const sequence = [];
  const seen = new Set();
  try {
    for (let index = 0; index < 80; index += 1) {
      await page.keyboard.press("Tab");
      const item = await page.evaluate(() => {
        const active = document.activeElement;
        if (!(active instanceof HTMLElement) || active === document.body) {
          return null;
        }
        const all = Array.from(document.querySelectorAll("*"));
        const visualProxy = active.matches(
          "input[type='checkbox'], input[type='radio']",
        )
          ? active.closest("label")
          : null;
        const visualElement = visualProxy ?? active;
        const visualStyle = getComputedStyle(visualElement);
        const box = visualElement.getBoundingClientRect();
        return {
          domIndex: all.indexOf(active),
          tag: active.tagName.toLowerCase(),
          label: (
            active.getAttribute("aria-label") ??
            active.textContent ??
            ""
          ).trim().slice(0, 100),
          tabIndex: active.tabIndex,
          hiddenOrInert:
            visualStyle.display === "none" ||
            visualStyle.visibility === "hidden" ||
            Number(visualStyle.opacity) === 0 ||
            box.width <= 1 ||
            box.height <= 1 ||
            Boolean(active.closest("[inert]")),
        };
      });
      if (!item) {
        break;
      }
      const key = `${item.domIndex}:${item.tag}:${item.label}`;
      if (seen.has(key)) {
        break;
      }
      seen.add(key);
      assert.equal(
        item.hiddenOrInert,
        false,
        `${label}: focus reached hidden/inert ${item.tag}: ${item.label}`,
      );
      assert.ok(
        item.tabIndex >= 0,
        `${label}: focus reached tabindex=${item.tabIndex}`,
      );
      sequence.push(item);
    }
  } finally {
    await page.evaluate(() => {
      document.body.removeAttribute("tabindex");
      document.activeElement?.blur();
      window.scrollTo(0, 0);
    });
  }
  assert.ok(
    sequence.length >= 4,
    `${label}: keyboard sequence did not reach content`,
  );
  assert.equal(
    isStrictDomOrder(sequence.map((item) => item.domIndex)),
    true,
    `${label}: keyboard order diverged from DOM order: ${
      sequence.map((item) => item.label).join(" -> ")
    }`,
  );
  return {
    status: "passed",
    stopCount: sequence.length,
    first: sequence[0]?.label ?? null,
    last: sequence.at(-1)?.label ?? null,
  };
}

async function verifyPaperDrawer(page, viewportId) {
  await selectView(page, VIEWS.find((view) => view.id === "papers"));
  const trigger = page.getByRole("button", {
    name: /Observability for resilient service security/,
  }).first();
  await trigger.click();
  const dialog = page.locator(
    '[role="dialog"][aria-labelledby="paper-detail-title"]',
  );
  await dialog.waitFor();
  const close = dialog.getByRole("button", {
    name: "关闭论文详情",
    exact: true,
  });
  await page.waitForFunction(
    () => document.activeElement?.getAttribute("aria-label") === "关闭论文详情",
  );
  assert.equal(
    await page.locator("#root").evaluate((element) => element.inert),
    true,
  );
  assert.equal(
    await page.evaluate(() => document.body.style.overflow),
    "hidden",
  );
  const layout = await checkPageLayout(
    page,
    `${viewportId}-paper-detail`,
  );
  await capture(
    page,
    `${viewportId}-paper-detail.png`,
    false,
  );
  await close.focus();
  await page.keyboard.press("Shift+Tab");
  assert.equal(
    await page.evaluate(() =>
      Boolean(document.activeElement?.closest('[role="dialog"]')),
    ),
    true,
  );
  await page.keyboard.press("Tab");
  assert.equal(
    await page.evaluate(
      () => document.activeElement?.getAttribute("aria-label"),
    ),
    "关闭论文详情",
  );
  await page.keyboard.press("Escape");
  await dialog.waitFor({ state: "hidden" });
  assert.equal(
    await trigger.evaluate((element) => element === document.activeElement),
    true,
  );
  return {
    status: "passed",
    pageScrollWidth: layout.scrollWidth,
    viewportWidth: layout.viewportWidth,
    focusLoop: true,
    focusRestored: true,
  };
}

async function verifyTodoPanel(page, viewportId) {
  await page
    .locator('button[aria-label="打开方向待办"]:visible')
    .first()
    .click();
  const dialog = page.getByRole("dialog", { name: "方向待办" });
  await dialog.waitFor();
  await dialog.getByRole("link", {
    name: "打开原分析",
    exact: true,
  }).first().waitFor();
  await dialog.getByRole("searchbox", { name: "搜索待办" }).waitFor();
  await dialog.getByRole("combobox", { name: "待办排序" }).waitFor();
  await dialog.getByRole("button", {
    name: "导出 Markdown",
    exact: true,
  }).waitFor();
  const layout = await checkPageLayout(
    page,
    `${viewportId}-direction-todo`,
  );
  const bounds = await dialog.evaluate((element) => {
    const box = element.getBoundingClientRect();
    return {
      left: box.left,
      right: box.right,
      width: box.width,
      viewportWidth: document.documentElement.clientWidth,
    };
  });
  assert.ok(bounds.left >= -1);
  assert.ok(bounds.right <= bounds.viewportWidth + 1);
  assert.equal(
    await page.locator("#root").evaluate((element) => element.inert),
    true,
  );
  assert.equal(
    await page.evaluate(() => document.body.style.overflow),
    "hidden",
  );
  await capture(
    page,
    `${viewportId}-direction-todo.png`,
    false,
  );
  await page.keyboard.press("Escape");
  await dialog.waitFor({ state: "hidden" });
  assert.equal(
    await page.locator("#root").evaluate((element) => element.inert),
    false,
  );
  return {
    status: "passed",
    pageScrollWidth: layout.scrollWidth,
    viewportWidth: layout.viewportWidth,
    dialogLeft: bounds.left,
    dialogRight: bounds.right,
    searchable: true,
    sortable: true,
    exportVisible: true,
  };
}

async function capture(page, filename, fullPage) {
  assert.equal(
    report.screenshots.some((entry) => entry.filename === filename),
    false,
    `duplicate screenshot filename: ${filename}`,
  );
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
