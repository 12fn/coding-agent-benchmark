# Shared helpers for run_*.sh. Usage in a script:  source "$(dirname "$0")/lib/common.sh"; cb_init "$@"
# Positional args: BASE_URL MODEL TAG  (env overrides: BASE_URL, MODEL, TAG). Extra knobs via env.
# Box limits (POWER-INCIDENT.md): every run goes into a 16G memory-capped scope on at most 6 cores.
if [ "${CB_SCOPED:-}" != 1 ]; then
  export CB_SCOPED=1
  exec systemd-run --user --scope -q -p MemoryMax=${CB_MEM:-16G} taskset -c "${CB_CPUS:-26-31}" bash "$0" "$@"
fi
# Scrub the environment: models under test run arbitrary code, so no host credentials/tokens may leak in.
for _v in $(compgen -e); do
  case $_v in
    PATH|HOME|USER|LOGNAME|SHELL|LANG|LC_*|TERM|TZ|BASE_URL|MODEL|TAG|CB_*|BFCL_*|TAU2_*|EP_*|LCB_*|AIDER_*|SWE_*|TB_*|\
    FAKE_PORT|AGENT_ARGS|PROXY_INJECT|EVAL_*|HARNESS*|TASKS|TIMEOUT) ;;
    *) unset "$_v" ;;
  esac
done
source "$(dirname "${BASH_SOURCE[0]}")/../env.sh"
set -uo pipefail
# One model endpoint at a time, never two GPUs: refuse a second concurrent run script, and refuse if more than one
# local bench server (serve/ ports 8101-8104) is up. The lock is released when this script exits.
export CB_RUN_ID=${CB_RUN_ID:-$(basename "$0" .sh)-$$}
export CB_CPUS=${CB_CPUS:-26-31}
CB_PIDS=""
cb_cleanup() {
  for p in $CB_PIDS; do kill "$p" 2>/dev/null; done
  "$CB/venvs/cbtools/bin/python" "$CB_SRC/lib/sbx.py" reap
  rm -rf "$CB/sbx/$CB_RUN_ID" ${CB_SOCKS:-} 2>/dev/null
}
trap cb_cleanup EXIT; trap 'exit 130' INT TERM
FAIL=0
failed() { echo "STAGE FAILED: $*" >&2; FAIL=1; }
cb_guard() {
  exec 9>"$CB/run.lock"
  flock -n 9 || { echo "another run_*.sh holds $CB/run.lock; one endpoint at a time (POWER-INCIDENT.md)" >&2; exit 4; }
  [ "${BASE_URL#*//}" = "127.0.0.1:${FAKE_PORT:-18999}/v1" ] && return 0   # scripted fake server: no GPU load
  local up="" p
  for p in 8101 8102 8103 8104; do (echo > /dev/tcp/127.0.0.1/$p) 2>/dev/null && up="$up $p"; done
  set -- $up
  [ $# -le 1 ] || { echo "more than one model server is up (ports:$up); stop all but one (POWER-INCIDENT.md)" >&2; exit 4; }
  if [ $# = 1 ] && [ "${BASE_URL##*:}" != "$1/v1" ]; then
    echo "server on port $1 is up but BASE_URL is $BASE_URL; refusing to load a second endpoint" >&2; exit 4
  fi
}
cb_init() {
  BASE_URL=${1:-${BASE_URL:-}}; MODEL=${2:-${MODEL:-}}; TAG=${3:-${TAG:-}}
  if [ -z "$BASE_URL" ] || [ -z "$MODEL" ] || [ -z "$TAG" ]; then
    echo "usage: $0 BASE_URL MODEL TAG   (e.g. http://127.0.0.1:8000/v1 qwen4-35b-a3b qwen4-fp8-rtx6000)" >&2; exit 2
  fi
  BASE_URL=${BASE_URL%/}; ROOT_URL=${BASE_URL%/v1}
  BENCH=${BENCH:-$(basename "$0" .sh | sed 's/^run_//')}
  cb_guard
  OUT=$CB/results/$TAG/$BENCH; mkdir -p "$OUT"
  PYT=$CB/venvs/cbtools/bin/python
  # provenance
  { echo "{\"bench\":\"$BENCH\",\"base_url\":\"$BASE_URL\",\"model\":\"$MODEL\",\"tag\":\"$TAG\",\"started\":\"$(date -Is)\",\"host\":\"$(hostname)\",\"script\":\"$0\",\"args\":\"${*:4}\"}"; } >> "$OUT/runs.jsonl"
  curl -sf -m 10 "$BASE_URL/models" > "$OUT/models.json" || { echo "endpoint $BASE_URL not answering /models" >&2; exit 3; }
  cp "$CB_SRC"/../serve/CONFIGS.md "$OUT/serve-CONFIGS.md" 2>/dev/null || true
}
# Scripts that execute model-written code call this before anything else: no proven sandbox, no run.
cb_sandbox() { # PROFILE...
  echo "sandbox check ($*)"
  SBX_QUIET=1 "$CB_SRC/sandbox_test.sh" "$BASE_URL" "$@" 9>&- 2>&1 | tee "$OUT/sandbox_test.log"
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "sandbox_test.sh failed; refusing to run model-written code unsandboxed" >&2; exit 5; }
}
SBX="$CB/venvs/cbtools/bin/python $CB_SRC/lib/sbx.py"
# new_box -> BOX, a fresh box under $CB/sbx (in/ for inputs, out/ for results)
new_box() { BOX=$CB/sbx/$CB_RUN_ID/box.$RANDOM; mkdir -p "$BOX"/{home,in,out}; }
# take_box SUBDIR DEST: copy regular files out, then delete the box
take_box() { $SBX collect "$BOX" "$1" "$2" || failed "collect $1"; $SBX rmbox "$BOX"; }
# start_proxy_sock NAME [args...] -> SOCK (directory to pass to sbx.py --sock); inside, the endpoint is http://127.0.0.1:8000
start_proxy_sock() {
  local name=$1; shift
  SOCK=$CB/sbx/s$RANDOM$RANDOM; mkdir -p "$SOCK"; CB_SOCKS="${CB_SOCKS:-} $SOCK"
  $PYT "$CB_SRC/lib/recproxy.py" --upstream "$ROOT_URL" --unix "$SOCK/m.sock" --log "$OUT/$name.proxy.jsonl" \
       ${PROXY_INJECT:+--inject "$PROXY_INJECT"} "$@" > "$OUT/$name.proxy.out" 2>&1 9>&- &
  CB_PIDS="$CB_PIDS $!"
  for _ in $(seq 100); do [ -S "$SOCK/m.sock" ] && return; sleep 0.1; done
  echo "recproxy did not start" >&2; exit 3
}
# start_proxy NAME [extra recproxy args...] -> sets PROXY_URL (…/v1) and PROXY_ROOT; logs to $OUT/NAME.proxy.jsonl
start_proxy() {
  local name=$1; shift
  local port; port=$($PYT -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
  $PYT "$CB_SRC/lib/recproxy.py" --upstream "$ROOT_URL" --port "$port" --log "$OUT/$name.proxy.jsonl" \
       ${PROXY_INJECT:+--inject "$PROXY_INJECT"} "$@" > "$OUT/$name.proxy.out" 2>&1 9>&- &
  CB_PIDS="$CB_PIDS $!"
  for _ in $(seq 100); do (echo > /dev/tcp/127.0.0.1/$port) 2>/dev/null && break; sleep 0.1; done
  PROXY_ROOT="http://127.0.0.1:$port"; PROXY_URL="$PROXY_ROOT/v1"
}
