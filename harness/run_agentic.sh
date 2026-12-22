#!/usr/bin/env bash
# Agentic coding harnesses x local task set (18 tasks, hidden tests) against one endpoint.
#   run_agentic.sh BASE_URL MODEL TAG
# env: HARNESS (comma list or all: aider,opencode,codex,claude-direct,claude-litellm,qwen-code,goose,continue,cline,
#               mini-swe-agent,openhands; also aider-files, not in all)  TASKS (all | smoke | comma ids)  TIMEOUT (per task s, 0 = 1500)
#      HARNESS_PARALLEL (concurrent runs, default 4)
#      PROXY_INJECT (JSON merged into every model request, e.g. reasoning effort)
# Every harness runs in a container with no network except the model endpoint (lib/sbx.py, sandbox_test.sh).
# Output: results/<TAG>/agentic/<harness>/<task>/{proxy.jsonl,stdout.log,stderr.log,patch.diff,grade.json,result.json}
#         results/<TAG>/agentic/results.jsonl (one line per run)
source "$(dirname "$0")/lib/common.sh"; cb_init "$@"; cb_sandbox agent grade
$PYT "$CB_SRC/lib/agent_run.py" --harness "${HARNESS:-all}" --base-url "$BASE_URL" --model "$MODEL" --tag "$TAG" \
  --tasks "${TASKS:-all}" --timeout "${TIMEOUT:-0}" --parallel "${HARNESS_PARALLEL:-4}" ${PROXY_INJECT:+--inject "$PROXY_INJECT"} 2>&1 | tee -a "$OUT/run.log" || failed agent_run
$PYT "$CB_SRC/lib/report.py" "$CB/results/$TAG" 2>/dev/null | tail -n 40
exit $FAIL
