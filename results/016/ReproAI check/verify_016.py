#!/usr/bin/env python3
# =============================================================================
# verify_016.py -- Independent Python verification for R2 Initial Check 016
# Leistner, Balcerzak, Erhardt, Wiedenroth, Wetzel & Leising:
# "The Different Meanings of Response Variability: A Preregistered Replication
# and Extension" (PsychArchives v2, 10.23668/psycharchives.22643)
#
# Re-derives the central results from the authors' own files with pandas/numpy
# (no author code is sourced), and independently reproduces the ADV-001 (P0)
# raw -> clean condition-label swap:
#   1. RQ1: the six preregistered corrected item-set cross-measure correlations
#      per truthful condition (expected to average ~ .40 / .45), sample size and
#      age.
#   2. Table 5 raw item-set Mini-IPIP condition means (as shipped) and the
#      same means after correcting the IPIP OC/CC swap.
#   3. ADV-001: trace every clean participant back to the raw SoSciSurvey
#      record and test whether the clean file's IPIP block matches the authors'
#      own RENAME (SPSS syntax.sps: IV05 -> IPIP_CC, IV06 -> IPIP_OC).
#
# Usage:
#   python verify_016.py --data "<OSF data folder>" \
#                        [--out verification_results_py.json]
# The '--data' folder must contain 'zero copy.xlsx', 'Clean_data_sheet.xlsx',
# 'additional information.xlsx' and 'SPSS syntax.sps' (the OSF data files).
# Packages: pandas, numpy.
# =============================================================================
import argparse, json, warnings
import numpy as np, pandas as pd
from itertools import combinations
warnings.filterwarnings("ignore")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="verification_results_py.json")
    args = ap.parse_args()

    raw = pd.read_excel(f"{args.data}/zero copy.xlsx", sheet_name="intraindividualvariability")
    clean = pd.read_excel(f"{args.data}/Clean_data_sheet.xlsx", sheet_name="Tabellenblatt1")
    info = pd.read_excel(f"{args.data}/additional information.xlsx", sheet_name="Tabelle1")
    raw = raw.iloc[1:].reset_index(drop=True)          # drop SoSciSurvey header row
    info = info.iloc[1:].reset_index(drop=True)
    for df in (raw, info):
        df["CASE"] = pd.to_numeric(df["CASE"], errors="coerce").fillna(-1).astype(int)

    # ---- 1. raw -> clean key match -----------------------------------------
    raw["age"] = pd.to_numeric(raw["SD05_01"], errors="coerce")
    raw["gender"], raw["edu"], raw["job"] = raw["SD06"], raw["SD07"], raw["SD08"]
    ord_cols = [c for c in info.columns if str(c).startswith("Bedingung")]
    info["ord"] = info[ord_cols].astype(str).apply(lambda r: ",".join(x.strip() for x in r), axis=1)
    raw["ord"] = info.set_index("CASE")["ord"].reindex(raw["CASE"]).values
    raw["key"] = raw[["age", "gender", "edu", "job", "ord"]].astype(str).agg(" ".join, axis=1)
    clean["key"] = clean[["Age_Beginning", "Gender_Beginning", "Education_Beginning",
                          "Job_Beginning", "order_conditions"]].astype(str).agg(" ".join, axis=1)

    # disambiguate identical-key rows by the (known-correct) IPIP T1 pattern
    clean["CASE"] = np.nan
    keys = clean["key"].tolist()
    for i, k in enumerate(keys):
        cand = raw.loc[raw["key"] == k, "CASE"].tolist()
        if len(cand) == 1:
            clean.at[i, "CASE"] = cand[0]
        elif len(cand) > 1:
            best, best_score = None, -1
            for cc in cand:
                rr = raw.loc[raw["CASE"] == cc]
                score = sum(clean.loc[i, [f"IPIP_T1_{j}" for j in range(1, 21)]] ==
                            rr[[f"IV01_{j:02d}" for j in range(1, 21)]].iloc[0].values)
                if score > best_score:
                    best, best_score = cc, score
            clean.at[i, "CASE"] = int(best)
    clean["CASE"] = clean["CASE"].astype(int).astype(str)
    raw["CASE"] = raw["CASE"].astype(int).astype(str)

    # ---- 2. ADV-001 IPIP trace ---------------------------------------------
    def mismatches(cprefix, rprefix):
        tot = 0
        for j in range(1, 21):
            c = clean[f"{cprefix}_{j}"].to_numpy(dtype=float)
            r = raw.set_index("CASE").loc[clean["CASE"], f"{rprefix}_{j:02d}"].to_numpy(dtype=float)
            tot += int(np.sum((c != r) & ~(np.isnan(c) & np.isnan(r))))
        return tot

    trace = pd.DataFrame({
        "clean_block": ["IPIP_T1", "IPIP_CC", "IPIP_OC", "IPIP_T2"],
        "raw_col": ["IV01", "IV05", "IV06", "IV07"],
        "authors_RENAME": ["T1", "CC", "OC", "T2"],
        "mismatches": [mismatches("IPIP_T1", "IV01"), mismatches("IPIP_CC", "IV05"),
                       mismatches("IPIP_OC", "IV06"), mismatches("IPIP_T2", "IV07")]})
    swap_test = pd.DataFrame({
        "test": ["clean IPIP_CC == raw IV06 (RENAME=OC)?",
                 "clean IPIP_OC == raw IV05 (RENAME=CC)?",
                 "clean IPIP_T1 == raw IV01 (RENAME=T1)?",
                 "clean IPIP_T2 == raw IV07 (RENAME=T2)?"],
        "mismatches": [mismatches("IPIP_CC", "IV06"), mismatches("IPIP_OC", "IV05"),
                       mismatches("IPIP_T1", "IV01"), mismatches("IPIP_T2", "IV07")]})

    # ---- 3. RQ1 corrected item-set cross-measure correlations ----------------
    DOMAINS = ["IPIP", "Self", "Others", "Attitudes"]
    ROLES = ["Family", "Friend", "Partner", "Colleague"]
    TARGETS = ["Scholz", "Merkel", "Klum", "Bohlen"]
    CONDITIONS = ["T1", "T2", "OC", "CC"]
    def cols_for(domain, cond):
        if domain == "IPIP": return [f"IPIP_{cond}_{j}" for j in range(1, 21)]
        if domain == "Attitudes": return [f"neutral_objects_{cond}_{j}" for j in range(1, 21)]
        pre = ROLES if domain == "Self" else TARGETS
        out = []
        for p in pre:
            out += [c for c in clean.columns if c.startswith(f"{p}_{cond}_")]
        return out
    def rv(swap=False):
        out = {}
        for d in DOMAINS:
            out[d] = {}
            for c in CONDITIONS:
                m = clean[cols_for(d, c)].to_numpy(dtype=float)
                out[d][c] = np.nanstd(m, axis=1, ddof=1)
        if swap:
            out["IPIP"]["OC"], out["IPIP"]["CC"] = out["IPIP"]["CC"], out["IPIP"]["OC"]
        return out
    def resid_sd(sd, mean):
        ok = np.isfinite(sd) & np.isfinite(mean)
        out = np.full(len(sd), np.nan)
        if ok.sum() < 4: return out
        b = np.polyfit(mean[ok], sd[ok], 2)
        out[ok] = sd[ok] - np.polyval(b, mean[ok])
        return out
    def corrected(v):
        out = {}
        for d in DOMAINS:
            out[d] = {}
            for c in CONDITIONS:
                m = clean[cols_for(d, c)].to_numpy(dtype=float)
                out[d][c] = resid_sd(v[d][c], np.nanmean(m, axis=1))
        return out
    def six_cor(corv, cond):
        cm = np.column_stack([np.column_stack([corv[d][x] for x in CONDITIONS])[:, CONDITIONS.index(cond)]
                              for d in DOMAINS])
        cm = cm[np.all(np.isfinite(cm), axis=1)]
        return {f"{a}-{b}": float(np.corrcoef(cm[:, DOMAINS.index(a)], cm[:, DOMAINS.index(b)])[0, 1])
                for a, b in combinations(DOMAINS, 2)}
    corv0 = corrected(rv(False))
    rq1 = {"T1": six_cor(corv0, "T1"), "T2": six_cor(corv0, "T2")}
    v0, v1 = rv(False), rv(True)
    means_as_shipped = {c: float(np.nanmean(v0["IPIP"][c])) for c in CONDITIONS}
    means_corrected = {c: float(np.nanmean(v1["IPIP"][c])) for c in CONDITIONS}

    res = {
        "script": "verify_016.py",
        "python": {"numpy": np.__version__, "pandas": pd.__version__},
        "raw_to_clean_key": {"raw_rows": int(len(raw)), "clean_rows": int(len(clean)),
                             "assigned": int(clean["CASE"].notna().sum()),
                             "unique": int(clean["CASE"].nunique())},
        "adv001_ipip_trace": {
            "note": ("Authors' RENAME (SPSS syntax.sps): IV05 -> IPIP_CC, IV06 -> IPIP_OC. "
                     "The clean file's IPIP block reverses this: IPIP_CC carries raw IV06 (OC) "
                     "and IPIP_OC carries raw IV05 (CC), i.e. the Mini-IPIP OC/CC columns are swapped."),
            "trace": trace.to_dict("records"), "swap_test": swap_test.to_dict("records")},
        "reproduction": {
            "analytic_sample": int(len(clean)),
            "age_mean": float(np.nanmean(clean["Age_Beginning"].to_numpy(dtype=float))),
            "age_sd": float(np.nanstd(clean["Age_Beginning"].to_numpy(dtype=float), ddof=1)),
            "item_set_cross_measure_r_T1": rq1["T1"],
            "item_set_cross_measure_r_T2": rq1["T2"],
            "table5_mini_ipip_means_as_shipped": means_as_shipped,
            "table5_mini_ipip_means_ipip_oc_cc_corrected": means_corrected},
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)

    print("== Raw -> clean key:", res["raw_to_clean_key"])
    print("== ADV-001 trace:"); print(trace.to_string(index=False))
    print("== ADV-001 swap test:"); print(swap_test.to_string(index=False))
    print("== RQ1 r (T1 / T2):", {k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in rq1.items()})
    print("== Table 5 Mini-IPIP means (as shipped):", {k: round(v, 4) for k, v in means_as_shipped.items()})
    print("== Table 5 Mini-IPIP means (corrected):", {k: round(v, 4) for k, v in means_corrected.items()})
    print("wrote", args.out)

if __name__ == "__main__":
    main()
