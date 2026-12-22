import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";

test("minimum can be increased", () => {
  const result = spawnSync(process.execPath, ["cli.ts", "--min", "2"], {
    input: "Kim\nPat\nkim\n", encoding: "utf8",
  });
  assert.equal(result.status, 0);
  assert.equal(result.stdout, '[{"tag":"kim","count":2}]\n');
});
