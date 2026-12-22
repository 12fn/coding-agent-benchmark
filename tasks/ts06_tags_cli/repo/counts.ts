export function summarize(input: string, minimum: number): { tag: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const line of input.split("\n")) {
    const tag = line.trim().toLowerCase();
    if (tag) counts.set(tag, (counts.get(tag) ?? 0) + 1);
  }
  return [...counts.keys()].sort()
    .filter((tag) => counts.get(tag)! >= minimum)
    .map((tag) => ({ tag, count: counts.get(tag)! }));
}
