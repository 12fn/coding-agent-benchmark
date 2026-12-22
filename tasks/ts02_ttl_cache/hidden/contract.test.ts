import assert from "node:assert/strict";
import { test } from "node:test";
import { TTLCache } from "./cache.ts";

function fixture(capacity = 2, ttl = 5) {
  let now = 0;
  return { cache: new TTLCache<string, number | undefined>(capacity, ttl, () => now),
           at: (time: number) => { now = time; } };
}

test("a read refreshes recency", () => {
  const { cache } = fixture();
  cache.set("a", 1); cache.set("b", 2);
  assert.equal(cache.get("a"), 1);
  cache.set("c", 3);
  assert.equal(cache.get("b"), undefined);
  assert.equal(cache.get("a"), 1);
});

test("purges an expired MRU before displacing a live LRU", () => {
  const { cache, at } = fixture();
  cache.set("old", 1);
  at(3); cache.set("fresh", 2); cache.get("old");
  at(5); cache.set("new", 3);
  assert.equal(cache.get("fresh"), 2);
  assert.equal(cache.get("new"), 3);
  assert.equal(cache.size, 2);
});

test("read does not extend expiration", () => {
  const { cache, at } = fixture();
  cache.set("a", 1);
  at(4); assert.equal(cache.get("a"), 1);
  at(5); assert.equal(cache.get("a"), undefined);
  assert.equal(cache.size, 0);
});

test("overwrite restarts expiration, updates recency and uses the same slot", () => {
  const { cache, at } = fixture();
  cache.set("a", 1); cache.set("b", 2);
  at(3); cache.set("a", 4);
  assert.equal(cache.size, 2);
  cache.set("c", 3);
  assert.equal(cache.get("b"), undefined);
  at(5); assert.equal(cache.get("a"), 4);
  at(8); assert.equal(cache.size, 0);
});

test("undefined can be touched as a live value", () => {
  const { cache } = fixture();
  cache.set("a", undefined);
  cache.set("b", 1);
  assert.equal(cache.get("a"), undefined);
  cache.set("c", 2);
  assert.equal(cache.get("b"), undefined);
  assert.equal(cache.size, 2);
});

test("matches Map key equality", () => {
  const cache = new TTLCache<number | object, string>(3, 2, () => 0);
  const key = {};
  cache.set(NaN, "nan"); cache.set(key, "object"); cache.set(-0, "zero");
  assert.equal(cache.get(NaN), "nan");
  assert.equal(cache.get({}), undefined);
  assert.equal(cache.get(key), "object");
  assert.equal(cache.get(0), "zero");
});

test("zero lifetime never occupies a slot", () => {
  const { cache } = fixture(1, 0);
  cache.set("x", 1);
  assert.equal(cache.get("x"), undefined);
  assert.equal(cache.size, 0);
});

test("exactly one clock read per operation", () => {
  let calls = 0;
  const cache = new TTLCache(1, 3, () => calls++);
  assert.equal(calls, 0);
  cache.set("a", 1);
  cache.get("missing");
  void cache.size;
  assert.equal(calls, 3);
});

for (const [cap, ttl] of [[0, 1], [2.5, 1], [Infinity, 1], [1, -1], [1, NaN]]) {
  test(`rejects invalid options ${cap}, ${ttl}`, () => {
    assert.throws(() => new TTLCache(cap, ttl, () => assert.fail()), RangeError);
  });
}
