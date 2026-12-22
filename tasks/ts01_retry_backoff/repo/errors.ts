export function isTransientStatus(status: number): boolean {
  return status === 429 || (status >= 500 && status <= 599);
}
