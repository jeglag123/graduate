import assert from "node:assert/strict";
import test from "node:test";

import {
  assertAcceptanceHealth,
  parseAcceptanceBaseUrl,
} from "../scripts/acceptanceTarget.mjs";


test("acceptance runner rejects production frontend and backend ports", () => {
  for (const port of [8000, 5173]) {
    assert.throws(
      () => parseAcceptanceBaseUrl(`http://127.0.0.1:${port}`),
      /正式服务保留端口/,
    );
  }
});


test("acceptance runner accepts an isolated URL", () => {
  assert.equal(
    parseAcceptanceBaseUrl("http://127.0.0.1:8043/"),
    "http://127.0.0.1:8043",
  );
});


test("acceptance runner requires an acceptance runtime identity", () => {
  assert.throws(
    () =>
      assertAcceptanceHealth({
        status: "ok",
        service: "wenmai-api",
        version: "batch-25",
        runtime: "production",
      }),
    /拒绝把正式后端当作验收服务/,
  );
  assert.doesNotThrow(() =>
    assertAcceptanceHealth({
      status: "ok",
      service: "wenmai-api",
      version: "batch-25-acceptance",
      runtime: "acceptance",
    }),
  );
});
