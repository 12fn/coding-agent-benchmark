# Coding benchmark

Each starting repository lives under `<id>/repo/`. Give the agent the corresponding `TASK.md`.
Use `./grade.sh <task_id> <workdir>` on a writable copy. Run `./validate.sh` to check the baseline and reference solution for every task.

| Task | Language | Difficulty | Category | Summary |
| --- | --- | --- | --- | --- |
| [py01_csv_etl](py01_csv_etl/TASK.md) | python | medium | multi-file change | Summarize order exports by region. |
| [py02_schema_validation](py02_schema_validation/TASK.md) | python | medium | feature addition | Validate nested JSON records and return JSON Pointer errors. |
| [py03_text_chunker](py03_text_chunker/TASK.md) | python | medium | feature addition | Chunk retrieval documents with overlapping windows and source offsets. |
| [py04_config_loader](py04_config_loader/TASK.md) | python | easy | bug fix | Apply explicit environment overrides to service settings. |
| [py05_sql_builder](py05_sql_builder/TASK.md) | python | easy | feature addition | Build parameterized inventory queries with filters and limits. |
| [py06_log_parser](py06_log_parser/TASK.md) | python | easy | parser | Parse service log lines and preserve message text. |
| [py07_ontology_linker](py07_ontology_linker/TASK.md) | python | hard | feature addition | Resolve ontology aliases and ambiguous overlapping mentions. |
| [ts01_retry_backoff](ts01_retry_backoff/TASK.md) | typescript | medium | feature addition | Retry transient operations with capped exponential backoff. |
| [ts02_ttl_cache](ts02_ttl_cache/TASK.md) | typescript | hard | feature addition | Combine least-recently-used eviction with per-entry expiration. |
| [ts03_rate_limiter](ts03_rate_limiter/TASK.md) | typescript | medium | feature addition | Refill independent request token buckets with a supplied clock. |
| [ts04_json_rollup](ts04_json_rollup/TASK.md) | typescript | easy | bug fix | Roll up active JSON events by normalized source. |
| [ts05_billing_refactor](ts05_billing_refactor/TASK.md) | typescript | medium | behavior-preserving refactor | Extract shared billing calculations while preserving invoices and receipts. |
| [ts06_tags_cli](ts06_tags_cli/TASK.md) | typescript | easy | CLI tool | Add a standard-input CLI for tag frequency summaries. |
| [go01_uptime_windows](go01_uptime_windows/TASK.md) | go | easy | bug fix | Avoid double-counting overlapping service uptime intervals. |
| [go02_worker_pool](go02_worker_pool/TASK.md) | go | hard | Go concurrency | Run bounded parallel work with ordered results and cancellation. |
| [go03_stream_merge](go03_stream_merge/TASK.md) | go | medium | Go concurrency | Fan in event streams while honoring closure and cancellation. |
| [go04_storage_size](go04_storage_size/TASK.md) | go | medium | parser | Parse exact binary storage sizes with fractional units. |
| [go05_dispatch_manifest](go05_dispatch_manifest/TASK.md) | go | medium | multi-file change | Batch tenant records under byte and count limits and emit a JSON manifest. |
