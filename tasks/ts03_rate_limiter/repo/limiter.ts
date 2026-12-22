export class RateLimiter {
  private remaining = new Map<string, number>();
  private capacity: number;

  constructor(capacity: number, _refillPerSecond: number, _now: () => number) {
    this.capacity = capacity;
  }

  allow(key: string, cost = 1): boolean {
    const tokens = this.remaining.get(key) ?? this.capacity;
    if (tokens < cost) return false;
    this.remaining.set(key, tokens - cost);
    return true;
  }
}
