export function bucketKey(tenant: string, resource: string): string {
  return [tenant, resource].map(encodeURIComponent).join(":");
}
