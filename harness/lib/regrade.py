#!/usr/bin/env python3
"""Regrade saved work after a hidden test is corrected: regrade.py TASK TAG...
Keeps the first grade as grade.v1.json / grade.v1.log and marks result.json with regraded=true."""
import json, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CB = Path(__file__).resolve().parents[1]; RES = Path("/models/bench/coding/results")
task, tags = sys.argv[1], sys.argv[2:]
def one(d):
    g = subprocess.run(["bash", str(CB / "tasks/grade.sh"), task, str(d / "box"), "repo"], capture_output=True, text=True)
    last = [l for l in g.stdout.splitlines() if l.startswith("{") and '"task"' in l]
    if not last: return d, None, None, (g.stdout + g.stderr)[-400:]
    new, res = json.loads(last[-1]), json.loads((d / "result.json").read_text()); old = bool(res["ok"])
    for n in ("grade.json", "grade.log"):
        v1 = d / n.replace(".", ".v1.")
        if not v1.exists(): shutil.copy2(d / n, v1)
    (d / "grade.json").write_text(json.dumps(new)); (d / "grade.log").write_text(g.stdout + g.stderr)
    res.update(ok=bool(new["ok"]), tests_passed=new.get("passed"), tests_failed=new.get("failed"), regraded=True)
    (d / "result.json").write_text(json.dumps(res, indent=1)); return d, old, res["ok"], ""
dirs = [d for t in tags for d in sorted((RES / t / "agentic").glob(f"*/{task}")) if (d / "result.json").exists()]
bad = 0
with ThreadPoolExecutor(6) as ex:
    for d, old, new, err in ex.map(one, dirs):
        if new is None: bad += 1; print("NO GRADE", d, err)
        elif old != new: print("CHANGED", d.relative_to(RES), old, "->", new)
for t in tags:  # keep results.jsonl, which report.py reads, in step with the result.json files
    log = RES / t / "agentic/results.jsonl"; rows = [json.loads(l) for l in log.read_text().splitlines() if l.strip()]
    if not log.with_suffix(".v1.jsonl").exists(): shutil.copy2(log, log.with_suffix(".v1.jsonl"))
    for r in rows:
        if r["task"] == task: r.update(json.loads((log.parent / r["harness"] / task / "result.json").read_text()))
    log.write_text("".join(json.dumps(r) + "\n" for r in rows))
print(len(dirs), "regraded,", bad, "without a grade"); sys.exit(bool(bad))
