#!/usr/bin/env python3
"""
verify_002.py -- Independent Python re-implementation for R2 Initial Check 002
(Hussey: "No evidence of differences between hierarchical versus distinction
relations in self-based ACT exercises: A critical reanalysis of Foody et al.
(2013) and Foody et al. (2015)").

This is a computational reproduction / critical reanalysis. There is no raw
participant data: the author rebuilt independent two-sample Welch's t-tests and
Hedges' g effect sizes from summary statistics extracted from the original
papers (Foody 2013 means from WebPlotDigitizer + change scores, SDs from the
error bars; Foody 2015 means and SDs from Table 2), then ran a multiverse
analysis. The shipped code + data live on OSF (osf.io/ztd8n) and GitHub
(ianhussey/verification_foody_et_al_2013).

What this script does (it does NOT execute any of the authors' code):
  1. Rebuilds the post-intervention two-sample Welch's t-tests and Hedges' g
     (with 95% CI and Bonferroni-adjusted 98.33% CI) from the means/SDs in the
     author's processed data, and compares them to the author's shipped tables.
  2. Recomputes the Morris (2008) baseline-adjusted Hedges' g for each outcome.
  3. Recomputes the pooled ("distress") outcome.
  4. Reconstructs the full multiverse specification set (4 outcomes x 2 baseline
     x 2 familywise-error settings, pooled never Bonferroni-corrected) and checks
     that every confidence interval includes zero (the central claim).
  5. Verifies the reporting checks independently: Holm and Bonferroni correction
     of the original RM-ANOVA interaction p-values, the familywise false-positive
     rate FPR = 1 - (1 - alpha)^3, and the implied power (18/group, two-sided,
     80% -> d = 0.96).

Usage:
  python verify_002.py --data "<path to the OSF 'code'+'data' folder>" \
                        [--out verification_results.json]

The data folder is the one downloaded from https://osf.io/ztd8n/ (it contains
code/ and data/). All paths are resolved relative to --data; there are no
hardcoded machine paths. Requires: numpy, pandas, scipy.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np
from scipy import stats

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def welch(m1, m2, sd1, sd2, n1, n2):
    """Welch's independent-samples t-test from descriptive statistics."""
    se = math.sqrt(sd1 ** 2 / n1 + sd2 ** 2 / n2)
    t = (m1 - m2) / se
    df = (sd1 ** 2 / n1 + sd2 ** 2 / n2) ** 2 / (
        (sd1 ** 2 / n1) ** 2 / (n1 - 1) + (sd2 ** 2 / n2) ** 2 / (n2 - 1))
    p = 2 * stats.t.sf(abs(t), df)
    return se, t, df, p


def hedges_g(m1, m2, sd1, sd2, n1, n2, alpha=0.05):
    """Hedges' g (bias-corrected Cohen's d) with a normal-approximation CI.

    Cohen's d uses the pooled-with-equal-weight SD (sqrt((sd1^2+sd2^2)/2)), the
    same convention as the author's t_test_from_descriptives(). The bias
    correction is g = d * (1 - 3/(4*(n1+n2-2)-1)). The CI uses the standard
    large-sample SE for d, scaled to g by the g/d ratio.
    """
    se, t, df, p = welch(m1, m2, sd1, sd2, n1, n2)
    d = (m1 - m2) / math.sqrt((sd1 ** 2 + sd2 ** 2) / 2)
    g = d * (1 - (3 / ((4 * (n1 + n2 - 2)) - 1)))
    sed = math.sqrt((n1 + n2) / (n1 * n2) + d ** 2 / (2 * (n1 + n2)))
    scale = g / d if d != 0 else 1.0
    z = stats.norm.ppf(1 - alpha / 2)
    lo = g - z * sed * scale
    hi = g + z * sed * scale
    return dict(g=g, lower=lo, upper=hi, d=d, t=t, df=df, p=p, se=se)


def read_csv(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="path to the OSF 'code'+'data' folder")
    ap.add_argument("--out", default="verification_results.json")
    a = ap.parse_args()

    data_dir = a.data
    code_dir = os.path.join(data_dir, "code")
    data_proc = os.path.join(data_dir, "data", "processed")

    res = {"script": "verify_002.py", "data_folder": os.path.basename(os.path.normpath(a.data))}

    # ------------------------------------------------------------------ #
    # 1. read the author's processed data (post-intervention summary stats)
    # ------------------------------------------------------------------ #
    # 2013 processed file has sd_assuming_ci and sd_assuming_sem columns.
    p13 = os.path.join(data_proc, "foody et al 2013 publication", "data_processed.csv")
    p15 = os.path.join(data_proc, "foody et al 2015 publication", "data_processed.csv")

    def load(path):
        rows = read_csv(path)
        out = {}
        for r in rows:
            out[(r["outcome"], r["timepoint"], r["condition"])] = {
                "n": float(r["n"]), "mean": float(r["mean"]),
                "sd_ci": float(r.get("sd_assuming_ci", r.get("sd", "nan"))),
                "sd_sem": float(r.get("sd_assuming_sem", r.get("sd", "nan"))),
            }
        return out

    d13 = load(p13)
    d15 = load(p15)

    # ------------------------------------------------------------------ #
    # 2. recompute post-intervention Hedges' g (SEM SDs) -> table_1 / table_2
    # ------------------------------------------------------------------ #
    outcomes = ["anxiety", "discomfort", "stress"]

    def post(study):
        return {o: (study[(o, "postintervention", "distinction")],
                    study[(o, "postintervention", "hierarchy")]) for o in outcomes}

    def pooled_post(study):
        # pooled mean = average of the three outcome means per condition; pooled
        # SD = sqrt((sd_a^2+sd_b^2+sd_c^2)/3)  (the author's Eq. 7)
        mp = {}
        sp = {}
        for cond in ("distinction", "hierarchy"):
            means = [study[(o, "postintervention", cond)]["mean"] for o in outcomes]
            sds = [study[(o, "postintervention", cond)]["sd_sem"] for o in outcomes]
            mp[cond] = sum(means) / 3
            sp[cond] = math.sqrt(sum(s * s for s in sds) / 3)
        return mp, sp

    table1 = {}
    for study, key in ((d13, "2013"), (d15, "2015")):
        n = 18 if key == "2013" else 12
        for o in outcomes:
            md, hd = post(study)[o]
            m1, sd1 = md["mean"], md["sd_sem"]
            m2, sd2 = hd["mean"], hd["sd_sem"]
            table1[(key, o)] = hedges_g(m1, m2, sd1, sd2, n, n, alpha=0.05)
        mp, sp = pooled_post(study)
        table1[(key, "Distress (pooled)")] = hedges_g(mp["distinction"], mp["hierarchy"],
                                                      sp["distinction"], sp["hierarchy"], n, n, alpha=0.05)

    # ------------------------------------------------------------------ #
    # 3. Morris (2008) baseline-adjusted Hedges' g -> table_3
    # ------------------------------------------------------------------ #
    def base(study):
        return {o: (study[(o, "baseline", "distinction")],
                    study[(o, "baseline", "hierarchy")]) for o in outcomes}

    def pooled_base(study):
        mp, sp = {}, {}
        for cond in ("distinction", "hierarchy"):
            means = [study[(o, "baseline", cond)]["mean"] for o in outcomes]
            sds = [study[(o, "baseline", cond)]["sd_sem"] for o in outcomes]
            mp[cond] = sum(means) / 3
            sp[cond] = math.sqrt(sum(s * s for s in sds) / 3)
        return mp, sp

    morris = {}
    for study, key in ((d13, "2013"), (d15, "2015")):
        n = 18 if key == "2013" else 12
        for o in outcomes + ["Distress (pooled)"]:
            if o == "Distress (pooled)":
                mp, sp = pooled_post(study)
                mb, sb = pooled_base(study)
                g_post = hedges_g(mp["distinction"], mp["hierarchy"],
                                  sp["distinction"], sp["hierarchy"], n, n, alpha=0.05)
                g_base = hedges_g(mb["distinction"], mb["hierarchy"],
                                  sb["distinction"], sb["hierarchy"], n, n, alpha=0.05)
            else:
                md, hd = post(study)[o]
                mb, hb = base(study)[o]
                g_post = hedges_g(md["mean"], hd["mean"], md["sd_sem"], hd["sd_sem"], n, n, alpha=0.05)
                g_base = hedges_g(mb["mean"], hb["mean"], mb["sd_sem"], hb["sd_sem"], n, n, alpha=0.05)
            morris[(key, o)] = {
                "g_post": g_post["g"], "g_base": g_base["g"],
                "adjusted": g_post["g"] - g_base["g"],
                "lower": g_post["lower"] - g_base["g"],
                "upper": g_post["upper"] - g_base["g"],
            }

    # ------------------------------------------------------------------ #
    # 4. multiverse specification set + all-CIs-include-zero claim
    # ------------------------------------------------------------------ #
    multiverse = {}
    all_null = True
    for key, n in (("2013", 18), ("2015", 12)):
        study = d13 if key == "2013" else d15
        specs = []
        for o in outcomes + ["Distress (pooled)"]:
            if o == "Distress (pooled)":
                mp, sp = pooled_post(study)
                m1, sd1 = mp["distinction"], sp["distinction"]
                m2, sd2 = mp["hierarchy"], sp["hierarchy"]
            else:
                md, hd = post(study)[o]
                m1, sd1 = md["mean"], md["sd_sem"]
                m2, sd2 = hd["mean"], hd["sd_sem"]
            # no baseline control, 95% CI
            t = table1[(key, o)]
            specs.append((o, False, False, t["g"], t["lower"], t["upper"]))
            # baseline controlled (Morris), 95% CI
            m = morris[(key, o)]
            specs.append((o, True, False, m["adjusted"], m["lower"], m["upper"]))
            if o != "Distress (pooled)":
                # no baseline control, 98.33% CI (Bonferroni for 3 outcomes)
                t98 = hedges_g(m1, m2, sd1, sd2, n, n, alpha=0.05 / 3)
                specs.append((o, False, True, t98["g"], t98["lower"], t98["upper"]))
                # baseline controlled, 98.33% CI
                mb, hb = base(study)[o]
                g98 = hedges_g(m1, m2, sd1, sd2, n, n, alpha=0.05 / 3)
                mb98 = hedges_g(mb["mean"], hb["mean"], mb["sd_sem"], hb["sd_sem"], n, n, alpha=0.05 / 3)
                specs.append((o, True, True, g98["g"] - mb98["g"],
                              g98["lower"] - mb98["g"], g98["upper"] - mb98["g"]))
        multiverse[key] = []
        for om, bl, bf, g, lo, hi in sorted(specs, key=lambda s: s[3]):
            incl = lo <= 0 <= hi
            if not incl:
                all_null = False
            multiverse[key].append(dict(outcome=om, baseline=bl, bonferroni=bf,
                                        g=round(g, 3), lower=round(lo, 3), upper=round(hi, 3),
                                        includes_zero=incl))
        res[f"multiverse_{key}"] = {"count": len(specs), "all_ci_include_zero": all(
            s["includes_zero"] for s in multiverse[key]), "specs": multiverse[key]}

    # ------------------------------------------------------------------ #
    # 5. reporting checks
    # ------------------------------------------------------------------ #
    # Holm & Bonferroni on the 2013 RM-ANOVA interaction p-values (.45,.33,.04)
    p2013 = [0.45, 0.33, 0.04]
    res["holm_2013"] = {"input": p2013,
                        "holm": [round(x, 3) for x in stats.false_discovery_control(np.array(p2013), method="none")] if False
                        else [round(float(v), 3) for v in _holm(p2013)]}
    res["bonferroni_2013"] = [round(min(1.0, p * 3), 3) for p in p2013]
    res["fpr_three_outcomes"] = 1 - (1 - 0.05) ** 3
    # power implied by n=18/group, two-sided, 80%
    res["power_18_per_group"] = _power_d(18, 0.80)
    res["power_at_d_0_96"] = _power(0.96, 18)

    # ------------------------------------------------------------------ #
    # 6. compare to the author's shipped tables
    # ------------------------------------------------------------------ #
    compare = []
    tab_dir = {
        "2013": os.path.join(code_dir, "foody et al 2013 publication", "analysis", "tables"),
        "2015": os.path.join(code_dir, "foody et al 2015 publication", "analysis", "tables"),
    }
    for key, td in tab_dir.items():
        t1 = os.path.join(td, "table_1.csv")
        if os.path.exists(t1):
            for r in read_csv(t1):
                om = r["outcome_measure"]
                if om == "Distress (pooled)":
                    key_om = "Distress (pooled)"
                else:
                    key_om = om.lower()
                mine = table1[(key, key_om)]
                compare.append(dict(study=key, table="table_1", outcome=om,
                                    author_g=float(r["hedges_g"]), mine_g=round(mine["g"], 2),
                                    author_lower=float(r["lower"]), author_upper=float(r["upper"]),
                                    match=abs(float(r["hedges_g"]) - mine["g"]) < 0.02))
        t3 = os.path.join(td, "table_3.csv")
        if os.path.exists(t3):
            for r in read_csv(t3):
                om = r["outcome_measure"]
                if om == "Distress (pooled)":
                    key_om = "Distress (pooled)"
                else:
                    key_om = om.lower()
                mine = morris[(key, key_om)]
                compare.append(dict(study=key, table="table_3", outcome=om,
                                    author_g=float(r["adjusted_hedges_g"]), mine_g=round(mine["adjusted"], 2),
                                    author_lower=float(r["adjusted_lower"]), author_upper=float(r["adjusted_upper"]),
                                    match=abs(float(r["adjusted_hedges_g"]) - mine["adjusted"]) < 0.02))
    res["table_comparison"] = compare
    res["table_comparison_all_match"] = all(c["match"] for c in compare)

    # ------------------------------------------------------------------ #
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, default=str)

    print(json.dumps({k: res[k] for k in ("holm_2013", "bonferroni_2013", "fpr_three_outcomes",
                                          "power_18_per_group", "power_at_d_0_96",
                                          "table_comparison_all_match") if k in res},
                     indent=1, default=str))
    for key in ("2013", "2015"):
        m = res[f"multiverse_{key}"]
        print(f"\n== multiverse {key}: {m['count']} specs, all CIs include 0 = {m['all_ci_include_zero']}")
        for s in m["specs"]:
            print(f"   {s['outcome']:<18} base={str(s['baseline']):5s} bonf={str(s['bonferroni']):5s} "
                  f"g={s['g']:6.3f} CI=[{s['lower']:6.3f},{s['upper']:6.3f}] inc0={s['includes_zero']}")
    print(f"\nwrote {a.out}")


def _holm(p):
    """Holm-Bonferroni correction, preserving input order."""
    n = len(p)
    idx = sorted(range(n), key=lambda i: p[i])
    out = [0.0] * n
    prev = 0.0
    for rank, i in enumerate(idx, start=1):
        adj = max(p[i] * (n - rank + 1), prev)
        adj = min(adj, 1.0)
        out[i] = adj
        prev = adj
    return out


def _power(d, n, alpha=0.05):
    """Power of a two-sample t-test (equal n) for effect size d."""
    df = 2 * n - 2
    nc = d * math.sqrt(n / 2)
    tc = stats.t.ppf(1 - alpha / 2, df)
    return float(stats.t.cdf(-tc, df, nc) + (1 - stats.t.cdf(tc, df, nc)))


def _power_d(n, target=0.80, alpha=0.05):
    """Effect size d giving the target power for n per group (bisection)."""
    lo, hi = 0.1, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if _power(mid, n, alpha) < target:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 4)


if __name__ == "__main__":
    main()
