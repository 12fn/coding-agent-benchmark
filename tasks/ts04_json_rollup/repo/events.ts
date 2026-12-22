export type Event = { source: string; active: boolean };

export function normalize(item: unknown): Event | undefined {
  if (!item || typeof item !== "object" || Array.isArray(item)) return;
  const { source, active } = item as Record<string, unknown>;
  if (typeof source !== "string" || typeof active !== "boolean") return;
  const name = source.trim().toLowerCase();
  if (name) return { source: name, active };
}
