import assert from "node:assert/strict";
import { mkdir, readFile, stat, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { chromium } from "playwright-core";

import {
  displayRounded,
  isStrictDomOrder,
  meetsMinimumTarget,
} from "./acceptanceChecks.mjs";


const BASE_URL = (
  process.env.WENMAI_PRODUCTION_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_A6_OUTPUT ??
  path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    "..",
    "..",
    ".tmp",
    "a6-mobile-acceptance",
  );

const report = {
  baseUrl: BASE_URL,
  startedAt: new Date().toISOString(),
  health: null,
  capabilities: null,
  checks: {},
  screenshots: [],
  consoleErrors: [],
  expectedConsoleErrors: [],
};

const supplementalDiagnosticViewports = [
  {
    viewportId: "1280x800",
    width: 1280,
    height: 800,
    hasTouch: false,
    deviceScaleFactor: 1,
  },
  {
    viewportId: "1160x800",
    width: 1160,
    height: 800,
    hasTouch: false,
    deviceScaleFactor: 1,
  },
  {
    viewportId: "1024x768",
    width: 1024,
    height: 768,
    hasTouch: false,
    deviceScaleFactor: 1,
  },
  {
    viewportId: "768x1024",
    width: 768,
    height: 1024,
    hasTouch: true,
    deviceScaleFactor: 2,
  },
];


async function main() {
  report.health = await fetchJson("/api/health");
  assert.deepEqual(report.health, {
    status: "ok",
    service: "wenmai-api",
    version: "batch-32",
    runtime: "production",
  });
  report.capabilities = await fetchJson("/api/capabilities");
  assert.deepEqual(report.capabilities.source_capabilities, {
    crossref: true,
    openalex: true,
    arxiv: true,
  });
  await mkdir(OUTPUT_DIR, { recursive: true });

  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  try {
    const desktopContext = await browser.newContext({
      viewport: { width: 1440, height: 900 },
    });
    const desktopPage = await desktopContext.newPage();
    watchPageErrors(desktopPage);
    await desktopPage.goto(BASE_URL, {
      waitUntil: "networkidle",
    });
    await desktopPage.getByRole("heading", {
      name: "检索研究方向",
    }).waitFor();
    const desktopMobileEntry = desktopPage
      .locator('a[aria-label="打开移动端自检"]:visible')
      .first();
    await desktopMobileEntry.waitFor();
    await desktopMobileEntry.click();
    await desktopPage.getByRole("heading", {
      name: "移动端自检",
    }).waitFor();
    report.checks.desktop = await verifyDiagnosticsPage(
      desktopPage,
      {
        viewportId: "1440x900",
        hasTouch: false,
        deviceScaleFactor: 1,
        captureName: "a6-1440-mobile-diagnostics.png",
      },
    );
    await desktopContext.close();

    const mobileContext = await browser.newContext({
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
      deviceScaleFactor: 2,
    });
    const mobilePage = await mobileContext.newPage();
    watchPageErrors(mobilePage);
    await mobilePage.goto(BASE_URL, {
      waitUntil: "networkidle",
    });
    await mobilePage.getByRole("heading", {
      name: "检索研究方向",
    }).waitFor();
    const mobileEntry = mobilePage
      .locator('a[aria-label="打开移动端自检"]:visible')
      .first();
    await mobileEntry.waitFor();
    const navigationLayout = await mobileEntry.evaluate((element) => {
      const box = element.getBoundingClientRect();
      return {
        width: box.width,
        height: box.height,
        pageScrollWidth: document.documentElement.scrollWidth,
        viewportWidth: document.documentElement.clientWidth,
      };
    });
    assert.ok(
      meetsMinimumTarget(
        navigationLayout.width,
        navigationLayout.height,
      ),
    );
    assert.ok(
      navigationLayout.pageScrollWidth <= navigationLayout.viewportWidth + 1,
    );
    await mobileEntry.click();
    await mobilePage.getByRole("heading", {
      name: "移动端自检",
    }).waitFor();
    report.checks.navigation = {
      status: "passed",
      desktopEntryVisible: true,
      mobileEntryVisible: true,
      mobileEntry: {
        ...navigationLayout,
        width: displayRounded(navigationLayout.width),
        height: displayRounded(navigationLayout.height),
      },
    };
    report.checks.mobile = await verifyDiagnosticsPage(
      mobilePage,
      {
        viewportId: "390x844",
        hasTouch: true,
        deviceScaleFactor: 2,
        captureName: "a6-390-mobile-diagnostics.png",
      },
    );
    await mobileContext.close();

    report.checks.supplementalDiagnosticViewports = [];
    for (const viewport of supplementalDiagnosticViewports) {
      const context = await browser.newContext({
        viewport: {
          width: viewport.width,
          height: viewport.height,
        },
        isMobile: viewport.hasTouch,
        hasTouch: viewport.hasTouch,
        deviceScaleFactor: viewport.deviceScaleFactor,
      });
      const page = await context.newPage();
      watchPageErrors(page);
      await page.goto(`${BASE_URL}/mobile`, {
        waitUntil: "networkidle",
      });
      report.checks.supplementalDiagnosticViewports.push(
        await verifyDiagnosticsPage(page, {
          viewportId: viewport.viewportId,
          hasTouch: viewport.hasTouch,
          deviceScaleFactor: viewport.deviceScaleFactor,
          captureName:
            `a6-${viewport.viewportId}-mobile-diagnostics.png`,
        }),
      );
      await context.close();
    }
    assert.deepEqual(
      [
        report.checks.desktop.viewport,
        ...report.checks.supplementalDiagnosticViewports.map(
          (entry) => entry.viewport,
        ),
        report.checks.mobile.viewport,
      ],
      [
        "1440x900",
        "1280x800",
        "1160x800",
        "1024x768",
        "768x1024",
        "390x844",
      ],
    );

    const recoveryContext = await browser.newContext({
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
      deviceScaleFactor: 2,
    });
    const recoveryPage = await recoveryContext.newPage();
    watchPageErrors(recoveryPage, { allowExpected503: true });
    report.checks.failureRecovery = await verifyFailureAndRecovery(
      recoveryPage,
    );
    await recoveryContext.close();

    assert.deepEqual(report.consoleErrors, []);
    assert.deepEqual(
      report.expectedConsoleErrors
        .map((entry) => new URL(entry.url).pathname)
        .sort(),
      ["/api/capabilities", "/api/health"],
    );
    report.completedAt = new Date().toISOString();
    await writeFile(
      path.join(OUTPUT_DIR, "a6-mobile-report.json"),
      JSON.stringify(report, null, 2),
      "utf8",
    );
    console.log(
      `A6 mobile acceptance passed: ${report.screenshots.length} screenshots`,
    );
  } finally {
    await browser.close();
  }
}


async function verifyDiagnosticsPage(page, expected) {
  await page.getByRole("heading", { name: "移动端自检" }).waitFor();
  await page.getByText("wenmai-api", { exact: true }).waitFor();
  await page.getByText("production", { exact: true }).waitFor();
  await page.getByText("batch-32", { exact: true }).waitFor();
  await page.locator("[data-source-capability]").first().waitFor();
  assert.equal(
    await page.locator("[data-source-capability]").count(),
    3,
  );
  assert.deepEqual(
    await page.locator("[data-source-capability]").evaluateAll((rows) =>
      rows.map((row) => ({
        source: row.getAttribute("data-source-capability"),
        available: row.getAttribute("data-available"),
      })),
    ),
    [
      { source: "crossref", available: "true" },
      { source: "openalex", available: "true" },
      { source: "arxiv", available: "true" },
    ],
  );
  await page.getByText(/HTTP Date header/).waitFor();
  await page.locator('[data-touch-target-result="pass"]').waitFor();
  await page.keyboard.press("Tab");
  assert.equal(
    await page.evaluate(() => (document.activeElement?.textContent ?? "").trim()),
    "跳到主要内容",
  );
  await page.keyboard.press("Enter");
  assert.equal(
    await page.evaluate(() => document.activeElement?.id),
    "mobile-main",
  );
  const keyboardOrder = await verifyKeyboardOrder(page);
  const viewportText = await page
    .locator('[data-diagnostic="viewport"]')
    .innerText();
  const [width, height] = expected.viewportId.split("x").map(Number);
  assert.match(viewportText, new RegExp(`${width} × ${height}px`));
  assert.match(
    viewportText,
    expected.hasTouch ? /是（检测到触点）/ : /否/,
  );
  assert.match(
    viewportText,
    new RegExp(
      expected.deviceScaleFactor.toFixed(0) ===
        expected.deviceScaleFactor.toString()
        ? expected.deviceScaleFactor.toString()
        : expected.deviceScaleFactor.toFixed(2),
    ),
  );
  await assertNoSensitiveText(page);
  const layout = await inspectLayout(page);
  assert.ok(
    layout.scrollWidth <= layout.viewportWidth + 1,
    `${expected.viewportId}: horizontal overflow`,
  );
  assert.ok(layout.markedTargets >= 4);
  assert.deepEqual(layout.undersizedMarkedTargets, []);
  assert.deepEqual(layout.undersizedAllTargets, []);
  assert.deepEqual(layout.unnamedTargets, []);
  assert.equal(layout.h1Count, 1);
  await capture(
    page,
    expected.captureName,
    false,
  );
  return {
    status: "passed",
    viewport: expected.viewportId,
    pageScrollWidth: layout.scrollWidth,
    viewportWidth: layout.viewportWidth,
    markedTargets: layout.markedTargets,
    minimumTarget: layout.minimumTarget,
    touchTargetCheck: "pass",
    timeDifferenceVisible: true,
    keyboardOrder,
  };
}


async function verifyFailureAndRecovery(page) {
  let healthAttempts = 0;
  let capabilityAttempts = 0;
  await page.route("**/api/health", async (route) => {
    healthAttempts += 1;
    if (healthAttempts === 1) {
      await delay(500);
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({
          detail: { code: "unavailable", message: "健康服务暂时不可用" },
        }),
      });
      return;
    }
    await route.continue();
  });
  await page.route("**/api/capabilities", async (route) => {
    capabilityAttempts += 1;
    if (capabilityAttempts === 1) {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({
          detail: { code: "unavailable", message: "能力服务暂时不可用" },
        }),
      });
      return;
    }
    await route.continue();
  });

  await page.goto(`${BASE_URL}/mobile`, {
    waitUntil: "domcontentloaded",
  });
  await page.getByRole("heading", { name: "移动端自检" }).waitFor();
  await page.getByText("正在读取健康接口…", { exact: true }).waitFor();
  await page.getByText("健康接口不可用", { exact: true }).waitFor();
  await page.getByText("三源能力暂不可用", { exact: true }).waitFor();
  assert.ok((await page.getByRole("alert").count()) >= 2);
  await page.locator('[data-diagnostic="viewport"]').waitFor();
  assert.ok(
    (await page.getByRole("button", { name: "重新检查" }).count()) >= 1,
  );
  await assertNoSensitiveText(page);
  await capture(page, "a6-390-health-error.png", false);

  await page.getByRole("button", { name: "重新检查" }).first().click();
  await page.getByText("服务已连接", { exact: true }).waitFor();
  await page.getByText("wenmai-api", { exact: true }).waitFor();
  await page.locator('[data-source-capability="arxiv"]').waitFor();
  assert.equal(
    await page
      .locator('[data-source-capability="arxiv"]')
      .getAttribute("data-available"),
    "true",
  );
  await page.locator('[data-touch-target-result="pass"]').waitFor();
  const layout = await inspectLayout(page);
  assert.ok(layout.scrollWidth <= layout.viewportWidth + 1);
  await capture(page, "a6-390-recovered.png", false);
  return {
    status: "passed",
    loadingVisible: true,
    healthFailureVisible: true,
    capabilityFailureVisible: true,
    recovered: true,
    healthAttempts,
    capabilityAttempts,
    pageScrollWidth: layout.scrollWidth,
  };
}


async function inspectLayout(page) {
  const raw = await page.evaluate(() => {
    const visible = (element) => {
      const box = element.getBoundingClientRect();
      const style = getComputedStyle(element);
      return (
        style.display !== "none" &&
        style.visibility !== "hidden" &&
        Number(style.opacity) !== 0 &&
        box.width > 1 &&
        box.height > 1
      );
    };
    const measure = (element) => {
      const box = element.getBoundingClientRect();
      return {
        label:
          element.getAttribute("aria-label") ??
          element.textContent?.trim() ??
          element.tagName.toLowerCase(),
        width: box.width,
        height: box.height,
      };
    };
    const marked = Array.from(
      document.querySelectorAll("[data-mobile-touch-target]"),
    )
      .filter(visible)
      .map(measure);
    const all = Array.from(
      document.querySelectorAll("button, a[href]"),
    )
      .filter(visible)
      .map(measure);
    const unnamedTargets = Array.from(
      document.querySelectorAll("button, a[href]"),
    )
      .filter(visible)
      .filter(
        (element) =>
          !(element.getAttribute("aria-label") ?? "").trim() &&
          !(element.textContent ?? "").trim(),
      )
      .map((element) => element.tagName.toLowerCase());
    return {
      viewportWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
      h1Count: document.querySelectorAll("h1").length,
      markedTargets: marked.length,
      marked,
      all,
      unnamedTargets,
    };
  });
  const undersizedMarkedTargets = raw.marked.filter(
    (item) => !meetsMinimumTarget(item.width, item.height),
  );
  const undersizedAllTargets = raw.all.filter(
    (item) => !meetsMinimumTarget(item.width, item.height),
  );
  return {
    ...raw,
    undersizedMarkedTargets,
    undersizedAllTargets,
    minimumTarget: raw.all.length
      ? {
          width: displayRounded(
            Math.min(...raw.all.map((item) => item.width)),
            1,
          ),
          height: displayRounded(
            Math.min(...raw.all.map((item) => item.height)),
            1,
          ),
        }
      : null,
  };
}


async function verifyKeyboardOrder(page) {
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
  assert.deepEqual(positiveTabIndex, []);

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
        const style = getComputedStyle(visualElement);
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
          hidden:
            style.display === "none" ||
            style.visibility === "hidden" ||
            Number(style.opacity) === 0 ||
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
        item.hidden,
        false,
        `keyboard focus reached a hidden or inert ${item.tag}: ${item.label}`,
      );
      assert.ok(
        item.tabIndex >= 0,
        `keyboard focus reached tabindex=${item.tabIndex}: ${item.label}`,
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
  assert.ok(sequence.length >= 4, "keyboard order did not reach content");
  assert.equal(
    isStrictDomOrder(sequence.map((item) => item.domIndex)),
    true,
    `keyboard order followed a non-DOM sequence: ${
      sequence.map((item) => item.label).join(" -> ")
    }`,
  );
  return {
    stopCount: sequence.length,
    first: sequence[0]?.label ?? null,
    last: sequence.at(-1)?.label ?? null,
  };
}


async function assertNoSensitiveText(page) {
  const text = await page.locator("body").innerText();
  assert.doesNotMatch(text, /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i);
  assert.doesNotMatch(text, /OPENALEX_MAILTO\s*=/i);
  assert.doesNotMatch(text, /api[_ -]?key\s*[:=]/i);
  assert.doesNotMatch(text, /sk-[a-z0-9-]{8,}/i);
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


function watchPageErrors(page, { allowExpected503 = false } = {}) {
  page.on("console", (message) => {
    if (message.type() === "error") {
      let location;
      try {
        location = new URL(message.location().url, BASE_URL);
      } catch {
        report.consoleErrors.push(message.text());
        return;
      }
      const expectedEndpoint = [
        "/api/health",
        "/api/capabilities",
      ].includes(location.pathname);
      const expectedCount = report.expectedConsoleErrors.filter(
        (entry) => new URL(entry.url).pathname === location.pathname,
      ).length;
      if (
        allowExpected503 &&
        message.text().includes("503 (Service Unavailable)") &&
        expectedEndpoint &&
        expectedCount < 1
      ) {
        report.expectedConsoleErrors.push({
          url: location.href,
          text: message.text(),
        });
        return;
      }
      report.consoleErrors.push(message.text());
    }
  });
  page.on("pageerror", (error) => {
    report.consoleErrors.push(error.message);
  });
}


async function fetchJson(pathname) {
  const response = await fetch(`${BASE_URL}${pathname}`);
  assert.ok(response.ok, `${pathname}: HTTP ${response.status}`);
  return response.json();
}


function delay(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}


await main();
