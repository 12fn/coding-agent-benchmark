# Three open models in eleven coding tools

**Private, internal draft. Not peer reviewed.** Read the paper: [paper/paper.pdf](paper/paper.pdf) (5 pages).

## Bottom line

We gave three open models the same 18 coding tasks inside 11 coding tools. Each model ran on a single GPU.

| | Muse Glimmer 1.5 30B | Inkling 2 Mini | Qwen4 35B |
|---|---|---|---|
| Solved, of 198 | **188** | 182 | 176 |
| Solved without Aider and the overflow task, of 170 | 170 | 169 | 161 |
| Median time per task | 92 s | 51 s | 35 s |

- **All three can run real coding tools from one GPU.**
- **For a coding-agent demo, start with Muse.** It solved every task in 8 of the 11 tools, but it is the slowest.
- **If speed matters more, use Qwen4.** It misses more.
- **Test the exact pairing before a demo.** Goose failed with Qwen4 until we repaired the stream between them, and Continue
  stops silently with one common vLLM setting.
- **Avoid Aider with these models.** It gives them no tools to call, and they often stopped early or never finished a reply.
  Loading the files in advance helped Muse but not the other two.

![Failed runs by task](figures/misses-by-task.png)

## How far to trust it

Each combination ran once, so a gap of one or two tasks in a tool means nothing. The tasks are small, were written for this
test, and are too easy to separate the top two models. One unclear task was corrected after the runs and regraded for every
model, which changed three results. Nobody outside the project has checked this. The paper has the full list.

## What is here

| Folder | Contents |
|---|---|
| `paper/` | the paper and its LaTeX source |
| `data/runs.csv` | one row per run: result, time, requests, tokens, tool calls, and the grade before the correction |
| `figures/` | the charts |
| `analysis/build.py` | rebuilds every table and chart from the data (`python3 analysis/build.py`, needs matplotlib) |
| `tasks/` | the 18 tasks with specifications, starting code, reference solutions and hidden tests |
| `harness/` | the scripts that ran the tools and graded the work, for reading; paths need editing to run elsewhere |

**Please keep the hidden tests private.** Once they are public, models can train on them and the test stops working.

The tasks, harness, analysis and text were produced with AI agents under the direction of Finnegan Norris.
