export type Line = { sku: string; unitCents: number; units: number };

export function invoice(lines: Line[], basisPoints: number): {
  items: { sku: string; cents: number }[];
  netCents: number;
  taxCents: number;
  grossCents: number;
} {
  const items = lines.map((line) => ({ sku: line.sku, cents: line.unitCents * line.units }));
  const netCents = items.reduce((sum, item) => sum + item.cents, 0);
  const taxCents = Math.round(netCents * basisPoints / 10_000);
  return { items, netCents, taxCents, grossCents: netCents + taxCents };
}
