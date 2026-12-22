import assert from "node:assert/strict";
import { test } from "node:test";
import { RateLimiter } from "./limiter.ts";
import { bucketKey } from "./client.ts";

function fixture(capacity = 3, rate = 2) {
  let time = 0;
  return { limiter: new RateLimiter(capacity, rate, () => time),
           at: (next: number) => { time = next; } };
}

test("the initial allowance is per key", () => {
  const { limiter, at } = fixture();
  assert.equal(limiter.allow("alpha", 3), true);
  at(250);
  assert.equal(limiter.allow("beta", 3), true);
  assert.equal(limiter.allow("alpha"), false);
  assert.equal(limiter.allow("beta"), false);
});

test("fractional tokens survive denied attempts", () => {
  const { limiter, at } = fixture(1, 1);
  assert.equal(limiter.allow("a"), true);
  for (const time of [250, 500, 750]) {
    at(time); assert.equal(limiter.allow("a"), false);
  }
  at(1000); assert.equal(limiter.allow("a"), true);
});

test("refill clamps to capacity", () => {
  const { limiter, at } = fixture();
  limiter.allow("a", 3);
  at(100000);
  assert.equal(limiter.allow("a", 4), false);
  assert.equal(limiter.allow("a", 3), true);
  assert.equal(limiter.allow("a"), false);
});

test("refill is accounted independently after staggered calls", () => {
  const { limiter, at } = fixture(1, 1);
  limiter.allow("a");
  at(500); limiter.allow("b");
  at(1000);
  assert.equal(limiter.allow("a"), true);
  assert.equal(limiter.allow("b"), false);
  at(1500); assert.equal(limiter.allow("b"), true);
});

test("zero refill keeps a finite budget", () => {
  const { limiter, at } = fixture(2, 0);
  assert.equal(limiter.allow("a"), true);
  at(10000);
  assert.equal(limiter.allow("a", 2), false);
  assert.equal(limiter.allow("a"), true);
  assert.equal(limiter.allow("a"), false);
});

test("bad costs do not consult the clock", () => {
  const limiter = new RateLimiter(2, 1, () => assert.fail());
  for (const cost of [0, -1, 1.5, Infinity, NaN]) {
    assert.throws(() => limiter.allow("a", cost), RangeError);
  }
});

for (const [capacity, rate] of [[0, 1], [1.5, 2], [Infinity, 2], [2, -1], [2, Infinity]]) {
  test(`rejects invalid options ${capacity}, ${rate}`, () => {
    assert.throws(() => new RateLimiter(capacity, rate, () => assert.fail()), RangeError);
  });
}

test("bucket identifiers escape literal colons", () => {
  assert.equal(bucketKey("a:b", "c d"), "a%3Ab:c%20d");
});
