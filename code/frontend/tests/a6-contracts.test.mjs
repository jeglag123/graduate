import assert from "node:assert/strict";
import test from "node:test";

import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const vite = await createServer({
  root: process.cwd(),
  appType: "custom",
  logLevel: "silent",
  server: { middlewareMode: true },
});

test.after(async () => {
  await vite.close();
});

async function loadModule(path) {
  return vite.ssrLoadModule(path);
}

function diagnosticsFixture(overrides = {}) {
  const serverTime = Date.parse("2026-12-14T10:00:00.000Z");
  return {
    healthStatus: "ready",
    health: {
      health: {
        status: "ok",
        service: "wenmai-api",
        version: "batch-32",
        runtime: "production",
      },
      serverDate: new Date(serverTime).toUTCString(),
      requestedAt: serverTime - 1000,
      receivedAt: serverTime + 1000,
    },
    healthError: null,
    capabilitiesStatus: "ready",
    capabilities: {
      openalex_mailto_configured: true,
      sources: ["crossref", "openalex", "arxiv"],
      source_capabilities: {
        crossref: true,
        openalex: true,
        arxiv: false,
      },
    },
    capabilitiesError: null,
    refresh: () => {},
    ...overrides,
  };
}

test("A6 mobile diagnostics identifies the real SPA path", async () => {
  const { isMobileDiagnosticsPath } = await loadModule(
    "/src/lib/mobileDiagnostics.ts",
  );

  assert.equal(isMobileDiagnosticsPath("/mobile"), true);
  assert.equal(isMobileDiagnosticsPath("/mobile/"), true);
  assert.equal(isMobileDiagnosticsPath("/workspace"), false);
});

test("A6 clock difference uses the HTTP Date midpoint", async () => {
  const { calculateClockDifference } = await loadModule(
    "/src/lib/mobileDiagnostics.ts",
  );
  const serverTime = Date.parse("2026-12-14T10:00:00.000Z");
  const difference = calculateClockDifference(
    new Date(serverTime).toUTCString(),
    serverTime - 1500,
    serverTime - 500,
  );

  assert.ok(difference);
  assert.equal(Math.round(difference.offsetMilliseconds), 1000);
  assert.match(difference.label, /客户端比服务端慢/);
  assert.match(difference.sourceLabel, /HTTP Date/);
  assert.equal(
    calculateClockDifference(null, serverTime, serverTime),
    null,
  );
});

test("A6 touch target assessment measures 40px instead of static copy", async () => {
  const { summarizeTouchTargets } = await loadModule(
    "/src/lib/mobileDiagnostics.ts",
  );

  const passed = summarizeTouchTargets([
    { label: "返回", width: 40, height: 40 },
    { label: "重试", width: 88, height: 44 },
  ]);
  assert.equal(passed.passed, true);
  assert.deepEqual(passed.failures, []);
  assert.equal(passed.minimumWidth, 40);
  assert.equal(passed.minimumHeight, 40);

  const failed = summarizeTouchTargets([
    { label: "返回", width: 39.5, height: 44 },
  ]);
  assert.equal(failed.passed, false);
  assert.equal(failed.failures[0].label, "返回");
});

test("A6 mobile diagnostics renders service, three source booleans, metrics, and time delta", async () => {
  const { MobileDiagnosticsView } = await loadModule(
    "/src/features/mobile/MobileDiagnosticsPage.tsx",
  );
  const markup = renderToStaticMarkup(
    React.createElement(MobileDiagnosticsView, {
      diagnostics: diagnosticsFixture(),
      viewport: {
        width: 390,
        height: 844,
        hasTouch: true,
        devicePixelRatio: 2,
      },
      touchTargets: {
        passed: true,
        count: 3,
        minimumWidth: 40,
        minimumHeight: 40,
        failures: [],
      },
      onMeasure: () => {},
    }),
  );

  assert.match(markup, /wenmai-api/);
  assert.match(markup, /production/);
  assert.match(markup, /batch-32/);
  assert.match(markup, /data-source-capability="crossref"[^>]*data-available="true"/);
  assert.match(markup, /data-source-capability="openalex"[^>]*data-available="true"/);
  assert.match(markup, /data-source-capability="arxiv"[^>]*data-available="false"/);
  assert.match(markup, /390 × 844px/);
  assert.match(markup, /检测到触点/);
  assert.match(markup, />2</);
  assert.match(markup, /HTTP Date header/);
  assert.match(markup, /已实测 3 个关键目标/);
  assert.match(markup, /data-touch-target-result="pass"/);
  assert.doesNotMatch(markup, /private-contact@example\.test/);
  assert.doesNotMatch(markup, /OPENALEX_MAILTO=/);
  assert.doesNotMatch(markup, /sk-a6-must-never-appear/);
});

test("A6 mobile diagnostics remains useful when health and capabilities fail", async () => {
  const { MobileDiagnosticsView } = await loadModule(
    "/src/features/mobile/MobileDiagnosticsPage.tsx",
  );
  const markup = renderToStaticMarkup(
    React.createElement(MobileDiagnosticsView, {
      diagnostics: diagnosticsFixture({
        healthStatus: "error",
        health: null,
        healthError: "无法连接本地 API。",
        capabilitiesStatus: "error",
        capabilities: null,
        capabilitiesError: "能力接口不可用。",
      }),
      viewport: {
        width: 390,
        height: 844,
        hasTouch: true,
        devicePixelRatio: 2,
      },
      touchTargets: {
        passed: false,
        count: 2,
        minimumWidth: 32,
        minimumHeight: 40,
        failures: [
          { label: "重新检查", width: 32, height: 40 },
        ],
      },
      onMeasure: () => {},
    }),
  );

  assert.match(markup, /移动端自检/);
  assert.match(markup, /健康接口不可用/);
  assert.match(markup, /三源能力暂不可用/);
  assert.match(markup, /重新检查/);
  assert.match(markup, /未通过/);
  assert.match(markup, /data-touch-target-result="fail"/);
});

test("A6 app shell exposes a direct mobile diagnostics entry", async () => {
  const source = await loadModule(
    "/src/components/layout/AppShell.tsx",
  );
  assert.equal(typeof source.AppShell, "function");
  const markup = renderToStaticMarkup(
    React.createElement(
      source.AppShell,
      {
        health: {
          status: "online",
          data: {
            status: "ok",
            service: "wenmai-api",
            version: "batch-32",
            runtime: "production",
          },
          checkedAt: new Date().toISOString(),
          refresh: () => {},
        },
        activeView: "overview",
        analysisAvailable: false,
        onSelectView: () => {},
        onNewSearch: () => {},
      },
      React.createElement("div", null, "content"),
    ),
  );
  assert.match(markup, /href="\/mobile"/);
  assert.match(markup, /打开移动端自检/);
});
