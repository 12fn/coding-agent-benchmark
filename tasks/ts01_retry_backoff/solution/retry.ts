export type RetryOptions = {
  attempts: number;
  baseMs: number;
  maxMs: number;
  sleep: (ms: number) => Promise<void>;
  shouldRetry?: (error: unknown, attempt: number) => boolean;
};

export async function retry<T>(
  operation: (attempt: number) => T | Promise<T>,
  options: RetryOptions,
): Promise<T> {
  const { attempts, baseMs, maxMs, sleep, shouldRetry } = options;
  if (![attempts, baseMs, maxMs].every(Number.isSafeInteger) ||
      attempts < 1 || baseMs < 0 || maxMs < 0) {
    throw new RangeError("invalid retry options");
  }

  let delay = Math.min(baseMs, maxMs);
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await operation(attempt);
    } catch (error) {
      if (attempt === attempts || shouldRetry?.(error, attempt) === false) {
        throw error;
      }
    }
    await sleep(delay);
    delay = Math.min(maxMs, delay * 2);
  }
}
