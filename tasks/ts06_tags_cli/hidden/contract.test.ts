import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";

const usage = "Usage: node cli.ts [--min N]\n";
function run(args: string[], input = "") {
  const { status, stdout, stderr } = spawnSync(process.execPath, ["cli.ts", ...args], {
    input, encoding: "utf8", timeout: 3000,
  });
  return { status, stdout, stderr };
}

test("empty input prints an empty JSON array", () => {
  assert.deepEqual(run([]), {status:0, stdout:"[]\n", stderr:""});
});

test("supports UTF-8, CRLF and an unterminated final tag", () => {
  assert.deepEqual(run([], "  Z \r\nÉ\r\né\r\nalpha"), {
    status:0, stdout:'[{"tag":"alpha","count":1},{"tag":"z","count":1},{"tag":"é","count":2}]\n', stderr:"",
  });
});

test("leading zeros are allowed", () => {
  assert.deepEqual(run(["--min","002"], "A\na\nb"), {
    status:0, stdout:'[{"tag":"a","count":2}]\n', stderr:"",
  });
});

test("threshold may leave no matching records", () => {
  assert.deepEqual(run(["--min","9007199254740991"], "x\nx"), {status:0,stdout:"[]\n",stderr:""});
});

test("prints usage on help", () => {
  assert.deepEqual(run(["--help"], "ignored"), {status:0, stdout:usage, stderr:""});
});

for (const args of [["--min"],["--min","0"],["--min","+1"],["--min","1e2"],["--min","9007199254740992"],["--help","x"],["file"]]) {
  test("usage error for " + args.join(" "), () => {
    assert.deepEqual(run(args, "ignored"), {status:2, stdout:"", stderr:usage});
  });
}
