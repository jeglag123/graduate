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
  process.env.WENMAI_A2_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "14",
    "01a27318-297f-7fe2-83e8-509b0c1ae89c",
    "a2",
  );
const STORAGE_KEY = "wenmai.direction-todos.v2";
const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  health: null,
  demoJobId: null,
  checks: [],
  screenshots: [],
  consoleErrors: [],
  expectedConsoleErrors: [],
};

async function main() {
  report.health = await fetchJson("/api/health");
  assert.deepEqual(report.health, {
    status: "ok",
    service: "wenmai-api",
    version: "batch-32",
    runtime: "production",
  });
  await mkdir(OUTPUT_DIR, { recursive: true });

  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  await context
    .grantPermissions(["clipboard-read", "clipboard-write"], {
      origin: BASE_URL,
    })
    .catch(() => {});
  const page = await context.newPage();
  page.on("console", (message) => {
    if (message.type() === "error") {
      const location = message.location();
      const expectedMissingJob =
        location.url.includes(
          `/api/jobs/${"f".repeat(32)}/result`,
        ) && message.text().includes("404");
      if (expectedMissingJob) {
        report.expectedConsoleErrors.push({
          text: message.text(),
          url: location.url,
        });
      } else {
        report.consoleErrors.push(message.text());
      }
    }
  });
  page.on("pageerror", (error) => {
    report.consoleErrors.push(error.message);
  });

  try {
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.getByRole("heading", { name: "检索研究方向" }).waitFor();
    await page.getByRole("button", { name: "打开离线演示" }).click();
    await page.waitForFunction(
      () =>
        /^[a-f0-9]{32}$/.test(
          new URL(window.location.href).searchParams.get("job") ?? "",
        ),
    );
    report.demoJobId = jobIdFromUrl(page.url());
    await waitForDemoResult(page);
    await page.getByRole("tab", { name: "选题", exact: true }).click();
    await page.getByText("方向发现", { exact: true }).waitFor();

    const cards = page.locator("[data-direction-type] article");
    await cards.nth(1).waitFor();
    const firstTitle = await cards.nth(0).locator("h3").first().innerText();
    const secondTitle = await cards.nth(1).locator("h3").first().innerText();
    await cards
      .nth(0)
      .getByRole("button", { name: "加入待办", exact: true })
      .click();
    await cards
      .nth(1)
      .getByRole("button", { name: "加入待办", exact: true })
      .click();
    await openTodoPanel(page);
    let dialog = page.getByRole("dialog", { name: "方向待办" });
    await dialog.getByText(firstTitle, { exact: true }).waitFor();
    await dialog.getByText(secondTitle, { exact: true }).waitFor();
    await waitForTodoAvailability(dialog);

    const lock = await page.evaluate(() => ({
      bodyOverflow: document.body.style.overflow,
      rootInert: document.getElementById("root")?.inert ?? false,
      pageScrollWidth: document.documentElement.scrollWidth,
      viewportWidth: document.documentElement.clientWidth,
    }));
    assert.equal(lock.bodyOverflow, "hidden");
    assert.equal(lock.rootInert, true);
    assert.ok(lock.pageScrollWidth <= lock.viewportWidth + 1);
    report.checks.push({
      name: "open-and-lock-background",
      status: "passed",
      ...lock,
    });
    await capture(page, "1440x900-a2-todo-panel.png", false);

    const search = dialog.getByRole("searchbox", {
      name: "搜索待办",
    });
    await search.fill(firstTitle);
    await dialog.locator("[data-todo-item]").first().waitFor();
    assert.equal(await dialog.locator("[data-todo-item]").count(), 1);
    await search.fill("不存在的待办关键词");
    await dialog.getByText("没有匹配的待办", { exact: true }).waitFor();
    await dialog
      .getByRole("button", { name: "清除搜索", exact: true })
      .click();
    assert.equal(await dialog.locator("[data-todo-item]").count(), 2);

    const firstItem = todoItemByTitle(dialog, firstTitle);
    await firstItem
      .getByRole("combobox", { name: `待办状态：${firstTitle}` })
      .selectOption("reading");
    await page.waitForFunction(
      ({ key, title }) => {
        const state = JSON.parse(
          window.localStorage.getItem(key) ?? "{}",
        );
        return state.todos?.some(
          (todo) => todo.title === title && todo.status === "reading",
        );
      },
      { key: STORAGE_KEY, title: firstTitle },
    );
    await dialog
      .getByRole("combobox", { name: "待办排序" })
      .selectOption("status");
    assert.deepEqual(
      await dialog
        .locator("[data-todo-item]")
        .evaluateAll((items) =>
          items.map((item) => item.getAttribute("data-todo-status")),
        ),
      ["unread", "reading"],
    );
    report.checks.push({
      name: "search-status-sort",
      status: "passed",
      statuses: ["unread", "reading"],
    });

    const keyboardItems = dialog.locator("[data-todo-item]");
    await keyboardItems.nth(0).focus();
    const firstFocusedId = await page.evaluate(
      () =>
        document.activeElement?.getAttribute("data-todo-item") ?? null,
    );
    await page.keyboard.press("ArrowDown");
    const secondFocusedId = await page.evaluate(
      () =>
        document.activeElement?.getAttribute("data-todo-item") ?? null,
    );
    assert.ok(firstFocusedId);
    assert.ok(secondFocusedId);
    assert.notEqual(secondFocusedId, firstFocusedId);
    await page.keyboard.press("Enter");
    await page.getByRole("tab", { name: "论文", exact: true }).waitFor();
    assert.equal(
      await page
        .getByRole("tab", { name: "论文", exact: true })
        .getAttribute("aria-selected"),
      "true",
    );
    report.checks.push({
      name: "keyboard-item-navigation-and-activation",
      status: "passed",
      firstFocusedId,
      secondFocusedId,
    });

    await openTodoPanel(page);
    dialog = page.getByRole("dialog", { name: "方向待办" });
    await waitForTodoAvailability(dialog);
    const removeSecond = dialog.getByRole("button", {
      name: `移除待办：${secondTitle}`,
      exact: true,
    });
    await removeSecond.click();
    await dialog.getByRole("button", { name: "撤销移除" }).waitFor();
    await assertNoUndersizedTargets(dialog, "undo-bar");
    assert.equal(await dialog.locator("[data-todo-item]").count(), 1);
    await dialog.getByRole("button", { name: "撤销移除" }).click();
    await dialog.getByText(secondTitle, { exact: true }).waitFor();
    assert.equal(await dialog.locator("[data-todo-item]").count(), 2);
    report.checks.push({
      name: "remove-and-undo",
      status: "passed",
    });

    const [download] = await Promise.all([
      page.waitForEvent("download"),
      dialog
        .getByRole("button", { name: "导出 Markdown", exact: true })
        .click(),
    ]);
    const downloadPath = await download.path();
    assert.ok(downloadPath);
    const markdown = await readFile(downloadPath, "utf8");
    assert.match(markdown, /^# 方向待办/m);
    assert.match(markdown, new RegExp(escapeRegExp(firstTitle)));
    assert.match(markdown, new RegExp(escapeRegExp(secondTitle)));
    assert.match(markdown, /- 状态：在读/);
    report.checks.push({
      name: "markdown-export",
      status: "passed",
      filename: download.suggestedFilename(),
      bytes: Buffer.byteLength(markdown, "utf8"),
    });

    await page.reload({ waitUntil: "networkidle" });
    await waitForDemoResult(page);
    await openTodoPanel(page);
    dialog = page.getByRole("dialog", { name: "方向待办" });
    await waitForTodoAvailability(dialog);
    assert.equal(
      await todoItemByTitle(dialog, firstTitle)
        .getByRole("combobox", { name: `待办状态：${firstTitle}` })
        .inputValue(),
      "reading",
    );
    report.checks.push({
      name: "refresh-persistence",
      status: "passed",
    });

    await page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    await page.evaluate(() => {
      window.__a2OriginalFetch = window.fetch;
      window.fetch = (input, init) =>
        String(input).includes("/result")
          ? Promise.reject(new TypeError("offline"))
          : window.__a2OriginalFetch(input, init);
    });
    await openTodoPanel(page);
    dialog = page.getByRole("dialog", { name: "方向待办" });
    await dialog
      .getByText("暂时无法校验原分析", { exact: true })
      .first()
      .waitFor();
    assert.ok(
      await dialog
        .getByRole("button", { name: "重新校验", exact: true })
        .first()
        .isVisible(),
    );
    await assertNoUndersizedTargets(dialog, "offline-retry");
    await page.evaluate(() => {
      window.fetch = window.__a2OriginalFetch;
      delete window.__a2OriginalFetch;
    });
    await dialog
      .getByRole("button", { name: "重新校验", exact: true })
      .first()
      .click();
    await waitForTodoAvailability(dialog);
    await page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    report.checks.push({
      name: "offline-fallback-and-retry",
      status: "passed",
    });

    const staleTitle = "已过期分析待办";
    await page.evaluate(
      ({ key, title }) => {
        const state = JSON.parse(
          window.localStorage.getItem(key) ?? "{}",
        );
        const staleJobId = "f".repeat(32);
        const source = state.todos[0];
        state.todos.push({
          ...source,
          id: `${staleJobId}:${source.directionId}`,
          jobId: staleJobId,
          title,
          addedAt: new Date().toISOString(),
        });
        window.localStorage.setItem(key, JSON.stringify(state));
      },
      { key: STORAGE_KEY, title: staleTitle },
    );
    await page.reload({ waitUntil: "networkidle" });
    await waitForDemoResult(page);
    await openTodoPanel(page);
    dialog = page.getByRole("dialog", { name: "方向待办" });
    const staleItem = todoItemByTitle(dialog, staleTitle);
    await staleItem
      .getByText("原分析已失效", { exact: true })
      .waitFor();
    assert.equal(
      await staleItem.getByText("打开原分析", { exact: true }).count(),
      0,
    );
    assert.equal(
      await staleItem.getByText("查看论文范围", { exact: true }).count(),
      0,
    );
    assert.equal(
      await staleItem
        .getByRole("button", { name: "复制关键词", exact: true })
        .count(),
      1,
    );
    await staleItem
      .getByRole("button", { name: "复制关键词", exact: true })
      .click();
    await staleItem
      .getByText("关键词已复制", { exact: true })
      .waitFor();
    report.checks.push({
      name: "expired-job-card",
      status: "passed",
      staleJobId: "f".repeat(32),
    });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(150);
    const mobileLayout = await page.evaluate(() => {
      const dialogElement = document.querySelector('[role="dialog"]');
      const box = dialogElement?.getBoundingClientRect();
      const initialScrollY = window.scrollY;
      window.scrollBy(0, 240);
      return {
        viewportWidth: document.documentElement.clientWidth,
        pageScrollWidth: document.documentElement.scrollWidth,
        dialogLeft: box?.left ?? null,
        dialogRight: box?.right ?? null,
        dialogHeight: box?.height ?? null,
        bodyOverflow: document.body.style.overflow,
        paddingBottom: dialogElement
          ? getComputedStyle(dialogElement).paddingBottom
          : null,
        safeAreaClass:
          dialogElement?.className.includes(
            "safe-area-inset-bottom",
          ) ?? false,
        initialScrollY,
        scrollYAfterWheel: window.scrollY,
      };
    });
    assert.ok(
      mobileLayout.pageScrollWidth <= mobileLayout.viewportWidth + 1,
    );
    assert.ok(
      mobileLayout.dialogLeft >= -1 &&
        mobileLayout.dialogRight <= mobileLayout.viewportWidth + 1,
    );
    assert.equal(mobileLayout.bodyOverflow, "hidden");
    assert.equal(
      mobileLayout.scrollYAfterWheel,
      mobileLayout.initialScrollY,
    );
    assert.ok(mobileLayout.paddingBottom !== null);
    assert.equal(mobileLayout.safeAreaClass, true);
    await capture(page, "390x844-a2-todo-invalid.png", false);

    const closeButton = dialog.getByRole("button", {
      name: "关闭方向待办",
      exact: true,
    });
    await closeButton.focus();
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
      "关闭方向待办",
    );
    await page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    await page.waitForFunction(
      () =>
        document.activeElement
          ?.getAttribute("aria-label")
          ?.includes("打开方向待办") ?? false,
    );
    assert.match(
      (await page.evaluate(
        () => document.activeElement?.getAttribute("aria-label") ?? "",
      )) ?? "",
      /打开方向待办/,
    );
    report.checks.push({
      name: "mobile-safe-area-scroll-lock-and-focus",
      status: "passed",
      ...mobileLayout,
    });

    await openTodoPanel(page);
    dialog = page.getByRole("dialog", { name: "方向待办" });
    await dialog.getByText(staleTitle, { exact: true }).waitFor();
    await dialog
      .getByRole("button", { name: "清空待办", exact: true })
      .click();
    await dialog.getByText(/确认清空 \d+ 项待办/).waitFor();
    await assertNoUndersizedTargets(dialog, "clear-confirmation");
    await dialog
      .getByRole("button", { name: "取消", exact: true })
      .click();
    assert.ok((await dialog.locator("[data-todo-item]").count()) > 0);
    await dialog
      .getByRole("button", { name: "清空待办", exact: true })
      .click();
    await dialog
      .getByRole("button", { name: "确认清空", exact: true })
      .click();
    await dialog
      .getByText("还没有候选事项", { exact: true })
      .waitFor();
    await capture(page, "390x844-a2-todo-empty.png", false);
    assert.equal(
      await page.evaluate(
        (key) => window.localStorage.getItem(key),
        STORAGE_KEY,
      ),
      null,
    );
    await page
      .getByRole("button", { name: "前往方向页", exact: true })
      .click();
    await dialog.waitFor({ state: "hidden" });
    assert.equal(
      await page
        .getByRole("tab", { name: "选题", exact: true })
        .getAttribute("aria-selected"),
      "true",
    );
    await page
      .getByText("方向发现", { exact: true })
      .waitFor();
    report.checks.push({
      name: "clear-confirmation-and-empty-routing",
      status: "passed",
    });

    assert.deepEqual(report.consoleErrors, []);
    report.completedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "a2-todo-report.json"),
      JSON.stringify(report, null, 2),
      "utf8",
    );
    console.log(
      `A2 todo acceptance passed: ${report.screenshots.length} screenshots`,
    );
  } finally {
    await context.close();
    await browser.close();
  }
}

async function openTodoPanel(page) {
  await page
    .locator('button[aria-label="打开方向待办"]:visible')
    .first()
    .click();
  await page.getByRole("dialog", { name: "方向待办" }).waitFor();
}

async function waitForTodoAvailability(dialog) {
  await dialog
    .getByRole("link", { name: "打开原分析", exact: true })
    .first()
    .waitFor();
}

async function assertNoUndersizedTargets(dialog, label) {
  const undersized = await dialog
    .locator("button, a[href], input, select, textarea")
    .evaluateAll((elements) =>
      elements
        .map((element) => {
          const box = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          if (
            box.width <= 1 ||
            box.height <= 1 ||
            style.display === "none" ||
            style.visibility === "hidden"
          ) {
            return null;
          }
          if (box.width >= 40 && box.height >= 40) {
            return null;
          }
          return {
            text: element.textContent?.trim().slice(0, 40) ?? "",
            label: element.getAttribute("aria-label"),
            width: box.width,
            height: box.height,
          };
        })
        .filter(Boolean),
    );
  assert.deepEqual(undersized, [], `${label} has undersized targets`);
}

function todoItemByTitle(dialog, title) {
  return dialog
    .locator("[data-todo-item]")
    .filter({ hasText: title })
    .first();
}

async function waitForDemoResult(page) {
  await page.getByRole("tab", {
    name: "概览",
    exact: true,
  }).waitFor();
  await page.getByText("检索完成", { exact: true }).waitFor();
}

async function capture(page, filename, fullPage) {
  const filePath = path.join(OUTPUT_DIR, filename);
  await page.screenshot({ path: filePath, fullPage });
  const fileStat = await stat(filePath);
  assert.ok(fileStat.size > 5_000, `${filename} is unexpectedly small`);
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

function jobIdFromUrl(value) {
  const jobId = new URL(value).searchParams.get("job");
  assert.match(jobId ?? "", /^[a-f0-9]{32}$/);
  return jobId;
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

await main();
