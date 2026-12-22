#!/usr/bin/env python3
"""Sandbox launcher: the only place that starts containers for agents, model-written code and its grading.

Every container: no network at all, non-root uid 64000 (owns nothing on the host), all capabilities dropped,
no-new-privileges, read-only root filesystem, tmpfs /tmp, memory/CPU/pids limits, nothing from /home mounted.
Toolchains are mounted read-only at their host paths; the only writable mount is the per-run box (/work).
The model endpoint, when a run needs one, is a unix socket in /run/cb served by recproxy on the host; a relay
inside the container exposes it as http://127.0.0.1:8000.

THE HOST MUST NEVER open, diff or run git on files an agent could have written: a planted symlink or .git/config
would act with the host user's rights. Use collect() (regular files only) or work on them in another container, and
only ever bind-mount a box itself, never a path inside it (the agent can replace that path with a symlink).

  sbx.py run --profile P [--box DIR] [--stage DIR] [--src DIR] [--sock DIR] [--env K=V].. [--timeout S] [--mem 4g]
             [--cwd DIR] [--image I] [--box-at /testbed] -- CMD...
  sbx.py collect BOX SUBDIR DEST      copy regular files out of a box
  sbx.py rmbox BOX                    delete a box
  sbx.py reap                         remove leftover containers of this run (CB_RUN_ID)
"""
import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import time
import uuid
from pathlib import Path

CB = Path(os.environ.get("CB", "/models/bench/coding")).resolve()
IMAGE = os.environ.get("CB_SBX_IMAGE", "cb-sandbox:1")
UID = 64000
PORT = 8000
MIN_FREE = 20 * 2**30  # kill the container if its run brings /models below this
V = "venvs/"
# read-only toolchain mounts, relative to CB. Never add results/, repos/ with solutions, datasets/ or cache/ as a whole:
# they hold earlier transcripts, hidden tests and reference solutions.
PROFILES = {
    "none": [],
    "agent": ["npm", "bin", "toolchains/go", "toolchains/node", V + "aider", V + "litellm", V + "minisweagent",
              V + "openhands", V + "grade"],
    "grade": ["toolchains/go", "toolchains/node", V + "grade"],
    "aider": [V + "aider", V + "cbtools", "bin", "toolchains/go", "toolchains/node", "toolchains/cargo",
              "toolchains/rustup", "toolchains/jdk", "toolchains/boost", "aider-bench/npm-install", "repos/aider"],
    "bfcl": [V + "bfcl"],
    "evalplus": [V + "evalplus", "cache/xdg/evalplus"],
    "lcb": [V + "lcb", "repos/LiveCodeBench", "datasets/lcb"],
}
T = f"{CB}/toolchains"
BOOST = f"{T}/boost/usr"
PROFILE_ENV = {"aider": {"RUSTUP_HOME": f"{T}/rustup", "CMAKE_PREFIX_PATH": BOOST, "BOOST_ROOT": BOOST,
                         "CPATH": f"{BOOST}/include", "LIBRARY_PATH": f"{BOOST}/lib/x86_64-linux-gnu",
                         "LD_LIBRARY_PATH": f"{BOOST}/lib/x86_64-linux-gnu", "CARGO_BUILD_JOBS": "2", "MAKEFLAGS": "-j2"}}
PATHS = [f"{CB}/bin", f"{CB}/npm/bin", f"{T}/node/bin", f"{T}/go/bin", f"{T}/cargo/bin", f"{T}/jdk/bin"]


def guard(p):
    """A bind source must be a real path under CB (never /home, never a symlink out of CB)."""
    r = Path(p).resolve(strict=True)
    if not r.is_relative_to(CB) or r == CB or "," in str(r):
        raise SystemExit(f"sbx: refusing to mount {p} -> {r}")
    return str(r)


def mount(src, dst, ro=True):
    return ["--mount", f"type=bind,src={guard(src)},dst={dst}" + (",readonly" if ro else "")]


def docker_args(profile="none", box=None, stage=None, src=None, sock=None, env=None, mem="4g", cwd=None,
                box_at="/work", name=None):
    home = "/work/home" if box and box_at == "/work" else "/tmp/home"
    a = [*(["--name", name] if name else []), "--label", "cb.sandbox=1",
         "--label", f"cb.run={os.environ.get('CB_RUN_ID', 'adhoc')}",
         "--network", "none", "--user", f"{UID}:{UID}", "--read-only", "--cap-drop=ALL",
         "--security-opt=no-new-privileges", "--init", "--pull", "never", "--log-driver", "none",
         "--hostname", "bench", "--ipc", "private", "--shm-size", "256m",
         "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=2g,mode=1777", "--memory", mem, "--memory-swap", mem,
         "--cpuset-cpus", os.environ.get("CB_CPUS", "26-31"), "--pids-limit", "1024",
         "--ulimit", "core=0", "--ulimit", "nofile=16384", "--ulimit", "fsize=4294967296"]
    for rel in PROFILES[profile]:
        a += mount(CB / rel, str(CB / rel))
    if box:
        a += mount(box, box_at, ro=False)
    if stage:
        a += mount(stage, "/stage")
    if src:
        a += mount(src, "/src")
    if sock:
        a += mount(sock, "/run/cb")
    e = {"HOME": home, "USER": "bench", "LOGNAME": "bench", "SHELL": "/bin/bash", "LANG": "C.UTF-8", "TMPDIR": "/tmp",
         "PATH": ":".join(PATHS + ["/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"]),
         "XDG_CACHE_HOME": f"{home}/.cache", "GOPATH": f"{home}/go", "GOCACHE": f"{home}/.cache/go-build",
         "GOPROXY": "off", "GOSUMDB": "off", "GOTOOLCHAIN": "local", "GOFLAGS": "-p=6", "GOMAXPROCS": "6",
         "JAVA_HOME": f"{T}/jdk", "PYTHONDONTWRITEBYTECODE": "1", "DO_NOT_TRACK": "1",
         "PIP_NO_INDEX": "1", "npm_config_offline": "true", "npm_config_update_notifier": "false", **PROFILE_ENV.get(profile, {}), **(env or {})}
    if profile != "none":
        for k, v in e.items():
            a += ["--env", f"{k}={v}"]
    else:  # foreign images (SWE-bench) keep their own PATH etc.
        for k, v in {"HOME": home, **(env or {})}.items():
            a += ["--env", f"{k}={v}"]
    return a + ["--workdir", cwd or ("/work" if box and box_at == "/work" else "/tmp")]


RELAY = ('mkdir -p "$HOME" 2>/dev/null; '
         f'if [ -S /run/cb/m.sock ]; then (socat -t 3600 TCP-LISTEN:{PORT},bind=127.0.0.1,fork,reuseaddr,backlog=256 '
         'UNIX-CONNECT:/run/cb/m.sock 2>/dev/null &); '
         f'for i in $(seq 200); do (: </dev/tcp/127.0.0.1/{PORT}) 2>/dev/null && break; sleep 0.05; done; fi; exec "$@"')


def kill(name):
    subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run(argv, timeout=3600, stdout=None, stderr=None, image=None, **kw):
    """Run argv in a sandbox. Returns (exit_code | None on timeout, timed_out, note)."""
    name = f"cb-{uuid.uuid4().hex[:12]}"
    cmd = ["docker", "run", "--rm", *docker_args(name=name, **kw), image or IMAGE,
           "/bin/bash", "-c", RELAY, "sbx", *map(str, argv)]
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
    end = time.time() + timeout
    try:
        while True:
            try:
                return p.wait(timeout=max(0.01, min(5, end - time.time()))), False, ""
            except subprocess.TimeoutExpired:
                note = "timeout" if time.time() >= end else (
                    "disk guard: /models low" if shutil.disk_usage(CB).free < MIN_FREE else "")
                if note:
                    kill(name)
                    p.wait()
                    return None, note == "timeout", note
    finally:
        if p.poll() is None:
            kill(name)


def new_box(path):
    """A fresh box directory that uid 64000 can write to."""
    path = Path(path)
    path.mkdir(parents=True)
    (path / "home").mkdir()
    return path


def open_box(path):
    """Host-written (trusted) box contents -> accessible to uid 64000. Only before the first container touches it."""
    subprocess.run(["chmod", "-R", "a+rwX", str(path)], check=True)


def unlock(box):
    """Files the sandbox uid created -> readable/deletable by the host user."""
    run(["bash", "-c", "chmod -R a+rwX /work 2>/dev/null; true"], box=box, timeout=600)


def collect(box, sub, dest, max_bytes=8 * 2**30):
    """Copy regular files from box/sub to dest. Links and special files are dropped, sizes are bounded."""
    unlock(box)
    p = subprocess.Popen(["docker", "run", "--rm", *docker_args(src=box), IMAGE, "tar", "-C", f"/src/{sub}", "-cf", "-", "."],
                         stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    total = 0
    with tarfile.open(fileobj=p.stdout, mode="r|") as tf:
        for m in tf:
            total += m.size
            if total > max_bytes:
                p.kill()
                raise SystemExit("sbx collect: box output too large")
            if not (m.isreg() or m.isdir()):
                continue
            try:
                tf.extract(m, dest, filter="data")
            except tarfile.FilterError:
                continue
    return p.wait()


def rmbox(box):
    g = Path(guard(box))
    unlock(g)
    shutil.rmtree(g, ignore_errors=True)  # rmtree does not follow symlinks


def reap():
    rid = os.environ.get("CB_RUN_ID")
    if rid:
        ids = subprocess.run(["docker", "ps", "-aq", "--filter", f"label=cb.run={rid}"], capture_output=True,
                             text=True).stdout.split()
        if ids:
            subprocess.run(["docker", "rm", "-f", *ids], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--profile", default="none", choices=PROFILES)
    for x in ("box", "stage", "src", "sock", "cwd", "image"):
        r.add_argument("--" + x)
    r.add_argument("--box-at", default="/work")
    r.add_argument("--env", action="append", default=[])
    r.add_argument("--timeout", type=float, default=3600)
    r.add_argument("--mem", default="4g")
    r.add_argument("argv", nargs=argparse.REMAINDER)
    c = sp.add_parser("collect")
    c.add_argument("box"), c.add_argument("sub"), c.add_argument("dest")
    d = sp.add_parser("rmbox")
    d.add_argument("box")
    sp.add_parser("reap")
    a = ap.parse_args()
    if a.cmd == "run":
        argv = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
        rc, to, note = run(argv, timeout=a.timeout, profile=a.profile, box=a.box, stage=a.stage, src=a.src,
                           sock=a.sock, env=dict(x.split("=", 1) for x in a.env), mem=a.mem, cwd=a.cwd, image=a.image, box_at=a.box_at)
        if note:
            print(f"sbx: killed ({note})", file=sys.stderr)
        sys.exit(124 if rc is None else rc)
    if a.cmd == "collect":
        sys.exit(collect(a.box, a.sub, a.dest))
    if a.cmd == "rmbox":
        rmbox(a.box)
    if a.cmd == "reap":
        reap()


if __name__ == "__main__":
    main()
