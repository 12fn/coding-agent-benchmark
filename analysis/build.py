#!/usr/bin/env python3
"""Rebuild every table, number and figure in the paper from data/runs.csv."""
import csv, statistics as st
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
B = Path(__file__).resolve().parents[1]
R = list(csv.DictReader(open(B / "data/runs.csv")))
for r in R:
    for k in ("solved", "solved_before_regrade", "timed_out", "requests", "tool_calls", "prompt_tokens", "completion_tokens", "malformed_calls", "empty_responses"): r[k] = int(r[k])
    r["wall_s"] = float(r["wall_s"])
M = ["Muse", "Inkling", "Qwen4"]; COL = dict(zip(M, ["#257de0", "#f47230", "#00b894"]))
NAME = {"claude-direct": "Claude Code (direct)", "claude-litellm": "Claude Code (LiteLLM)", "cline": "Cline", "codex": "Codex", "continue": "Continue",
        "goose": "Goose", "mini-swe-agent": "mini-SWE-agent", "opencode": "OpenCode", "openhands": "OpenHands", "qwen-code": "Qwen Code",
        "aider": "Aider", "aider-files": "Aider, files loaded"}
MAIN = [h for h in NAME if h != "aider-files"]; T = sorted({r["task"] for r in R})
sel = lambda **q: [r for r in R if all(r[k] == v if not isinstance(v, (list, set)) else r[k] in v for k, v in q.items())]
S = lambda rs: sum(r["solved"] for r in rs)
for m in M: assert len(sel(model=m, tool=MAIN)) == 198, m
med = lambda rs, k: st.median(r[k] for r in rs)
def table(path, head, rows, spec):
    (B / "paper" / path).write_text("\\begin{tabular}{%s}\n\\toprule\n%s \\\\\n\\midrule\n%s\n\\bottomrule\n\\end{tabular}\n" % (
        spec, " & ".join(head), "\n".join(r if isinstance(r, str) else " & ".join(map(str, r)) + r" \\" for r in rows)))
tex = lambda s: s.replace("_", r"\_")
rows = [[NAME[h]] + [S(sel(model=m, tool=h)) for m in M] + [f"{med(sel(model=m, tool=h), 'wall_s'):.0f}" for m in M] for h in MAIN]
rows += [r"\midrule", ["All 11 tools (of 198)"] + [r"\textbf{%d}" % S(sel(model=m, tool=MAIN)) for m in M] + [f"{med(sel(model=m, tool=MAIN), 'wall_s'):.0f}" for m in M]]
if len(sel(tool="aider-files")) == 54: rows += [r"\midrule", [NAME["aider-files"]] + [S(sel(model=m, tool="aider-files")) for m in M] + [f"{med(sel(model=m, tool='aider-files'), 'wall_s'):.0f}" for m in M]]
table("tab-tools.tex", ["", *M, *M], rows, "lrrrrrr")
NA = [h for h in MAIN if h != "aider"]; nogo = [t for t in T if t != "go05_dispatch_manifest"]
D = [("All 11 tools, all 18 tasks", MAIN, T), ("Without Aider", NA, T), ("Without the overflow task", MAIN, nogo), ("Without either", NA, nogo)]
table("tab-robust.tex", ["", *M, "of"], [[n] + [S(sel(model=m, tool=h, task=t)) for m in M] + [len(sel(model="Muse", tool=h, task=t))] for n, h, t in D], "lrrrr")
table("tab-tasks.tex", ["Task", *M], [[r"\texttt{%s}" % tex(t)] + [S(sel(model=m, tool=MAIN, task=t)) for m in M] for t in T], "lrrr")
A = lambda m: sel(model=m, tool=MAIN); f = lambda x: f"{x:,.0f}"
table("tab-cost.tex", ["Per run", *M], [["Median time (s)"] + [f(med(A(m), "wall_s")) for m in M], ["Mean time (s)"] + [f(st.mean(r["wall_s"] for r in A(m))) for m in M],
      ["Mean model requests"] + [f"{st.mean(r['requests'] for r in A(m)):.1f}" for m in M], ["Mean input tokens"] + [f(st.mean(r["prompt_tokens"] for r in A(m))) for m in M],
      ["Median output tokens"] + [f(med(A(m), "completion_tokens")) for m in M], ["Mean output tokens"] + [f(st.mean(r["completion_tokens"] for r in A(m))) for m in M], r"\midrule",
      ["Tool calls, all runs"] + [f(sum(r["tool_calls"] for r in A(m))) for m in M], ["Malformed tool calls, all runs"] + [sum(r["malformed_calls"] for r in A(m)) for m in M],
      ["Runs stopped at 25 minutes"] + [sum(r["timed_out"] for r in A(m)) for m in M]], "lrrr")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": "#d9d9d9", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#191919"})
def dress(ax, axis="x"):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.grid(axis=axis, color="#e8e8e8", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
def save(fig, n): fig.savefig(B / f"figures/{n}.pdf", bbox_inches="tight"); fig.savefig(B / f"figures/{n}.png", dpi=180, bbox_inches="tight"); plt.close(fig)
order = sorted(MAIN, key=lambda h: med(sel(model="Muse", tool=h), "wall_s")); fig, ax = plt.subplots(figsize=(6.4, 3.7))
for i, h in enumerate(order):
    v = [med(sel(model=m, tool=h), "wall_s") for m in M]; ax.plot([min(v), max(v)], [i, i], color="#d9d9d9", lw=2, zorder=1)
    for m, x, dy in zip(M, v, (0, .17, -.17)): ax.scatter(x, i + dy, s=52, color=COL[m], edgecolor="white", lw=1.6, zorder=3, label=m if i == 0 else None)
ax.set_yticks(range(len(order)), [NAME[h] for h in order]); ax.set_xlim(0, 160); ax.set_xlabel("Median time per task (seconds)"); dress(ax)
ax.legend(loc="lower center", bbox_to_anchor=(.4, 1.0), ncol=3, frameon=False, handletextpad=.2); save(fig, "time-by-tool")
miss = {t: [sum(1 - r["solved"] for r in sel(model=m, tool=MAIN, task=t)) for m in M] for t in T}; o = sorted((t for t in T if sum(miss[t])), key=lambda t: (sum(miss[t]), t))
fig, ax = plt.subplots(figsize=(6.4, 3.9))
for i, t in enumerate(o):
    x = 0
    for m, k in zip(M, miss[t]):
        if k: ax.barh(i, k - .12, left=x + .06, height=.58, color=COL[m]); ax.text(x + k / 2, i, k, ha="center", va="center", color="#191919", fontsize=7.5) if k > 1 else None
        x += k
ax.set_yticks(range(len(o)), o); ax.set_xlabel("Failed runs (of 33 per task: 11 tools, 3 models)"); dress(ax); ax.set_xlim(0, 27)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=COL[m]) for m in M], M, loc="lower center", bbox_to_anchor=(.4, 1.0), ncol=3, frameon=False, handlelength=1, handleheight=1); save(fig, "misses-by-task")
for n in ("tab-tools", "tab-robust", "tab-cost"): print(n, (B / f"paper/{n}.tex").read_text())
print("clean tasks:", [t for t in T if not sum(miss[t])]); print("regrade changed:", [(r["model"], r["tool"], r["task"]) for r in R if r["solved"] != r["solved_before_regrade"]])
