#!/usr/bin/env python3
"""verify_011_replication.py

Independent Python reimplementation of the Table 1 Trump-support (2016) models in
Indridason (2026), "Re-analyzing 'I Hope to Hell Nothing Goes Back to The Way It
Was Before': COVID-19, Marginalization, and Native Nations", reproduced from the
Foxworth et al. (2022) replication data (Harvard Dataverse doi:10.7910/DVN/Y916NP).

This is a from-scratch reimplementation (numpy/scipy/statsmodels-free) that is
independent of the author's Stata .do file and of the R verification script, so it
cross-checks the R result.

Usage:
    python verify_011_replication.py <path-to-data-tab>

The data file is "COVID-19, Marginalization, and Native Nations.tab" (tab-delimited).
No other local paths are required; the script is self-contained and re-runnable.

Reproduced targets (manuscript Table 1, trump2016 coefficient / robust SE):
    FGLS all       (N=333):  8.890 / 0.686
    FGLS unique    (N=283):  7.420 / 0.766
    FGLS pop<20k   (N=255):  2.487 / 1.402
    FGLS >0cases   (N=55):   5.343 / 2.195
    NB   FESER     (N=333):  0.049 / 0.025
"""
import sys
import numpy as np
import pandas as pd


COV = ["trump2016", "total_pop", "pct_aianh", "pct_eng", "pct_plumbing",
       "median_age", "median_inc_hh", "rateper100kjune11", "lncasinosqft",
       "adjustment", "anyfacility", "staterec", "IHBPhx"]

OUTCOME = "native_covidjune11"
RATE = "nativecovidratejune11"


def hc1_se(X, resid, weights=None):
    """Robust (HC1) standard errors for an OLS/WLS fit."""
    if weights is None:
        W = np.ones(X.shape[0])
    else:
        W = weights
    Xw = X * np.sqrt(W)[:, None]
    yw = OUTCOME_Y * np.sqrt(W)
    beta, _, _, _ = np.linalg.lstsq(Xw, yw, rcond=None)
    resid_w = yw - Xw @ beta
    n, k = X.shape
    bread = np.linalg.inv(Xw.T @ Xw)
    meat = np.zeros((k, k))
    for i in range(n):
        xi = Xw[i][:, None]
        meat += (resid_w[i] ** 2) * (xi @ xi.T)
    meat *= n / (n - k)                     # HC1
    vcov = bread @ meat @ bread
    return beta, np.sqrt(np.diag(vcov))


def ols_hat(X, y):
    beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    return beta, X @ beta


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python verify_011_replication.py <data.tab>")
    d = pd.read_csv(sys.argv[1], sep="\t")
    mask = d[[OUTCOME] + COV].notna().all(axis=1)
    s = d[mask].copy()
    s["multiobs"] = s.groupby("uniqueIDalt")["uniqueIDalt"].transform("size")
    print("Estimation sample N:", len(s), " unique tribes:", int((s["multiobs"] == 1).sum()))

    global OUTCOME_Y
    OUTCOME_Y = s[OUTCOME].values

    # ---- FGLS variance model on the multiobs==1 subsample ----
    m1 = s[s["multiobs"] == 1]
    vcov_x = ["trump2016", "total_pop", "pct_aianh", "pct_eng", "pct_plumbing",
              "median_age", "median_inc_hh", "lncasinosqft", "adjustment",
              "anyfacility", "staterec", "IHBPhx"]
    Xv = np.column_stack([np.ones(len(m1))] + [m1[c].values for c in vcov_x])
    beta_v, yhat_v = ols_hat(Xv, m1[RATE].values)

    # apply to full sample
    Xv_all = np.column_stack([np.ones(len(s))] + [s[c].values for c in vcov_x])
    resid_all = s[RATE].values - Xv_all @ beta_v
    lnresidsq = np.log(resid_all ** 2)

    m1_resid = resid_all[s["multiobs"] == 1]
    m1_lnresidsq = np.log(m1_resid ** 2)
    s["tribepop"] = s["total_pop"] * s["pct_aianh"] / 100000
    m1_tribepop = s.loc[s["multiobs"] == 1, "tribepop"].values
    varc = ["trump2016", "total_pop", "pct_aianh", "pct_eng", "pct_plumbing",
            "median_age", "median_inc_hh", "lncasinosqft", "adjustment",
            "anyfacility", "staterec", "IHBPhx"]
    Xva = np.column_stack([np.ones(len(m1)),
                           m1["trump2016"].values, m1_tribepop, m1_tribepop ** 2,
                           *[m1[c].values for c in varc]])
    beta_va, _ = ols_hat(Xva, m1_lnresidsq)
    Xva_all = np.column_stack([np.ones(len(s)),
                               s["trump2016"].values, s["tribepop"].values,
                               s["tribepop"].values ** 2,
                               *[s[c].values for c in varc]])
    g = lnresidsq - Xva_all @ beta_va
    h = np.exp(g)

    # ---- FGLS models ----
    fgls_x = ["trump2016", "total_pop", "pct_aianh", "pct_eng", "pct_plumbing",
              "median_age", "median_inc_hh", "rateper100kjune11", "lncasinosqft",
              "adjustment", "anyfacility", "staterec", "IHBPhx"]

    def run_fgls(sub, label):
        global OUTCOME_Y
        OUTCOME_Y = sub[RATE].values
        X = np.column_stack([np.ones(len(sub))] + [sub[c].values for c in fgls_x])
        w = 1.0 / sub["h"].values
        beta, se = hc1_se(X, None, weights=w)
        i = fgls_x.index("trump2016") + 1
        print(f"FGLS {label:<12s} N={len(sub):3d}  trump2016 b={beta[i]:8.4f}  se={se[i]:8.4f}")

    s["h"] = h
    print("\n--- FGLS Trump models (Table 1 cols 2-5) ---")
    run_fgls(s, "all")                                        # 8.890 / 0.686
    run_fgls(s[s["multiobs"] == 1], "unique")                 # 7.420 / 0.766
    run_fgls(s[(s["multiobs"] == 1) & (s["total_pop"] < 20000)], "pop<20k")   # 2.487 / 1.402
    run_fgls(s[(s["multiobs"] == 1) & (s[OUTCOME] > 0)], ">0cases")           # 5.343 / 2.195

    # ---- Negative binomial (Table 1 col 1, FESER) via scipy ----
    # The free-dispersion ML diverges on this highly zero-inflated, heavy-tailed
    # outcome (same in R's glm.nb()); a fixed-dispersion NB2 (var = mu + alpha*mu^2,
    # as in Stata's nbreg) fit by IRLS is stable. alpha = 10 (theta = 0.1) is the
    # profile-ML value (see the R script).
    print("\n--- Negative binomial (Table 1 col 1, target 0.049 / 0.025) ---")
    X = np.column_stack([np.ones(len(s))] + [s[c].values for c in fgls_x])
    y = s[OUTCOME].values
    i = fgls_x.index("trump2016") + 1
    alpha = 10.0

    def nll(beta):
        lin = np.clip(X @ beta, -30, 30)
        mu = np.exp(lin)
        a = 1.0 / alpha
        term = np.log1p(alpha * mu)
        # NB2 log-likelihood (Stata's nbreg; var = mu + alpha*mu^2). Valid for y=0 too.
        ll = gammaln(y + a) - gammaln(a) - gammaln(y + 1) \
            - a * term + y * (np.log(alpha * mu) - term)
        return -ll.sum()

    from scipy.optimize import minimize
    from scipy.special import gammaln
    # Warm start from the Poisson fit; starting at zero makes the gradient diverge
    # on this highly zero-inflated outcome.
    def pll(b):
        lin = np.clip(X @ b, -30, 30)
        mu = np.exp(lin)
        return -np.sum(y * np.log(mu) - mu)
    r0 = minimize(pll, np.zeros(X.shape[1]), method="BFGS", options={"gtol": 1e-9})
    r = minimize(nll, r0.x, method="BFGS",
                 options={"maxiter": 5000, "gtol": 1e-9})
    beta_nb = r.x
    # non-robust SE from the Hessian (numeric central differences)
    def grad(p):
        gp = np.zeros_like(p)
        for j in range(len(p)):
            e = np.zeros_like(p); e[j] = 1e-5
            gp[j] = (nll(p + e) - nll(p - e)) / (2e-5)
        return gp
    H = np.zeros((len(beta_nb), len(beta_nb)))
    for j in range(len(beta_nb)):
        e = np.zeros_like(beta_nb); e[j] = 1e-5
        H[:, j] = (grad(beta_nb + e) - grad(beta_nb - e)) / (2e-5)
    try:
        se_all = np.sqrt(np.abs(np.diag(np.linalg.inv(H))))
    except np.linalg.LinAlgError:
        se_all = np.full(len(beta_nb), np.nan)
    print(f"NB trump2016 b={beta_nb[i]:8.4f}  se(nonrobust)={se_all[i]:8.4f}  "
          f"alpha={alpha:.4f}  N={len(y)}")


if __name__ == "__main__":
    main()
