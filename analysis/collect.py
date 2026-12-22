#!/usr/bin/env python3
"""Turn the raw run records into data/runs.csv. Usage: collect.py RESULTS_DIR (only needed on the benchmark machine)."""
import csv, json, sys
from pathlib import Path
RES = Path(sys.argv[1]); OUT = Path(__file__).resolve().parents[1] / "data/runs.csv"
TAGS = {"Muse": "muse-nvfp4-rtx6000", "Inkling": "inkling-fp8-rtx6000", "Qwen4": "qwen4-fp8-rtx6000"}
COLS = ["model", "tool", "task", "language", "solved", "solved_before_regrade", "tests_passed", "tests_failed", "wall_s", "timed_out",
        "requests", "tool_calls", "prompt_tokens", "completion_tokens", "malformed_calls", "empty_responses", "compat_shims"]
rows = []
for m, t in TAGS.items():
    for f in sorted((RES / t / "agentic").glob("*/*/result.json")):
        r = json.loads(f.read_text())
        if r["task"] == "smoke": continue
        v1 = f.parent / "grade.v1.json"; e = r.get("format_errors") or {}
        rows.append([m, r["harness"], r["task"], r["lang"], int(r["ok"]), int(json.loads(v1.read_text())["ok"]) if v1.exists() else int(r["ok"]),
                     r["tests_passed"], r["tests_failed"], r["wall_s"], int(bool(r["timed_out"])), r["requests"], r["tool_calls"],
                     r["prompt_tokens"], r["completion_tokens"], e.get("missing_required", 0) + e.get("unknown_tool", 0),
                     e.get("empty_response", 0), "+".join(r.get("compat_shims") or [])])
with open(OUT, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(COLS); w.writerows(rows)
print(len(rows), "runs")
