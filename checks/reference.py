"""Reference values for the statistics of the page, computed with scipy and statsmodels.

Writes checks/reference.json. checks/check_core.mjs then runs the page's own functions
(taken from index.html) on the same inputs and compares the results.

Run from the repository root:  python checks/reference.py
"""
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep, proportion_confint

ROOT = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(ROOT / "data" / "market_survey_2020.csv", encoding="utf-8")))
for r in rows:
    r["tested"], r["positive"] = int(r["tested"]), int(r["positive"])

ref = {}

# 1. survey totals and groups
def groups(key):
    out = {}
    for r in rows:
        g = out.setdefault(r[key], [0, 0])
        g[0] += r["positive"]
        g[1] += r["tested"]
    return out

ref["totals"] = {"products": len(rows), "tested": sum(r["tested"] for r in rows), "positive": sum(r["positive"] for r in rows)}
ref["groups"] = {"processing": groups("processing"), "fish": groups("fish")}

# 2. exact (Clopper-Pearson) intervals
pairs = sorted({(r["positive"], r["tested"]) for r in rows}
               | {tuple(v) for g in ref["groups"].values() for v in g.values()}
               | {(72, 259), (0, 1), (1, 1), (1, 2), (3, 1000), (500, 1000), (1999, 2000), (0, 5000), (37, 44), (250, 7000)})
def cp(x, n, conf=0.95):
    ci = stats.binomtest(x, n).proportion_ci(confidence_level=conf, method="exact")
    return [ci.low, ci.high]
ref["cp"] = [{"x": x, "n": n, "ci": cp(x, n)} for x, n in pairs]
ref["cp90"] = [{"x": x, "n": n, "ci": cp(x, n, 0.90)} for x, n in [(3, 10), (0, 10), (72, 259)]]

# 3. Wilson and Newcombe intervals
ref["wilson"] = [{"x": x, "n": n, "ci": list(proportion_confint(x, n, alpha=0.05, method="wilson"))} for x, n in pairs if n <= 2000]
two = [(9, 10, 3, 10), (21, 30, 39, 55), (0, 40, 0, 29), (9, 40, 18, 120), (3, 25, 8, 30), (40, 40, 72, 259), (1, 200, 72, 259), (55, 60, 9, 10)]
ref["newcombe"] = [{"t": t, "ci": list(confint_proportions_2indep(t[0], t[1], t[2], t[3], method="newcomb", compare="diff", alpha=0.05))} for t in two]

# 4. Fisher's exact test, two-sided
tables = [(9, 1, 3, 7), (39, 16, 18, 102), (0, 10, 0, 10), (7, 0, 0, 9), (8, 2, 0, 10), (21, 9, 39, 16), (9, 31, 18, 102), (3, 22, 8, 22),
          (40, 0, 72, 187), (1, 199, 72, 187), (24, 25, 19, 50), (14, 12, 8, 2), (120, 380, 72, 187), (5, 995, 0, 259)]
rng = np.random.default_rng(20201023)
for _ in range(40):
    n1, n2 = int(rng.integers(1, 120)), int(rng.integers(1, 260))
    a, c = int(rng.integers(0, n1 + 1)), int(rng.integers(0, n2 + 1))
    tables.append((a, n1 - a, c, n2 - c))
ref["fisher"] = [{"t": t, "p": float(stats.fisher_exact([[t[0], t[1]], [t[2], t[3]]], alternative="two-sided")[1])} for t in tables]

# 5. exact binomial test and upper tail
bt = [(3, 10, 0.6), (9, 10, 0.3), (39, 55, 0.5), (0, 10, 0.2), (72, 259, 0.35), (7, 7, 0.5), (18, 120, 0.3)]
ref["binomtest"] = [{"x": x, "n": n, "p0": p0, "p": float(stats.binomtest(x, n, p0).pvalue)} for x, n, p0 in bt]
tails = [(1, 100, 0.01), (3, 100, 0.01), (2, 40, 0.00135), (5, 259, 0.01), (1, 10, 0.05), (12, 500, 0.01), (1, 3000, 0.0001)]
ref["tail"] = [{"x": x, "n": n, "p": p, "v": float(stats.binom.sf(x - 1, n, p))} for x, n, p in tails]

# 6. Holm adjustment
sets = [[0.001, 0.04, 0.03, 0.2, 0.5], [0.049, 0.049, 0.049], [1.0, 0.0002, 0.01], [0.2]]
ref["holm"] = [{"p": s, "adj": [float(v) for v in multipletests(s, method="holm")[1]]} for s in sets]

# 7. larval density (most probable number) from x of n portions of mass m (kg)
def mpn(x, n, m):
    lo, hi = cp(x, n)
    f = lambda p: None if p >= 1 else -math.log1p(-p) / m
    return {"est": f(x / n), "lo": f(lo), "hi": f(hi)}
ref["mpn"] = [{"x": x, "n": n, "m": m, "v": mpn(x, n, m)} for x, n, m in
              [(9, 10, 0.2), (3, 10, 0.2), (4, 10, 0.2), (0, 10, 0.2), (9, 9, 0.2), (8, 8, 0.2), (6, 8, 0.2), (3, 9, 0.2), (7, 10, 0.2), (8, 10, 0.2), (21, 30, 0.1)]]

# 8. units needed to find at least one positive: smallest n by direct search
def n_detect(p, se, conf):
    n = 1
    while 1 - (1 - p * se) ** n < conf - 1e-12:
        n += 1
    return n
dd = [(0.3, 0.95, 0.95), (0.3, 1.0, 0.95), (0.05, 0.95, 0.95), (0.01, 0.95, 0.99), (0.9, 0.95, 0.95), (0.5, 1.0, 0.95), (0.18, 0.9, 0.9), (0.001, 1.0, 0.95)]
ref["ndetect"] = [{"p": p, "se": se, "conf": c, "n": n_detect(p, se, c)} for p, se, c in dd]
ref["upper_all_negative"] = [{"n": n, "conf": 0.95, "se": se, "v": min(1.0, float(stats.beta.ppf(0.95, 1, n)) / se)} for n in (5, 10, 20, 30, 59, 300) for se in (1.0, 0.95)]

# 9. expected half-width of the exact interval, full sum over all outcomes
def ehw(n, p):
    x = np.arange(n + 1)
    pr = stats.binom.pmf(x, n, p)
    lo = np.where(x == 0, 0.0, stats.beta.ppf(0.025, x, n - x + 1))
    hi = np.where(x == n, 1.0, stats.beta.ppf(0.975, x + 1, n - x))
    return float(np.sum(pr * (hi - lo) / 2))
ee = [(10, 0.3), (30, 0.3), (81, 0.3), (100, 0.05), (259, 0.278), (500, 0.5), (1000, 0.9), (2400, 0.5), (40, 0.0), (17, 1.0)]
ref["ehw"] = [{"n": n, "p": p, "v": ehw(n, p)} for n, p in ee]
def n_estimate(p, d):
    """smallest n from which the expected half-width stays at or below d (searched to 800)"""
    last_above = 0
    for n in range(1, 801):
        if ehw(n, p) > d:
            last_above = n
    return last_above + 1
ne = [(0.3, 0.10), (0.3, 0.15), (0.05, 0.05), (0.5, 0.10), (0.9, 0.08), (0.278, 0.06)]
ref["nestimate"] = [{"p": p, "d": d, "n": n_estimate(p, d)} for p, d in ne]

# 10. power of Fisher's test against a fixed earlier result, by enumeration of every outcome
def power(x0, n0, n1, p1, alpha=0.05):
    tot = 0.0
    for x1 in range(n1 + 1):
        if stats.fisher_exact([[x1, n1 - x1], [x0, n0 - x0]])[1] <= alpha:
            tot += stats.binom.pmf(x1, n1, p1)
    return float(tot)
pp = [(39, 55, 30, 0.4), (39, 55, 60, 0.45), (3, 10, 40, 0.6), (3, 10, 300, 0.8), (72, 259, 50, 0.5), (72, 259, 120, 0.15), (9, 10, 25, 0.5), (0, 10, 60, 0.35), (18, 120, 80, 0.35)]
ref["power"] = [{"x0": a, "n0": b, "n1": c, "p1": d, "v": power(a, b, c, d)} for a, b, c, d in pp]
def n_compare(x0, n0, p1, target, nmax):
    last_below = 0
    for n1 in range(1, nmax + 1):
        if power(x0, n0, n1, p1) < target:
            last_below = n1
    return last_below + 1 if last_below < nmax else None
nc = [(39, 55, 0.4, 0.8, 250), (9, 10, 0.5, 0.8, 250), (72, 259, 0.5, 0.8, 250), (3, 10, 0.6, 0.8, 250), (18, 120, 0.35, 0.9, 250)]
ref["ncompare"] = [{"x0": a, "n0": b, "p1": c, "target": d, "nmax": e, "n": n_compare(a, b, c, d, e)} for a, b, c, d, e in nc]

json.dump(ref, open(ROOT / "checks" / "reference.json", "w", encoding="utf-8"), indent=1)
print("reference.json written:", ", ".join(f"{k} {len(v) if hasattr(v, '__len__') else ''}" for k, v in ref.items()))
