# Combine least-recently-used eviction with per-entry expiration

Update the exported `TTLCache<K, V>` class in `cache.ts`. Keep its constructor
`(capacity: number, ttlMs: number, now: () => number)`, `set(key, value): void`,
`get(key): V | undefined`, and read-only numeric `size` getter.
Throw RangeError if capacity is not a positive safe integer or ttlMs is negative
or non-finite. The supplied clock returns finite, nondecreasing milliseconds.
Use one clock reading per public operation and do not read it in the constructor.

Each set establishes an expiration at the current time plus ttlMs, and marks the key
the most recently used. A successful get marks the key most recently used without
extending its lifetime. At or after its expiration the entry is absent. Size is the
number of live entries. Before evicting a key for capacity, discard any expired keys.
If a new key still needs space, evict the least recently used live key. Replacing a
live entry needs no additional slot. A zero lifetime retains no entries.
Keys follow Map equality, and an undefined value occupies a slot and can be touched
like any other value. Keep the catalog adapter `labelFor(cache, id)` returning the
cached string or `Unknown (<id>)` for a miss.

## Visible tests

From the repository root, run:

```sh
node --test
```
