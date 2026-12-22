import assert from "node:assert/strict";
import { test } from "node:test";
import { TTLCache } from "./cache.ts";
import { labelFor } from "./catalog.ts";

test("catalog falls back at expiration", () => {
  let now = 0;
  const cache = new TTLCache<string, string>(4, 10, () => now);
  cache.set("42", "Spanner");
  assert.equal(labelFor(cache, "42"), "Spanner");
  now = 10;
  assert.equal(labelFor(cache, "42"), "Unknown (42)");
});
