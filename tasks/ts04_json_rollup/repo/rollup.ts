import { normalize } from "./events.ts";

export function rollup(input: unknown[]): { source: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const item of input) {
    const event = normalize(item);
    if (!event) continue;
    counts.set(event.source, (counts.get(event.source) ?? 0) + 1);
  }
  return [...counts.keys()].map((source) => ({ source, count: counts.get(source)! }));
}
