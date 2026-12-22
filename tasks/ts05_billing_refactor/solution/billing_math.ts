export function lineTotal(line: { unitCents: number; units: number }): number {
  return line.unitCents * line.units;
}

export function taxFor(netCents: number, basisPoints: number): number {
  return Math.round(netCents * basisPoints / 10_000);
}
