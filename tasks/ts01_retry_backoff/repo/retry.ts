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
  return await operation(1);
}
