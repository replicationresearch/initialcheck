"""Dual-language ReproAI verification script (Python) for Submission 028.

Usage:
    python verify_028.py [path_to_open_access_data.csv] [output_json_path]
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def resolve_csv_path(cli_arg: str | None) -> Path:
    if cli_arg:
        p = Path(cli_arg)
        if p.exists():
            return p
    candidates = [
        Path("submission_tmp/028/Open access data.csv"),
        Path("../../../submission_tmp/028/Open access data.csv"),
        Path("Open access data.csv"),
    ]
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError(
        "Pass the path to 'Open access data.csv' as the first CLI argument."
    )


def cronbach_alpha(df: pd.DataFrame, cols: list[str]) -> dict:
    sub = df[cols].dropna()
    k = len(cols)
    item_vars = sub.var(ddof=1).sum()
    tot_var = sub.sum(axis=1).var(ddof=1)
    alpha = (k / (k - 1.0)) * (1.0 - item_vars / tot_var)
    return {"n": int(len(sub)), "k": k, "alpha": round(float(alpha), 6)}


def spss_skew_kurt(s: pd.Series) -> dict:
    x = s.dropna().to_numpy(dtype=float)
    n = len(x)
    m = x.mean()
    sd = x.std(ddof=1)
    z = (x - m) / sd
    g1 = (n / ((n - 1) * (n - 2))) * np.sum(z**3)
    g2 = (n * (n + 1) / ((n - 1) * (n - 2) * (n - 3))) * np.sum(z**4) - (
        3 * (n - 1) ** 2 / ((n - 2) * (n - 3))
    )
    return {"n": int(n), "skewness_G1": round(float(g1), 6), "kurtosis_G2": round(float(g2), 6)}


def run_ols(df: pd.DataFrame, y_col: str, x_cols: list[str]) -> dict:
    sub = df[[y_col] + x_cols].dropna().copy()
    n = len(sub)
    y = sub[y_col].to_numpy(dtype=float)
    X_raw = sub[x_cols].to_numpy(dtype=float)
    X = np.column_stack([np.ones(n), X_raw])
    k = X_raw.shape[1]
    df_resid = n - k - 1

    XtX_inv = np.linalg.inv(X.T @ X)
    beta_hat = XtX_inv @ X.T @ y
    resid = y - X @ beta_hat
    sse = float(resid @ resid)
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - sse / sst
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / df_resid
    mse = sse / df_resid
    se = np.sqrt(np.diag(XtX_inv) * mse)
    t_vals = beta_hat / se
    p_vals = 2.0 * stats.t.sf(np.abs(t_vals), df=df_resid)
    t_crit = float(stats.t.ppf(0.975, df=df_resid))
    ci_low = beta_hat - t_crit * se
    ci_high = beta_hat + t_crit * se

    f_stat = ((sst - sse) / k) / mse
    f_p = float(stats.f.sf(f_stat, k, df_resid))

    sd_y = float(np.std(y, ddof=1))
    sd_x = np.std(X_raw, axis=0, ddof=1)
    std_betas = [None] + [float(beta_hat[i + 1] * sd_x[i] / sd_y) for i in range(k)]

    terms = {}
    names = ["Intercept"] + x_cols
    for i, name in enumerate(names):
        terms[name] = {
            "B": round(float(beta_hat[i]), 6),
            "SE": round(float(se[i]), 6),
            "ci_low": round(float(ci_low[i]), 6),
            "ci_high": round(float(ci_high[i]), 6),
            "t": round(float(t_vals[i]), 6),
            "p": float(p_vals[i]),
            "beta": round(std_betas[i], 6) if std_betas[i] is not None else None,
        }

    return {
        "outcome": y_col,
        "n": int(n),
        "r2": round(float(r2), 6),
        "adj_r2": round(float(adj_r2), 6),
        "f_stat": round(float(f_stat), 6),
        "f_p": float(f_p),
        "terms": terms,
    }


def main() -> None:
    csv_arg = sys.argv[1] if len(sys.argv) > 1 else None
    out_arg = sys.argv[2] if len(sys.argv) > 2 else None
    csv_path = resolve_csv_path(csv_arg)
    out_path = (
        Path(out_arg)
        if out_arg
        else Path(__file__).resolve().with_name("verification_results.json")
    )

    df = pd.read_csv(csv_path, na_values=[" ", "  ", ""])
    df = df.apply(pd.to_numeric, errors="coerce")
    orig_cols = int(df.shape[1])

    # Compute SMCSQ scale means exactly as SPSS COMPUTE mean(...)
    passive_cols = [f"smcsq_{i}" for i in range(1, 9)]
    online_cols = [f"smcsq_{i}" for i in range(10, 16)]
    fam_cols = [f"smcsq_{i}" for i in range(16, 23)]
    df["passive_sm"] = df[passive_cols].mean(axis=1)
    df["active_sm_online"] = df[online_cols].mean(axis=1)
    df["active_sm_fam"] = df[fam_cols].mean(axis=1)

    # Verify SMCSQ row completeness matches valid N=139,140,139
    demographics = {
        "N": int(len(df)),
        "cols": orig_cols,
        "bipoc_1_n": int((df["BIPOC"] == 1).sum()),
        "bipoc_1_pct": round(float((df["BIPOC"] == 1).mean() * 100), 4),
        "bipoc_0_n": int((df["BIPOC"] == 0).sum()),
        "bipoc_0_pct": round(float((df["BIPOC"] == 0).mean() * 100), 4),
        "gender_0_n": int((df["gender"] == 0).sum()),
        "gender_0_pct": round(float((df["gender"] == 0).mean() * 100), 4),
        "gender_1_n": int((df["gender"] == 1).sum()),
        "gender_2_n": int((df["gender"] == 2).sum()),
        "lgbtq_1_n": int((df["LGBTQ"] == 1).sum()),
        "lgbtq_1_pct": round(float((df["LGBTQ"] == 1).mean() * 100), 4),
        "age_n": int(df["age"].notna().sum()),
        "age_mean": round(float(df["age"].mean()), 6),
        "age_sd": round(float(df["age"].std(ddof=1)), 6),
        "college_1_n": int((df["college"] == 1).sum()),
        "college_2_n": int((df["college"] == 2).sum()),
        "college_enrolled_n": int(df["college"].isin([1, 2]).sum()),
        "college_enrolled_pct": round(float(df["college"].isin([1, 2]).mean() * 100), 4),
        "college_3_n": int((df["college"] == 3).sum()),
        "college_3_pct": round(float((df["college"] == 3).mean() * 100), 4),
        "howlongcollege_n": int(df["howlongcollege"].notna().sum()),
        "howlongcollege_3_n": int((df["howlongcollege"] == 3).sum()),
        "howlongcollege_3_of_134_pct": round(
            float((df["howlongcollege"] == 3).sum() / df["howlongcollege"].notna().sum() * 100),
            4,
        ),
        "howlongcollege_3_of_140_pct": round(
            float((df["howlongcollege"] == 3).sum() / 140 * 100), 4
        ),
        "howlongcollege_3_of_141_pct": round(
            float((df["howlongcollege"] == 3).sum() / len(df) * 100), 4
        ),
    }

    ders_subscale_items = {
        "nonacceptance": [
            "DERS_11_angry_NONACCEPT",
            "DERS_12_embarrassed_NONACCEPT",
            "DERS_21_ashamed_NONACCEPT",
            "DERS_23_weak_NONACCEPT",
            "DERS_25_guilty_NONACCEPT",
            "DERS_29_irritatied_NONACCEPT",
        ],
        "goals": [
            "DERS_13_dif_work_done_GOAL",
            "DERS_18_dif_focus_GOAL",
            "DERS_20_still_get_done_GOAL",
            "DERS_26_dif_concentrate_GOAL",
            "DERS_33_dif_think_GOAL",
        ],
        "impulse": [
            "DERS_3_overwhelm_feel_IMPUL",
            "DERS_14_out_of_control_IMPUL",
            "DERS_19_out_of_control_IMPUL",
            "DERS_24_remain_cntrl_IMPUL",
            "DERS_27_dif_cntrol_bx_IMPUL",
            "DERS_32_lose_cntrl_IMPUL",
        ],
        "awareness": [
            "DERS_2_pay_attent_feel_AWAR",
            "DERS_6_attent_feel_AWAR",
            "DERS_8_care_feel_AWAR",
            "DERS_10_acknowl_emot_AWAR",
            "DERS_17_valid_AWAR",
            "DERS_34_figure_out_AWARE",
        ],
        "strategies": [
            "DERS_15_remain_long_time_STRAT",
            "DERS_16_depress_STRAT",
            "DERS_22_feel_better_STRAT",
            "DERS_28_nothing_feel_better_STRAT",
            "DERS_30_bad_abt_self_STRAT",
            "DERS_31_wallow_STRAT",
            "DERS_35_long_time_to_feel_better_STRAT",
            "DERS_36_emo_overwhelm_STRAT",
        ],
        "clarity": [
            "DERS_1_clear_feel_CLAR",
            "DERS_4_no_idea_feel_CLAR",
            "DERS_5_diff_sense_feel_CLAR",
            "DERS_7_know_feel_CLAR",
            "DERS_9_confuse_feel_CLAR",
        ],
    }
    ders_rev_cols = [
        "DERS_1_clear_feel_CLAR",
        "DERS_2_pay_attent_feel_AWAR",
        "DERS_6_attent_feel_AWAR",
        "DERS_7_know_feel_CLAR",
        "DERS_8_care_feel_AWAR",
        "DERS_10_acknowl_emot_AWAR",
        "DERS_17_valid_AWAR",
        "DERS_20_still_get_done_GOAL",
        "DERS_22_feel_better_STRAT",
        "DERS_24_remain_cntrl_IMPUL",
        "DERS_34_figure_out_AWARE",
    ]

    emot_cols = [f"rEmotEx_{i}" for i in range(1, 6)]
    cyn_cols = [f"rCynicism_{i}" for i in range(1, 6)]
    eff_cols = [f"rrProf_eff_{i}" for i in range(1, 7)]
    psqi_comp_cols = [f"PSQI_{i}" for i in range(1, 8)]

    alphas = {
        "passive_sm": cronbach_alpha(df, passive_cols),
        "active_sm_online": cronbach_alpha(df, online_cols),
        "active_sm_fam": cronbach_alpha(df, fam_cols),
        "gad7": cronbach_alpha(df, [f"rAnx_{i}" for i in range(1, 8)]),
        "phq8": cronbach_alpha(df, [f"PHQ_{i}" for i in range(1, 9)]),
        "negaffect": cronbach_alpha(df, ["rPID_8", "rPID_9", "rPID_10", "rPID_11", "rPID_15"]),
        "ders_nonacceptance": cronbach_alpha(df, ders_subscale_items["nonacceptance"]),
        "ders_goals": cronbach_alpha(df, ders_subscale_items["goals"]),
        "ders_impulse": cronbach_alpha(df, ders_subscale_items["impulse"]),
        "ders_awareness": cronbach_alpha(df, ders_subscale_items["awareness"]),
        "ders_strategies": cronbach_alpha(df, ders_subscale_items["strategies"]),
        "ders_clarity": cronbach_alpha(df, ders_subscale_items["clarity"]),
        "ders_6subscale": cronbach_alpha(df, list(ders_subscale_items.keys())),
        "mbi_emotex": cronbach_alpha(df, emot_cols),
        "mbi_cynicism": cronbach_alpha(df, cyn_cols),
        "mbi_acadeff": cronbach_alpha(df, eff_cols),
        "mbi_16item": cronbach_alpha(df, emot_cols + cyn_cols + eff_cols),
        "psqi_7comp": cronbach_alpha(df, psqi_comp_cols),
    }

    # Check pre-reversed DERS in CSV vs SPSS RECODE
    max_diff_no_recode = {}
    max_diff_with_recode = {}
    df_double_rev = df.copy()
    for c in ders_rev_cols:
        df_double_rev[c] = 6.0 - df_double_rev[c]
    for sub_name, cols in ders_subscale_items.items():
        m_no = df[cols].mean(axis=1)
        m_re = df_double_rev[cols].mean(axis=1)
        diff_no = float((m_no - df[sub_name]).abs().max())
        diff_re = float((m_re - df[sub_name]).abs().max())
        max_diff_no_recode[sub_name] = round(diff_no, 6)
        max_diff_with_recode[sub_name] = round(diff_re, 6)

    # Unrounded DERS full scale sum (SPSS keeps full floating-point precision prior to CSV export)
    unrounded_subs = pd.DataFrame(
        {k: df[v].mean(axis=1) for k, v in ders_subscale_items.items()}
    )
    df["DERS_full_scale_sum_unrounded"] = unrounded_subs.sum(axis=1, min_count=1)

    # Check rProf_eff vs rrProf_eff
    prof_rev_diff = max(
        float((df[f"rrProf_eff_{i}"] - (6.0 - df[f"rProf_eff_{i}"])).abs().max())
        for i in range(1, 7)
    )

    ders_reverse_check = {
        "max_abs_diff_no_recode": max_diff_no_recode,
        "max_abs_diff_with_recode": max_diff_with_recode,
        "awareness_shipped_mean": round(float(df["awareness"].mean()), 6),
        "awareness_double_reversed_mean": round(
            float(df_double_rev[ders_subscale_items["awareness"]].mean(axis=1).mean()), 6
        ),
        "ders_full_scale_sum_diff_unrounded_max": round(
            float((df["DERS_full_scale_sum_unrounded"] - df["DERS_full_scale_sum"]).abs().max()), 6
        ),
        "rProf_eff_vs_rrProf_eff_6minus_max_diff": round(prof_rev_diff, 6),
    }

    r_anx_phq, p_anx_phq = stats.pearsonr(
        df[["Anx_sum", "PHQ_sum"]].dropna()["Anx_sum"],
        df[["Anx_sum", "PHQ_sum"]].dropna()["PHQ_sum"],
    )
    valid_psqi = df["PSQI_sum"].dropna()
    internals_and_cutoffs = {
        "r_anx_phq": round(float(r_anx_phq), 6),
        "p_anx_phq": float(p_anx_phq),
        "n_anx_phq": int(df[["Anx_sum", "PHQ_sum"]].dropna().shape[0]),
        "int_sx_distribution": spss_skew_kurt(df["int_sx"]),
        "gad7_mild_5_9_n": int(((df["Anx_sum"] >= 5) & (df["Anx_sum"] <= 9)).sum()),
        "gad7_mod_10_14_n": int(((df["Anx_sum"] >= 10) & (df["Anx_sum"] <= 14)).sum()),
        "gad7_sev_15_plus_n": int((df["Anx_sum"] >= 15).sum()),
        "phq8_major_10_19_n": int(((df["PHQ_sum"] >= 10) & (df["PHQ_sum"] <= 19)).sum()),
        "phq8_sev_20_plus_n": int((df["PHQ_sum"] >= 20).sum()),
        "psqi_valid_n": int(len(valid_psqi)),
        "psqi_gt5_n": int((valid_psqi > 5).sum()),
        "psqi_gt5_pct_valid": round(float((valid_psqi > 5).mean() * 100), 4),
        "psqi_gt5_pct_total": round(float((valid_psqi > 5).sum() / len(df) * 100), 4),
        "psqi_ge5_n": int((valid_psqi >= 5).sum()),
        "psqi_ge5_pct_valid": round(float((valid_psqi >= 5).mean() * 100), 4),
        "psqi_ge5_pct_total": round(float((valid_psqi >= 5).sum() / len(df) * 100), 4),
        "hab_sleep_eff_gt100_n": int((df["hab_sleep_eff"] > 100).sum()),
        "unmapped_sleep1_ids": [
            int(x) for x in df.loc[df["Sleep_1"].notna() & ~df["Sleep_1"].isin(list(range(16, 25))), "ID"]
        ],
        "unmapped_sleep3_ids": [
            int(x) for x in df.loc[df["Sleep_3"].notna() & ~df["Sleep_3"].isin([1,2,3,4,5,6,7,8,9,12]), "ID"]
        ],
    }

    t1_vars = [
        "passive_sm",
        "active_sm_fam",
        "active_sm_online",
        "int_sx",
        "negaffect_sum",
        "DERS_full_scale_sum",
        "PSQI_sum",
        "burnout_total_sum",
    ]
    table1_descriptives = {}
    for v in t1_vars:
        s = df[v].dropna()
        table1_descriptives[v] = {
            "n": int(len(s)),
            "mean": round(float(s.mean()), 6),
            "sd": round(float(s.std(ddof=1)), 6),
            "min": round(float(s.min()), 6),
            "max": round(float(s.max()), 6),
        }

    table1_correlations = {}
    for i in range(len(t1_vars)):
        for j in range(i + 1, len(t1_vars)):
            v1, v2 = t1_vars[i], t1_vars[j]
            sub = df[[v1, v2]].dropna()
            r, p = stats.pearsonr(sub[v1], sub[v2])
            table1_correlations[f"{v1}__x__{v2}"] = {
                "n": int(len(sub)),
                "r": round(float(r), 6),
                "p": float(p),
            }

    x_cols = ["passive_sm", "active_sm_fam", "active_sm_online"]
    regressions = {
        "Table2_int_sx": run_ols(df, "int_sx", x_cols),
        "Table3_negaffect_sum": run_ols(df, "negaffect_sum", x_cols),
        "Table4_DERS_full_scale_sum_csv": run_ols(df, "DERS_full_scale_sum", x_cols),
        "Table4_DERS_full_scale_sum_unrounded": run_ols(df, "DERS_full_scale_sum_unrounded", x_cols),
        "Table5_PSQI_sum": run_ols(df, "PSQI_sum", x_cols),
        "Table6_burnout_total_sum": run_ols(df, "burnout_total_sum", x_cols),
    }

    # Sensitivity checks excluding partial-missingness SPSS SUM() artifacts
    phq_complete = df[[f"PHQ_{i}" for i in range(1, 9)]].notna().all(axis=1)
    ders_sub_complete = df[list(ders_subscale_items.keys())].notna().all(axis=1)
    burn_complete = df[emot_cols + cyn_cols + eff_cols].notna().all(axis=1)

    df_t2_cc = df[phq_complete & df[[f"rAnx_{i}" for i in range(1, 8)]].notna().all(axis=1)]
    df_t4_cc = df[ders_sub_complete]
    df_t6_cc = df[burn_complete]

    sensitivity_complete_case = {
        "partial_sum_ids": {
            "phq_incomplete_ids": [int(x) for x in df.loc[~phq_complete & df["PHQ_sum"].notna(), "ID"]],
            "ders_subscale_incomplete_ids": [int(x) for x in df.loc[~ders_sub_complete & df["DERS_full_scale_sum"].notna(), "ID"]],
            "burnout_incomplete_ids": [int(x) for x in df.loc[~burn_complete & df["burnout_total_sum"].notna(), "ID"]],
        },
        "Table2_int_sx_complete": run_ols(df_t2_cc, "int_sx", x_cols),
        "Table4_DERS_complete": {
            "desc_n": int(df_t4_cc["DERS_full_scale_sum"].notna().sum()),
            "desc_mean": round(float(df_t4_cc["DERS_full_scale_sum"].mean()), 6),
            "desc_sd": round(float(df_t4_cc["DERS_full_scale_sum"].std(ddof=1)), 6),
            "desc_min": round(float(df_t4_cc["DERS_full_scale_sum"].min()), 6),
            "regression": run_ols(df_t4_cc, "DERS_full_scale_sum_unrounded", x_cols),
        },
        "Table6_burnout_complete": {
            "desc_n": int(df_t6_cc["burnout_total_sum"].notna().sum()),
            "desc_mean": round(float(df_t6_cc["burnout_total_sum"].mean()), 6),
            "desc_sd": round(float(df_t6_cc["burnout_total_sum"].std(ddof=1)), 6),
            "desc_min": round(float(df_t6_cc["burnout_total_sum"].min()), 6),
            "regression": run_ols(df_t6_cc, "burnout_total_sum", x_cols),
        },
    }

    result = {
        "engine": "Python",
        "csv_rows": int(len(df)),
        "csv_cols": orig_cols,
        "demographics": demographics,
        "alphas": alphas,
        "ders_reverse_check": ders_reverse_check,
        "internals_and_cutoffs": internals_and_cutoffs,
        "table1_descriptives": table1_descriptives,
        "table1_correlations": table1_correlations,
        "regressions": regressions,
        "sensitivity_complete_case": sensitivity_complete_case,
    }

    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Python verification wrote {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    main()
