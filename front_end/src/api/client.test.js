import { test } from "node:test";
import assert from "node:assert/strict";
import { identifyImage, normalizeResult, rolexHealth } from "./client.js";

test("normalizes both Rolex engines and their failure outcomes", () => {
  const payload = { predicted_class: "daytona", probabilities: {}, timings_ms: { total: 1 } };
  assert.deepEqual(normalizeResult(payload, "rolex"), { kind: "rolex_match", data: payload });
  assert.equal(normalizeResult({ ...payload, unknown_watch: true }, "rolex").kind, "unknown_watch");
  assert.equal(normalizeResult({ ...payload, predicted_class: "No Watch Detected" }, "rolex").kind, "no_watch");
  assert.throws(() => normalizeResult({ predicted_class: "daytona" }, "rolex"));
});

test("client maps HTTP failures and uses the configured health endpoint", async () => {
  const originalFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () => ({ ok: false, status: 413 });
    await assert.rejects(identifyImage(new Blob(["image"]), "rolex"), { kind: "file" });
    globalThis.fetch = async () => ({ ok: false, status: 503 });
    await assert.rejects(identifyImage(new Blob(["image"]), "rolex"), { kind: "server" });
    assert.equal(await rolexHealth(), false);
    globalThis.fetch = async () => { throw new TypeError("offline"); };
    await assert.rejects(identifyImage(new Blob(["image"]), "rolex"), { kind: "network" });
    globalThis.fetch = async () => ({ ok: true });
    assert.equal(await rolexHealth(), true);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("normalizes local and provider outcomes and rejects malformed results", () => {
  for (const [status, candidate, kind] of [["match", { brand: "Omega" }, "catalog_match"],
    ["no_match", null, "catalog_no_match"], ["no_watch", null, "catalog_no_watch"]]) {
    assert.equal(normalizeResult({ provider: "local", status, candidate }, "all").kind, kind);
  }
  assert.equal(normalizeResult({ provider: "watchid", candidates: [] }, "watchid").kind, "catalog_no_match");
  assert.equal(normalizeResult({ provider: "watchid", candidates: [{}] }, "watchid").kind, "catalog_match");
  assert.throws(() => normalizeResult({ provider: "local", status: "match", candidate: null }, "all"));
  assert.throws(() => normalizeResult({ provider: "watchid", candidates: [{}, {}] }, "watchid"));
});

test("normalizes the candidates state and rejects malformed candidate lists", () => {
  const list = [{ brand: "Omega", model: "Seamaster", reference: "1" }];
  const result = normalizeResult({ provider: "local", status: "candidates", candidate: null, candidates: list }, "all");
  assert.equal(result.kind, "catalog_candidates");
  assert.deepEqual(result.data.candidates, list);
  const many = Array.from({ length: 4 }, (_, i) => ({ brand: "B", reference: String(i) }));
  assert.throws(() => normalizeResult({ provider: "local", status: "candidates", candidate: null, candidates: many }, "all"));
  assert.throws(() => normalizeResult({ provider: "local", status: "candidates", candidate: null, candidates: [] }, "all"));
  assert.throws(() => normalizeResult({ provider: "local", status: "candidates", candidate: {}, candidates: list }, "all"));
});
