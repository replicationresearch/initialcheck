#!/usr/bin/env python3
# =============================================================================
# verify_001.py -- Independent Python re-implementation for R2 Initial Check 001
# Ibarra & Suri: "Perceptual Decoys Do Not Reliably Bias Choice:
# Boundary-Condition Evidence" (bioRxiv 10.1101/2025.11.02.686051, v2)
#
# Re-derives the descriptive statistics and paired-samples t-tests reported in
# the manuscript directly from the OSF "Data for R" sheet of
# MegafileTestTrials.xlsx, using only numpy / pandas / scipy (no author code).
# The R script verify_001.R is the confirmatory run in the authors' tool (R);
# this script cross-checks the same values in a second language.
#
# Usage:
#   python verify_001.py --data "<path to the 'Data for R' CSV>" \
#                        [--out verification_results_py.json]
# =============================================================================
import sys, json, argparse, re
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, pandas as pd, scipy
from scipy import stats

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True, help="path to the 'Data for R' CSV")
ap.add_argument("--out", default="verification_results_py.json")
a = ap.parse_args()

d = pd.read_csv(a.data)
res = {"script": "verify_001.py", "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__}

def paired_ttest(x, y, drop_outliers=True):
    x = np.asarray(x, float); y = np.asarray(y, float)
    m = ~(np.isnan(x) | np.isnan(y)); x, y = x[m], y[m]
    diff = x - y
    removed = 0
    if drop_outliers and len(diff) > 1 and diff.std() > 0:
        z = (diff - diff.mean()) / diff.std()
        keep = np.abs(z) <= 3
        removed = int((~keep).sum())
        if removed:
            x, y, diff = x[keep], y[keep], diff[keep]
    t, p = stats.ttest_rel(x, y)
    dz = diff.mean() / diff.std() if diff.std() > 0 else np.nan
    return {"n": len(x), "t": round(float(t), 4), "p": float(p),
            "M1": float(x.mean()), "SD1": float(x.std(ddof=1)),
            "M2": float(y.mean()), "SD2": float(y.std(ddof=1)),
            "dz": float(dz), "removed": removed}

# --- accuracy data prep ------------------------------------------------------
d["Correct_or_Incorrect"] = pd.to_numeric(d["Correct_or_Incorrect"], errors="coerce")
acc = d.dropna(subset=["Correct_or_Incorrect"]).copy()

# verify condition x decoy-orientation x big-orientation semantic mapping
res["mapping_check"] = {
    "decoy_orientation_by_condition": {str(k): v for k, v in acc.groupby(["Condition", "Decoy_Orientation"]).size().items()},
    "congruent_decoy_matches_big": bool(
        (acc.loc[acc.Condition == "Congruent", "Decoy_Orientation"] ==
         acc.loc[acc.Condition == "Congruent", "Big_Orientation"]).all()),
    "incongruent_decoy_opposite_big": bool(
        (acc.loc[acc.Condition == "Incongruent", "Decoy_Orientation"] !=
         acc.loc[acc.Condition == "Incongruent", "Big_Orientation"]).all()),
    "baseline_decoy_none": bool((acc.loc[acc.Condition == "Baseline", "Decoy_Orientation"] == "None").all()),
}

# participant-level mean per cell, flag cells |z|>3 within cell (author's rule)
sm = acc.groupby(["participantClean", "Binned_Level", "Condition", "Big_Orientation"], as_index=False)["Correct_or_Incorrect"].mean()
sm["z"] = sm.groupby(["Binned_Level", "Condition", "Big_Orientation"])["Correct_or_Incorrect"].transform(
    lambda s: (s - s.mean()) / s.std() if s.std() > 0 else 0)
out = sm[sm["z"].abs() > 3]
res["accuracy_pipeline"] = {
    "rows_total": int(len(d)), "rows_after_na": int(len(acc)),
    "outlier_cells": int(len(out)),
    "outlier_participants": sorted(out["participantClean"].unique().tolist())}
to_drop = out[["participantClean", "Binned_Level", "Condition", "Big_Orientation"]]
d42 = acc.merge(to_drop, on=["participantClean", "Binned_Level", "Condition", "Big_Orientation"], how="left", indicator=True)
d42 = d42[d42["_merge"] == "left_only"].drop(columns="_merge")
d42 = d42[~d42.participantClean.isin([15, 19, 20, 26, 33, 37, 45, 49])]
res["main_anova_n"] = int(d42.participantClean.nunique())

# level x condition t-tests
def lc_ttest(dat, level, c1, c2):
    sub = dat[(dat.Binned_Level == level) & (dat.Condition.isin([c1, c2]))]
    g = sub.groupby(["participantClean", "Condition"], as_index=False)["Correct_or_Incorrect"].mean()
    x = g.loc[g.Condition == c1, "Correct_or_Incorrect"].values
    y = g.loc[g.Condition == c2, "Correct_or_Incorrect"].values
    r = paired_ttest(x, y)
    r.update({"level": int(level), "c1": c1, "c2": c2})
    return r
res["level_condition_ttests"] = {}
for L in [1, 2, 3, 4]:
    for c1, c2 in [("Baseline", "Congruent"), ("Baseline", "Incongruent"), ("Congruent", "Incongruent")]:
        res["level_condition_ttests"][f"L{L}_{c1}vs{c2}"] = lc_ttest(d42, L, c1, c2)

# orientation x condition t-tests
res["orientation_condition_ttests"] = {}
for cond in ["Baseline", "Congruent", "Incongruent"]:
    sub = d42[(d42.Condition == cond)]
    g = sub.groupby(["participantClean", "Big_Orientation"], as_index=False)["Correct_or_Incorrect"].mean()
    x = g.loc[g.Big_Orientation == "Tall", "Correct_or_Incorrect"].values
    y = g.loc[g.Big_Orientation == "Wide", "Correct_or_Incorrect"].values
    r = paired_ttest(x, y); r.update({"cond": cond}); res["orientation_condition_ttests"][cond] = r

# orientation x level t-tests
res["orientation_level_ttests"] = {}
for L in [1, 2, 3, 4]:
    sub = d42[d42.Binned_Level == L]
    g = sub.groupby(["participantClean", "Big_Orientation"], as_index=False)["Correct_or_Incorrect"].mean()
    x = g.loc[g.Big_Orientation == "Tall", "Correct_or_Incorrect"].values
    y = g.loc[g.Big_Orientation == "Wide", "Correct_or_Incorrect"].values
    r = paired_ttest(x, y); r.update({"level": int(L)}); res["orientation_level_ttests"][f"L{L}"] = r

# --- reaction-time pipeline ---------------------------------------------------
rt = d.copy()
rt["ReactionTime"] = pd.to_numeric(rt["ReactionTime"], errors="coerce")
rt["Correct_or_Incorrect"] = pd.to_numeric(rt["Correct_or_Incorrect"], errors="coerce")
rt = rt.dropna(subset=["ReactionTime", "Correct_or_Incorrect"])
rag = rt.groupby(["participantClean", "Condition", "Correct_or_Incorrect"], as_index=False)["ReactionTime"].mean()
rag["z"] = rag.groupby(["Condition", "Correct_or_Incorrect"])["ReactionTime"].transform(
    lambda s: (s - s.mean()) / s.std() if s.std() > 0 else 0)
rout = rag[rag["z"].abs() > 3]
res["rt_pipeline"] = {"rows_total": int(len(d)), "rows_after_na": int(len(rt)),
    "outlier_cells": int(len(rout)), "outlier_participants": sorted(rout.participantClean.unique().tolist())}
rto = rt.merge(rout[["participantClean", "Condition", "Correct_or_Incorrect"]], on=["participantClean", "Condition", "Correct_or_Incorrect"], how="left", indicator=True)
rto = rto[rto["_merge"] == "left_only"].drop(columns="_merge")
rto = rto[~rto.participantClean.isin([7, 12, 39])]

def rt_ttest(dat, oc, c1, c2):
    sub = dat[dat.Correct_or_Incorrect == oc]
    g = sub.groupby(["participantClean", "Condition"], as_index=False)["ReactionTime"].mean()
    x = g.loc[g.Condition == c1, "ReactionTime"].values
    y = g.loc[g.Condition == c2, "ReactionTime"].values
    r = paired_ttest(x, y); r.update({"outcome": int(oc), "c1": c1, "c2": c2}); return r
res["rt_ttests"] = {}
for oc in [1, 0]:
    for c1, c2 in [("Baseline", "Congruent"), ("Baseline", "Incongruent"), ("Congruent", "Incongruent")]:
        res["rt_ttests"][f"{'correct' if oc==1 else 'incorrect'}_{c1}vs{c2}"] = rt_ttest(rto, oc, c1, c2)

# decoy selection, no-response, PII scan
res["decoy_selection"] = {"total_trials": int(len(d)),
    "decoy_selected": int((d["Clicked"].astype(str).str.contains("Decoy", case=False)).sum())}
res["no_response_trials"] = int(pd.to_numeric(d["Correct_or_Incorrect"], errors="coerce").isna().sum())
res["pii_scan"] = {
    "columns": list(d.columns),
    "free_text_like": [c for c in d.columns if d[c].dtype == object and c in ("TestTrialsMouse.clicked_name", "Clicked", "Condition", "Decoy_Orientation", "Big_Orientation", "Correct_Big_Orient")],
    "participant_ids_min_max": [int(d.participantClean.min()), int(d.participantClean.max())],
    "has_email": bool((d.astype(str).apply(lambda c: c.str.contains("@", na=False))).any().any()),
    "has_phone_or_long_number": bool((d.astype(str).apply(lambda c: c.str.match(r"^\d{7,}$", na=False))).any().any()),
}

json.dump(res, open(a.out, "w"), indent=1, ensure_ascii=False)
print("wrote", a.out)
print("mapping:", json.dumps(res["mapping_check"], ensure_ascii=False))
print("decoy_selected:", res["decoy_selection"]["decoy_selected"], "of", res["decoy_selection"]["total_trials"])
print("pii_scan emails/longnum:", res["pii_scan"]["has_email"], res["pii_scan"]["has_phone_or_long_number"])
