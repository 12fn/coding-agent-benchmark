export function taxLabel(cents: number, basisPoints: number): string {
  return `Tax: ${Math.round(cents * basisPoints / 10_000)} cents`;
}
