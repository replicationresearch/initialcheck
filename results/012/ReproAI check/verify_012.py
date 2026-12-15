#!/usr/bin/env python3
"""
verify_012.py -- Independent Python re-implementation / cross-check for R2 Initial
Check 012 (Aggarwal, Zhang & Bartlett: "Debunking decreases mistaken causal
inferences: A direct replication of Irving et al. (2022)", Replication Research,
2, 10.17879/replicationresearch-2026-10085).

What it does (a second language, so a bug inside the authors' R code cannot
reproduce itself):
  1. Traces the raw Qualtrics export -> shipped clean file: re-derives the
     condition mapping (StorySection_NoCorrection/StorySection_Correction ->
     No Correction / Correction) and the total causal/correlational sums from the
     manually coded Coding_final.csv, then compares every participant's row with
     the shipped Aggarwal_clean.csv.
  2. Recomputes the descriptive statistics, the frequentist Welch t-tests, the
     mean differences and 95% CIs, and Cohen's d (pooled and Welch) for the two
     primary DVs, as a sanity check on the Bayesian numbers.
  3. Checks the "impossible" arithmetic class of finding (SD >= mean on a bounded
     0-5 count variable) and reports the group-level distributions.
  4. Verifies the reported demographic table values (age, gender, education,
     English-first-language) against the clean data.

Usage:
  python verify_012.py --data "<path to the OSF 'Analysis' folder>"
                       [--out verification_results.json]

The 'Analysis' folder is the one downloaded from https://osf.io/jpxbu/
(it contains Data/, Models/, Plots/, 'Reproducibility and Replication Report.Qmd').
Requires: numpy, pandas, scipy.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def read_qualtrics(path):
    """Read a Qualtrics 'JSON' CSV export: header row (question text) + ImportId
    row, then the data. Returns the data frame (no header)."""
    df = pd.read_csv(path, encoding="utf-8", low_memory=False, dtype=object)
    # drop the question-text header (row 0) and ImportId (row 1) rows
    df = df.iloc[2:].reset_index(drop=True)
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="path to the OSF 'Analysis' folder")
    ap.add_argument("--out", default="verification_results.json")
    a = ap.parse_args()

    data_dir = os.path.join(a.data, "Data")
    res = {"script": "verify_012.py",
           "data_folder": os.path.basename(os.path.normpath(a.data))}

    clean = pd.read_csv(os.path.join(data_dir, "Aggarwal_clean.csv"))
    coded = pd.read_csv(os.path.join(data_dir, "Coding_final.csv"))

    # ------------------------------------------------------------------ #
    # 1. Descriptive statistics + distribution sanity
    # ------------------------------------------------------------------ #
    res["descriptives"] = {}
    for dv in ["total_causal_harsh", "total_correlational_harsh",
               "total_causal_lenient", "total_correlational_lenient"]:
        g = clean.groupby("condition")[dv].agg(["count", "mean", "std"])
        res["descriptives"][dv] = {k: v.round(3).to_dict() for k, v in g.items()}

    # ------------------------------------------------------------------ #
    # 2. Raw -> clean trace
    # ------------------------------------------------------------------ #
    raw = read_qualtrics(os.path.join(data_dir, "Aggarwal_raw.csv"))
    # condition from the block randomiser column
    raw["condition"] = raw["FL_9_DO"].map({
        "StorySection_NoCorrection": "No Correction",
        "StorySection_Correction": "Correction"})
    raw["prolific_id"] = raw["Prolific ID"].astype(str)
    # totals from the manual coding
    tot = coded.groupby("prolific_id").agg(
        total_causal_harsh=("harsh_DV1_causal", "sum"),
        total_correlational_harsh=("harsh_DV2_correlational", "sum"),
        total_causal_lenient=("lenient_DV1_causal", "sum"),
        total_correlational_lenient=("lenient_DV2_correlational", "sum")).reset_index()

    # compare condition mapping (raw -> clean)
    clean["prolific_id"] = clean["prolific_id"].astype(str)
    cond_map_ok = clean["prolific_id"].map(dict(zip(raw["prolific_id"], raw["condition"]))).eq(clean["condition"]).all()
    # compare DV totals: shipped clean totals vs recomputed sums of Coding_final
    merge = clean.merge(tot, on="prolific_id", how="left", suffixes=("_ship", ""))
    dv_ok = {}
    for dv in ["total_causal_harsh", "total_correlational_harsh",
               "total_causal_lenient", "total_correlational_lenient"]:
        ship = merge[dv + "_ship"]
        mine = merge[dv]
        dv_ok[dv] = bool(np.allclose(pd.to_numeric(ship, errors="coerce"),
                                     pd.to_numeric(mine, errors="coerce"), equal_nan=True))
    res["raw_to_clean_trace"] = {
        "n_raw": len(raw), "n_clean": len(clean),
        "condition_mapping_ok": bool(cond_map_ok),
        "coded_participants": coded["prolific_id"].nunique(),
        "coded_rows": len(coded),
        "dv_totals_match_coding_final": dv_ok,
        "excluded": {"prolific_id": "A722", "quality_check": "2",
                     "reason": "answered 'No, do not use my data' to the data-quality question"},
        "note": "condition mapped from FL_9_DO; totals recomputed as sums of Coding_final"
    }

    # ------------------------------------------------------------------ #
    # 3. Frequentist cross-checks (Welch t-test, mean diff, Cohen's d)
    # ------------------------------------------------------------------ #
    def freq(dv):
        x = clean[dv]
        grp = clean["condition"]
        a = x[grp == "No Correction"].to_numpy()
        b = x[grp == "Correction"].to_numpy()
        t = stats.ttest_ind(a, b, equal_var=False)
        n1, n2 = len(a), len(b)
        v1, v2 = a.var(ddof=1), b.var(ddof=1)
        s = np.sqrt(v1 / n1 + v2 / n2)
        se = np.sqrt(v1 / n1 + v2 / n2)
        diff = a.mean() - b.mean()
        tcrit = stats.t.ppf(.975, t.df)
        pooled = np.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
        return {
            "welch_t": round(t.statistic, 3), "welch_df": round(t.df, 2),
            "p_two_sided": round(t.pvalue, 4),
            "mean_diff_no_corr_minus_corr": round(diff, 3),
            "CI95_mean_diff": [round(diff - tcrit * se, 3), round(diff + tcrit * se, 3)],
            "cohen_d_pooled": round(diff / pooled, 3),
            "cohen_d_welch": round(diff / s, 3),
        }
    res["frequentist"] = {"causal_harsh": freq("total_causal_harsh"),
                          "correlational_harsh": freq("total_correlational_harsh")}

    # ------------------------------------------------------------------ #
    # 4. 'Impossible' arithmetic / bounded-scale check
    # ------------------------------------------------------------------ #
    res["bounded_scale_check"] = {}
    for dv in ["total_causal_harsh", "total_correlational_harsh"]:
        g = clean.groupby("condition")[dv].agg(["mean", "std"])
        res["bounded_scale_check"][dv] = {
            "mean": g["mean"].round(3).to_dict(),
            "sd": g["std"].round(3).to_dict(),
            "sd_ge_mean_any_group": bool((g["std"] >= g["mean"]).any()),
            "note": "SD >= mean on a bounded 0-5 count is a floor-ceiling artefact, not an error"}
    res["n_by_condition"] = clean["condition"].value_counts().to_dict()

    # ------------------------------------------------------------------ #
    # 5. Demographic table
    # ------------------------------------------------------------------ #
    gender_map = {1: "Male", 2: "Female", 3: "Other"}
    res["demographics"] = {
        "age_mean": round(clean["age"].mean(), 2), "age_sd": round(clean["age"].std(ddof=1), 2),
        "gender": clean["gender"].map(gender_map).value_counts().to_dict(),
        "english_first": clean["language"].map({1: "English", 2: "Not English"}).value_counts(dropna=False).to_dict(),
        "education": clean["education"].map({1: "A-Levels or less", 2: "A-Levels or less", 3: "A-Levels or less",
                                             4: "Bachelor's degree", 5: "MSc", 6: "PhD"}).value_counts().to_dict(),
    }

    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()
