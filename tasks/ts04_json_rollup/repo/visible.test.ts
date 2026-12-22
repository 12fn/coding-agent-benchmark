import assert from "node:assert/strict";
import { test } from "node:test";
import { rollup } from "./rollup.ts";

test("inactive events do not inflate source totals", () => {
  assert.deepEqual(rollup([{ source: "web", active: true }, { source: " WEB ", active: false }]),
                   [{ source: "web", count: 1 }]);
});
