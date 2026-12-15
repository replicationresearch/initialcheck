#!/usr/bin/env python3
"""
verify_003.py -- Independent Python re-implementation for R2 Initial Check 003
(Traini: "Educational Systems and the Trade-Off between Labour Market Allocation
and Equality of Educational Opportunity. A replication of Bol and van de
Werfhorst (2013)").

What it does (no code from the authors is executed; Stata is not installed on the
audit machine, so every model is recomputed from first principles in Python):

  1. Recomputes the two-step "independent verification" regressions that reproduce
     the original Bol & van de Werfhorst (2013) results, as reported in the
     manuscript Tables 2 (OE) and 3 (ED). These are weighted least squares (WLS)
     with pweight = 1 / reported standard error of the country-level dependent
     variable, using the Stata pweight robust (survey linearized / HC1) variance
     estimator.
  2. Recomputes the author's new analyses reported in Table 4:
       OE: OLS with heteroscedasticity-consistent HC3 standard errors
           (the manuscript calls these "Efron heteroscedastic standard errors").
       ED: Feasible Generalized Least Squares (FGLS) with the Lewis & Linzer
           (2005) known-sampling-variance weights, using the Stata pweight robust
           (HC1) variance estimator.
  3. Recomputes the leave-one-country-out robustness checks described in the
     "Findings" section (whether the tracking coefficient stays significant).
  4. Recomputes the Lewis & Linzer "expected R^2" (0.74) reported in the text.

Usage:
  python verify_003.py --data "<path to Bol&vanDEwerf.dta>" \
                       [--out verification_results.json]

The data file is the country-level dataset shipped on OSF (n3crx): 29 countries,
one row per country, with the two-step coefficients (oe2_coef / oe2_se for OE,
ed3_coef / ed3_se for ED) and the country-level covariates.

Requires: numpy, pandas (pandas.read_stata, so pyreadstat/stata backend).
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd


try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass


# --------------------------------------------------------------------------- #
# Robust variance / model helpers
# --------------------------------------------------------------------------- #
def ols_robust(X, y, kind="hc3"):
    """OLS with an HC (heteroscedasticity-consistent) robust covariance matrix.

    kind: 'hc0' | 'hc1' (Stata pweight / survey linearized) | 'hc3'.
    Returns (b, se, r2). r2 is the unweighted R^2.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ (X.T @ y)
    e = y - X @ b
    N, k = X.shape
    H = X @ XtX_inv @ X.T
    h = np.diag(H)
    if kind == "hc3":
        w = e ** 2 / (1 - h) ** 2
    elif kind == "hc1":
        w = e ** 2 * (N / (N - k))
    else:  # hc0
        w = e ** 2
    V = XtX_inv @ (X.T @ np.diag(w) @ X) @ XtX_inv
    se = np.sqrt(np.diag(V))
    ss_res = float(np.sum(e ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot else float("nan")
    return b, se, r2


def wls_pweight(X, y, wt):
    """Weighted least squares with Stata pweight robust (HC1) standard errors.

    Objective: minimise sum(wt * (y - X b)^2).  The robust covariance is the
    weighted HC1, matching Stata's `regress, robust` / `svy` linearized VCE:
        V = [N/(N-k)] * (X'WX)^-1 X' W diag(u^2) W X (X'WX)^-1
    where u are the residuals of the weighted fit and W = diag(wt).
    Returns (b, se, r2) with the weighted R^2.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    wt = np.asarray(wt, dtype=float)
    W = np.diag(wt)
    XWX = X.T @ W @ X
    XWX_inv = np.linalg.inv(XWX)
    b = XWX_inv @ (X.T @ W @ y)
    e = y - X @ b
    N, k = X.shape
    V = XWX_inv @ (X.T @ W @ np.diag(e ** 2) @ W @ X) @ XWX_inv
    V = V * (N / (N - k))
    se = np.sqrt(np.diag(V))
    ybar = np.average(y, weights=wt)
    ss_res = float(np.sum(wt * (e ** 2)))
    ss_tot = float(np.sum(wt * ((y - ybar) ** 2)))
    r2 = 1 - ss_res / ss_tot if ss_tot else float("nan")
    return b, se, r2


def fgls_lewis_linzer(df, dv, se_var, select_vars, final_vars, restrict_pol):
    """FGLS with known sampling-error variance (Lewis & Linzer 2005), as coded in
    the author's replication.do.

    Steps (mirrors the Stata code exactly):
      1. Select the analysis sample with an OLS regression on `select_vars`
         (optionally restricted to pol != missing for the "restricted" samples).
      2. Residuals of that selection regression -> sum(resid^2).
      3. omega_sq = ed3_se^2 ; G = diag(omega_sq) ; S = inv(X'X) X' G X
         where X is the *final* model design (final_vars + constant).
      4. sigma_hat_sq = (sum_resid_sq - sum_omega_sq + tr(S)) / (N - k)
         (set to 0 if negative).
      5. weight = 1 / sqrt(omega_sq + sigma_hat_sq).
      6. WLS of dv on final_vars with that weight (pweight robust HC1 SEs).
    Returns (b, se, r2, N).
    """
    s = df.copy()
    if restrict_pol:
        s = s[s["pol"].notna()].copy()
    s = s[s[select_vars].notna().all(axis=1) & s[dv].notna() & s[se_var].notna()].copy()
    Xs = np.column_stack([s[v].to_numpy() for v in select_vars] + [np.ones(len(s))])
    bs = np.linalg.lstsq(Xs, s[dv].to_numpy(), rcond=None)[0]
    resid = s[dv].to_numpy() - Xs @ bs
    sum_resid_sq = float(np.sum(resid ** 2))
    omega_sq = (s[se_var].to_numpy() ** 2).astype(float)
    sum_omega_sq = float(np.sum(omega_sq))
    G = np.diag(omega_sq)
    X = np.column_stack([s[v].to_numpy() for v in final_vars] + [np.ones(len(s))])
    N, k = X.shape
    S = np.linalg.inv(X.T @ X) @ (X.T @ G @ X)
    tr_S = float(np.trace(S))
    sigma_hat_sq = (sum_resid_sq - sum_omega_sq + tr_S) / (N - k)
    if sigma_hat_sq < 0:
        sigma_hat_sq = 0.0
    wt = 1.0 / np.sqrt(omega_sq + sigma_hat_sq)
    b, se, r2 = wls_pweight(X, s[dv].to_numpy(), wt)
    return b, se, r2, N


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="path to Bol&vanDEwerf.dta")
    ap.add_argument("--out", default="verification_results.json")
    a = ap.parse_args()

    d = pd.read_stata(a.data)
    res = {"script": "verify_003.py",
           "data_folder": os.path.basename(os.path.normpath(a.data)),
           "n_rows": int(len(d)), "n_columns": int(d.shape[1])}

    # --- Table 2 (OE): WLS pweight = 1/oe2_se ------------------------------
    def oe_fit(formula):
        s = d[d["oe2_coef"].notna() & d["oe2_se"].notna()].copy()
        s = s[s[formula].notna().all(axis=1)]
        X = np.column_stack([s[v].to_numpy() for v in formula] + [np.ones(len(s))])
        return wls_pweight(X, s["oe2_coef"].to_numpy(), 1.0 / s["oe2_se"].to_numpy()) + (len(s),)

    def ed_fit(formula):
        s = d[d["ed3_coef"].notna() & d["ed3_se"].notna()].copy()
        s = s[s[formula].notna().all(axis=1)]
        X = np.column_stack([s[v].to_numpy() for v in formula] + [np.ones(len(s))])
        return wls_pweight(X, s["ed3_coef"].to_numpy(), 1.0 / s["ed3_se"].to_numpy()) + (len(s),)

    def row(label, b, se, r2, n, coef_i=0):
        return {"model": label, "tracking_b": round(float(b[coef_i]), 3),
                "tracking_se": round(float(se[coef_i]), 3), "R2": round(float(r2), 2), "N": int(n)}

    t2 = {}
    b, se, r2, n = oe_fit(["tracking", "vocational", "specificity"])
    t2["Table2_OE_M3"] = row("OE M3 (reduced)", b, se, r2, n)
    b, se, r2, n = oe_fit(["tracking", "vocational", "specificity", "gdp", "edusp", "public"])
    t2["Table2_OE_M4"] = row("OE M4 (full)", b, se, r2, n)
    b, se, r2, n = ed_fit(["tracking", "vocational", "specificity"])
    t2["Table3_ED_M5"] = row("ED M5 (reduced)", b, se, r2, n)
    b, se, r2, n = ed_fit(["tracking", "vocational", "specificity", "gdp", "edusp", "epl", "unempl"])
    t2["Table3_ED_M6"] = row("ED M6 (full)", b, se, r2, n)
    res["table2_3_original_verification"] = t2

    # --- Table 4: OE with HC3 ----------------------------------------------
    def oe_hc3(formula):
        s = d[d["oe2_coef"].notna()].copy()
        s = s[s[formula].notna().all(axis=1)]
        X = np.column_stack([s[v].to_numpy() for v in formula] + [np.ones(len(s))])
        return ols_robust(X, s["oe2_coef"].to_numpy(), "hc3") + (len(s),)

    t4_oe = {}
    b, se, r2, n = oe_hc3(["tracking"])
    t4_oe["Table4_OE_M1"] = row("OE M1 (tracking, HC3)", b, se, r2, n)
    b, se, r2, n = oe_hc3(["tracking", "vocational", "specificity", "pol"])
    t4_oe["Table4_OE_M2"] = row("OE M2 (+voc spec pol, HC3)", b, se, r2, n)
    res["table4_OE_HC3"] = t4_oe

    # --- Table 4: ED with FGLS (Lewis & Linzer) ----------------------------
    t4_ed = {}
    b, se, r2, n = fgls_lewis_linzer(d, "ed3_coef", "ed3_se",
                                     select_vars=["tracking"], final_vars=["tracking"], restrict_pol=False)
    t4_ed["Table4_ED_M1a"] = row("ED M1a (tracking, all, FGLS)", b, se, r2, n)
    b, se, r2, n = fgls_lewis_linzer(d, "ed3_coef", "ed3_se",
                                     select_vars=["tracking", "vocational", "specificity"],
                                     final_vars=["tracking"], restrict_pol=True)
    t4_ed["Table4_ED_M1b"] = row("ED M1b (tracking, restricted, FGLS)", b, se, r2, n)
    b, se, r2, n = fgls_lewis_linzer(d, "ed3_coef", "ed3_se",
                                     select_vars=["tracking", "vocational", "specificity", "pol"],
                                     final_vars=["tracking", "vocational", "specificity", "pol"],
                                     restrict_pol=True)
    t4_ed["Table4_ED_M2"] = row("ED M2 (full, restricted, FGLS)", b, se, r2, n)
    res["table4_ED_FGLS"] = t4_ed

    # --- Lewis & Linzer expected R^2 (reported as 0.74) --------------------
    s = d[d["pol"].notna() & d["ed3_coef"].notna() & d["ed3_se"].notna()].copy()
    m_omega = float(np.mean(s["ed3_se"].to_numpy() ** 2))
    s_yy = float(np.var(s["ed3_coef"].to_numpy(), ddof=1))
    res["lewis_linzer_expected_R2"] = {
        "mean_sampling_variance": round(m_omega, 4),
        "cross_country_variance_dv": round(s_yy, 4),
        "expected_R2": round(1 - m_omega / s_yy, 4),
        "manuscript": "0.14 / 0.55 -> 0.74 (0.74 = 1 - 0.14/0.55)"}

    # --- Leave-one-country-out robustness (Table 4 models) ------------------
    def loo_oe(formula):
        out = {}
        base = oe_hc3(formula)
        for _, r in d.iterrows():
            cnt = r["cnt"]
            s = d[d["cnt"] != cnt]
            s = s[s[formula].notna().all(axis=1) & s["oe2_coef"].notna()]
            if len(s) < 5:
                continue
            X = np.column_stack([s[v].to_numpy() for v in formula] + [np.ones(len(s))])
            b, se, r2 = ols_robust(X, s["oe2_coef"].to_numpy(), "hc3")
            out[cnt] = {"tracking_b": round(float(b[0]), 4), "tracking_se": round(float(se[0]), 4),
                        "p": round(float(2 * _t_sf(abs(b[0] / se[0]), len(s) - len(formula) - 1)), 4),
                        "sig": bool(abs(b[0] / se[0]) > _t_crit(len(s) - len(formula) - 1))}
        return base, out

    def _t_sf(t, df):
        from math import gamma, sqrt
        # survival function of Student's t via scipy if available
        try:
            from scipy import stats
            return float(stats.t.sf(t, df))
        except Exception:
            return float("nan")

    def _t_crit(df):
        try:
            from scipy import stats
            return float(stats.t.ppf(0.975, df))
        except Exception:
            return float("nan")

    res["loo"] = {}
    for label, formula in [("OE_M1", ["tracking"]),
                           ("OE_M2", ["tracking", "vocational", "specificity", "pol"]),
                           ("ED_M1a", ["tracking"]),
                           ("ED_M1b", ["tracking"]),
                           ("ED_M2", ["tracking", "vocational", "specificity", "pol"])]:
        base = None
        if label.startswith("OE"):
            base, out = loo_oe(formula)
            res["loo"][label] = {"base": row("base", *base), "by_country": out}
        else:
            # FGLS leave-one-out: re-select and recompute with the country dropped
            out = {}
            for _, r in d.iterrows():
                cnt = r["cnt"]
                sub = d[d["cnt"] != cnt]
                if label == "ED_M1a":
                    b, se, r2, n = fgls_lewis_linzer(sub, "ed3_coef", "ed3_se",
                                                     select_vars=["tracking"], final_vars=["tracking"], restrict_pol=False)
                elif label == "ED_M1b":
                    b, se, r2, n = fgls_lewis_linzer(sub, "ed3_coef", "ed3_se",
                                                     select_vars=["tracking", "vocational", "specificity"],
                                                     final_vars=["tracking"], restrict_pol=True)
                else:
                    b, se, r2, n = fgls_lewis_linzer(sub, "ed3_coef", "ed3_se",
                                                     select_vars=["tracking", "vocational", "specificity", "pol"],
                                                     final_vars=["tracking", "vocational", "specificity", "pol"],
                                                     restrict_pol=True)
                tval = b[0] / se[0]
                out[cnt] = {"tracking_b": round(float(b[0]), 4), "tracking_se": round(float(se[0]), 4),
                            "p": round(float(2 * _t_sf(abs(tval), n - len(formula) - 1)), 4),
                            "sig": bool(abs(tval) > _t_crit(n - len(formula) - 1))}
            res["loo"][label] = {"by_country": out}

    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))

    print("Table 2/3 (original verification, WLS pweight):")
    for k, v in t2.items():
        print(f"  {k}: tracking b={v['tracking_b']} se={v['tracking_se']} R2={v['R2']} N={v['N']}")
    print("Table 4 OE (HC3):")
    for k, v in t4_oe.items():
        print(f"  {k}: tracking b={v['tracking_b']} se={v['tracking_se']} R2={v['R2']} N={v['N']}")
    print("Table 4 ED (FGLS):")
    for k, v in t4_ed.items():
        print(f"  {k}: tracking b={v['tracking_b']} se={v['tracking_se']} R2={v['R2']} N={v['N']}")
    print("Lewis-Linzer expected R2:", res["lewis_linzer_expected_R2"])
    print("\nwrote", a.out)


if __name__ == "__main__":
    main()
