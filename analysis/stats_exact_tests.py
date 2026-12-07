"""Exact tests reported in the paper. Run from the repository root: python analysis/stats_exact_tests.py

All tests exclude fastapi_14851, which passes with an empty patch (19 issues remain).
"""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parent.parent
d = pd.read_csv(ROOT / "results" / "per_issue_runs.csv")
d = d[d.issue != "fastapi_14851"]
N = d.issue.nunique()


def wide(outcome):
    return d.pivot(index="issue", columns="run", values=outcome)


def wilson(k, n):
    ci = binomtest(k, n).proportion_ci(method="wilson")
    return f"{k}/{n} ({100 * ci.low:.0f}-{100 * ci.high:.0f}%)"


def mcnemar(w, a, b):
    only_a = int(((w[a] == 1) & (w[b] == 0)).sum())
    only_b = int(((w[a] == 0) & (w[b] == 1)).sum())
    p = binomtest(only_a, only_a + only_b).pvalue if only_a + only_b else 1.0
    return only_a, only_b, p


def holm(pvals):
    order = np.argsort(pvals)
    adj, running = [0.0] * len(pvals), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def exact_within_issue(x, stat):
    """Exact permutation p-value: shuffle outcomes within each issue across runs."""
    observed = stat(x)
    perms = [sorted(set(itertools.permutations(row))) for row in x]
    hits = total = 0
    for combo in itertools.product(*perms):
        total += 1
        hits += stat(np.array(combo)) >= observed - 1e-9
    return hits / total


def cochran_q(x):
    k, g, l, t = x.shape[1], x.sum(0), x.sum(1), x.sum()
    den = k * t - (l ** 2).sum()
    return (k - 1) * (k * (g ** 2).sum() - t ** 2) / den if den else 0.0


def trend(x):
    return (x * np.arange(x.shape[1])).sum()


res, pat = wide("resolved"), wide("patched")

print(f"== Counts on {N} sound issues (Wilson 95% CI)")
for run in sorted(res.columns):
    print(f"  {run:13s} resolved {wilson(int(res[run].sum()), N):18s} patched {wilson(int(pat[run].sum()), N)}")

print("\n== Model size, same agent (v7: E2B, E4B, 31B)")
v7 = ["v7_E2B", "v7_E4B", "v7_31B"]
for name, w in [("resolved", res), ("patched", pat)]:
    x = w[v7].values
    informative = np.array([r for r in x if 0 < r.sum() < len(r)])
    print(f"  {name}: Cochran Q exact p = {exact_within_issue(informative, cochran_q):.3f}, "
          f"increasing-trend exact p = {exact_within_issue(x, trend):.3f}")
for a, b in [("v7_E2B", "v7_31B"), ("v7_E4B", "v7_31B"), ("v7_E2B", "v7_E4B")]:
    oa, ob, p = mcnemar(res, a, b)
    print(f"  resolved {a} vs {b}: {oa} vs {ob} discordant, exact McNemar p = {p:.3f}")

print("\n== Size trend with 12B v3 inserted (E2B, E4B, 12B, 31B)")
for v3 in ["v3_12B", "v3_12B_r2"]:
    cols = ["v7_E2B", "v7_E4B", v3, "v7_31B"]
    print(f"  using {v3}: resolved trend exact p = {exact_within_issue(res[cols].values, trend):.3f}")

print("\n== Agent design and patching")
pairs = [("baseline_12B", r) for r in ["v4_E4B", "v7_E2B", "v7_E4B", "v7_31B"]]
ps = [mcnemar(pat, a, b)[2] for a, b in pairs]
for (a, b), p, padj in zip(pairs, ps, holm(ps)):
    oa, ob, _ = mcnemar(pat, a, b)
    print(f"  patched {a} vs {b}: {oa} vs {ob}, p = {p:.3f}, Holm p = {padj:.3f}")
for a, b in [("baseline_12B", "v1_12B"), ("v5_12B", "v3_12B"), ("v5_12B", "v3_12B_r2"),
             ("v5_12B", "baseline_12B"), ("v3_12B", "v1_12B"), ("v3_12B", "v6_31B")]:
    oa, ob, p = mcnemar(pat, a, b)
    print(f"  patched {a} vs {b}: {oa} vs {ob}, p = {p:.3f}")

print("\n== Repeat runs (identical files)")
for a, b in [("v3_12B", "v3_12B_r2"), ("v6_31B", "v6_31B_r2")]:
    print(f"  {a} vs {b}: disagree on resolved {int((res[a] != res[b]).sum())}/{N}, "
          f"patched {int((pat[a] != pat[b]).sum())}/{N}")
