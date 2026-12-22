#!/usr/bin/env python3
"""Aggregate coding/tool-calling results.

  report.py RESULTS_DIR/<tag>            one tag: per-benchmark summary -> <tag>/summary.json + printed table
  report.py --compare RESULTS_DIR        every tag side by side -> RESULTS_DIR/COMPARE.md (+ compare.json)
"""
import csv
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def agentic(d):
    f = d / "agentic" / "results.jsonl"
    if not f.exists():
        return None
    latest = {}
    for line in open(f):
        r = json.loads(line)
        latest[(r["harness"], r["task"])] = r  # last run of each (harness, task) wins
    by = defaultdict(list)
    for (h, t), r in latest.items():
        if t != "smoke":
            by[h].append(r)
    out = {}
    for h, rs in sorted(by.items()):
        fe = defaultdict(int)
        for r in rs:
            for k, v in (r.get("format_errors") or {}).items():
                fe[k] += v
        out[h] = {"tasks": len(rs), "solved": sum(1 for r in rs if r.get("ok")),
                  "pass_rate": round(sum(1 for r in rs if r.get("ok")) / len(rs), 3),
                  "timeouts": sum(1 for r in rs if r.get("timed_out")),
                  "harness_errors": sum(1 for r in rs if r.get("harness_error")),
                  "median_wall_s": statistics.median(r["wall_s"] for r in rs),
                  "mean_requests": round(statistics.mean(r.get("requests", 0) for r in rs), 1),
                  "mean_completion_tokens": round(statistics.mean(r.get("completion_tokens", 0) for r in rs)),
                  "mean_prompt_tokens": round(statistics.mean(r.get("prompt_tokens", 0) for r in rs)),
                  "tool_calls": sum(r.get("tool_calls", 0) for r in rs),
                  "format_errors": dict(fe),
                  "peeked_runs": sum(1 for r in rs if r.get("peeks")),
                  "by_lang": {lang: f"{sum(1 for r in rs if r.get('lang') == lang and r.get('ok'))}/"
                                    f"{sum(1 for r in rs if r.get('lang') == lang)}"
                              for lang in sorted({r.get("lang") for r in rs if r.get("lang")})}}
    smoke = {h: r.get("ok") for (h, t), r in latest.items() if t == "smoke"}
    return {"harnesses": out, "smoke": smoke}


def bfcl(d):
    f = d / "bfcl" / "score" / "data_overall.csv"
    if not f.exists():
        return None
    rows = list(csv.DictReader(open(f)))
    keep = ["Overall Acc", "Non-Live AST Acc", "Live Acc", "Multi Turn Acc", "Irrelevance Detection",
            "Relevance Detection", "Latency Mean (s)"]
    return {r["Model"]: {k: r.get(k) for k in keep if k in r} for r in rows}


TAU2_CAVEAT = ("self-simulation: the tested model also played the customer and the NL judge; not a clean ranking between "
               "models and not comparable with the tau2 leaderboard (retail is the most affected)")


def tau2(d):
    base = d / "tau2"
    if not base.exists():
        return None
    out = {}
    for f in sorted(base.glob("*/results.json")):
        sims = json.load(open(f)).get("simulations") or []
        rw = [((s.get("reward_info") or {}).get("reward") or 0.0) for s in sims]
        term = defaultdict(int)
        for s in sims:
            term[str(s.get("termination_reason"))] += 1
        out[f.parent.name] = {"sims": len(sims), "avg_reward": round(sum(rw) / len(rw), 4) if rw else None,
                              "pass": sum(1 for x in rw if x >= 0.999), "termination": dict(term)}
    if out:
        out["caveat"] = TAU2_CAVEAT
    return out or None


def evalplus(d):
    base = d / "evalplus"
    out = {}
    for f in sorted(base.glob("*.samples_eval_results.json")) if base.exists() else []:
        ev = json.load(open(f))["eval"]
        n = len(ev)
        b = sum(1 for v in ev.values() if v[0]["base_status"] == "pass")
        p = sum(1 for v in ev.values() if v[0]["base_status"] == "pass" and v[0]["plus_status"] == "pass")
        gens = base / f.name.replace(".samples_eval_results.json", ".gens.jsonl")
        toks = [((json.loads(x).get("usage") or {}).get("completion_tokens") or 0) for x in open(gens)] if gens.exists() else []
        out[f.name.split(".")[0]] = {"n": n, "base_pass@1": round(b / n, 4), "plus_pass@1": round(p / n, 4),
                                     "mean_completion_tokens": round(statistics.mean(toks)) if toks else None}
    return out or None


def lcb(d):
    f = d / "livecodebench" / "results.json"
    return json.load(open(f))["summary"] if f.exists() else None


def swebench(d):
    f = d / "swebench" / "results.json"
    return json.load(open(f))["summary"] if f.exists() else None


def aider(d):
    f = d / "aider_polyglot" / "stats.txt"
    if not f.exists():
        return None
    t = open(f).read()
    out = {}
    for k in ("test_cases", "pass_rate_1", "pass_rate_2", "percent_cases_well_formed", "num_malformed_responses",
              "syntax_errors", "exhausted_context_windows", "test_timeouts", "seconds_per_case",
              "prompt_tokens", "completion_tokens"):
        m = re.search(rf"^\s*{k}:\s*(\S+)", t, re.M)
        if m:
            out[k] = m.group(1)
    return out


BENCH = {"agentic": agentic, "bfcl": bfcl, "tau2": tau2, "evalplus": evalplus, "livecodebench": lcb,
         "aider_polyglot": aider, "swebench": swebench}


def summarize(tagdir):
    tagdir = Path(tagdir)
    s = {"tag": tagdir.name}
    for k, fn in BENCH.items():
        try:
            v = fn(tagdir)
        except Exception as e:  # never let one broken result hide the others
            v = {"error": repr(e)}
        if v:
            s[k] = v
    json.dump(s, open(tagdir / "summary.json", "w"), indent=1)
    return s


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--compare":
        root = Path(sys.argv[2])
        tags = [summarize(p) for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith("smoke")]
        json.dump(tags, open(root / "compare.json", "w"), indent=1)
        lines = ["# Coding / tool-calling comparison", "", "| tag | agentic solved (best harness) | BFCL overall (FC) | "
                 "tau2 airline/retail/telecom (self-simulated, see note) | HumanEval+ / MBPP+ | LCB pass@1 | aider polyglot pass_2 | SWE-bench mini |",
                 "|---|---|---|---|---|---|---|---|"]
        for s in tags:
            ag = (s.get("agentic") or {}).get("harnesses") or {}
            best = max(ag.items(), key=lambda kv: kv[1]["pass_rate"], default=(None, None))
            bf = s.get("bfcl") or {}
            fc = next((v.get("Overall Acc") for k, v in bf.items() if "(FC)" in k), None)
            t2 = s.get("tau2") or {}
            ep = s.get("evalplus") or {}
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
                s["tag"], f"{best[0]}: {best[1]['solved']}/{best[1]['tasks']}" if best[0] else "",
                fc or "", "/".join(str((t2.get(x) or {}).get("avg_reward", "-")) for x in ("airline", "retail", "telecom")),
                f"{(ep.get('humaneval') or {}).get('plus_pass@1', '-')} / {(ep.get('mbpp') or {}).get('plus_pass@1', '-')}",
                (s.get("livecodebench") or {}).get("pass@1", ""), (s.get("aider_polyglot") or {}).get("pass_rate_2", ""),
                "{resolved}/{n}".format(**s["swebench"]) if s.get("swebench") else ""))
        lines += ["", "## Agentic harness detail", "",
                  "| tag | harness | solved | timeouts | median wall s | mean req | mean out tok | format errors |",
                  "|---|---|---|---|---|---|---|---|"]
        for s in tags:
            for h, v in ((s.get("agentic") or {}).get("harnesses") or {}).items():
                lines.append(f"| {s['tag']} | {h} | {v['solved']}/{v['tasks']} | {v['timeouts']} | {v['median_wall_s']} | "
                             f"{v['mean_requests']} | {v['mean_completion_tokens']} | {v['format_errors'] or ''} |")
        lines += ["", f"Note on tau2: {TAU2_CAVEAT}."]
        (root / "COMPARE.md").write_text("\n".join(lines) + "\n")
        print("\n".join(lines))
        return
    print(json.dumps(summarize(sys.argv[1]), indent=1))


if __name__ == "__main__":
    main()
