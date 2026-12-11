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
from scipy import optimize, stats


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
    return {
        "n": int(n),
        "skewness_G1": round(float(g1), 6),
        "kurtosis_G2": round(float(g2), 6),
    }


def pearson_with_ci(df: pd.DataFrame, col1: str, col2: str) -> dict:
    sub = df[[col1, col2]].dropna()
    n = int(len(sub))
    df_cor = n - 2
    r, p = stats.pearsonr(sub[col1], sub[col2])
    r_f = float(r)
    z = float(np.arctanh(r_f))
    se_z = 1.0 / float(np.sqrt(n - 3.0))
    z_crit = float(stats.norm.ppf(0.975))
    ci_low = float(np.tanh(z - z_crit * se_z))
    ci_high = float(np.tanh(z + z_crit * se_z))
    return {
        "n": n,
        "df": df_cor,
        "r": round(r_f, 6),
        "ci_low": round(ci_low, 6),
        "ci_high": round(ci_high, 6),
        "p": float(p),
    }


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
    std_se = [None] + [float(se[i + 1] * sd_x[i] / sd_y) for i in range(k)]

    terms = {}
    names = ["Intercept"] + x_cols
    for i, name in enumerate(names):
        b_std = std_betas[i]
        se_std = std_se[i]
        terms[name] = {
            "B": round(float(beta_hat[i]), 6),
            "SE": round(float(se[i]), 6),
            "ci_low": round(float(ci_low[i]), 6),
            "ci_high": round(float(ci_high[i]), 6),
            "t": round(float(t_vals[i]), 6),
            "p": float(p_vals[i]),
            "beta": round(b_std, 6) if b_std is not None else None,
            "beta_ci_low": round(b_std - t_crit * se_std, 6) if b_std is not None else None,
            "beta_ci_high": round(b_std + t_crit * se_std, 6) if b_std is not None else None,
        }

    return {
        "outcome": y_col,
        "n": int(n),
        "df_model": int(k),
        "df_resid": int(df_resid),
        "r2": round(float(r2), 6),
        "adj_r2": round(float(adj_r2), 6),
        "f_stat": round(float(f_stat), 6),
        "f_p": float(f_p),
        "terms": terms,
    }


def std_beta_wald_contrasts(df: pd.DataFrame, y_col: str, x_cols: list[str]) -> dict:
    sub = df[[y_col] + x_cols].dropna().copy()
    n = int(len(sub))
    df_resid = n - len(x_cols) - 1
    zy = ((sub[y_col] - sub[y_col].mean()) / sub[y_col].std(ddof=1)).to_numpy(dtype=float)
    zX = ((sub[x_cols] - sub[x_cols].mean()) / sub[x_cols].std(ddof=1)).to_numpy(dtype=float)
    X = np.column_stack([np.ones(n), zX])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ zy
    resid = zy - X @ b
    mse = float(resid @ resid) / df_resid
    cov_b = XtX_inv * mse
    t_crit = float(stats.t.ppf(0.975, df=df_resid))

    idx_map = {col: i + 1 for i, col in enumerate(x_cols)}
    i_on = idx_map["active_sm_online"]
    out = {}
    for label, other_col in [
        ("online_minus_fam", "active_sm_fam"),
        ("online_minus_passive", "passive_sm"),
    ]:
        i_ot = idx_map[other_col]
        diff = float(b[i_on] - b[i_ot])
        se_d = float(np.sqrt(cov_b[i_on, i_on] + cov_b[i_ot, i_ot] - 2.0 * cov_b[i_on, i_ot]))
        t_d = diff / se_d
        p_d = float(2.0 * stats.t.sf(abs(t_d), df=df_resid))
        out[label] = {
            "n": n,
            "df": df_resid,
            "d_beta": round(diff, 6),
            "se": round(se_d, 6),
            "ci_low": round(diff - t_crit * se_d, 6),
            "ci_high": round(diff + t_crit * se_d, 6),
            "t": round(t_d, 6),
            "p": p_d,
        }
    return out


def steiger_dependent_r(df: pd.DataFrame, y_col: str, x1_col: str, x2_col: str) -> dict:
    sub = df[[y_col, x1_col, x2_col]].dropna()
    n = int(len(sub))
    r12 = float(stats.pearsonr(sub[y_col], sub[x1_col])[0])
    r13 = float(stats.pearsonr(sub[y_col], sub[x2_col])[0])
    r23 = float(stats.pearsonr(sub[x1_col], sub[x2_col])[0])
    r_bar = 0.5 * (r12 + r13)
    f_val = min((1.0 - r23) / (2.0 * (1.0 - r_bar**2)), 1.0)
    h_val = (1.0 - f_val * r_bar**2) / (1.0 - r_bar**2)
    z_stat = float(
        (np.arctanh(r12) - np.arctanh(r13)) * np.sqrt((n - 3.0) / (2.0 * (1.0 - r23) * h_val))
    )
    p_val = float(2.0 * stats.norm.sf(abs(z_stat)))
    return {
        "n": n,
        "r_online": round(r12, 6),
        "r_other": round(r13, 6),
        "r_predictors": round(r23, 6),
        "z": round(z_stat, 6),
        "p": p_val,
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
    raw_eff_cols = [f"rProf_eff_{i}" for i in range(1, 7)]
    eff_cols = [f"rrProf_eff_{i}" for i in range(1, 7)]
    psqi_comp_cols = [f"PSQI_{i}" for i in range(1, 8)]

    # PSQI Component 5 audit: 10-item (5a-5j shipped bug) vs 9-item (5b-5j Buysse et al. 1989)
    c5_10_cols = [f"rSleep_5a_j_1_{i}" for i in range(1, 11)]
    c5_9_cols = [f"rSleep_5a_j_1_{i}" for i in range(2, 11)]

    nmiss_10 = df[c5_10_cols].isna().sum(axis=1)
    s10 = df[c5_10_cols].sum(axis=1, min_count=1).where(nmiss_10 <= 1, np.nan)
    c5_10 = pd.Series(
        np.where(s10.isna(), np.nan, np.where(s10 == 0, 0.0, np.where(s10 <= 9, 1.0, np.where(s10 <= 18, 2.0, 3.0)))),
        index=df.index,
    )

    nmiss_9 = df[c5_9_cols].isna().sum(axis=1)
    s9 = df[c5_9_cols].sum(axis=1, min_count=1).where(nmiss_9 <= 1, np.nan)
    c5_9 = pd.Series(
        np.where(s9.isna(), np.nan, np.where(s9 == 0, 0.0, np.where(s9 <= 9, 1.0, np.where(s9 <= 18, 2.0, 3.0)))),
        index=df.index,
    )
    df["PSQI_5_fixed9"] = c5_9
    psqi_comp_fixed9_cols = ["PSQI_1", "PSQI_2", "PSQI_3", "PSQI_4", "PSQI_5_fixed9", "PSQI_6", "PSQI_7"]
    nmiss_psqi_fixed9 = df[psqi_comp_fixed9_cols].isna().sum(axis=1)
    df["PSQI_sum_fixed9"] = df[psqi_comp_fixed9_cols].sum(axis=1, min_count=1).where(
        nmiss_psqi_fixed9 <= 2, np.nan
    )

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
        "psqi_7comp_fixed9": cronbach_alpha(df, psqi_comp_fixed9_cols),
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

    unrounded_subs = pd.DataFrame(
        {k: df[v].mean(axis=1) for k, v in ders_subscale_items.items()}
    )
    df["DERS_full_scale_sum_unrounded"] = unrounded_subs.sum(axis=1, min_count=1)

    prof_rev_6_diff = max(
        float((df[f"rrProf_eff_{i}"] - (6.0 - df[f"rProf_eff_{i}"])).abs().max())
        for i in range(1, 7)
    )
    prof_rev_7_diff = max(
        float((df[f"rrProf_eff_{i}"] - (7.0 - df[f"rProf_eff_{i}"])).abs().max())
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
        "rProf_eff_vs_rrProf_eff_6minus_max_diff": round(prof_rev_6_diff, 6),
        "rProf_eff_plus_rrProf_eff_minus7_max_diff": round(prof_rev_7_diff, 6),
    }

    anx_phq_cor = pearson_with_ci(df, "Anx_sum", "PHQ_sum")
    valid_psqi = df["PSQI_sum"].dropna()
    internals_and_cutoffs = {
        "r_anx_phq": anx_phq_cor["r"],
        "df_anx_phq": anx_phq_cor["df"],
        "ci_low_anx_phq": anx_phq_cor["ci_low"],
        "ci_high_anx_phq": anx_phq_cor["ci_high"],
        "p_anx_phq": anx_phq_cor["p"],
        "n_anx_phq": anx_phq_cor["n"],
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
            int(x) for x in df.loc[df["Sleep_3"].notna() & ~df["Sleep_3"].isin([1, 2, 3, 4, 5, 6, 7, 8, 9, 12]), "ID"]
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
            table1_correlations[f"{v1}__x__{v2}"] = pearson_with_ci(df, v1, v2)

    focal_correlations = {
        "passive_sm__x__active_sm_fam": pearson_with_ci(df, "passive_sm", "active_sm_fam"),
        "active_sm_online__x__int_sx": pearson_with_ci(df, "active_sm_online", "int_sx"),
        "active_sm_online__x__negaffect_sum": pearson_with_ci(df, "active_sm_online", "negaffect_sum"),
        "active_sm_online__x__DERS_full_scale_sum": pearson_with_ci(df, "active_sm_online", "DERS_full_scale_sum"),
        "active_sm_online__x__PSQI_sum": pearson_with_ci(df, "active_sm_online", "PSQI_sum"),
        "active_sm_online__x__PSQI_sum_fixed9": pearson_with_ci(df, "active_sm_online", "PSQI_sum_fixed9"),
        "active_sm_online__x__burnout_total_sum": pearson_with_ci(df, "active_sm_online", "burnout_total_sum"),
        "active_sm_fam__x__active_sm_online": pearson_with_ci(df, "active_sm_fam", "active_sm_online"),
        "passive_sm__x__active_sm_online": pearson_with_ci(df, "passive_sm", "active_sm_online"),
        "Anx_sum__x__PHQ_sum": anx_phq_cor,
    }

    x_cols = ["passive_sm", "active_sm_fam", "active_sm_online"]
    regressions = {
        "Table2_int_sx": run_ols(df, "int_sx", x_cols),
        "Table3_negaffect_sum": run_ols(df, "negaffect_sum", x_cols),
        "Table4_DERS_full_scale_sum_csv": run_ols(df, "DERS_full_scale_sum", x_cols),
        "Table4_DERS_full_scale_sum_unrounded": run_ols(df, "DERS_full_scale_sum_unrounded", x_cols),
        "Table5_PSQI_sum": run_ols(df, "PSQI_sum", x_cols),
        "Table5_PSQI_sum_fixed9": run_ols(df, "PSQI_sum_fixed9", x_cols),
        "Table6_burnout_total_sum": run_ols(df, "burnout_total_sum", x_cols),
    }

    # PSQI Component 5 detailed comparison (9-item 5b-5j vs 10-item 5a-5j)
    both_c5 = df["sleep_dist_final"].notna() & c5_9.notna()
    changed_mask = both_c5 & (df["sleep_dist_final"] != c5_9)
    valid_psqi_fixed9 = df["PSQI_sum_fixed9"].dropna()
    psqi_component5_audit = {
        "shipped_10item_recomp_max_abs_diff": round(
            float((c5_10[both_c5] - df.loc[both_c5, "sleep_dist_final"]).abs().max()), 6
        ),
        "valid_c5_n": int(both_c5.sum()),
        "c5_changed_n": int(changed_mask.sum()),
        "c5_changed_pct": round(float(changed_mask.sum() / both_c5.sum() * 100), 4),
        "c5_changed_ids": [int(x) for x in df.loc[changed_mask, "ID"]],
        "shipped_psqi_sum": {
            "n": int(len(valid_psqi)),
            "mean": round(float(valid_psqi.mean()), 6),
            "sd": round(float(valid_psqi.std(ddof=1)), 6),
            "min": round(float(valid_psqi.min()), 6),
            "max": round(float(valid_psqi.max()), 6),
            "gt5_n": int((valid_psqi > 5).sum()),
            "gt5_pct_valid": round(float((valid_psqi > 5).mean() * 100), 4),
            "ge5_n": int((valid_psqi >= 5).sum()),
            "ge5_pct_valid": round(float((valid_psqi >= 5).mean() * 100), 4),
        },
        "fixed9_psqi_sum": {
            "n": int(len(valid_psqi_fixed9)),
            "mean": round(float(valid_psqi_fixed9.mean()), 6),
            "sd": round(float(valid_psqi_fixed9.std(ddof=1)), 6),
            "min": round(float(valid_psqi_fixed9.min()), 6),
            "max": round(float(valid_psqi_fixed9.max()), 6),
            "gt5_n": int((valid_psqi_fixed9 > 5).sum()),
            "gt5_pct_valid": round(float((valid_psqi_fixed9 > 5).mean() * 100), 4),
            "ge5_n": int((valid_psqi_fixed9 >= 5).sum()),
            "ge5_pct_valid": round(float((valid_psqi_fixed9 >= 5).mean() * 100), 4),
        },
        "cor_active_sm_online_shipped": focal_correlations["active_sm_online__x__PSQI_sum"],
        "cor_active_sm_online_fixed9": focal_correlations["active_sm_online__x__PSQI_sum_fixed9"],
        "table5_ols_fixed9": regressions["Table5_PSQI_sum_fixed9"],
        "n_miss_psqi_counts_all": {
            f"miss_{k}": int((df["N_miss_PSQI"] == k).sum()) for k in [0, 1, 2, 3, 7]
        },
        "valid_psqi_with_1_or_2_missing_n": int(
            df.loc[df["PSQI_sum"].notna(), "N_miss_PSQI"].isin([1, 2]).sum()
        ),
        "valid_psqi_with_1_or_2_missing_pct": round(
            float(df.loc[df["PSQI_sum"].notna(), "N_miss_PSQI"].isin([1, 2]).mean() * 100), 4
        ),
    }

    # MBI reversal & subscale checks
    mbi_all_raw = df[emot_cols + cyn_cols + raw_eff_cols]
    burn_complete = df[emot_cols + cyn_cols + eff_cols].notna().all(axis=1)
    mbi_reversal_and_subscales = {
        "raw_item_min": round(float(mbi_all_raw.min().min()), 6),
        "raw_item_max": round(float(mbi_all_raw.max().max()), 6),
        "theoretical_16item_min": 16,
        "theoretical_16item_max": 96,
        "observed_total_min_all": round(float(df["burnout_total_sum"].min()), 6),
        "observed_total_min_complete16": round(
            float(df.loc[burn_complete, "burnout_total_sum"].min()), 6
        ),
        "rProf_plus_rrProf_minus7_max_abs_diff": round(prof_rev_7_diff, 6),
        "correlations": {
            "acad_eff_sum__x__EmotEx_sum": pearson_with_ci(df, "acad_eff_sum", "EmotEx_sum"),
            "acad_eff_sum__x__cynicism_sum": pearson_with_ci(df, "acad_eff_sum", "cynicism_sum"),
            "EmotEx_sum__x__cynicism_sum": pearson_with_ci(df, "EmotEx_sum", "cynicism_sum"),
            "active_sm_online__x__acad_eff_sum": pearson_with_ci(df, "active_sm_online", "acad_eff_sum"),
            "active_sm_online__x__EmotEx_sum": pearson_with_ci(df, "active_sm_online", "EmotEx_sum"),
            "active_sm_online__x__cynicism_sum": pearson_with_ci(df, "active_sm_online", "cynicism_sum"),
        },
    }

    # GAD-7 & PHQ-8 item/sum checks
    anx_item_cols = [f"rAnx_{i}" for i in range(1, 8)]
    phq_item_cols = [f"PHQ_{i}" for i in range(1, 9)]
    anx_corr_vals = df[anx_item_cols].corr().to_numpy()[np.triu_indices(7, 1)]
    phq_corr_vals = df[phq_item_cols].corr().to_numpy()[np.triu_indices(8, 1)]
    check_targets = [
        "passive_sm",
        "active_sm_fam",
        "active_sm_online",
        "negaffect_sum",
        "DERS_full_scale_sum",
        "PSQI_sum",
        "PSQI_sum_fixed9",
        "burnout_total_sum",
    ]
    gad7_phq8_checks = {
        "gad7_item_min": round(float(df[anx_item_cols].min().min()), 6),
        "gad7_item_max": round(float(df[anx_item_cols].max().max()), 6),
        "gad7_min_pairwise_r": round(float(anx_corr_vals.min()), 6),
        "gad7_max_pairwise_r": round(float(anx_corr_vals.max()), 6),
        "phq8_item_min": round(float(df[phq_item_cols].min().min()), 6),
        "phq8_item_max": round(float(df[phq_item_cols].max().max()), 6),
        "phq8_min_pairwise_r": round(float(phq_corr_vals.min()), 6),
        "phq8_max_pairwise_r": round(float(phq_corr_vals.max()), 6),
        "anx_sum_correlations": {t: pearson_with_ci(df, "Anx_sum", t) for t in check_targets},
        "phq_sum_correlations": {t: pearson_with_ci(df, "PHQ_sum", t) for t in check_targets},
    }

    # H1 replication comparison vs Schwartz et al. (2024) (r = .22 and .27, N = 426) & power at n = 139
    h1_obs = focal_correlations["active_sm_online__x__int_sx"]
    r_h1_exact = float(
        stats.pearsonr(
            df[["active_sm_online", "int_sx"]].dropna()["active_sm_online"],
            df[["active_sm_online", "int_sx"]].dropna()["int_sx"],
        )[0]
    )
    n_h1 = h1_obs["n"]
    n_ref = 426
    se_2samp = float(np.sqrt(1.0 / (n_h1 - 3.0) + 1.0 / (n_ref - 3.0)))
    z_vs_22 = float((np.arctanh(r_h1_exact) - np.arctanh(0.22)) / se_2samp)
    z_vs_27 = float((np.arctanh(r_h1_exact) - np.arctanh(0.27)) / se_2samp)

    z_crit = float(stats.norm.ppf(0.975))
    t_crit_h1 = float(stats.t.ppf(0.975, df=n_h1 - 2))

    def power_fisher_z(r_true: float, n_val: int) -> float:
        zb = float(np.arctanh(r_true) * np.sqrt(n_val - 3.0))
        return float(stats.norm.cdf(zb - z_crit) + stats.norm.cdf(-zb - z_crit))

    def power_exact_t(r_true: float, n_val: int) -> float:
        ncp = float(r_true / np.sqrt(1.0 - r_true**2) * np.sqrt(n_val - 2.0))
        return float(
            stats.nct.sf(t_crit_h1, df=n_val - 2, nc=ncp)
            + stats.nct.cdf(-t_crit_h1, df=n_val - 2, nc=ncp)
        )

    r80_fisher = float(np.tanh((z_crit + float(stats.norm.ppf(0.80))) / np.sqrt(n_h1 - 3.0)))
    r80_exact_t = float(
        optimize.brentq(lambda r_val: power_exact_t(r_val, n_h1) - 0.80, 0.01, 0.50, xtol=1e-10)
    )

    h1_replication_and_power = {
        "observed": h1_obs,
        "fisher_z_vs_schwartz_r22_N426": {
            "r_ref": 0.22,
            "n_ref": n_ref,
            "z": round(z_vs_22, 6),
            "p": float(2.0 * stats.norm.sf(abs(z_vs_22))),
        },
        "fisher_z_vs_schwartz_r27_N426": {
            "r_ref": 0.27,
            "n_ref": n_ref,
            "z": round(z_vs_27, 6),
            "p": float(2.0 * stats.norm.sf(abs(z_vs_27))),
        },
        "sensitivity_power_n139_alpha05_twotailed": {
            "power_r22_fisher_z": round(power_fisher_z(0.22, n_h1), 6),
            "power_r22_exact_t": round(power_exact_t(0.22, n_h1), 6),
            "power_r27_fisher_z": round(power_fisher_z(0.27, n_h1), 6),
            "power_r27_exact_t": round(power_exact_t(0.27, n_h1), 6),
            "r_80pct_fisher_z": round(r80_fisher, 6),
            "r_80pct_exact_t": round(r80_exact_t, 6),
        },
    }

    # H2 standardized-beta Wald contrasts & Steiger's dependent-correlation tests
    contrast_outcomes = [
        "int_sx",
        "negaffect_sum",
        "DERS_full_scale_sum",
        "PSQI_sum",
        "PSQI_sum_fixed9",
        "burnout_total_sum",
    ]
    h2_contrasts = {}
    for y_col in contrast_outcomes:
        h2_contrasts[y_col] = {
            "std_beta_wald": std_beta_wald_contrasts(df, y_col, x_cols),
            "steiger_dependent_r": {
                "online_vs_fam": steiger_dependent_r(df, y_col, "active_sm_online", "active_sm_fam"),
                "online_vs_passive": steiger_dependent_r(df, y_col, "active_sm_online", "passive_sm"),
            },
        }

    # SMCSQ floor percentages, age quantiles, and gender == 1 uniqueness check
    s_online = df["active_sm_online"].dropna()
    online_item_pct1 = {
        c: round(float((df[c].dropna() == 1).mean() * 100), 4) for c in online_cols
    }
    fam_item_pct1 = {
        c: round(float((df[c].dropna() == 1).mean() * 100), 4) for c in fam_cols
    }
    s_age = df["age"].dropna()
    age_q = np.quantile(s_age.to_numpy(dtype=float), [0.0, 0.25, 0.50, 0.75, 1.0])

    smcsq_floor_and_privacy = {
        "active_sm_online_floor": {
            "n": int(len(s_online)),
            "mean": round(float(s_online.mean()), 6),
            "sd": round(float(s_online.std(ddof=1)), 6),
            "exact_1_00_n": int((s_online == 1.0).sum()),
            "exact_1_00_pct": round(float((s_online == 1.0).mean() * 100), 4),
            "le_1_50_n": int((s_online <= 1.5).sum()),
            "le_1_50_pct": round(float((s_online <= 1.5).mean() * 100), 4),
            "distribution": spss_skew_kurt(s_online),
        },
        "online_items_pct_eq_1": online_item_pct1,
        "online_items_pct_eq_1_min": round(min(online_item_pct1.values()), 4),
        "online_items_pct_eq_1_max": round(max(online_item_pct1.values()), 4),
        "fam_items_pct_eq_1": fam_item_pct1,
        "fam_items_pct_eq_1_min": round(min(fam_item_pct1.values()), 4),
        "fam_items_pct_eq_1_max": round(max(fam_item_pct1.values()), 4),
        "age_summary": {
            "n": int(len(s_age)),
            "mean": round(float(s_age.mean()), 6),
            "sd": round(float(s_age.std(ddof=1)), 6),
            "min": round(float(age_q[0]), 6),
            "q25": round(float(age_q[1]), 6),
            "median": round(float(age_q[2]), 6),
            "q75": round(float(age_q[3]), 6),
            "max": round(float(age_q[4]), 6),
            "unique_2dec_values_n": int(s_age.nunique()),
        },
        "gender_cell_check": {
            "gender_0_n": int((df["gender"] == 0).sum()),
            "gender_1_n": int((df["gender"] == 1).sum()),
            "gender_2_n": int((df["gender"] == 2).sum()),
            "singleton_gender_1_ids": [int(x) for x in df.loc[df["gender"] == 1, "ID"]],
        },
    }

    # Sensitivity checks excluding partial-missingness SPSS SUM() artifacts
    phq_complete = df[[f"PHQ_{i}" for i in range(1, 9)]].notna().all(axis=1)
    ders_sub_complete = df[list(ders_subscale_items.keys())].notna().all(axis=1)

    df_t2_cc = df[phq_complete & df[[f"rAnx_{i}" for i in range(1, 8)]].notna().all(axis=1)]
    df_t4_cc = df[ders_sub_complete]
    df_t6_cc = df[burn_complete]

    sensitivity_complete_case = {
        "partial_sum_ids": {
            "phq_incomplete_ids": [
                int(x) for x in df.loc[~phq_complete & df["PHQ_sum"].notna(), "ID"]
            ],
            "ders_subscale_incomplete_ids": [
                int(x) for x in df.loc[~ders_sub_complete & df["DERS_full_scale_sum"].notna(), "ID"]
            ],
            "burnout_incomplete_ids": [
                int(x) for x in df.loc[~burn_complete & df["burnout_total_sum"].notna(), "ID"]
            ],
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
        "focal_correlations": focal_correlations,
        "regressions": regressions,
        "psqi_component5_audit": psqi_component5_audit,
        "mbi_reversal_and_subscales": mbi_reversal_and_subscales,
        "gad7_phq8_checks": gad7_phq8_checks,
        "h1_replication_and_power": h1_replication_and_power,
        "h2_contrasts": h2_contrasts,
        "smcsq_floor_and_privacy": smcsq_floor_and_privacy,
        "sensitivity_complete_case": sensitivity_complete_case,
    }

    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Python verification wrote {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    main()
