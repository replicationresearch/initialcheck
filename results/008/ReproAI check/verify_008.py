#!/usr/bin/env python3
"""verify_008.py -- Independent Python re-implementation of the worked
numerical examples in Lakens, Leach, Haans, Uygun Tunc & Tunc (2026),
"How to analyze a replication study" (PsyArXiv 10.31234/osf.io/7ydgu_v1).

This is a theoretical / methodological manuscript with no empirical dataset.
The reproduction check is therefore the independent recomputation, in a
different language from the authors' R code, of every worked number in the
text: the Fisher-z correlation comparison, the equivalence test, the 90% and
95% confidence intervals, and the probability / likelihood claims.

Usage:
    python verify_008.py [--json out.json]

Dependencies: scipy (for the normal distribution). No input files, no local
paths -- fully self-contained and reusable.
"""

import math
import json
import sys
from scipy.stats import norm

# ---- Inputs exactly as in the manuscript ----
r1, n1 = 0.6, 20
r2, n2 = 0.8, 25
eq_bound_r = 0.4
alpha = 0.05

results = {}


def fz(r):
    return 0.5 * math.log((1 + r) / (1 - r))


def rec(tag, value, printed, tol=2e-3):
    ok = bool(abs(value - printed) <= tol)
    results[tag] = {"value": value, "printed": printed, "match": ok}
    return ok


# ---- Step 1: Fisher z-transform and null-hypothesis test ----
z1 = fz(r1)
z2 = fz(r2)
zdiff = z1 - z2
se = math.sqrt(1 / (n1 - 3) + 1 / (n2 - 3))
Z = (zdiff - 0) / se
p2 = 2 * norm.cdf(-abs(Z))

rec("z1", z1, 0.6931)
rec("z2", z2, 1.0986)
rec("z1_minus_z2", zdiff, -0.4055)
rec("SE", se, 0.3229)
rec("Z", Z, -1.256)
rec("p_two_tailed", p2, 0.209)

# ---- Step 2: Equivalence bounds and two one-sided tests ----
dz = fz(eq_bound_r)
zl = (zdiff - (-dz)) / se
zu = (zdiff - dz) / se
p_l = norm.cdf(-zl)          # upper-tail probability for z_l
p_u = norm.cdf(zu)           # lower-tail probability for z_u

rec("delta_z", dz, 0.4236)
rec("z_l", zl, 0.0561)
rec("z_u", zu, -2.568)
rec("p_l", p_l, 0.4776)
rec("p_u", p_u, 0.0051)

# ---- Step 3: Confidence intervals ----
ci90_l = zdiff - norm.ppf(1 - alpha) * se
ci90_u = zdiff + norm.ppf(1 - alpha) * se
ci95_l = zdiff - norm.ppf(1 - alpha / 2) * se
ci95_u = zdiff + norm.ppf(1 - alpha / 2) * se
rec("ci90_z_low", ci90_l, -0.9366)
rec("ci90_z_high", ci90_u, 0.1256)
rec("ci90_r_low", math.tanh(ci90_l), -0.734)
rec("ci90_r_high", math.tanh(ci90_u), 0.125)
results["ci95_z"] = [ci95_l, ci95_u]

# ---- Step 4: Probability / likelihood claims ----
claims = {
    "p_all3_significant_true_effect": (0.8 ** 3, 0.512, 1e-3),
    "p_at_least1_significant_no_effect": (1 - 0.95 ** 3, 0.143, 1e-3),
    "LR_single_power8": (0.8 / 0.05, 16.0, 1e-3),
    "LR_two_significant_power3": (0.3 ** 2 / 0.05 ** 2, 36.0, 1e-3),
    "LR_two_significant_power8": (0.8 ** 2 / 0.05 ** 2, 256.0, 1e-3),
    "LR_one_of_two_power5": (0.5 * 0.5 / (0.05 * 0.95), 5.26, 5e-3),
    "LR_single_alpha01_power8": (0.8 / 0.01, 80.0, 1e-3),
    "alpha_product": (0.05 * 0.05, 0.0025, 1e-3),
}
for k, (v, p, tol) in claims.items():
    rec(k, v, p, tol)


def lr_2of3(power):
    return power ** 2 * (1 - power) / (0.05 ** 2 * (1 - 0.05))


# power at which 2-of-3 significant gives LR = 32 (Royall's "strong evidence")
lo, hi = 0.05, 0.5
for _ in range(60):
    mid = (lo + hi) / 2
    if lr_2of3(mid) < 32:
        lo = mid
    else:
        hi = mid
p33 = (lo + hi) / 2
rec("power_LR32_2of3", p33, 0.34)
results["lr_2of3_at_0.34"] = lr_2of3(0.34)

# ---- Summary ----
matched = sum(1 for v in results.values()
              if isinstance(v, dict) and v.get("match"))
total = sum(1 for v in results.values() if isinstance(v, dict) and "match" in v)
results["_summary"] = {
    "manuscript": "How to analyze a replication study (Lakens, Leach, Haans, "
                  "Uygun Tunc & Tunc, 2026)",
    "preprint_doi": "10.31234/osf.io/7ydgu_v1",
    "note": ("Theoretical/methodological manuscript: no empirical dataset. "
             "Verification = independent recomputation of every worked numeric "
             "example and probability claim, cross-checked against the "
             "authors' own R code in verify_008.R."),
    "claims_checked": total,
    "claims_matched": matched,
    "language": "Python 3 (scipy) independent recomputation",
}

if "--json" in sys.argv:
    out = sys.argv[sys.argv.index("--json") + 1]
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"Wrote {out}")

print(f"Claims checked: {total}; matched at printed precision: {matched}")
for k, v in results.items():
    if isinstance(v, dict) and "match" in v:
        flag = "OK" if v["match"] else "DIFF"
        print(f"  {flag:4} {k:38} recomputed={v['value']:.6g}  printed={v['printed']}")
