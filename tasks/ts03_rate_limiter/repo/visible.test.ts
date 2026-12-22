import assert from "node:assert/strict";
import { test } from "node:test";
import { RateLimiter } from "./limiter.ts";

test("tokens recover over time", () => {
  let time = 0;
  const limiter = new RateLimiter(1, 2, () => time);
  assert.equal(limiter.allow("uploads"), true);
  assert.equal(limiter.allow("uploads"), false);
  time = 500;
  assert.equal(limiter.allow("uploads"), true);
});
