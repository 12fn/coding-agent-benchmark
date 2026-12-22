type Bucket = { tokens: number; time: number };

export class RateLimiter {
  private buckets = new Map<string, Bucket>();
  private capacity: number;
  private refillPerSecond: number;
  private now: () => number;

  constructor(capacity: number, refillPerSecond: number, now: () => number) {
    if (!Number.isSafeInteger(capacity) || capacity < 1 ||
        !Number.isFinite(refillPerSecond) || refillPerSecond < 0) {
      throw new RangeError("invalid limiter options");
    }
    this.capacity = capacity;
    this.refillPerSecond = refillPerSecond;
    this.now = now;
  }

  allow(key: string, cost = 1): boolean {
    if (!Number.isSafeInteger(cost) || cost < 1) {
      throw new RangeError("invalid request cost");
    }
    const time = this.now();
    const before = this.buckets.get(key) ?? { tokens: this.capacity, time };
    const elapsed = time - before.time;
    const replenished = this.refillPerSecond === 0 ? 0 : elapsed / 1000 * this.refillPerSecond;
    const available = Math.min(this.capacity, before.tokens + replenished);
    const accepted = available >= cost;
    this.buckets.set(key, { time, tokens: accepted ? available - cost : available });
    return accepted;
  }
}
