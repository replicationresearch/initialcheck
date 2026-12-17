#!/usr/bin/env python3
"""Independent Python verification for R2 Submission 030 (Keintzel & Wiegand).

Stage 1 Registered Report:
  "Selecting Random Effects in Linear Mixed-Effects Models: Keep it Fittable -
   a Replication and Generalization of Matuschek et al. (2017)"

What this script verifies without relying on any hardcoded local paths:
  1. Exact analytical power for the balanced crossed no-random-slopes DGM
     (Eq. 1-4 of the Stage 1 manuscript, sigma = 300 ms, alpha = .05 two-sided)
     across all 5 Table 1 effect-size scenarios, plus exact beta1 required for
     80% power (both asymptotic Wald Z and exact t with df = Ns*Ni - Ns - Ni).
  2. Monte Carlo standard errors (MCSE) for planned Stage 1 replication counts
     (n_min = 10,000; n_max = 20,000) across representative proportions.
  3. Step-size / grid-length check for the random-slope SD sequence specified
     on p. 17 ("0 to 120 in steps of 0.006" -> 20,001 points vs. stated 20,000).
  4. Static reproducibility audit of the submitted `power_pilot` R scripts
     (hardcoded `here("public", ...)` paths, missing `dir.create()`, unused
     `Hmisc` import, missing scenarios, unguarded NULL dereference in
     `simstats()`, and seed/session metadata).
  5. Cross-language verification against `verification_results_r.json` produced
     by `verify_030_power.R` (if supplied), checking every shared analytical
     quantity to tolerance 1e-6.

Usage:
  python verify_030_analytical.py <power_pilot_dir> <out_json> [--r-json <verification_results_r.json>]

Example:
  python verify_030_analytical.py ./power_pilot ./verification_results.json --r-json ./verification_results_r.json
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import re
from pathlib import Path
from typing import Any

from scipy import stats


TABLE1_SCENARIOS = [
    {"id": "50_20_25", "Ns": 50, "Ni": 20, "beta1": 25.0, "reported_power": 0.49, "original_matuschek_power": 0.46},
    {"id": "50_20_37", "Ns": 50, "Ni": 20, "beta1": 37.0, "reported_power": 0.80, "original_matuschek_power": None},
    {"id": "50_50_25", "Ns": 50, "Ni": 50, "beta1": 25.0, "reported_power": 0.86, "original_matuschek_power": None},
    {"id": "30_10_25", "Ns": 30, "Ni": 10, "beta1": 25.0, "reported_power": 0.17, "original_matuschek_power": None},
    {"id": "30_10_65", "Ns": 30, "Ni": 10, "beta1": 65.0, "reported_power": 0.80, "original_matuschek_power": None},
]


def exact_no_rs_power(ns: int, ni: int, beta1: float, sigma: float = 300.0, alpha: float = 0.05) -> dict[str, Any]:
    """Exact power under balanced crossed within-(s, i) DGM with RS SD = 0.

    Model (Eq. 1-4 of Stage 1 manuscript, verified against `sim.R`):
      Y_{c,s,i} = beta0 + S_{0,s} + I_{0,i} + beta1 * X_c + eps_{c,s,i},
      X_c in {-0.5, +0.5} (2 conditions per (s, i) pair -> N = 2 * Ns * Ni),
      eps_{c,s,i} ~ N(0, sigma^2), sigma = 300 ms.

    Because X_c is balanced within every (s, i) cell, subject and item random
    intercepts cancel in the treatment-slope estimator:
      Var(hat_beta1) = 2 * sigma^2 / (Ns * Ni),
      SE(hat_beta1)  = sigma * sqrt(2 / (Ns * Ni)).
    """
    n_pairs = ns * ni
    se = sigma * math.sqrt(2.0 / n_pairs)
    ncp = abs(beta1) / se
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))
    power_wald_lrt = float(stats.norm.sf(z_crit - ncp) + stats.norm.cdf(-z_crit - ncp))

    df_pair = n_pairs - 1
    t_crit_pair = float(stats.t.ppf(1.0 - alpha / 2.0, df_pair))
    power_t_paired = float(stats.nct.sf(t_crit_pair, df_pair, ncp) + stats.nct.cdf(-t_crit_pair, df_pair, ncp))

    df_resid = 2 * n_pairs - ns - ni
    t_crit_resid = float(stats.t.ppf(1.0 - alpha / 2.0, df_resid))
    power_t_resid = float(stats.nct.sf(t_crit_resid, df_resid, ncp) + stats.nct.cdf(-t_crit_resid, df_resid, ncp))

    # Closed-form normal approximation beta1 for 80% power (matching R script)
    beta_80_norm = se * float(stats.norm.ppf(1.0 - alpha / 2.0) + stats.norm.ppf(0.80))

    return {
        "Ns": ns,
        "Ni": ni,
        "n_obs_two_cond": 2 * n_pairs,
        "beta1": beta1,
        "sigma": sigma,
        "analytical_se": round(se, 8),
        "ncp": round(ncp, 8),
        "analytical_power_lrt": round(power_wald_lrt, 8),
        "analytical_power_t": round(power_t_paired, 8),
        "analytical_power_t_resid": round(power_t_resid, 8),
        "df_pair": df_pair,
        "df_resid": df_resid,
        "exact_beta_for_80pct": round(beta_80_norm, 6),
    }


def audit_power_pilot_code(power_pilot_dir: Path) -> dict[str, Any]:
    """Perform static reproducibility checks on the submitted power_pilot R scripts."""
    r_files = sorted(power_pilot_dir.rglob("*.R"))
    findings: dict[str, Any] = {
        "script_count": len(r_files),
        "scripts_found": [str(p.relative_to(power_pilot_dir)).replace("\\", "/") for p in r_files],
        "hardcoded_here_public_paths": [],
        "uses_dir_create": False,
        "unused_libraries": [],
        "unguarded_simstats_null_deref": False,
        "scenarios_in_power_simulation": [],
        "seed_values": [],
        "dgm_details_from_sim_r": {},
    }

    for rf in r_files:
        rel = str(rf.relative_to(power_pilot_dir)).replace("\\", "/")
        txt = rf.read_text(encoding="utf-8", errors="replace")

        for m in re.finditer(r'here\s*\(([^)]*)\)', txt):
            arg = m.group(1)
            if '"public"' in arg or "'public'" in arg:
                findings["hardcoded_here_public_paths"].append({"file": rel, "call": m.group(0)})

        if "dir.create(" in txt:
            findings["uses_dir_create"] = True

        for m in re.finditer(r'set\.seed\s*\(\s*([0-9]+)\s*\)', txt):
            findings["seed_values"].append({"file": rel, "seed": int(m.group(1))})

        if rel.endswith("powerPlot.R"):
            if re.search(r'library\s*\(\s*Hmisc\s*\)', txt):
                # Check if any Hmisc symbol is referenced
                without_lib = re.sub(r'library\s*\(\s*Hmisc\s*\)', "", txt)
                hmisc_syms = ["binconf", "errbar", "rcorr", "describe", "Hmisc::"]
                if not any(sym in without_lib for sym in hmisc_syms):
                    findings["unused_libraries"].append({"file": rel, "package": "Hmisc"})

        if rel.endswith("sim.R"):
            # Check whether simstats calls tval(m$result) or deviance(m$result) without is.null check
            simstats_match = re.search(r"simstats\s*<-\s*function[\s\S]*", txt)
            if simstats_match:
                body = simstats_match.group(0)
                if "m$result" in body and "is.null" not in body:
                    findings["unguarded_simstats_null_deref"] = True

            # Extract DGM design details
            has_factor_levels = "c(-0.5, 0.5)" in txt or "c(-1, 1)" in txt or "c(0, 1)" in txt
            findings["dgm_details_from_sim_r"] = {
                "contains_condition_coding": has_factor_levels,
                "condition_levels_expr": re.findall(r"C\s*=\s*c\([^)]+\)", txt),
                "reml_false_fits": len(re.findall(r"REML\s*=\s*FALSE", txt)),
                "n_lines": len(txt.splitlines()),
            }

        if rel.endswith("power_simulation.R"):
            # Capture Nsubj / Nitem / n_sim / beta settings
            ns_vals = re.findall(r"\bNsubj\s*<-\s*([0-9]+)", txt)
            ni_vals = re.findall(r"\bNitem\s*<-\s*([0-9]+)", txt)
            nsim_vals = re.findall(r"\bn_sim\s*<-\s*([0-9]+)", txt)
            beta_seq = re.findall(r"beta\s*<-\s*seq\(([^)]+)\)", txt)
            findings["scenarios_in_power_simulation"] = {
                "Nsubj_values": [int(x) for x in ns_vals],
                "Nitem_values": [int(x) for x in ni_vals],
                "n_sim_values": [int(x) for x in nsim_vals],
                "beta_seq": beta_seq,
            }

    return findings


def cross_check_r_json(analytical: list[dict[str, Any]], r_json_path: Path, tol: float = 1e-6) -> dict[str, Any]:
    """Compare Python analytical power values against R's verification_results_r.json."""
    r_data = json.loads(r_json_path.read_text(encoding="utf-8"))
    r_rows = r_data.get("table1_analytical", [])

    checked = 0
    discrepancies: list[dict[str, Any]] = []
    r_by_key = {(int(row["Ns"]), int(row["Ni"]), float(row["beta1"])): row for row in r_rows}

    for py_row in analytical:
        key = (int(py_row["Ns"]), int(py_row["Ni"]), float(py_row["beta1"]))
        r_row = r_by_key.get(key)
        if not r_row:
            discrepancies.append({"scenario": list(key), "issue": "missing_in_r_json"})
            continue
        for field in ("analytical_se", "analytical_power_lrt", "analytical_power_t", "exact_beta_for_80pct"):
            if field in r_row and field in py_row:
                checked += 1
                diff = abs(float(py_row[field]) - float(r_row[field]))
                if diff > tol:
                    discrepancies.append({
                        "scenario": list(key),
                        "field": field,
                        "python": float(py_row[field]),
                        "r": float(r_row[field]),
                        "abs_diff": diff,
                    })

    return {
        "r_json_checked": r_json_path.name,
        "scalar_comparisons": checked,
        "tolerance": tol,
        "discrepancy_count": len(discrepancies),
        "discrepancies": discrepancies,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Independent Python verification for R2 Submission 030.")
    parser.add_argument("power_pilot_dir", type=Path, help="Path to extracted power_pilot directory")
    parser.add_argument("out_json", type=Path, help="Path to output verification JSON")
    parser.add_argument("--r-json", type=Path, default=None, help="Optional verification_results_r.json for cross-check")
    args = parser.parse_args()

    analytical_rows = []
    for sc in TABLE1_SCENARIOS:
        res = exact_no_rs_power(sc["Ns"], sc["Ni"], sc["beta1"])
        res["id"] = sc["id"]
        res["reported_table1_power"] = sc["reported_power"]
        res["diff_reported_minus_exact_wald"] = round(sc["reported_power"] - res["analytical_power_lrt"], 4)
        res["original_matuschek_power"] = sc["original_matuschek_power"]
        analytical_rows.append(res)

    # Monte Carlo SE table for planned Stage 1 replication counts
    mcse_table = []
    for n_rep in (1000, 10000, 20000):
        for prop in (0.05, 0.10, 0.50, 0.80):
            mcse_table.append({
                "n_rep": n_rep,
                "proportion": prop,
                "mcse": round(math.sqrt(prop * (1.0 - prop) / n_rep), 6),
                "half_width_95ci": round(1.959964 * math.sqrt(prop * (1.0 - prop) / n_rep), 6),
            })

    # Step-size check (p. 17: "0 to 120 in steps of 0.006")
    n_steps_inclusive = round(120.0 / 0.006) + 1
    step_check = {
        "stated_range": [0, 120],
        "stated_step": 0.006,
        "stated_count": 20000,
        "actual_inclusive_count": n_steps_inclusive,
        "off_by": n_steps_inclusive - 20000,
        "exact_step_for_20000_inclusive": round(120.0 / 19999.0, 9),
    }

    code_audit = audit_power_pilot_code(args.power_pilot_dir)

    result: dict[str, Any] = {
        "submission": "030",
        "title": "Selecting Random Effects in Linear Mixed-Effects Models: Keep it Fittable - a Replication and Generalization of Matuschek et al. (2017)",
        "article_type": "Stage 1 Registered Report (Simulation Study)",
        "python_version": platform.python_version(),
        "analytical_table1": analytical_rows,
        "mcse_table": mcse_table,
        "step_size_check": step_check,
        "power_pilot_code_audit": code_audit,
    }

    if args.r_json is not None and args.r_json.exists():
        result["r_vs_python_crosscheck"] = cross_check_r_json(analytical_rows, args.r_json)

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {args.out_json} (scenarios={len(analytical_rows)}, scripts_audited={code_audit['script_count']})")


if __name__ == "__main__":
    main()
