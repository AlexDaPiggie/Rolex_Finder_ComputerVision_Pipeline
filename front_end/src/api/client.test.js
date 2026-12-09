import { test } from "node:test";
import assert from "node:assert/strict";
import { identifyImage, normalizeResult, rolexHealth } from "./client.js";

test("normalizes both Rolex engines and their failure outcomes", () => {
  const payload = { predicted_class: "daytona", probabilities: {}, timings_ms: { total: 1 } };
  assert.deepEqual(normalizeResult(payload), { kind: "rolex_match", data: payload });
  assert.equal(normalizeResult({ ...payload, unknown_watch: true }).kind, "unknown_watch");
  assert.equal(normalizeResult({ ...payload, predicted_class: "No Watch Detected" }).kind, "no_watch");
  assert.throws(() => normalizeResult({ predicted_class: "daytona" }));
});

test("client maps HTTP failures and uses the configured health endpoint", async () => {
  const originalFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () => ({ ok: false, status: 413 });
    await assert.rejects(identifyImage(new Blob(["image"])), { kind: "file" });
    globalThis.fetch = async () => ({ ok: false, status: 503 });
    await assert.rejects(identifyImage(new Blob(["image"])), { kind: "server" });
    assert.equal(await rolexHealth(), false);
    globalThis.fetch = async () => { throw new TypeError("offline"); };
    await assert.rejects(identifyImage(new Blob(["image"])), { kind: "network" });
    globalThis.fetch = async () => ({ ok: true });
    assert.equal(await rolexHealth(), true);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
