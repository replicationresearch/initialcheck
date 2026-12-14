#!/usr/bin/env python3
"""
verify_029.py -- Independent Python re-implementation for R2 Initial Check 029
(Schnyder, Wyssen & Ertl: "Mental Self-Rotation During Passive Whole-Body
Rotation: A Replication of van Elk & Blanke (2014)").

What it does (no code from the authors is executed):
  1. Rebuilds the processed trial file from the raw BIDS-style TSV files
     (label mapping, correctness, 2-SD outlier flag, exclusions, colour cue) and
     compares it cell-by-cell with the authors' shipped data_processed_chair.csv.
  2. Audits the software's own 'response' (correctness) column by phase.
  3. Recomputes every repeated-measures ANOVA in the manuscript (Tables A1, A2,
     A3, A5, A6) from first principles (orthonormal contrasts, Greenhouse-Geisser
     df when Mauchly's test is significant, partial and generalized eta squared).
  4. Recomputes the descriptive statistics quoted in the text and Table 7.
  5. Adds checks the manuscript does not report: 95% CIs for the congruency
     effect per phase, 95% CI for partial eta squared, power of N = 20 for the
     original effect, and a formal comparison of original vs replication effect.

Usage:
  python verify_029.py --data "<path to the OSF 'real data' folder>" \
                       [--shipped "<path to shipped data_processed_chair.csv>"] \
                       [--out verification_results.json]

The 'real data' folder is the one downloaded from https://osf.io/y9xga/
(it contains data/raw/chair data/, data/raw/survey data/, data/processed/).
Requires: numpy, pandas, scipy, openpyxl (only for the survey .xlsx; falls back
to the shipped processed survey CSV if openpyxl is missing).
"""
import argparse
import glob
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass


# --------------------------------------------------------------------------- #
# 1. raw -> processed
# --------------------------------------------------------------------------- #
def build_processed(raw_dir):
    parts = pd.read_csv(os.path.join(raw_dir, "participants.tsv"), sep="\t")
    frames = []
    for pid in parts["participant_id"]:
        f = os.path.join(raw_dir, pid, "ses-001", f"{pid}_ses-001_task-vanElk_beh.tsv")
        d = pd.read_csv(f, sep="\t")
        img = d["image"].str.replace("_dark2", "", regex=False)
        stim = img.str.split("_").str[0]
        hand = img.str.split("_").str[1]
        mdir = stim.str[0].map({"R": "CW", "L": "CCW", "0": "0"})
        orient = stim.str[1:].replace("", "0")
        btn = d["resp_button"].str[1].str.upper()
        rt = 1000.0 * d["resp_time"]
        corr = np.where(btn == "O", "no resp", np.where(hand == btn, "correct", "incorrect"))
        keep = mdir != "0"
        m, s = rt[keep].mean(), rt[keep].std(ddof=1)
        out = pd.DataFrame({
            "id": pid,
            "phase": d["phase"],
            "chair_rotation_direction": d["rot_dir"].map({"right": "CW", "left": "CCW"}),
            "mental_rotation_direction": mdir,
            "figure_orientation": orient.astype(int),
            "colored_hand": hand,
            "rt": rt,
            "correctness": corr,
            "outlier": ~((rt - m).abs() <= 2 * s),
            "software_response": d["response"],
        })
        frames.append(out)
    df = pd.concat(frames, ignore_index=True)
    df["exclusion"] = ((df.correctness != "correct") | df.outlier | (df.mental_rotation_direction == "0"))

    def cue(r):
        o, h, md = r.figure_orientation, r.colored_hand, r.mental_rotation_direction
        if o in (0, 45):
            return h
        if o == 90:
            return "L" if md == "CCW" else "R"
        return "R" if h == "L" else "L"

    df["color_cue"] = df.apply(cue, axis=1)
    return df


# --------------------------------------------------------------------------- #
# 2. repeated-measures ANOVA from first principles
# --------------------------------------------------------------------------- #
def _orth_contrast(k):
    """k x (k-1) orthonormal contrast matrix (Helmert-type)."""
    c = np.zeros((k, k - 1))
    for j in range(1, k):
        c[:j, j - 1] = 1.0
        c[j, j - 1] = -j
    return c / np.linalg.norm(c, axis=0)


def rm_anova(data, dv, subject, factors):
    """Full-factorial within-subject ANOVA. Returns rows like rstatix::anova_test
    (GG correction applied to effects with df1 > 1 when Mauchly p < .05)."""
    levels = [sorted(data[f].unique(), key=str) for f in factors]
    cells = list(itertools.product(*levels))
    wide = data.pivot_table(index=subject, columns=factors, values=dv, aggfunc="mean")
    wide = wide.reindex(columns=pd.MultiIndex.from_tuples(cells, names=factors) if len(factors) > 1 else [c[0] for c in cells])
    Y = wide.to_numpy()
    n, p = Y.shape
    grand = Y.mean()
    ss_subj = p * ((Y.mean(axis=1) - grand) ** 2).sum()
    rows, err_total = [], 0.0
    effects = []
    for r in range(1, len(factors) + 1):
        for combo in itertools.combinations(range(len(factors)), r):
            mats = [(_orth_contrast(len(levels[i])) if i in combo else np.ones((len(levels[i]), 1)) / np.sqrt(len(levels[i])))
                    for i in range(len(factors))]
            C = mats[0]
            for M in mats[1:]:
                C = np.kron(C, M)
            Z = Y @ C
            zbar = Z.mean(axis=0)
            ss_eff = n * (zbar ** 2).sum()
            ss_err = ((Z - zbar) ** 2).sum()
            df1 = C.shape[1]
            df2 = df1 * (n - 1)
            F = (ss_eff / df1) / (ss_err / df2)
            eps, mauchly_p = 1.0, None
            if df1 > 1:
                S = np.cov(Z, rowvar=False)
                eps = np.trace(S) ** 2 / (df1 * np.trace(S @ S))
                # Mauchly's W
                W = np.linalg.det(S) / (np.trace(S) / df1) ** df1
                dfc = df1 * (df1 + 1) / 2 - 1
                fct = 1 - (2 * df1 ** 2 + df1 + 2) / (6 * df1 * (n - 1))
                chi = -(n - 1) * fct * np.log(W)
                mauchly_p = float(stats.chi2.sf(chi, dfc))
            corr = df1 > 1 and mauchly_p is not None and mauchly_p < .05
            e = eps if corr else 1.0
            pval = stats.f.sf(F, df1 * e, df2 * e)
            name = " x ".join(factors[i] for i in combo)
            effects.append(dict(effect=name, DFn=df1 * e, DFd=df2 * e, F=F, p=pval,
                                pes=ss_eff / (ss_eff + ss_err), ss_eff=ss_eff, ss_err=ss_err,
                                GG_eps=eps, mauchly_p=mauchly_p, GG_applied=bool(corr)))
            err_total += ss_err
    for e in effects:
        e["ges"] = e["ss_eff"] / (e["ss_eff"] + ss_subj + err_total)
        rows.append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in e.items()
                     if k not in ("ss_eff", "ss_err")})
    return rows


def pes_ci(F, df1, df2, level=.95):
    """CI for partial eta^2 by inverting the noncentral F (Steiger, 2004)."""
    from scipy.optimize import brentq
    a = (1 - level) / 2

    def lam_for(q):
        f = lambda lam: stats.ncf.cdf(F, df1, df2, lam) - q if lam > 0 else stats.f.cdf(F, df1, df2) - q
        if stats.f.cdf(F, df1, df2) < q:
            return 0.0
        return brentq(f, 1e-9, 1e4)

    lo, hi = lam_for(1 - a), lam_for(a)
    conv = lambda lam: lam / (lam + df1 + df2 + 1)
    return conv(lo), conv(hi)


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="path to the OSF 'real data' folder")
    ap.add_argument("--shipped", default=None, help="shipped data_processed_chair.csv (default: <data>/data/processed/...)")
    ap.add_argument("--out", default="verification_results.json")
    a = ap.parse_args()

    raw_dir = os.path.join(a.data, "data", "raw", "chair data")
    shipped = a.shipped or os.path.join(a.data, "data", "processed", "data_processed_chair.csv")
    res = {"script": "verify_029.py", "data_folder": os.path.basename(os.path.normpath(a.data))}

    df = build_processed(raw_dir)

    # ---- compare with shipped file -------------------------------------------------
    if os.path.exists(shipped):
        sh = pd.read_csv(shipped)
        cols = ["id", "phase", "chair_rotation_direction", "mental_rotation_direction", "figure_orientation",
                "colored_hand", "rt", "correctness", "outlier", "exclusion", "color_cue"]
        mine = df[cols].copy()
        sh["mental_rotation_direction"] = sh["mental_rotation_direction"].astype(str)
        same = {c: bool((np.isclose(mine[c], sh[c]) if c == "rt" else (mine[c].astype(str).values == sh[c].astype(str).values)).all())
                for c in cols}
        res["raw_to_processed"] = {"rows_mine": len(mine), "rows_shipped": len(sh), "columns_identical": same,
                                   "all_identical": all(same.values())}

    # ---- software correctness column audit ----------------------------------------
    tab = pd.crosstab(df.phase, df.software_response)
    res["software_response_column"] = {
        "by_phase": tab.to_dict(orient="index"),
        "recomputed_by_phase": pd.crosstab(df.phase, df.correctness).to_dict(orient="index"),
        "note": "software flag marks ~50% of deceleration trials incorrect (chance level) but ~3% of acceleration trials;"
                " recomputed correctness (pressed button == coloured hand) is ~97% in both phases"}
    res["error_rates"] = {
        "incorrect_pct_all_trials": round(100 * (df.correctness == "incorrect").mean(), 2),
        "no_response_pct_all_trials": round(100 * (df.correctness == "no resp").mean(), 2),
        "no_response_rt_ms": sorted(set(df.loc[df.correctness == "no resp", "rt"].round(0))),
        "responses_slower_than_1500ms": int(((df.correctness != "no resp") & (df.rt > 1500)).sum()),
        "max_responded_rt_ms": round(df.loc[df.correctness != "no resp", "rt"].max(), 1),
        "outlier_pct_non0": round(100 * df.loc[df.mental_rotation_direction != "0", "outlier"].mean(), 2),
    }
    z = df[(df.figure_orientation == 0) & (~df.outlier) & (df.correctness == "correct")]
    res["zero_degree_rt"] = {"M": round(z.rt.mean(), 1), "SD": round(z.rt.std(ddof=1), 1),
                             "manuscript": "M = 551 ms, SD = 158"}

    # ---- cell means --------------------------------------------------------------
    keep = df[~df.exclusion].copy()
    keep["figure_orientation"] = keep.figure_orientation.astype(str)
    cm = (keep.groupby(["id", "chair_rotation_direction", "mental_rotation_direction", "figure_orientation", "phase"])
          .rt.mean().reset_index())
    f3 = ["chair_rotation_direction", "mental_rotation_direction", "figure_orientation"]
    res["anova_A1_acceleration"] = rm_anova(cm[cm.phase == "acc"], "rt", "id", f3)
    res["anova_A2_deceleration"] = rm_anova(cm[cm.phase == "dec"], "rt", "id", f3)
    cm3 = cm.groupby(["id", "chair_rotation_direction", "mental_rotation_direction", "phase"]).rt.mean().reset_index()
    res["anova_A3_phase"] = rm_anova(cm3, "rt", "id", ["chair_rotation_direction", "mental_rotation_direction", "phase"])

    # descriptives quoted in the text (SD across id x cell means, as rstatix::get_summary_stats does)
    desc = {}
    for ph in ("acc", "dec"):
        sub = cm[cm.phase == ph]
        desc[ph] = {
            "by_orientation": sub.groupby("figure_orientation").rt.agg(["mean", "std"]).round(0).to_dict(orient="index"),
            "by_chair_x_mental": sub.groupby(["chair_rotation_direction", "mental_rotation_direction"]).rt.agg(["mean", "std"]).round(0)
                .reset_index().to_dict(orient="records"),
            "by_chair": sub.groupby("chair_rotation_direction").rt.agg(["mean", "std"]).round(0).to_dict(orient="index"),
        }
    res["descriptives_text"] = desc

    # ---- spatial compatibility (Tables A5, A6, 7) --------------------------------
    sc = (keep[keep.figure_orientation != "90"].groupby(["id", "color_cue", "colored_hand", "chair_rotation_direction", "phase"])
          .rt.mean().reset_index())
    fs = ["color_cue", "colored_hand", "chair_rotation_direction"]
    res["anova_A5_spatial_acc"] = rm_anova(sc[sc.phase == "acc"], "rt", "id", fs)
    res["anova_A6_spatial_dec"] = rm_anova(sc[sc.phase == "dec"], "rt", "id", fs)
    t7 = sc.groupby(["phase", "color_cue", "colored_hand", "chair_rotation_direction"]).rt.agg(
        M="mean", SE=lambda x: x.std(ddof=1) / np.sqrt(len(x))).round(0).reset_index()
    res["table7_means_se"] = t7.to_dict(orient="records")

    # ---- additional checks the manuscript does not report ------------------------
    sub = cm.copy()
    sub["cong"] = np.where(sub.chair_rotation_direction == sub.mental_rotation_direction, "congruent", "incongruent")
    pp = sub.groupby(["id", "phase", "cong"]).rt.mean().unstack("cong")
    extra = {}
    for ph in ("acc", "dec"):
        dlt = (pp.loc[(slice(None), ph), "incongruent"] - pp.loc[(slice(None), ph), "congruent"]).to_numpy()
        n = len(dlt)
        m, se = dlt.mean(), dlt.std(ddof=1) / np.sqrt(n)
        tcrit = stats.t.ppf(.975, n - 1)
        extra[ph] = {"congruency_effect_ms_incong_minus_cong": round(m, 2),
                     "CI95": [round(m - tcrit * se, 2), round(m + tcrit * se, 2)],
                     "t": round(m / se, 3), "df": n - 1, "dz": round(m / dlt.std(ddof=1), 3),
                     "note": "equals the chair x mental interaction (F = t^2) on 2x2 cell means averaged over orientation"}
    dd = (pp.xs("acc", level="phase").incongruent - pp.xs("acc", level="phase").congruent) - \
         (pp.xs("dec", level="phase").incongruent - pp.xs("dec", level="phase").congruent)
    n = len(dd)
    extra["acc_minus_dec_difference"] = {"M": round(dd.mean(), 2),
                                         "CI95": [round(dd.mean() - stats.t.ppf(.975, n - 1) * dd.std(ddof=1) / np.sqrt(n), 2),
                                                  round(dd.mean() + stats.t.ppf(.975, n - 1) * dd.std(ddof=1) / np.sqrt(n), 2)],
                                         "t": round(dd.mean() / (dd.std(ddof=1) / np.sqrt(n)), 3)}
    for lab, F, d1, d2 in (("replication_acc_interaction", 13.86, 1, 19), ("original_acc_interaction", 7.7, 1, 17),
                           ("replication_three_way", 5.40, 1, 19)):
        lo, hi = pes_ci(F, d1, d2)
        extra[f"pes_CI95_{lab}"] = [round(lo, 3), round(hi, 3)]
    # power of N = 20 for the original effect (eta_p^2 = .31, within 1-df effect)
    pes = .31
    for N in (18, 20, 22):
        lam = pes / (1 - pes) * (N - 1)
        crit = stats.f.ppf(.95, 1, N - 1)
        extra.setdefault("power_for_original_effect", {})[f"N={N}"] = round(float(stats.ncf.sf(crit, 1, N - 1, lam)), 3)
    # original vs replication effect: dz from F(1, n-1) -> t = sqrt(F); dz = t / sqrt(n)
    d_o, n_o = np.sqrt(7.7) / np.sqrt(18), 18
    d_r, n_r = np.sqrt(13.86) / np.sqrt(20), 20
    se = lambda d, n: np.sqrt(1 / n + d ** 2 / (2 * n))
    zdiff = (d_r - d_o) / np.sqrt(se(d_o, n_o) ** 2 + se(d_r, n_r) ** 2)
    extra["original_vs_replication"] = {"dz_original": round(d_o, 3), "dz_replication": round(d_r, 3),
                                        "z_difference": round(zdiff, 3), "p_two_sided": round(2 * stats.norm.sf(abs(zdiff)), 3)}
    # small-telescopes benchmark d33 for the original (n = 18, paired t-test): effect with 33% power
    from scipy.optimize import brentq
    tcrit = stats.t.ppf(.975, 17)
    d33 = brentq(lambda d: stats.nct.sf(tcrit, 17, d * np.sqrt(18)) - 1 / 3, 1e-4, 3)
    extra["small_telescopes_d33_original"] = round(d33, 3)
    res["additional_checks"] = extra

    # ---- survey: descriptives + strategy-compliance sensitivity ------------------
    sv_path = os.path.join(a.data, "data", "processed", "data_processed_survey.csv")
    if os.path.exists(sv_path):
        sv = pd.read_csv(sv_path)
        res["survey"] = {
            "n": int(len(sv)), "female": int((sv.gender == "f").sum()), "male": int((sv.gender == "m").sum()),
            "age_M": round(sv.age.mean(), 2), "age_SD": round(sv.age.std(ddof=1), 2),
            "age_range": [int(sv.age.min()), int(sv.age.max())],
            "strategy_pct_M": round(sv.percent_strategy_used.mean(), 2),
            "strategy_pct_SD": round(sv.percent_strategy_used.std(ddof=1), 2),
            "strategy_below_50pct": sv.loc[sv.percent_strategy_used < 50, ["participant_id", "percent_strategy_used"]]
                .to_dict(orient="records"),
            "OSIQ_object_M_SD": [round(sv.scale_object.mean(), 2), round(sv.scale_object.std(ddof=1), 2)],
            "OSIQ_spatial_M_SD": [round(sv.scale_spatial.mean(), 2), round(sv.scale_spatial.std(ddof=1), 2)],
        }
        sens = {}
        for thr in (50, 30):
            ok_ids = set(sv.loc[sv.percent_strategy_used >= thr, "participant_id"])
            sub_acc = cm[(cm.phase == "acc") & cm.id.isin(ok_ids)]
            sub_dec = cm[(cm.phase == "dec") & cm.id.isin(ok_ids)]
            pick = lambda rows: next(r for r in rows if r["effect"] == "chair_rotation_direction x mental_rotation_direction")
            ia = pick(rm_anova(sub_acc, "rt", "id", f3)); idc = pick(rm_anova(sub_dec, "rt", "id", f3))
            sens[f"strategy>={thr}%"] = {"n": len(ok_ids),
                                         "acc_interaction": {k: ia[k] for k in ("DFn", "DFd", "F", "p", "pes")},
                                         "dec_interaction": {k: idc[k] for k in ("DFn", "DFd", "F", "p", "pes")}}
        res["sensitivity_strategy_compliance"] = sens
        print("\n== survey", json.dumps(res["survey"], indent=1))
        print("== strategy sensitivity", json.dumps(sens, indent=1))

    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps({k: res[k] for k in ("raw_to_processed", "error_rates", "zero_degree_rt") if k in res}, indent=1, default=str))
    for k in ("anova_A1_acceleration", "anova_A2_deceleration", "anova_A3_phase", "anova_A5_spatial_acc", "anova_A6_spatial_dec"):
        print("\n==", k)
        for r in res[k]:
            print(f"  {r['effect']:<75} F({r['DFn']:.2f},{r['DFd']:.2f}) = {r['F']:.2f}, p = {r['p']:.3f}, "
                  f"pes = {r['pes']:.2f}, ges = {r['ges']:.2f}{'  [GG]' if r['GG_applied'] else ''}")
    print("\n== additional", json.dumps(extra, indent=1))
    print(f"\nwrote {a.out}")


if __name__ == "__main__":
    main()
