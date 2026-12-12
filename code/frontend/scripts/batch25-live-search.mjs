import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

import { chromium } from "playwright-core";


const BASE_URL = (
  process.env.WENMAI_LIVE_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");
const EDGE_PATH =
  process.env.WENMAI_EDGE_PATH ??
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const OUTPUT_DIR =
  process.env.WENMAI_LIVE_OUTPUT ??
  path.resolve(
    "C:\\Users\\JJ\\.codex",
    "visualizations",
    "2026",
    "12",
    "12",
    "01a26a2e-68cb-7110-8bc3-9d7c02d4c878",
    "batch27-live",
  );
const SOURCES = [
  "crossref",
  "openalex",
  "semantic_scholar",
  "arxiv",
];
const TERMINAL_STATUSES = new Set([
  "completed",
  "partial",
  "failed",
  "cancelled",
  "timed_out",
]);


async function main() {
  const health = await fetchJson("/api/health");
  assert.equal(health.status, "ok");
  assert.equal(health.service, "wenmai-api");
  assert.equal(health.version, "batch-28");
  assert.equal(health.runtime, "production");

  const capabilities = await fetchJson("/api/capabilities");
  assert.deepEqual(capabilities.sources, SOURCES);
  assert.equal(
    typeof capabilities.openalex_mailto_configured,
    "boolean",
  );
  assert.equal(
    typeof capabilities.semantic_scholar_key_configured,
    "boolean",
  );

  await mkdir(OUTPUT_DIR, { recursive: true });
  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: process.env.WENMAI_HEADLESS !== "false",
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await context.newPage();

  try {
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.getByRole("heading", { name: "检索研究方向" }).waitFor();
    await configureSources(page, SOURCES);
    await page.locator('input[name="topic"]').fill("software testing");
    await page.locator('input[name="startYear"]').fill("2021");
    await page.locator('input[name="endYear"]').fill("2026");
    await page.locator('input[name="limitPerSource"]').fill("5");

    const advanced = page.locator("summary").filter({
      hasText: "高级设置",
    });
    if (!(await advanced.evaluate(
      (element) => element.parentElement?.open ?? false,
    ))) {
      await advanced.click();
    }
    await page.locator('input[name="timeoutSeconds"]').fill("120");
    const references = page
      .locator("label")
      .filter({ hasText: "引用元数据" })
      .locator('input[type="checkbox"]');
    if (await references.isChecked()) {
      await references.uncheck();
    }

    await page.getByRole("button", { name: "开始检索" }).click();
    await page.waitForFunction(
      () =>
        /^[a-f0-9]{32}$/.test(
          new URL(window.location.href).searchParams.get("job") ?? "",
        ),
      undefined,
      { timeout: 15_000 },
    );
    const jobId = await page.evaluate(
      () => new URL(window.location.href).searchParams.get("job"),
    );
    const job = await waitForTerminal(jobId, 150_000);
    const bodyText = await page.locator("body").innerText();
    assert.doesNotMatch(bodyText, /缺少数据源执行器/);
    assert.doesNotMatch(JSON.stringify(job), /缺少数据源执行器/);
    assert.deepEqual(
      job.sources.map((source) => source.source),
      SOURCES,
    );
    assert.ok(
      job.sources.every((source) =>
        ["success", "empty", "failed"].includes(source.status),
      ),
      `unexpected source states: ${JSON.stringify(job.sources)}`,
    );

    let result = null;
    if (["completed", "partial"].includes(job.status)) {
      result = await fetchJson(`/api/jobs/${jobId}/result`);
      await page.getByRole("tab", { name: "概览" }).waitFor({
        timeout: 30_000,
      });
    } else {
      await page.locator("body").getByText(/失败|受限|超时/).first().waitFor({
        timeout: 30_000,
      });
    }
    assert.doesNotMatch(await page.locator("body").innerText(), /缺少数据源执行器/);
    const pageTextAfterSearch = await page.locator("body").innerText();
    if (job.status === "partial") {
      assert.match(pageTextAfterSearch, /部分来源完成/);
      assert.match(pageTextAfterSearch, /上游限流/);
      assert.match(pageTextAfterSearch, /重试失败来源/);
      assert.equal(
        await page.getByText("检索失败", { exact: true }).count(),
        0,
      );
    }
    if (capabilities.openalex_mailto_configured) {
      assert.match(pageTextAfterSearch, /OpenAlex mailto 已配置/);
    }
    if (!capabilities.semantic_scholar_key_configured) {
      assert.match(pageTextAfterSearch, /S2 Key 未配置/);
    }
    let directionChecks = null;
    if (result) {
      directionChecks = await verifyLiveDirections(
        page,
        result,
        jobId,
      );
    }

    const report = {
      base_url: BASE_URL,
      checked_at: new Date().toISOString(),
      job_id: jobId,
      job_status: job.status,
      sources: job.sources.map((source) => ({
        source: source.source,
        status: source.status,
        fetched_count: source.fetched_count,
        error_code: source.error_code,
        error: source.error,
        elapsed_ms: source.elapsed_ms,
      })),
      paper_count: result?.papers?.length ?? 0,
      capabilities,
      source_configuration: {
        openalex_mailto_configured:
          capabilities.openalex_mailto_configured,
        semantic_scholar_key_configured:
          capabilities.semantic_scholar_key_configured,
      },
      browser_checks: {
        partial_completion_visible:
          job.status !== "partial" ||
          /部分来源完成/.test(pageTextAfterSearch),
        rate_limit_copy_visible:
          !job.sources.some(
            (source) => source.error_code === "rate_limited",
          ) || /上游限流/.test(pageTextAfterSearch),
        retry_failed_visible:
          job.status !== "partial" ||
          /重试失败来源/.test(pageTextAfterSearch),
      },
      direction_checks: directionChecks,
    };
    await page.screenshot({
      path: path.join(OUTPUT_DIR, "software-testing-2021-2026.png"),
      fullPage: false,
    });
    await writeFile(
      path.join(OUTPUT_DIR, "live-search-report.json"),
      `${JSON.stringify(report, null, 2)}\n`,
      "utf8",
    );
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await context.close();
    await browser.close();
  }
}


async function verifyLiveDirections(page, result, jobId) {
  assert.ok(
    Array.isArray(result.direction_recommendations),
    "result must expose direction_recommendations",
  );
  assert.ok(
    result.direction_recommendations.length > 0,
    "real sample must expose at least one direction",
  );
  await page.getByRole("tab", { name: "选题", exact: true }).click();
  await page.getByText("方向发现", { exact: true }).waitFor();
  const groups = page.locator("[data-direction-type]");
  assert.equal(await groups.count(), 3);
  const cards = page.locator("[data-direction-type] article");
  const cardCount = await cards.count();
  assert.ok(cardCount > 0);
  const firstCard = cards.first();
  await firstCard.getByText("查看证据与论文", {
    exact: true,
  }).click();
  assert.equal(
    await firstCard
      .locator("details")
      .first()
      .evaluate((element) => element.open),
    true,
  );
  assert.ok(
    await firstCard.getByText(/关键词命中|图邻接|引用支持/).count(),
  );
  await page.screenshot({
    path: path.join(
      OUTPUT_DIR,
      "software-testing-directions-1440x900.png",
    ),
    fullPage: true,
  });

  await firstCard
    .getByRole("button", { name: "筛选到论文", exact: true })
    .click();
  await page.getByText("当前方向范围", { exact: false }).waitFor();
  assert.equal(
    await page.getByRole("tab", { name: "论文", exact: true })
      .getAttribute("aria-selected"),
    "true",
  );

  await page.setViewportSize({ width: 390, height: 844 });
  const topicsUrl = new URL(BASE_URL);
  topicsUrl.searchParams.set("job", jobId);
  topicsUrl.searchParams.set("view", "topics");
  await page.goto(topicsUrl.toString(), { waitUntil: "networkidle" });
  await page.getByText("方向发现", { exact: true }).waitFor();
  await page.locator("[data-direction-type] article summary").first().click();
  const mobileLayout = await page.evaluate(() => ({
    pageScrollWidth: document.documentElement.scrollWidth,
    viewportWidth: document.documentElement.clientWidth,
    cardCount: document.querySelectorAll(
      "[data-direction-type] article",
    ).length,
  }));
  assert.ok(
    mobileLayout.pageScrollWidth <= mobileLayout.viewportWidth + 1,
  );
  await page.screenshot({
    path: path.join(
      OUTPUT_DIR,
      "software-testing-directions-390x844.png",
    ),
    fullPage: true,
  });
  await page.setViewportSize({ width: 1440, height: 900 });

  return {
    direction_count: result.direction_recommendations.length,
    direction_types: [
      ...new Set(
        result.direction_recommendations.map(
          (direction) => direction.direction_type,
        ),
      ),
    ],
    group_count: 3,
    card_count: cardCount,
    related_paper_count: result.direction_recommendations.reduce(
      (total, direction) =>
        total + direction.related_papers.length,
      0,
    ),
    paper_scope_visible: true,
    mobile_layout: mobileLayout,
  };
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


async function waitForTerminal(jobId, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const job = await fetchJson(`/api/jobs/${jobId}`);
    if (TERMINAL_STATUSES.has(job.status)) {
      return job;
    }
    await new Promise((resolve) => setTimeout(resolve, 750));
  }
  throw new Error(`job ${jobId} did not finish within ${timeoutMs}ms`);
}


async function fetchJson(relativeUrl) {
  const response = await fetch(`${BASE_URL}${relativeUrl}`);
  if (!response.ok) {
    throw new Error(`${relativeUrl}: HTTP ${response.status}`);
  }
  return response.json();
}


main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
