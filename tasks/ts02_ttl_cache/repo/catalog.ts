import type { TTLCache } from "./cache.ts";

export function labelFor(cache: TTLCache<string, string>, id: string): string {
  return cache.get(id) ?? `Unknown (${id})`;
}
