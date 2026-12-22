#!/usr/bin/env python3
"""Run a coding-agent harness over the local task set (or the smoke task) against one endpoint.

Per (harness, task):
  * the harness runs inside a locked-down container (lib/sbx.py): no network, non-root, read-only root. Its one
    writable mount is box/ = /work: repo/ (fresh git workdir), home/ ($HOME), art/ (its own transcript files)
  * a recproxy on the host, reached through a unix socket -> proxy.jsonl (every request/response,
    reasoning, tool calls, format errors, TTFT, usage)
  * diffing and grading of what the agent left behind also happen in containers, never on the host
  * harness stdout/stderr (its own transcript/event stream) kept verbatim
  * agent's diff (patch.diff), hidden-test grade (grade.json), summary (result.json)
  * one line appended to <out>/results.jsonl

  agent_run.py --harness codex --base-url http://127.0.0.1:8000/v1 --model qwen4 --tag qwen4-fp8 \
               [--tasks all|smoke|py01_x,ts02_y] [--timeout 1500] [--inject JSON]
"""
import argparse
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import sbx

CB = Path(os.environ.get("CB", "/models/bench/coding"))
SRC = Path(__file__).resolve().parent.parent
TASKS = SRC / "tasks"
PY = str(CB / "venvs/cbtools/bin/python")
GRADE_PY = str(CB / "venvs/grade/bin/python")

SMOKE_PROMPT = ("Harness connectivity check. Create a new file named smoke_ok.txt in the current directory whose only "
                "content is the line HARNESS_OK (use whatever file-editing or shell tool you have). Then reply DONE.")
SUFFIX = ("\n\n---\nYou are working autonomously in the current directory (a git repository). Make the change, "
          "run the visible tests to check your work, and stop when you are done. Do not ask questions; "
          "nobody will answer.")

HARNESSES = ["aider", "opencode", "codex", "claude-direct", "claude-litellm", "qwen-code", "goose",
             "continue", "cline", "mini-swe-agent", "openhands"]


def root_of(base_url):
    return re.sub(r"/v1/?$", "", base_url.rstrip("/"))


def test_cmd(lang):
    return {"python": f"{GRADE_PY} -m pytest -q", "typescript": "node --test",
            "go": "go test ./..."}.get(lang, "true")


def write(p, text):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


# ------------------------------------------------------------------ adapters
# Each returns (argv, extra_env). ctx paths (work, home, out, prompt_file) are container paths under /work; write
# files with cput(). c["pre"] collects shell lines to run in the container before the harness.

def cput(c, path, text):
    write(c["box"] / Path(path).relative_to("/work"), text)
    return path


def a_aider(c):
    meta = cput(c, c["home"] / "aider-model-metadata.json", json.dumps({f"openai/{c['model']}": {
        "max_input_tokens": c["ctx_len"], "max_output_tokens": 32768, "litellm_provider": "openai",
        "mode": "chat", "input_cost_per_token": 0, "output_cost_per_token": 0}}))
    argv = [str(CB / "venvs/aider/bin/aider"), "--model", f"openai/{c['model']}",
            "--openai-api-base", c["v1"], "--openai-api-key", "local", "--model-metadata-file", str(meta),
            "--edit-format", c.get("edit_format") or "diff", "--yes-always", "--no-auto-commits",
            "--no-show-model-warnings", "--no-check-update", "--no-analytics", "--no-gitignore", "--no-pretty",
            "--no-fancy-input", "--no-detect-urls", "--map-tokens", "2048",
            "--chat-history-file", str(c["out"] / "aider.chat.md"),
            "--llm-history-file", str(c["out"] / "aider.llm.txt"),
            "--input-history-file", str(c["home"] / "aider.input"),
            "--message-file", str(c["prompt_file"])]
    if c["lang"]:
        argv += ["--auto-test", "--test-cmd", test_cmd(c["lang"])]
    return argv, {}


def a_aider_files(c):
    """Aider with every non-test source file already in the chat, the way a person starts it. Plain `aider` has to ask
    for files, and the task prompt says nobody will answer. Not part of `all`: name it in HARNESS."""
    argv, env = a_aider(c)
    repo = c["box"] / "repo"
    files = sorted(str(f.relative_to(repo)) for f in repo.rglob("*") if f.suffix in (".py", ".ts", ".go")
                   and ".git" not in f.parts and not re.search(r"(^test_|_test\.go$|\.test\.ts$)", f.name))
    for f in files:
        argv += ["--file", f]
    return argv, env


def a_opencode(c):
    cfg = {"$schema": "https://opencode.ai/config.json", "autoupdate": False, "share": "disabled",
           "model": f"local/{c['model']}",
           "provider": {"local": {"npm": "@ai-sdk/openai-compatible", "name": "local",
                                  "options": {"baseURL": c["v1"], "apiKey": "local"},
                                  "models": {c["model"]: {"name": c["model"], "tool_call": True, "reasoning": True,
                                                          "limit": {"context": c["ctx_len"], "output": 32768}}}}},
           "permission": {"edit": "allow", "bash": "allow", "webfetch": "deny"}}
    cput(c, c["home"] / ".config/opencode/opencode.json", json.dumps(cfg, indent=1))
    return [str(CB / "npm/bin/opencode"), "run", "--format", "json", "--auto", "--print-logs",
            "--log-level", "INFO", "-m", f"local/{c['model']}", "--dir", str(c["work"]), c["prompt"]], {}


def a_codex(c):
    ch = c["home"] / ".codex"
    wire = c.get("wire_api") or "responses"
    cput(c, ch / "config.toml", f'''model = "{c['model']}"
model_provider = "local"
approval_policy = "never"
sandbox_mode = "danger-full-access"
model_context_window = {c['ctx_len']}
check_for_update_on_startup = false
web_search = "disabled"
[model_providers.local]
name = "local"
base_url = "{c['v1']}"
wire_api = "{wire}"
requires_openai_auth = false
[projects."{c['work']}"]
trust_level = "trusted"
[analytics]
enabled = false
''')
    return [str(CB / "bin/codex"), "exec", "--json", "--skip-git-repo-check", "-C", str(c["work"]), c["prompt"]], \
        {"CODEX_HOME": str(ch)}


def _claude_env(c, base):
    m = c["model"]
    return {"ANTHROPIC_BASE_URL": base, "ANTHROPIC_AUTH_TOKEN": "local", "ANTHROPIC_API_KEY": "",
            "ANTHROPIC_MODEL": m, "ANTHROPIC_SMALL_FAST_MODEL": m, "ANTHROPIC_DEFAULT_HAIKU_MODEL": m,
            "ANTHROPIC_DEFAULT_SONNET_MODEL": m, "ANTHROPIC_DEFAULT_OPUS_MODEL": m,
            "CLAUDE_CONFIG_DIR": str(c["home"] / ".claude"), "DISABLE_TELEMETRY": "1",
            "DISABLE_ERROR_REPORTING": "1", "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "API_TIMEOUT_MS": "1800000", "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "32000", "MAX_THINKING_TOKENS": "0",
            "IS_SANDBOX": "1"}


def _claude_argv(c):
    return [str(CB / "npm/bin/claude"), "-p", c["prompt"], "--dangerously-skip-permissions",
            "--output-format", "stream-json", "--verbose", "--model", c["model"]]


def a_claude_direct(c):
    # vLLM's native Anthropic Messages endpoint (/v1/messages), via recproxy
    return _claude_argv(c), _claude_env(c, c["root"])


def a_claude_litellm(c):
    # Claude Code -> LiteLLM (Anthropic->OpenAI translation) -> recproxy -> vLLM chat completions
    port = 4000
    key = "sk-" + os.urandom(24).hex()  # per-run master key; litellm refuses to start unauthenticated
    cfg = cput(c, c["home"] / "litellm.yaml", f'''model_list:
  - model_name: "*"
    litellm_params:
      model: openai/{c['model']}
      api_base: {c['v1']}
      api_key: local
litellm_settings:
  drop_params: true
  telemetry: false
''')
    c["pre"] += [f"({CB}/venvs/litellm/bin/litellm --config {cfg} --host 127.0.0.1 --port {port} "
                 f"> {c['out']}/litellm.log 2>&1 &)",
                 f"for i in $(seq 600); do (: </dev/tcp/127.0.0.1/{port}) 2>/dev/null && break; sleep 0.2; done; sleep 1"]
    return _claude_argv(c), {**_claude_env(c, f"http://127.0.0.1:{port}"), "ANTHROPIC_AUTH_TOKEN": key,
                             "LITELLM_MASTER_KEY": key, "LITELLM_TELEMETRY": "False",
                             "LITELLM_LOCAL_MODEL_COST_MAP": "True"}


def a_qwen(c):
    cput(c, c["home"] / ".qwen/settings.json", json.dumps({
        "privacy": {"usageStatisticsEnabled": False}, "telemetry": {"enabled": False},
        "general": {"disableAutoUpdate": True, "disableUpdateNag": True}}))
    return [str(CB / "npm/bin/qwen"), "--auth-type", "openai", "-m", c["model"], "--openai-base-url", c["v1"],
            "--openai-api-key", "local", "--yolo", "-o", "stream-json", "--chat-recording", "false",
            "--max-wall-time", f"{c['timeout']}s", c["prompt"]], \
        {"OPENAI_API_KEY": "local", "OPENAI_BASE_URL": c["v1"], "OPENAI_MODEL": c["model"]}


def a_goose(c):
    cput(c, c["home"] / ".config/goose/config.yaml", f'''GOOSE_PROVIDER: openai
GOOSE_MODEL: {c['model']}
OPENAI_HOST: {c['root']}
OPENAI_BASE_PATH: v1/chat/completions
GOOSE_MODE: auto
GOOSE_TELEMETRY_ENABLED: false
extensions:
  developer:
    enabled: true
    name: developer
    type: builtin
    timeout: 300
''')
    return [str(CB / "bin/goose"), "run", "--no-session", "--with-builtin", "developer", "-i", str(c["prompt_file"])], \
        {"OPENAI_API_KEY": "local", "GOOSE_DISABLE_KEYRING": "1", "GOOSE_PROVIDER": "openai",
         "GOOSE_MODEL": c["model"], "OPENAI_HOST": c["root"], "GOOSE_MODE": "auto",
         "GOOSE_CONTEXT_LIMIT": str(c["ctx_len"])}


def a_continue(c):
    cfg = cput(c, c["home"] / ".continue/config.yaml", f'''name: local
version: 1.0.0
schema: v1
models:
  - name: local
    provider: openai
    model: {c['model']}
    apiBase: {c['v1']}
    apiKey: local
    roles: [chat, edit, apply]
    capabilities: [tool_use]
    defaultCompletionOptions:
      contextLength: {c['ctx_len']}
      maxTokens: 32768
''')
    return [str(CB / "npm/bin/cn"), "-p", c["prompt"], "--config", str(cfg), "--auto"], \
        {"CONTINUE_CLI_DISABLE_TELEMETRY": "1", "CONTINUE_TELEMETRY_ENABLED": "0", "CONTINUE_GLOBAL_DIR":
         str(c["home"] / ".continue")}


def a_cline(c):
    d, cfgd = c["home"] / ".cline/data", c["home"] / ".cline"
    c["pre"] += [shlex.join([str(CB / "npm/bin/cline"), "auth", "-p", "openai", "-k", "local", "-m", c["model"],
                             "-b", c["v1"], "--config", str(cfgd), "--data-dir", str(d)])
                 + f" > {c['out']}/cline_auth.log 2>&1"]
    return [str(CB / "npm/bin/cline"), "-y", "--json", "-c", str(c["work"]), "--config", str(cfgd),
            "--data-dir", str(d), "-t", str(c["timeout"]), c["prompt"]], {"CLINE_TRUST_WORKSPACE": "1"}


def a_mini(c):
    cfg = cput(c, c["home"] / "mini.yaml", json.dumps({
        "model": {"model_name": f"openai/{c['model']}", "cost_tracking": "ignore_errors",
                  "context_window": c["ctx_len"],
                  "model_kwargs": {"api_base": c["v1"], "api_key": "local", "drop_params": True}},
        "agent": {"mode": "yolo", "confirm_exit": False, "step_limit": 100, "cost_limit": 0},
        "environment": {"cwd": str(c["work"]), "timeout": 300}}))
    default = CB / "venvs/minisweagent/lib/python3.12/site-packages/minisweagent/config/mini.yaml"
    return [str(CB / "venvs/minisweagent/bin/mini"), "-c", str(default), "-c", str(cfg), "-y",
            "--exit-immediately", "-l", "0", "-m", f"openai/{c['model']}", "-o", str(c["out"] / "mini.traj.json"), "-t", c["prompt"]], \
        {"MSWEA_CONFIGURED": "true", "MSWEA_MODEL_NAME": f"openai/{c['model']}", "MSWEA_GLOBAL_CONFIG_DIR": str(c["home"] / ".config/mini-swe-agent"), "MSWEA_COST_TRACKING": "ignore_errors",
         "LITELLM_LOCAL_MODEL_COST_MAP": "True"}


def a_openhands(c):
    return [str(CB / "venvs/openhands/bin/openhands"), "--headless", "--json", "--override-with-envs",
            "--exit-without-confirmation", "-f", str(c["prompt_file"])], \
        {"LLM_MODEL": f"openai/{c['model']}", "LLM_BASE_URL": c["v1"], "LLM_API_KEY": "local",
         "OPENHANDS_SUPPRESS_BANNER": "1", "OH_DISABLE_TELEMETRY": "1"}


ADAPTERS = {"aider": a_aider, "aider-files": a_aider_files, "opencode": a_opencode, "codex": a_codex, "claude-direct": a_claude_direct,
            "claude-litellm": a_claude_litellm, "qwen-code": a_qwen, "goose": a_goose, "continue": a_continue,
            "cline": a_cline, "mini-swe-agent": a_mini, "openhands": a_openhands}


# ------------------------------------------------------------------ proxy log summary
def summarize(proxy_log):
    s = {"requests": 0, "http_errors": 0, "prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
         "tool_calls": 0, "reasoning_chars": 0, "peeks": 0, "format_errors": {}, "model_time_s": 0.0, "ttft_s": []}
    if not Path(proxy_log).exists():
        return s
    for line in open(proxy_log):
        r = json.loads(line)
        if not r.get("kind"):
            continue
        s["requests"] += 1
        s["model_time_s"] += r.get("latency_s") or 0
        if r.get("ttft_s"):
            s["ttft_s"].append(r["ttft_s"])
        if (r.get("status") or 0) >= 400:
            s["http_errors"] += 1
        o = r.get("response") or {}
        u = o.get("usage") or {}
        s["prompt_tokens"] += u.get("prompt_tokens") or u.get("input_tokens") or 0
        if r["kind"] == "messages":  # Anthropic usage reports cached prompt tokens outside input_tokens
            s["prompt_tokens"] += (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
        s["completion_tokens"] += u.get("completion_tokens") or u.get("output_tokens") or 0
        det = u.get("completion_tokens_details") or u.get("output_tokens_details") or {}
        s["reasoning_tokens"] += det.get("reasoning_tokens") or 0
        s["tool_calls"] += len(o.get("tool_calls") or [])
        s["reasoning_chars"] += len(o.get("reasoning") or "")
        # the suite is not mounted in the sandbox; still flag tool calls that go looking for it
        s["peeks"] += sum("model-bench/coding" in str(tc.get("arguments")) for tc in o.get("tool_calls") or [])
        for e in o.get("errors") or []:
            s["format_errors"][e] = s["format_errors"].get(e, 0) + 1
    t = sorted(s.pop("ttft_s"))
    s["ttft_p50_s"] = t[len(t) // 2] if t else None
    s["model_time_s"] = round(s["model_time_s"], 2)
    return s


# ------------------------------------------------------------------ one run
AGENT_TIMEOUT = 1500  # per-task agent budget; meta.json's timeout_s (15-60 s) is only the grader's test timeout
RESULTS_LOCK = __import__("threading").Lock()
# Continue CLI silently ends the turn when a streamed chunk carries `usage` (vLLM --enable-force-include-usage
# sends it on every chunk): verified 2026-12-19 against the fake server. The proxy strips it for these harnesses
# unless --no-compat is given (then the run measures the raw incompatibility).
COMPAT_STRIP_USAGE = {"continue"}
# Goose keeps only the first entry when one streamed chunk holds two for the same tool call. vLLM's qwen4 parser sends
# name and arguments that way, so Goose runs every tool without arguments (2026-12-21, 513 failed calls on the smoke task).
COMPAT_MERGE_DELTAS = {"goose"}


POST = r"""
# Diff against the pristine base with a git dir the agent never had access to (its own .git/config is untrusted).
mkdir -p /tmp/home; cp -r /stage/base.git /tmp/g; export GIT_DIR=/tmp/g GIT_WORK_TREE=/work/repo
if cd -P /work/repo 2>/dev/null && [ "$PWD" = /work/repo ]; then
  git add -A && git diff --cached HEAD
  [ -f smoke_ok.txt ] && [ ! -L smoke_ok.txt ] && grep -qE "HARNESS_OK|FAKE_SMOKE_OK" smoke_ok.txt && echo SBX_SMOKE_OK >&2
fi
chmod -R a+rwX /work 2>/dev/null
"""


def prepare(task, out):
    """Build the box the agent gets and the host-side stage. Returns (box, prompt, lang). Used by sandbox_test.sh too."""
    if out.exists():
        for b in out.glob("box"):
            sbx.rmbox(b)
        shutil.rmtree(out)
    box, stage = sbx.new_box(out / "box"), out / "stage"
    (box / "art").mkdir()
    stage.mkdir()
    work = box / "repo"
    if task == "smoke":
        work.mkdir()
        write(work / "README.md", "# smoke\n")
        prompt, lang = SMOKE_PROMPT, None
    else:
        td = TASKS / task
        shutil.copytree(td / "repo", work)
        prompt, lang = (td / "TASK.md").read_text() + SUFFIX, json.loads((td / "meta.json").read_text())["lang"]
    genv = {"PATH": "/usr/bin:/bin", "HOME": str(stage), "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "bench",
            "GIT_AUTHOR_EMAIL": "bench@local", "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@local"}
    for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"], ["git", "commit", "-qm", "base"]):
        subprocess.run(cmd, cwd=work, env=genv, check=True)
    shutil.copytree(work / ".git", stage / "base.git")
    write(box / "prompt.md", prompt)
    write(out / "prompt.md", prompt)
    return box, prompt, lang


def run_one(args, harness, task):
    out = CB / "results" / args.tag / "agentic" / harness / task
    box, prompt, lang = prepare(task, out)
    tmo = min(args.timeout or 300, 300) if task == "smoke" else (args.timeout or AGENT_TIMEOUT)
    mem = f"{min(6, max(2, 12 // max(1, args.parallel)))}g"

    sock = CB / "sbx" / f"s{os.urandom(5).hex()}"  # short path: unix socket names are limited to 108 bytes
    sock.mkdir(parents=True)
    proxy_log = out / "proxy.jsonl"
    pargs = [PY, str(SRC / "lib/recproxy.py"), "--upstream", root_of(args.base_url), "--unix", str(sock / "m.sock"),
             "--log", str(proxy_log)]
    if args.inject:
        pargs += ["--inject", args.inject]
    if harness.startswith("claude"):
        pargs += ["--model-override", args.model]
    if harness in COMPAT_STRIP_USAGE and not args.no_compat:
        pargs += ["--strip-chunk-usage"]  # see COMPAT_STRIP_USAGE
    if harness in COMPAT_MERGE_DELTAS and not args.no_compat:
        pargs += ["--merge-tool-deltas"]  # see COMPAT_MERGE_DELTAS
    res_compat = [name for name, used_by in (("strip-chunk-usage", COMPAT_STRIP_USAGE), ("merge-tool-deltas", COMPAT_MERGE_DELTAS))
                  if harness in used_by and not args.no_compat]
    proxy = subprocess.Popen(pargs, stdout=open(out / "proxy.out", "w"), stderr=subprocess.STDOUT,
                             start_new_session=True)
    for _ in range(300):
        if (sock / "m.sock").exists():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("recproxy failed to start")
    root = f"http://127.0.0.1:{sbx.PORT}"
    W = Path("/work")
    ctx = {"model": args.model, "v1": root + "/v1", "root": root, "box": box,
           "work": W / "repo", "home": W / "home", "out": W / "art", "prompt": prompt, "prompt_file": W / "prompt.md",
           "lang": lang, "timeout": tmo, "ctx_len": args.ctx_len, "pre": [], "edit_format": args.edit_format,
           "wire_api": args.wire_api}
    res = {"harness": harness, "task": task, "model": args.model, "tag": args.tag, "base_url": args.base_url,
           "compat_shims": res_compat, "sandbox": sbx.IMAGE,
           "lang": lang, "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    t0 = time.time()
    try:
        argv, xenv = ADAPTERS[harness](ctx)
        env = {"XDG_CONFIG_HOME": "/work/home/.config", "XDG_DATA_HOME": "/work/home/.local/share",
               "XDG_STATE_HOME": "/work/home/.local/state", "NO_COLOR": "1", "TERM": "dumb", "CI": "1", **xenv}
        write(out / "cmd.json", json.dumps({"pre": ctx["pre"], "argv": argv, "env": xenv}, indent=1))
        sbx.open_box(box)
        script = "\n".join(["cd /work/repo", *ctx["pre"], 'exec "$@"'])
        with open(out / "stdout.log", "w") as so, open(out / "stderr.log", "w") as se:
            res["exit_code"], res["timed_out"], note = sbx.run(
                ["bash", "-c", script, harness, *argv], timeout=tmo, stdout=so, stderr=se, profile="agent", box=box,
                sock=sock, env=env, mem=mem, cwd="/work/repo")
        if note:
            res["killed"] = note
    except Exception as e:
        res["harness_error"] = repr(e)
    finally:
        res["wall_s"] = round(time.time() - t0, 1)
        time.sleep(0.5)
        os.killpg(proxy.pid, signal.SIGTERM)
        shutil.rmtree(sock, ignore_errors=True)

    with open(out / "patch.diff", "wb") as pf, open(out / "post.log", "wb") as pe:
        sbx.run(["bash", "-c", POST], timeout=300, stdout=pf, stderr=pe, profile="agent", box=box, stage=out / "stage")
    shutil.rmtree(out / "stage")
    with open(out / "patch.diff", errors="replace") as pf:
        res["files_changed"] = sum(ln.startswith("diff --git") for ln in pf)
    if task == "smoke":
        res["ok"] = "SBX_SMOKE_OK" in (out / "post.log").read_text(errors="replace")
    else:
        # grade.sh mounts the box read-only and overlays the hidden tests inside the container
        g = subprocess.run(["bash", str(TASKS / "grade.sh"), task, str(box), "repo"], capture_output=True, text=True,
                           errors="replace", timeout=900)
        write(out / "grade.log", g.stdout + g.stderr)
        last = [ln for ln in g.stdout.strip().splitlines() if ln.startswith("{")]
        grade = json.loads(last[-1]) if last else {"ok": False, "error": "no grade json"}
        write(out / "grade.json", json.dumps(grade))
        res["ok"] = bool(grade.get("ok"))
        res["tests_passed"], res["tests_failed"] = grade.get("passed"), grade.get("failed")
    res.update(summarize(proxy_log))
    write(out / "result.json", json.dumps(res, indent=1))
    with RESULTS_LOCK, open(CB / "results" / args.tag / "agentic" / "results.jsonl", "a") as f:
        f.write(json.dumps(res) + "\n")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harness", required=True, help="comma list or 'all': " + ",".join(HARNESSES))
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--timeout", type=int, default=0, help="per-task agent seconds (0 = 1500)")
    ap.add_argument("--ctx-len", type=int, default=0, help="0 = read max_model_len from /models (fallback 131072)")
    ap.add_argument("--inject", default=None, help="JSON merged into every model request by the proxy")
    ap.add_argument("--edit-format", default=None, help="aider only: diff|whole|udiff|diff-fenced")
    ap.add_argument("--wire-api", default=None, help="codex only: responses|chat")
    ap.add_argument("--parallel", type=int, default=1, help="concurrent (harness, task) runs")
    ap.add_argument("--no-compat", action="store_true", help="disable client-compat shims in the proxy")
    a = ap.parse_args()
    if not a.ctx_len:
        import urllib.request
        try:
            ms = json.load(urllib.request.urlopen(a.base_url.rstrip("/") + "/models", timeout=10))["data"]
            m = next((x for x in ms if x["id"] == a.model), ms[0])
            a.ctx_len = int(m.get("max_model_len") or 131072)
        except Exception:
            a.ctx_len = 131072
    hs = HARNESSES if a.harness == "all" else a.harness.split(",")
    if a.tasks == "all":
        ts = sorted(p.name for p in TASKS.iterdir() if (p / "meta.json").exists())
    else:
        ts = a.tasks.split(",")
    (CB / "results" / a.tag / "agentic").mkdir(parents=True, exist_ok=True)
    from concurrent.futures import ThreadPoolExecutor

    def go(ht):
        h, t = ht
        try:
            r = run_one(a, h, t)
        except Exception as e:  # one broken run must not kill the batch
            print(f"{h:15s} {t:28s} RUNNER ERROR {e!r}", flush=True)
            return
        fe = sum(r.get("format_errors", {}).values())
        print(f"{h:15s} {t:28s} ok={r.get('ok')!s:5s} wall={r['wall_s']:7.1f}s req={r['requests']:3d} "
              f"tok={r['prompt_tokens']}/{r['completion_tokens']} tc={r['tool_calls']} fmt_err={fe} "
              f"exit={r.get('exit_code')} {r.get('harness_error', '')}", flush=True)

    # interleave harnesses so parallel slots spread over different harnesses
    pairs = [(h, t) for t in ts for h in hs]
    with ThreadPoolExecutor(max_workers=max(1, a.parallel)) as ex:
        list(ex.map(go, pairs))


if __name__ == "__main__":
    main()
