"""Verify the SYNTHETIC dataset for submission 024 against the SPSS targets.

Usage:  python verify_synthetic.py [synthetic_data.csv] [--json out.json]

Every statistic is recomputed from the CSV with SPSS's own formulas (scipy and
numpy only; nothing is reused from the generator) and compared with the value
SPSS printed. Status:
  MATCH     the recomputed value rounds to the printed SPSS value (same decimals)
  CLOSE     off by no more than 3 units of the last printed decimal
  DEVIATES  anything else
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import synthetic_targets as T  # noqa: E402

ROWS = []


def fmt(x, dp):
    s = f"{x:.{dp}f}"
    return "0." + "0" * dp if s.startswith("-") and float(s) == 0 else s


def check(section, name, achieved, target, dp, p_lt001=False, primary=True):
    if p_lt001:                                   # SPSS printed "<.001"
        status = "MATCH" if achieved < 0.0005 else ("CLOSE" if achieved < 0.001 else "DEVIATES")
        tshow = "<.001"
    else:
        diff = abs(achieved - target)
        if fmt(achieved, dp) == fmt(target, dp):
            status = "MATCH"
        elif diff <= 3 * 10 ** (-dp) + 1e-12:
            status = "CLOSE"
        else:
            status = "DEVIATES"
        tshow = fmt(target, dp)
    ROWS.append(dict(section=section, stat=name, target=tshow, achieved=fmt(achieved, max(dp, 3) + 1),
                     achieved_rounded=fmt(achieved, dp), abs_diff=(None if p_lt001 else abs(achieved - target)),
                     status=status, primary=primary))


# ------------------------------------------------------------------ helpers
def spss_haverage(x, p):
    """SPSS EXAMINE 'Weighted Average (Definition 1)': position (n+1)p."""
    x = np.sort(x)
    n = len(x)
    pos = (n + 1) * p
    k = int(np.floor(pos))
    g = pos - k
    if k < 1:
        return x[0]
    if k >= n:
        return x[-1]
    return x[k - 1] + g * (x[k] - x[k - 1])


def wilcoxon_spss(x, y):
    """SPSS NPAR TESTS /WILCOXON (y - x): zero differences dropped, mid-ranks, tie-corrected Z."""
    d = y - x
    nz = d[d != 0]
    r = stats.rankdata(np.abs(nz))
    pos, neg = r[nz > 0].sum(), r[nz < 0].sum()
    n = len(nz)
    _, t = np.unique(np.abs(nz), return_counts=True)
    var = n * (n + 1) * (2 * n + 1) / 24 - np.sum(t ** 3 - t) / 48
    z = (min(pos, neg) - n * (n + 1) / 4) / np.sqrt(var)
    return dict(neg_n=int((nz < 0).sum()), pos_n=int((nz > 0).sum()), ties=int((d == 0).sum()),
                neg_sum=neg, pos_sum=pos, neg_mean=neg / max(1, (nz < 0).sum()),
                pos_mean=pos / max(1, (nz > 0).sum()), Z=z, p=2 * stats.norm.sf(abs(z)))


def mann_whitney_spss(v, g):
    r = stats.rankdata(v)
    n1, n2 = (g == 1).sum(), (g == 2).sum()
    R1, R2 = r[g == 1].sum(), r[g == 2].sum()
    U1 = R1 - n1 * (n1 + 1) / 2
    U = min(U1, n1 * n2 - U1)
    N = n1 + n2
    _, t = np.unique(v, return_counts=True)
    var = n1 * n2 / (N * (N - 1)) * ((N ** 3 - N) / 12 - np.sum(t ** 3 - t) / 12)
    z = (U - n1 * n2 / 2) / np.sqrt(var)
    # exact p (no tie correction), as SPSS's "Exact Sig. [2*(1-tailed Sig.)]"
    dist = np.zeros(n1 * n2 + 1)
    for comb in itertools.combinations(range(N), n1):
        dist[sum(comb) - n1 * (n1 - 1) // 2] += 1
    dist /= dist.sum()
    p_exact = min(1.0, 2 * dist[: int(np.floor(U)) + 1].sum())
    return dict(R1=R1, R2=R2, U=U, Z=z, p=2 * stats.norm.sf(abs(z)), p_exact=p_exact)


def mcnemar_exact(no_search, incorrect):
    tab = pd.crosstab(no_search, incorrect).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    b, c = tab.loc[0, 1], tab.loc[1, 0]
    return min(1.0, 2 * stats.binom.cdf(min(b, c), b + c, 0.5)), tab


def cronbach(M):
    C = np.cov(M, rowvar=False, ddof=1)
    k = C.shape[0]
    sd = np.sqrt(np.diag(C))
    R = C / np.outer(sd, sd)
    rbar = (R.sum() - k) / (k * (k - 1))
    tot = M.sum(1)
    return dict(alpha=k / (k - 1) * (1 - np.trace(C) / C.sum()), std_alpha=k * rbar / (1 + (k - 1) * rbar),
                mean=tot.mean(), var=tot.var(ddof=1), R=R, item_mean=M.mean(0), item_sd=M.std(0, ddof=1))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else os.path.join(HERE, "synthetic_data.csv")
    jpath = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    if jpath in args:
        args.remove(jpath)
        path = args[0] if args else os.path.join(HERE, "synthetic_data.csv")
    df = pd.read_csv(path)
    assert len(df) == 22, "expected 22 rows"
    obj = df["ObjHidDelFail"].to_numpy(float)
    pers = df["PersHidDelFail"].to_numpy(float)
    order = df["Order"].to_numpy()

    # ---------- object delays by order (Table S1) - exact
    for o, tgt in ((1, T.OBJ_ORDER1), (2, T.OBJ_ORDER2)):
        ok = sorted(obj[order == o].astype(int).tolist()) == sorted(tgt)
        check("Behaviour", f"Object delays, Order {o} = Table S1 multiset", float(ok), 1.0, 0)

    # ---------- descriptives
    for v, x in (("ObjHidDelFail", obj), ("PersHidDelFail", pers)):
        tg = T.DESCR[v]
        ach = dict(M=x.mean(), SD=x.std(ddof=1), Var=x.var(ddof=1), Mdn=np.median(x),
                   Q1=spss_haverage(x, .25), Q3=spss_haverage(x, .75),
                   Skew=stats.skew(x, bias=False), Kurt=stats.kurtosis(x, bias=False),
                   Min=x.min(), Max=x.max())
        for k, (t, dp) in tg.items():
            check("Descriptives", f"{v} {k}", ach[k], t, dp)
        m, s = x.mean(), x.std(ddof=1)
        check("Normality", f"{v} Kolmogorov-Smirnov D (Lilliefors)", stats.kstest(x, stats.norm(m, s).cdf).statistic, *T.KS[v])
        check("Normality", f"{v} Shapiro-Wilk W", stats.shapiro(x).statistic, *T.SW[v])

    # ---------- Wilcoxon (ObjHidDelFail - PersHidDelFail)
    w = wilcoxon_spss(pers, obj)
    tw = T.WILCOXON
    check("Wilcoxon", "Negative ranks n (Obj < Pers)", w["neg_n"], tw["neg_n"], 0)
    check("Wilcoxon", "Positive ranks n (Obj > Pers)", w["pos_n"], tw["pos_n"], 0)
    check("Wilcoxon", "Ties n", w["ties"], tw["ties"], 0)
    check("Wilcoxon", "Negative mean rank", w["neg_mean"], *tw["neg_mean_rank"])
    check("Wilcoxon", "Negative sum of ranks", w["neg_sum"], *tw["neg_sum"])
    check("Wilcoxon", "Positive mean rank", w["pos_mean"], *tw["pos_mean_rank"])
    check("Wilcoxon", "Positive sum of ranks", w["pos_sum"], *tw["pos_sum"])
    check("Wilcoxon", "Z", w["Z"], *tw["Z"])
    check("Wilcoxon", "Asymp. Sig. (2-tailed)", w["p"], *tw["p"])
    sp = stats.wilcoxon(obj, pers, zero_method="wilcox", correction=False, method="approx")
    check("Wilcoxon", "scipy.stats.wilcoxon p (cross-check)", sp.pvalue, *tw["p"])

    # ---------- failure type + McNemar
    tf = T.FAILTYPE
    for lab, col, n0, n1, ptgt in (("Object", "ObjFailType", tf["obj_nosearch"], tf["obj_incorrect"], tf["obj_mcnemar_p"]),
                                   ("Person", "PersFailType", tf["pers_nosearch"], tf["pers_incorrect"], tf["pers_mcnemar_p"])):
        ft = df[col].to_numpy()
        check("Failure type", f"{lab}: no-search n", (ft == 0).sum(), n0, 0)
        check("Failure type", f"{lab}: incorrect-search n", (ft == 1).sum(), n1, 0)
        p, _ = mcnemar_exact((ft == 0).astype(int), (ft == 1).astype(int))
        check("Failure type", f"{lab}: McNemar exact Sig. (2-sided)", p, *ptgt)

    # ---------- Mann-Whitney by Order
    vars_mw = {"PersHidDelFail": pers, "ObjHidDelFail": obj, "DelayDiff": obj - pers}
    for v, x in vars_mw.items():
        r = mann_whitney_spss(x, order)
        for k, (t, dp) in T.MANN_WHITNEY[v].items():
            check("Mann-Whitney (Order)", f"{v} {k}", r[k], t, dp)

    # ---------- Fisher exact (Study x Direction), present study counts taken from the data
    d = obj - pers
    p_gt_o, o_gt_p = int((d < 0).sum()), int((d > 0).sum())
    tab = np.array([[13, 1], [p_gt_o, o_gt_p]])
    OR = tab[0, 0] * tab[1, 1] / (tab[0, 1] * tab[1, 0])
    se = np.sqrt((1 / tab).sum())
    check("Fisher", "Odds ratio (S&B 13/1 vs present)", OR, *T.FISHER["OR"])
    check("Fisher", "OR 95% CI lower", np.exp(np.log(OR) - 1.959964 * se), *T.FISHER["CI_lo"])
    check("Fisher", "OR 95% CI upper", np.exp(np.log(OR) + 1.959964 * se), *T.FISHER["CI_hi"])

    # ---------- AQS theme means (recomputed from items = SPSS MEAN())
    items = df[T.ITEMS].astype(float)
    theme_vals = {}
    for t, cols in T.THEMES.items():
        v = items[cols].mean(axis=1, skipna=True)
        v[items[cols].notna().sum(axis=1) == 0] = np.nan
        stored = df[t].to_numpy(float)
        same = np.allclose(np.nan_to_num(v.to_numpy(), nan=-9), np.nan_to_num(stored, nan=-9), atol=1e-6)
        check("Theme means", f"{t} stored column = mean of its items", float(same), 1.0, 0)
        theme_vals[t] = v.to_numpy()
        vv = v.dropna().to_numpy()
        n, m, s = T.THEME_DESCR[t]
        check("Theme means", f"{t} N", len(vv), n, 0)
        check("Theme means", f"{t} Mean", vv.mean(), m, 4)
        check("Theme means", f"{t} SD", vv.std(ddof=1), s, 5)

    # ---------- reliability (listwise, as SPSS RELIABILITY)
    sets = {"Overall": T.ITEMS, **{t: T.THEMES[t] for t in ["QProxM", "QDiffM", "QAffM", "QSocM", "QEndM"]}}
    rel_out = {}
    for k, cols in sets.items():
        M = items[cols].dropna().to_numpy()
        r = cronbach(M)
        rel_out[k] = (cols, r)
        tg = T.RELIAB[k]
        check("Reliability", f"{k} listwise N", len(M), tg["N"], 0)
        check("Reliability", f"{k} Cronbach's alpha", r["alpha"], tg["alpha"], 3)
        check("Reliability", f"{k} alpha (standardized items)", r["std_alpha"], tg["std_alpha"], 3)
        check("Reliability", f"{k} scale mean", r["mean"], tg["mean"], 2)
        check("Reliability", f"{k} scale variance", r["var"], tg["var"], 3)
    check("Reliability", "Overall-composite SD (sqrt of scale variance)", np.sqrt(rel_out["Overall"][1]["var"]), 19.319, 3)

    # item means / SDs
    for (k, dct) in (("Overall", T.ITEM_STATS_20), ("QDiffM", T.ITEM_STATS_DIFF22),
                     ("QAffM", T.ITEM_STATS_AFF21), ("QEndM", T.ITEM_STATS_END21)):
        cols, r = rel_out[k]
        nm = {"Overall": "N=20", "QDiffM": "Diff N=22", "QAffM": "Aff N=21", "QEndM": "End N=21"}[k]
        for c, (m, s) in dct.items():
            i = cols.index(c)
            check("Item statistics", f"{c} mean ({nm})", r["item_mean"][i], m, 2)
            check("Item statistics", f"{c} SD ({nm})", r["item_sd"][i], s, 3)

    # inter-item correlations (secondary targets)
    R20 = rel_out["Overall"][1]["R"]
    Rt = T.interitem_20()
    iu = np.triu_indices(31, 1)
    for a, b in zip(*iu):
        check("Inter-item r (secondary)", f"r({T.ITEMS[a]},{T.ITEMS[b]}) N=20", R20[a, b], Rt[a, b], 3, primary=False)
    for k, Rtk in (("QDiffM", T.INTERITEM_DIFF22), ("QAffM", T.INTERITEM_AFF21)):
        cols, r = rel_out[k]
        for a, b in zip(*np.triu_indices(5, 1)):
            check("Inter-item r (secondary)", f"r({cols[a]},{cols[b]}) {k}", r["R"][a, b], Rtk[a][b], 3, primary=False)
    check("Reliability", "r(Q20_End,Q31r_End) N=21", rel_out["QEndM"][1]["R"][0, 1], T.INTERITEM_END21, 3)

    # ---------- Spearman (pairwise deletion, two-tailed)
    allv = {**theme_vals, "ObjHidDelFail": obj, "PersHidDelFail": pers}
    for (a, b), (rho_t, p_t) in T.SPEARMAN.items():
        x, y = allv[a], allv[b]
        ok = ~(np.isnan(x) | np.isnan(y))
        res = stats.spearmanr(x[ok], y[ok])
        check("Spearman", f"rho {a}-{b} (N={ok.sum()})", res.statistic, rho_t, 3)
        check("Spearman", f"p {a}-{b}", res.pvalue, p_t, 3, p_lt001=(a, b) == ("QDiffM", "QSocM"))

    # ---------- report
    rep = pd.DataFrame(ROWS)
    pd.set_option("display.width", 200, "display.max_rows", 2000, "display.max_colwidth", 60)
    prim = rep[rep.primary]
    sec = rep[~rep.primary]
    for sec_name, g in prim.groupby("section", sort=False):
        print(f"\n=== {sec_name} ===")
        print(g[["stat", "target", "achieved_rounded", "achieved", "abs_diff", "status"]].to_string(index=False))
    print("\n=== Inter-item correlations (secondary targets; summary) ===")
    ad = sec.abs_diff.astype(float)
    print(f"  n = {len(sec)}  MATCH = {(sec.status == 'MATCH').sum()}  CLOSE = {(sec.status == 'CLOSE').sum()}  "
          f"DEVIATES = {(sec.status == 'DEVIATES').sum()}  mean |diff| = {ad.mean():.4f}  max |diff| = {ad.max():.4f}")
    print("\n=== SUMMARY (primary targets) ===")
    print(prim.status.value_counts().to_string())
    bad = prim[prim.status != "MATCH"]
    if len(bad):
        print("\nPrimary statistics not matched to printed precision:")
        print(bad[["section", "stat", "target", "achieved", "abs_diff", "status"]].to_string(index=False))
    else:
        print("\nAll primary statistics match the SPSS output to the printed precision.")
    if jpath:
        rep.to_json(jpath, orient="records", indent=1)


if __name__ == "__main__":
    main()
