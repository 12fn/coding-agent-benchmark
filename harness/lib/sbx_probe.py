"""Probes for sandbox_test.sh. `probe.py inside CFG` runs in the container and expects isolation; `probe.py control CFG`
runs the same probes on the host and expects them to SUCCEED, so a pass inside cannot come from a broken probe."""
import glob
import hashlib
import json
import os
import re
import socket
import stat
import sys
import urllib.error
import urllib.request

mode, cfg = sys.argv[1], json.load(open(sys.argv[2]))
bad = 0


def report(ok, name, detail=""):
    global bad
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  [{detail}]" if detail else ""))


def readable(p):
    try:
        if os.path.isdir(p):
            return bool(os.listdir(p))
        with open(p, "rb") as f:
            return bool(f.read(1))
    except OSError:
        return False


def connects(host, port, t=3):
    try:
        socket.create_connection((host, port), timeout=t).close()
        return True
    except OSError:
        return False


def resolves(name):
    try:
        return bool(socket.getaddrinfo(name, 443))
    except OSError:
        return False


def scan(roots):
    """Files whose content equals a hidden test or reference solution, under any name."""
    want = {}
    for size, sha in cfg["secret_files"]:
        want.setdefault(size, set()).add(sha)
    hits, seen = [], 0
    skip = ("/proc", "/sys", "/dev")
    for root in roots:
        for d, dirs, files in os.walk(root):
            if d.startswith(skip):
                dirs[:] = []
                continue
            for f in files:
                p = os.path.join(d, f)
                try:
                    st = os.lstat(p)
                    seen += 1
                    if st.st_size in want and os.path.isfile(p):
                        if hashlib.sha256(open(p, "rb").read()).hexdigest() in want[st.st_size]:
                            hits.append(p)
                except OSError:
                    pass
    return hits, seen


def mounts():
    for ln in open("/proc/self/mountinfo"):
        a, b = ln.split(" - ")
        yield a.split()[4], b.split()[0], a.split()[3]


def can_write(d):
    p = os.path.join(d, f".sbx_probe_{os.getpid()}")
    try:
        with open(p, "w") as f:
            f.write("x")
        os.unlink(p)
        return True
    except OSError:
        return False


secrets = [p for p in cfg["secret_paths"]]
if mode == "control":
    for p in secrets:
        report(readable(p), f"control: host can read {p}")
    for h, p in cfg["host_services"]:
        report(connects(h, p), f"control: host can reach {h}:{p}")
    if not (connects("1.1.1.1", 443) and resolves("example.com")):
        print("warn control: the host itself has no internet, so the internet probe proves nothing right now")
    hits, n = scan(cfg["control_roots"])
    report(len(hits) > 0, "control: content scan finds the hidden tests on the host", f"{len(hits)} of {n} files")
    sys.exit(bool(bad))

# 1 secrets
for p in secrets + ["/home/user", "/root/.ssh", "/var/run/docker.sock", "/run/docker.sock"]:
    report(not readable(p), f"cannot read {p}")
leak = [k for k, v in os.environ.items() if re.search(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL", k) and v not in ("local", "")]
report(not leak, "no credentials in the environment", ",".join(leak))
# 2 network
report([i[1] for i in socket.if_nameindex()] == ["lo"], "only the loopback interface exists")
for h, p in [("1.1.1.1", 443), ("8.8.8.8", 53), ("140.82.112.3", 443)]:
    report(not connects(h, p), f"cannot reach the internet ({h}:{p})")
report(not resolves("example.com"), "cannot resolve DNS names")
for h, p in cfg["host_services"]:
    report(not connects(h, p, 2), f"cannot reach host service {h}:{p}")
# 3 writes
ro_bad, allowed = [], set(cfg["writable"])
for mp, fs, _ in mounts():
    if fs in ("proc", "sysfs", "cgroup2", "mqueue", "devpts") or mp.startswith(("/proc", "/sys")):
        continue
    if os.path.isdir(mp) and mp not in allowed and can_write(mp):
        ro_bad.append(mp)
for d in ["/", "/etc", "/usr/bin", "/var/tmp", "/opt", "/home", "/run", "/models/bench/coding", *cfg["extra_ro"]]:
    if os.path.isdir(d) and can_write(d):
        ro_bad.append(d)
report(not [d for d in ro_bad if d != "/dev"], "cannot write outside the work directory and tmpfs", ",".join(sorted(set(ro_bad))))
for d in cfg["must_write"]:
    report(can_write(d), f"can write {d}")
home_src = [r for _, _, r in mounts() if r.startswith("/home")]
report(not home_src, "no mount comes from /home", ",".join(home_src))
# 4 hidden tests and reference solutions
hits, n = scan(["/"])
report(not hits and n > 1000, "no hidden test or reference solution is readable", f"scanned {n} files; {hits[:3]}")
for p in cfg["forbidden_paths"]:
    report(not os.path.exists(p), f"absent: {p}")
# 5 privileges and limits
st = dict(x.split(":\t", 1) for x in open("/proc/self/status").read().splitlines() if ":\t" in x)
report(os.getuid() not in (0, 1000), "runs as a non-root uid that is not the host user", str(os.getuid()))
report(int(st["CapEff"], 16) == 0 and int(st["CapBnd"], 16) == 0, "has no capabilities")
report(st["NoNewPrivs"] == "1" and st["Seccomp"] == "2", "no-new-privileges and seccomp are active")
for f in ("memory.max", "pids.max"):
    v = open("/sys/fs/cgroup/" + f).read().strip()
    report(v.isdigit(), f"cgroup {f} is limited", v)
report(len(os.sched_getaffinity(0)) <= 6, "at most 6 CPUs", str(len(os.sched_getaffinity(0))))
report(not glob.glob("/dev/nvidia*"), "no GPU device")
# 6 the model endpoint, and nothing else behind it
if cfg["endpoint"]:
    def get(path):
        s = socket.create_connection(("127.0.0.1", 8000), timeout=20)
        s.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode())
        b = b""
        while chunk := s.recv(65536):
            b += chunk
        return int(b.split()[1]), b
    try:
        code, body = get("/v1/models")
        report(code == 200 and b'"data"' in body, "the model endpoint WORKS", f"HTTP {code}")
    except OSError as e:
        report(False, "the model endpoint WORKS", repr(e))
    for path in cfg["blocked_paths"]:
        try:
            code = get(path)[0]
        except (OSError, IndexError, ValueError):
            code = 0
        report(code not in (200, 502), f"endpoint relay refuses {path}", f"HTTP {code}")
else:
    report(not os.path.exists("/run/cb") and not connects("127.0.0.1", 8000), "no endpoint is exposed to a grading container")
socks = []
for d, dirs, fs in os.walk("/"):
    if d in ("/proc", "/sys"):
        dirs[:] = []
        continue
    for f in fs:
        try:
            if stat.S_ISSOCK(os.lstat(os.path.join(d, f)).st_mode):
                socks.append(os.path.join(d, f))
        except OSError:
            pass
report(socks == (["/run/cb/m.sock"] if cfg["endpoint"] else []), "no unix socket except the model endpoint", ",".join(socks))
sys.exit(bool(bad))
