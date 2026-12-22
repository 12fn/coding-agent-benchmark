import assert from "node:assert/strict";
import { test } from "node:test";
import { retry } from "./retry.ts";

test("can recover after the first page request", async () => {
  const delays: number[] = [];
  const result = await retry((attempt) => {
    if (attempt === 1) throw new Error("busy");
    return "page";
  }, { attempts: 2, baseMs: 10, maxMs: 50, sleep: async (ms) => { delays.push(ms); } });
  assert.equal(result, "page");
  assert.deepEqual(delays, [10]);
});
