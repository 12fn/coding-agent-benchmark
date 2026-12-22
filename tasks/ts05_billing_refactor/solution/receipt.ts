import { taxFor } from "./billing_math.ts";

export function taxLabel(cents: number, basisPoints: number): string {
  return `Tax: ${taxFor(cents, basisPoints)} cents`;
}
