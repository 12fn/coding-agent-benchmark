import assert from "node:assert/strict";
import { test } from "node:test";
import { retry } from "./retry.ts";
import { isTransientStatus } from "./errors.ts";

const options = { attempts: 5, baseMs: 3, maxMs: 10, sleep: async (_ms: number) => {} };
const busy = new Error("busy");

test("first success skips all retry hooks", async () => {
  assert.equal(await retry(async (n) => n, {
    ...options, sleep: async () => assert.fail(), shouldRetry: () => assert.fail(),
  }), 1);
});

test("doubles the delay, caps it and awaits sleep", async () => {
  const events: string[] = [];
  const result = await retry(async (n) => {
    events.push("attempt " + n);
    if (n < 5) throw busy;
    return n;
  }, { ...options, sleep: async (ms) => { await Promise.resolve(); events.push("sleep " + ms); } });
  assert.equal(result, 5);
  assert.deepEqual(events, ["attempt 1","sleep 3","attempt 2","sleep 6","attempt 3","sleep 10","attempt 4","sleep 10","attempt 5"]);
});

test("caps the first delay, even at zero", async () => {
  const delays: number[] = [];
  await retry((n) => { if (n === 1) throw busy; }, {
    ...options, maxMs: 0, sleep: async (ms) => { delays.push(ms); },
  });
  assert.deepEqual(delays, [0]);
});

test("veto receives the original error and the attempt", async () => {
  await assert.rejects(retry(() => { throw busy; }, {
    ...options, shouldRetry: (error, n) => { assert.equal(error, busy); assert.equal(n, 1); return false; },
    sleep: async () => assert.fail(),
  }), (error) => error === busy);
});

test("final failure bypasses predicate and sleep", async () => {
  let calls = 0;
  await assert.rejects(retry(async () => { throw busy; }, {
    ...options, attempts: 2, shouldRetry: () => { calls++; return true; },
  }), (error) => error === busy);
  assert.equal(calls, 1);
});

test("sleep failures are propagated", async () => {
  await assert.rejects(retry(() => { throw busy; }, {
    ...options, sleep: async () => { throw new Error("clock"); },
  }), /clock/);
});

test("predicate exceptions are propagated", async () => {
  await assert.rejects(retry(() => { throw busy; }, {
    ...options, shouldRetry: () => { throw new Error("predicate"); },
  }), /predicate/);
});

for (const invalid of [{ attempts: 0 }, { attempts: 1.5 }, { baseMs: NaN }, { maxMs: -1 }, { baseMs: Infinity }]) {
  test("rejects options " + Object.keys(invalid)[0] + "=" + String(Object.values(invalid)[0]), async () => {
    await assert.rejects(retry(() => assert.fail(), { ...options, ...invalid }), RangeError);
  });
}

test("transient status categories are stable", () => {
  assert.deepEqual([428,429,499,500,599,600].filter(isTransientStatus), [429,500,599]);
});
