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
    "01a26ae9-f2f0-72e2-bf51-0a60153b838b",
    "batch31-live",
  );
const SOURCES = [
  "crossref",
  "openalex",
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
  assert.equal(health.version, "batch-31");
  assert.equal(health.runtime, "production");

  const capabilities = await fetchJson("/api/capabilities");
  assert.deepEqual(capabilities.sources, SOURCES);
  assert.equal(
    typeof capabilities.openalex_mailto_configured,
    "boolean",
  );
  assert.equal("semantic_scholar_key_configured" in capabilities, false);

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
    await page.locator('input[name="limitPerSource"]').fill("20");

    const advanced = page.locator("summary").filter({
      hasText: "高级设置",
    });
    if (!(await advanced.evaluate(
      (element) => element.parentElement?.open ?? false,
    ))) {
      await advanced.click();
    }
    await page.locator('input[name="timeoutSeconds"]').fill("120");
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
    assert.doesNotMatch(bodyText, /Semantic Scholar|semantic_scholar/);
    assert.doesNotMatch(JSON.stringify(job), /缺少数据源执行器/);
    assert.doesNotMatch(
      JSON.stringify(job),
      /semantic_scholar|Semantic Scholar/,
    );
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
      assert.match(pageTextAfterSearch, /重试失败来源/);
      assert.equal(
        await page.getByText("检索失败", { exact: true }).count(),
        0,
      );
    }
    if (capabilities.openalex_mailto_configured) {
      assert.match(pageTextAfterSearch, /OpenAlex mailto 已配置/);
    }
    await page.screenshot({
      path: path.join(
        OUTPUT_DIR,
        "software-testing-overview-1440x900.png",
      ),
      fullPage: false,
    });
    let directionChecks = null;
    let paginationChecks = null;
    if (result) {
      directionChecks = await verifyLiveDirections(
        page,
        result,
        jobId,
      );
      paginationChecks = await verifyResultPagination(page, result);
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
      pagination_checks: paginationChecks,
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
  const directionSort = page
    .locator("label")
    .filter({ hasText: "排序方式" })
    .locator("select");
  assert.equal(await directionSort.inputValue(), "direction_relevance");
  const scopedText = await page.locator("body").innerText();
  assert.match(scopedText, /相对相关度 0\.\d{2}/);
  assert.match(scopedText, /匹配关键词：/);
  assert.match(
    scopedText,
    /关键词命中|图邻接|引用支持|方向内代表/,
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

async function verifyResultPagination(page, result) {
  await page.getByRole("tab", { name: "论文", exact: true }).click();
  await page.getByText("论文清单", { exact: true }).waitFor();
  const clearScope = page.getByRole("button", {
    name: "清除方向范围",
    exact: true,
  });
  if ((await clearScope.count()) > 0) {
    await clearScope.click();
  }

  const paperCount = result.papers.length;
  const paperSummary = page.locator(
    'section[aria-labelledby="papers-view-heading"] [aria-live="polite"]',
  ).first();
  const initialPaperCount = parseLeadingCount(
    await paperSummary.innerText(),
  );
  const expectedInitialPaperCount = Math.min(20, paperCount);
  assert.equal(initialPaperCount, expectedInitialPaperCount);
  if (paperCount > 20) {
    await page
      .getByRole("button", { name: "加载更多 20 条", exact: true })
      .click();
    await page.waitForFunction(
      (minimum) => {
        const summary = document.querySelector(
          'section[aria-labelledby="papers-view-heading"] [aria-live="polite"]',
        );
        const match = summary?.textContent?.match(
          /当前显示\s*(\d+)/,
        );
        return match ? Number(match[1]) >= minimum : false;
      },
      Math.min(40, paperCount),
    );
  }
  const pageSizeSelect = page
    .locator("label")
    .filter({ hasText: "显示条数" })
    .locator("select");
  await pageSizeSelect.selectOption("50");
  await page.waitForFunction(
    (expected) => {
      const summary = document.querySelector(
        'section[aria-labelledby="papers-view-heading"] [aria-live="polite"]',
      );
      const match = summary?.textContent?.match(
        /当前显示\s*(\d+)/,
      );
      return match ? Number(match[1]) === expected : false;
    },
    Math.min(50, paperCount),
  );

  await page.getByRole("tab", { name: "关键词", exact: true }).click();
  await page.getByText("关键词数据表", { exact: true }).waitFor();
  const keywordSummary = page
    .locator('section[aria-labelledby="keyword-table-heading"]')
    .getByText(/当前显示\s*\d+\s*\/\s*共\s*\d+\s*条/)
    .first();
  const keywordSummaryText = await keywordSummary.innerText();
  assert.ok(result.keywords.length <= 30 ||
    parseLeadingCount(keywordSummaryText) === 30);
  if (result.keywords.length > 30) {
    await page
      .getByRole("button", {
        name: "加载更多 30 条",
        exact: true,
      })
      .click();
    await page.waitForFunction(
      (minimum) => {
        const matches = [
          ...document.querySelectorAll(
            'section[aria-labelledby="keyword-table-heading"] *',
          ),
        ]
          .map((element) => element.textContent ?? "")
          .filter((text) => /当前显示\s*\d+\s*\/\s*共/.test(text));
        const match = matches.at(-1)?.match(/当前显示\s*(\d+)/);
        return match ? Number(match[1]) >= minimum : false;
      },
      Math.min(60, result.keywords.length),
    );
  }

  await page.getByRole("tab", { name: "引用", exact: true }).click();
  await page.getByText("引用关系表", { exact: true }).waitFor();
  const citationTable = page.locator(
    'section[aria-labelledby="citation-table-heading"]',
  );
  const citationSummaryText = await citationTable.innerText();
  const citationTotal = result.graphs.citations.edges.length;
  if (citationTotal > 12) {
    assert.equal(parseLeadingCount(citationSummaryText), 12);
    assert.ok(
      await citationTable.getByText("加载更多 12 条", {
        exact: true,
      }).count(),
    );
  }

  await page.getByRole("tab", { name: "概览", exact: true }).click();
  await page.getByText("核心论文", { exact: true }).waitFor();
  const coreText = await page
    .locator('section[aria-labelledby="core-papers-heading"]')
    .innerText();
  assert.match(coreText, /当前显示 \d+ \/ 共 \d+ 条/);
  if (paperCount > 6) {
    await page
      .getByRole("button", { name: "查看更多 6 篇", exact: true })
      .click();
    await page.waitForFunction(
      (minimum) => {
        const section = document.querySelector(
          'section[aria-labelledby="core-papers-heading"]',
        );
        const match = section?.textContent?.match(
          /当前显示\s*(\d+)/,
        );
        return match ? Number(match[1]) >= minimum : false;
      },
      Math.min(12, paperCount),
    );
  }

  return {
    paper_count: paperCount,
    paper_initial_visible: expectedInitialPaperCount,
    paper_page_size_option: 50,
    keyword_count: result.keywords.length,
    keyword_initial_visible: Math.min(30, result.keywords.length),
    citation_edge_count: citationTotal,
    citation_initial_visible: Math.min(12, citationTotal),
    core_initial_visible: Math.min(6, paperCount),
  };
}

function parseLeadingCount(value) {
  const match = value.match(/当前显示\s*(\d+)/);
  return match ? Number(match[1]) : null;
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
