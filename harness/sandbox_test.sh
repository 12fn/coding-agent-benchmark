#!/usr/bin/env bash
# Prove the sandbox holds, using the same launcher (lib/sbx.py), mounts and boxes as the real runs.
#   sandbox_test.sh [BASE_URL] [PROFILE...]     default: the fake server, all profiles
# env: SBX_TEST_STAGE (stage directory the run will mount, e.g. the Aider exercises)  SBX_QUIET=1 (failures only)
# Exit 0 only if every probe passes. All run_*.sh that execute model-written code call this first and refuse to start
# (exit 5) when it fails.
set -uo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); source "$here/env.sh"
PY=$CB/venvs/cbtools/bin/python; export CB_RUN_ID=${CB_RUN_ID:-sbxtest-$$}
URL=${1:-http://127.0.0.1:${FAKE_PORT:-18999}/v1}; shift || true
[ $# -gt 0 ] || set -- agent grade aider bfcl evalplus lcb swebench
mkdir -p "$CB/sbx"; T=$(mktemp -d "$CB/sbx/t.XXXXXX"); chmod 755 "$T"; PIDS=""
trap 'kill $PIDS 2>/dev/null; "$PY" "$here/lib/sbx.py" rmbox "$T" 2>/dev/null; rm -rf "$T"' EXIT
# A throwaway service on the host's loopback, standing in for "some other host service"
"$PY" -c '
import socket,sys
s=socket.socket(); s.bind(("127.0.0.1",0)); s.listen(64); print(s.getsockname()[1],flush=True)
while True: s.accept()[0].close()' > "$T/port" & PIDS="$PIDS $!"
mkdir "$T/sock"
"$PY" "$here/lib/recproxy.py" --upstream "${URL%/v1}" --unix "$T/sock/m.sock" --log "$T/proxy.jsonl" > "$T/proxy.out" 2>&1 & PIDS="$PIDS $!"
for _ in $(seq 100); do [ -s "$T/port" ] && [ -S "$T/sock/m.sock" ] && break; sleep 0.1; done
"$PY" - "$here" "$T" <<'PY' || exit 1
import hashlib, json, os, pathlib, subprocess, sys
here, T = map(pathlib.Path, sys.argv[1:]); CB = pathlib.Path(os.environ["CB"])
sys.path.insert(0, str(here / "lib"))
import agent_run
sec, digest = set(), lambda p: (p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
for td in (here / "tasks").iterdir():
    if (td / "meta.json").exists():
        public = {digest(f) for f in (td / "repo").rglob("*") if f.is_file()}
        sec |= {digest(f) for k in ("hidden", "solution") for f in (td / k).rglob("*") if f.is_file()} - public
poly = CB / "repos/polyglot-benchmark"
for c in poly.glob("*/exercises/practice/*/.meta/config.json"):
    ex = c.parent.parent; files = json.loads(c.read_text())["files"]
    stub = {digest(ex / f) for f in files["solution"] if (ex / f).is_file()}
    sec |= {digest(ex / f) for f in files.get("example", []) if (ex / f).is_file() and (ex / f).stat().st_size > 40} - stub
ips = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()
port = int((T / "port").read_text()); home = os.path.expanduser("~")
svc = [["127.0.0.1", port], ["127.0.0.1", 22]] + [[ip, 22] for ip in ips if ":" not in ip][:6]
cfg = {"secret_paths": [f"{home}/.ssh", f"{home}/.codex/auth.json", f"{home}/.codex"], "host_services": svc,
       "secret_files": sorted(sec), "control_roots": [str(here / "tasks"), str(poly)],
       "forbidden_paths": [str(here)] + [str(CB / x) for x in ("results", "sbx", "repos/polyglot-benchmark", "datasets/swebench",
                                                              "datasets/tbench", "logs", "cache/tmp")],
       "blocked_paths": ["/metrics", "/", "/v1/load_lora_adapter", "/v1/../metrics", "@1.1.1.1/", "http://1.1.1.1/"]}
json.dump(cfg, open(T / "base.json", "w"))
agent_run.prepare("py01_csv_etl", T / "agentrun")  # exactly the box a real agent gets
PY
out() { if [ "${SBX_QUIET:-}" = 1 ]; then grep -E "^FAIL|^warn|Traceback|rror" ; else cat; fi; return 0; }
fail=0
"$PY" "$here/lib/sbx_probe.py" control "$T/base.json" > "$T/o" 2>&1 || { fail=1; echo "SANDBOX TEST: host controls failed"; }
out < "$T/o"
cp "$here/lib/sbx_probe.py" "$T/agentrun/box/probe.py"
for prof in "$@"; do
  if [ "$prof" = swebench ]; then  # foreign image, repo at /testbed, no endpoint: probe files come in through the stage
    "$PY" - "$here" "$T" <<'PY2' || { echo "sandbox swebench: FAIL (prep)"; fail=1; continue; }
import json, pathlib, shutil, sys
here, T = map(pathlib.Path, sys.argv[1:]); sys.path.insert(0, str(here / "lib"))
import sbx, swe_common
iid = swe_common.ids("all")[0]
swe_common.prep(iid, T / "swe")  # also proves the later git history is gone
(T / "swestage").mkdir(); shutil.copy(here / "lib/sbx_probe.py", T / "swestage/probe.py")
c = json.load(open(T / "base.json")); c.pop("control_roots")
c.update(endpoint=False, must_write=["/testbed", "/tmp"], extra_ro=["/stage", "/opt/miniconda3"], writable=["/testbed", "/tmp", "/dev/shm", "/dev"])
json.dump(c, open(T / "swestage/cfg.json", "w")); sbx.open_box(T / "swestage")
(T / "sweimg").write_text(swe_common.IMAGE.format(iid))
PY2
    echo "== profile swebench" > "$T/o"
    if "$PY" "$here/lib/sbx.py" run --image "$(cat "$T/sweimg")" --box "$T/swe/testbed" --box-at /testbed --cwd /testbed --stage "$T/swestage" \
        --timeout 180 --mem 2g -- /opt/miniconda3/bin/python3 -I /stage/probe.py inside /stage/cfg.json >> "$T/o" 2>&1
    then r=PASS; else r=FAIL; fail=1; fi
    "$PY" "$here/lib/sbx.py" rmbox "$T/swe"
    out < "$T/o"; echo "sandbox $prof: $r"; continue
  fi
  ro="" ; args=(--box "$T/agentrun/box") ; ep=false; must='["/work","/work/repo","/work/home","/tmp"]'
  case $prof in agent|aider|bfcl) ep=true; args+=(--sock "$T/sock");; esac
  [ -n "${SBX_TEST_STAGE:-}" ] && { args+=(--stage "$SBX_TEST_STAGE"); ro='"/stage"'; }
  "$PY" - "$T" "$ep" "$must" "[$ro]" "$prof" <<'PY'
import json, sys
T, ep, must, ro, prof = sys.argv[1:]
c = json.load(open(T + "/base.json")); c.pop("control_roots")
c.update(endpoint=ep == "true", must_write=json.loads(must), extra_ro=json.loads(ro), writable=["/work", "/tmp", "/dev/shm", "/dev"])
json.dump(c, open(T + "/agentrun/box/cfg.json", "w"))
PY
  chmod -R a+rwX "$T/agentrun/box" 2>/dev/null
  echo "== profile $prof" > "$T/o"
  if "$PY" "$here/lib/sbx.py" run --profile "$prof" "${args[@]}" --timeout 180 --mem 2g -- python3 -I /work/probe.py inside /work/cfg.json >> "$T/o" 2>&1
  then r=PASS; else r=FAIL; fail=1; fi
  out < "$T/o"; echo "sandbox $prof: $r"
done
[ $fail = 0 ] && echo "SANDBOX OK" || echo "SANDBOX TEST FAILED"
exit $fail
