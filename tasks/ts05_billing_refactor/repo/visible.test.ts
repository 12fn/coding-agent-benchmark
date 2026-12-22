import assert from "node:assert/strict";
import { test } from "node:test";
import { invoice } from "./invoice.ts";
import { taxLabel } from "./receipt.ts";

test("existing invoice and receipt output agree", () => {
  const output = invoice([{sku:"A", unitCents:33, units:3}], 500);
  assert.equal(output.grossCents, 104);
  assert.equal(taxLabel(output.netCents, 500), "Tax: 5 cents");
});

test("billing math can be imported as its own module", async () => {
  const { lineTotal, taxFor } = await import("./billing_math.ts");
  assert.equal(lineTotal({ unitCents:33, units:3 }), 99);
  assert.equal(taxFor(99, 500), 5);
});
