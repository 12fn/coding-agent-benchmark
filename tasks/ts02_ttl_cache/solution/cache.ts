type Entry<V> = { value: V; expires: number };

export class TTLCache<K, V> {
  private entries = new Map<K, Entry<V>>();
  private capacity: number;
  private ttlMs: number;
  private now: () => number;

  constructor(capacity: number, ttlMs: number, now: () => number) {
    if (!Number.isSafeInteger(capacity) || capacity < 1 ||
        !Number.isFinite(ttlMs) || ttlMs < 0) {
      throw new RangeError("invalid cache options");
    }
    this.capacity = capacity;
    this.ttlMs = ttlMs;
    this.now = now;
  }

  get size(): number {
    this.removeExpired(this.now());
    return this.entries.size;
  }

  get(key: K): V | undefined {
    const time = this.now();
    const entry = this.entries.get(key);
    if (entry === undefined) return undefined;
    this.entries.delete(key);
    if (time >= entry.expires) return undefined;
    this.entries.set(key, entry);
    return entry.value;
  }

  set(key: K, value: V): void {
    const time = this.now();
    this.removeExpired(time);
    this.entries.delete(key);
    if (this.ttlMs === 0) return;
    if (this.entries.size >= this.capacity) {
      const oldest = this.entries.keys().next();
      if (!oldest.done) this.entries.delete(oldest.value);
    }
    this.entries.set(key, { value, expires: time + this.ttlMs });
  }

  private removeExpired(time: number): void {
    for (const [key, entry] of this.entries) {
      if (time >= entry.expires) this.entries.delete(key);
    }
  }
}
