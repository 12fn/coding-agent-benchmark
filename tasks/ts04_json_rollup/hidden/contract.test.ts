import assert from "node:assert/strict";
import { test } from "node:test";
import { rollup } from "./rollup.ts";
import { normalize } from "./events.ts";

const active = (source: string) => ({ source, active: true });
const inactive = (source: string) => ({ source, active: false });
const count = (source: string, count: number) => ({ source, count });

const cases: [string, unknown[], ReturnType<typeof rollup>][] = [
  ["empty list", [], []],
  ["all inactive", [inactive("web"), inactive("batch")], []],
  ["groups case and whitespace", [active(" WEB "), active("web"), active("WeB")], [count("web",3)]],
  ["default string order", [active("é"), active("z"), active("a")], [count("a",1),count("z",1),count("é",1)]],
  ["malformed values", [null, [], 2, "web", {}, { active:true, source:0 }, { active:1, source:"a" }], []],
  ["blank normalized names", [active(" 	 "), active("x"), active(" ")], [count("x",1)]],
  ["map-sensitive names", [active("__proto__"), active("constructor"), active("constructor")], [count("__proto__",1),count("constructor",2)]],
  ["other fields are ignored", [{ ...active("api"), details:{ x:1 } }, inactive("api")], [count("api",1)]],
];

for (const [label, input, expected] of cases) {
  test(label, () => {
    const original = structuredClone(input);
    assert.deepEqual(rollup(input), expected);
    assert.deepEqual(input, original);
  });
}

test("audit normalization still includes inactive events", () => {
  assert.deepEqual(normalize(inactive(" Web ")), inactive("web"));
});
