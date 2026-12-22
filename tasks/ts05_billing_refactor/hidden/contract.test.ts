import assert from "node:assert/strict";
import { test } from "node:test";
import { invoice } from "./invoice.ts";
import { taxLabel } from "./receipt.ts";

for (const [net, bp, expected] of [[0, 25, 0], [49, 100, 0], [50, 100, 1], [-150, 100, -1], [10000, 235, 235]]) {
  test(`rounding for ${net} cents and ${bp} basis points`, async () => {
    const { taxFor } = await import("./billing_math.ts");
    assert.equal(taxFor(net, bp), expected);
    assert.equal(taxLabel(net, bp), `Tax: ${expected} cents`);
  });
}

test("returns JavaScript negative zero for a negative half-cent", async () => {
  const { taxFor } = await import("./billing_math.ts");
  assert.equal(taxFor(-50, 100), -0);
  assert.equal(taxLabel(-50, 100), "Tax: 0 cents");
});

test("lineTotal handles credits and zero units", async () => {
  const { lineTotal } = await import("./billing_math.ts");
  assert.equal(lineTotal({ unitCents:80, units:-2 }), -160);
  assert.equal(lineTotal({ unitCents:80, units:0 }), 0);
});

test("preserves presentation order and rounds tax on the net", () => {
  assert.deepEqual(invoice([
    { sku:"Z", unitCents:30, units:1 }, { sku:"A", unitCents:20, units:1 },
    { sku:"Z", unitCents:50, units:0 },
  ], 100), { items:[{sku:"Z",cents:30},{sku:"A",cents:20},{sku:"Z",cents:0}], netCents:50,taxCents:1,grossCents:51 });
});

test("empty invoice is stable", () => {
  assert.deepEqual(invoice([], 25), {items:[],netCents:0,taxCents:0,grossCents:0});
});
