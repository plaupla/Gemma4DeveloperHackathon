# Evaluating Gemma 4 Coding Agents with swegemma

Code, agent configurations, run logs and analysis for the paper *Evaluating Gemma 4 Coding Agents with swegemma: Patching, Correctness and Noise Across Four Model Sizes*.

The runs use the [Google – Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) on Kaggle and its SWE-bench-style harness, `swegemma`. Each run gives an agent 20 public GitHub issues (FastAPI, Rich, Requests, HTTPX) and grades its patch against hidden tests, on four L4 GPUs with a 32K-token context.

## Main results

On the 19 sound issues (fastapi_14851 passes with an empty patch and is excluded):

| Run | Agent | Model | Resolved | Patched |
|---|---|---|---|---|
| baseline_12B | Official sample | 12B | 3 | 8 |
| v1_12B | v1 | 12B | 3 | 18 |
| v3_12B / v3_12B_r2 | v3 (run twice) | 12B | 3 / 2 | 11 / 12 |
| v5_12B | v5 | 12B | 1 | 1 |
| v4_E4B | v4 | E4B | 0 | 17 |
| v6_31B / v6_31B_r2 | v6 (run twice) | 31B | 5 / 5 | 16 / 16 |
| v7_E2B / v7_E4B / v7_31B | v7 | E2B / E4B / 31B | 0 / 2 / 5 | 15 / 18 / 15 |

- **Agent design decides whether a patch is made.** On the same 12B model, v1 patched 18 issues and the baseline 8 (exact McNemar p = 0.002).
- **Model size decides whether it is right.** With the agent fixed at v7, resolved counts rise with size (exact trend test p = 0.010) and patched counts do not.
- **Run-to-run noise is larger on smaller models.** Two identical 12B runs disagreed on patched status for 9 of 19 issues; two identical 31B runs for 2.

## Repository layout

```
agents/           agent definitions
  v4/, v7/        full submission folders (agent.yaml, prompts, sampling, eval_config)
  v3/, v6/        system prompts as recorded in the run traces
notebooks/        one notebook per run; *_export.txt are full Kaggle exports (code and output)
results/
  run_manifest.csv      run → agent, model, source file, Kaggle version name
  per_issue_runs.csv    one row per issue per run (11 runs × 20 issues)
  console_logs/         Kaggle log downloads for the v7 runs
  traces/               per-task agent traces (ATIF JSON) for six runs
analysis/
  parse_logs.py         rebuilds per_issue_runs.csv from the notebooks and logs
  stats_exact_tests.py  Wilson intervals, exact McNemar, Cochran's Q and trend tests
  analysis.R            mixed-effects logistic regression (lme4, brms)
soundness/        empty-patch and reference-patch checks (to be added)
```

## Agent versions

| Version | Design | Limits per task |
|---|---|---|
| Baseline | Official sample: agent plus read-only analyzer subagent, graph tools | 10 min, 60 calls |
| v1 | Workflow prompt, capped reads | 6 min, 50 calls, 6,144 output, 2,048 thinking |
| v3 | Single agent, no subagent or graph tools, edit by call 12 | 6 min, 28 calls, 8,192 output, 4,096 thinking |
| v4 | v3s plus per-repository file maps and anti-loop rules | 5 min, 28 calls, 6,144 output, 1,536 thinking |
| v5 | Four-stage pipeline: localize, reproduce, patch, verify | 5 min, 32 calls shared |
| v6 | v3s (v3 tightened); only the model changes | 5 min, 28 calls, 8,192 output, 2,048 thinking |
| v7 | v6 plus a rule for malformed `edit_file` calls | 5 min, 28 calls, 8,192 output, 2,048 thinking |

## Reproducing the analysis

```bash
pip install pandas scipy numpy
python analysis/parse_logs.py        # rebuilds results/per_issue_runs.csv
python analysis/stats_exact_tests.py # prints every test reported in the paper
Rscript analysis/analysis.R          # mixed-effects models (needs dplyr, lme4, brms)
```

To rerun an agent, open the matching notebook on Kaggle with the competition data attached, set `MODEL_NAME` and run all cells. Runs need the competition's four-L4 GPU environment and take 45 minutes to 2 hours.

## What is not included

- **Competition data** (`tasks.jsonl`, repository snapshots, hidden tests, code graphs): available from the [competition page](https://www.kaggle.com/competitions/gemma-4-developer-agent/data) under its own terms.
- **Model weights and the wheelhouse:** the quantized Gemma 4 checkpoints (`gemma-4-{e2b,e4b,12b,31b}-it-qat-w4a16-ct`) are on Kaggle Models.

The traces contain issue text from public GitHub issues and excerpts of FastAPI (MIT), Rich (MIT), Requests (Apache 2.0) and HTTPX (BSD-3-Clause) source code, as read by the agents.

## Notes on the data

- **Patched** means the agent left a non-empty diff (`patch_chars > 0`).
- `notebooks/run08_v7_E2B.ipynb` and its traces came from a Kaggle output originally named `run07_v7_31b_1`; it is the E2B run.
- The two v3 and the two v6 runs are separate executions of identical files.

## Credits

The v3–v7 agents build on the public notebooks [Gemma 4 SuperAgent](https://www.kaggle.com/code/matterhorn3838/gemma-4-superagent) by matterhorn3838 and [Gemma 4 | Budget-Aware Coding Agent v2](https://www.kaggle.com/code/flexonafft/gemma-4-budget-aware-coding-agent-v2) by I. Zharov. The notebooks start from Ryan Holbrook's [Getting Started notebook](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent). The task-soundness method follows dmitriigluzdov's [Gemma 4: Task Soundness, Serving and Evaluation](https://www.kaggle.com/code/dmitriigluzdov/gemma-4-task-soundness-serving-and-evaluation).

## License

Code is released under the Apache License 2.0; choose "Apache License 2.0" when creating the GitHub repository so GitHub adds the licence file. Run logs, traces and the results table are released under CC BY 4.0.

## Citation

```
@misc{gemma4agenteval2027,
  title  = {Evaluating Gemma 4 Coding Agents with swegemma: Patching, Correctness and Noise Across Four Model Sizes},
  author = {[Author names]},
  year   = {2027},
  note   = {Workshop on Scaling Environments for Agents, ICLR 2027 (submitted)},
}
```
