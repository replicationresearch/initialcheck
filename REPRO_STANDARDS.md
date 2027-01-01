# Reproducibility-Check Standards (ReproAI; manual follow-up)

> **Status.** The initial check now uses **ReproCrowd** for reproducibility
> (`CHECK_RUNBOOK.md` Step 3): its Computational check runs the authors' code and
> compares every selected result, Descriptive compares the methods with the
> scripts, and Recreation rebuilds the analysis from the methods and raw data.
> These standards were written for the earlier agent-run ReproAI check. They
> remain the reference for:
> - reading the `ReproAI check/` folders of submissions checked before ReproCrowd;
> - following up a ReproCrowd finding by hand, e.g. a method note for a result
>   that did not reproduce (§4), conventions behind an apparent discrepancy
>   (§3; a contrast printed with the opposite sign is a sign convention, not a
>   failure), or the raw→clean label check that ReproCrowd does not perform (§2).


Purpose: encode the audit discipline learned from earlier reproducibility reports, so every
independent reproducibility check meets the same bar. Paste this at the start of a run, or
reference it as standing instructions. The examples come from real audits and stay anonymous:
describe the error, never the authors or the submission.

The single biggest differentiator from a "good enough" check is not raw capability — it is
**exhaustive, traceable, multi-source verification with explicit conventions and no silent
dismissals**. Every rule below exists because a real audit found a defect that a shortcut missed.

---

## 0. Ground rules
- Work on a **copy**; never modify the shipped originals. Keep an untouched reference copy
  (e.g. `extracted/`) and do all work in a working copy (e.g. `exec_check/`).
- **Scope is explicit.** State exactly which folders / OSF / GitHub / Zenodo nodes / repositories
  you may access. If the linked code repository is in scope, **inspect its commit history including
  deleted files** — the strongest evidence often lives there (e.g. a deleted script that derived the
  summary data, recovered via the raw GitHub URL of the old commit).
- Record the **engine, rules version, audit date, and host environment** (R/Python/Stata/SPSS/MATLAB
  versions) in the report header — the version gap is often the cause of a "discrepancy."
- Report **both** what reproduces and what does not, with exact numbers. A bare "cannot verify"
  without a method note is not acceptable (see §4).

## 1. Claim inventory FIRST — do not check before this
- Enumerate **every numeric claim** in the paper as a numbered list: C1, C2, … Cover:
  descriptives (each mean/SD), every ANOVA/regression effect **and its effect size**, every
  post-hoc/contrast, every correlation cell, every Bayes factor, every test statistic, sample
  size/age/sex, every percentage, and **every in-text quantity with its page number**.
- Go further than the abstract: check the **prose**, the **supplement**, the **figures' embedded
  values** (extract from the PDF / Word chart XML, not by eye), and **cited background numbers**
  from the original study.
- **Write the complete list to a file before** checking anything (`claim_inventory.json` or the
  first table of the report). No approval is needed. The file shows later what was checked and what
  was not, and it prevents "I verified the main things" shortcuts.
- Check each claim individually; mark ✅ (identical at reported precision) / ≈ (close,
  methodologically explicable) / ⚠ (discrepant) / ➖ (not independently checkable, with reason).
- Count coverage **by script**, not by estimate (e.g. "272/272 exhibit cells", "138 in-text
  quantities", "363/368 numeric tokens").

## 2. Trace to the most primitive source — not summary-vs-summary
- For **every** summary value, recompute from the most primitive source available: raw per-trial
  data, raw CSV item responses, the deleted/recovered derivation script, the original survey export.
- **Quantify discrepancies in actual units** (seconds, points, %). Define and state your rounding
  threshold **in advance** (e.g. "<0.01 s = rounding"). **Never** dismiss a deviation as
  "negligible rounding" unless it is below the stated threshold. A 0.02–0.25 s deviation in the
  primary DV is a finding, not rounding.
- **Distinguish three different things** and state which you found:
  (a) internal inconsistency of the summary file,
  (b) summary vs raw-source disagreement,
  (c) raw-source vs paper disagreement.
- **Verify the derivation chain**, not just the final number: identify the script that produced
  the summary (it may be a deleted file), confirm the raw file holds per-trial data (not just
  trial order), and recompute the means from the raw trials.

- **Verify the raw→clean *mapping and labels*, not just the numbers (the "script reproduces the
  numbers" trap).** When a package ships both a raw export and a "clean"/processed file, do **not**
  assume the clean file's column/block labels are correct. Re-derive the mapping: match **every**
  clean column/block back to the raw export **by value**, and then verify the *semantic* labels
  (condition, block, timepoint, item order) against **at least two independent sources**. "The
  author's script runs and reproduces every table" is **necessary but not sufficient** — if the
  script and the clean file are mutually consistent, a wrong label is invisible to every built-in
  reproducibility check.
  - Sources to cross-check: the authors' **own syntax/RENAME** (SPSS `.sps`, Stata, R
    data-wrangling block that builds the clean file), the **questionnaire/survey instruction
    pages** (which condition/block each variable belongs to), the **experimenter/log sheet** and
    the **randomiser output**, **per-block timestamps**, and the clean file's **own internal
    consistency** (do two blocks that must share the same condition actually share it?).
  - **Failure mode to look for (P0):** a clean file in which **one** block (e.g.
    a scale) is labelled with the *opposite* condition (OC/CC, T1/T2) relative to the authors' own
    RENAME **and** relative to the clean file's own other blocks for the same block index. The
    script still reproduces every manuscript number (script + clean file are internally
    consistent), so the swap is only caught by the raw→clean trace. If the clean file contradicts
    the authors' own syntax or its own other blocks, that is a **P0/P1** regardless of whether the
    code runs.
  - **Also verify item order within a block:** the "administered sequence" a
    derived indicator (e.g. longstring) is computed on must match the raw administered order, and
    the clean↔raw item mapping must be checked, not assumed.

  - **The "runs-and-reproduces-but-is-semantically-wrong" model-specification trap
    (P1/P2).** A bug can live in **which** quantity is fed into the model, not in the
    code's arithmetic: the author's script runs end-to-end, reproduces its own output, and even a
    same-formula reimplementation matches — yet the analysis tests the wrong thing. Example: a
    PET/PEESE publication-bias regression fed the **unstandardized** `SE` column into
    `mods = ~ I(sei)` instead of the **standardized** effect-size SE, so it estimated a spurious
    "bias", and the sign flipped once the right SE was used. Because the script, a clean
    run and a faithful reimplementation all agree, this is invisible to every "does the output
    recur" check. Catch it by (a) re-deriving the formula the paper's **Methods** describe (which
    SE/df/denominator), (b) **sanity-checking the sign/magnitude against the paper's own
    conclusion** (a "bias" that flips sign or becomes non-significant once the documented SE is
    used is a red flag), and (c) feeding the documented variable, **not** the column that merely
    happens to be named `SE`.

  - **The unit-of-analysis trap (P1 for a central test).** Repeated measurements are tested as if
    each one came from a new person. The code runs, a second implementation of the same formula
    agrees and every number matches, yet the error df are far too large and *p* is far too small.
    Count the independent units (people, dyads, classes, studies), compare them with the error df of
    every central test and recompute with the right error term: within-unit ANOVA, mixed model with
    random slopes for within-unit factors, or cluster-robust standard errors. Report both results.
    Example: 40 people rate 10 items in each of 2 conditions. A test with 798 error df treats all
    800 ratings as independent. The paired test has 39.

  - **Internal-consistency vs provenance are three different findings** — state which you found:
    the summary file is internally inconsistent, the summary disagrees with the raw source, or the
    raw source disagrees with the paper. A "reproduced the manuscript number" verdict only covers
    the last of these; the first two are findings in their own right.

## 3. State all statistical conventions up front
Before comparing, declare and match the paper's convention (do **not** assume a tool default):
- **Effect size:** classical (JASP default) vs partial vs generalized eta-squared. A
  "discrepancy" that vanishes under the paper's actual formula is a **false positive** — verify
  the paper's convention before reporting.
- **Sphericity correction** for repeated measures: none / Greenhouse–Geisser / Huynh–Feldt, and the
  resulting adjusted df. Match the paper's reported df. If two implementations give clearly
  different F values for the same effect, check the correction and the error term first.
- **Bland–Altman** difference direction (which-minus-which) and sign convention. Check the label
  against the actual sign (example: an axis label was inverted).
- **Robust variance / clustering:** HC1/HC3, cluster id, pooled vs separate variance, 2SLS first-stage
  F. Undocumented choices (e.g. HC3 behind an F) are findings.
- **Bayesian:** exact algorithm (JASP paired-samples equivalence BF / encompassing prior /
  Savage–Dickey), ROPE region, prior scale, seed. Note if only an approximation was possible.
- **Cohen's d sign convention:** d and t must share a sign for a two-sample t — a systematic sign
  flip is a real, self-falsifying finding.

## 4. No "cannot verify" without a method note
If a value cannot be reproduced exactly, the report must include:
(a) the **exact algorithm** you used,
(b) the **numeric gap** (your value vs reported),
(c) your judgment: **algorithm difference** vs **data/analysis issue** vs **version drift**.
- Prefer building a **real reimplementation** (even approximate, with a **fixed seed**) over a bare
  "cannot verify." If the original tool (JASP/Stata/SPSS/MATLAB) is unavailable, port its logic in
  R/Python and say explicitly "this is not a byte-for-byte <tool> reproduction."
- If a statistic is **seed-sensitive** (unseeded MCMC/posterior, jitter), **run it multiple times in
  fresh processes** and quantify the drift (example: δ came out 0.71 twice, 0.72 three times).
  That instability is itself a finding.

## 5. Independent recompute in a second language
- After (or instead of) running the author's code, **recompute the headline results from the raw
  data in a different language** (e.g. R author code → Python/scipy recompute) so a bug inside the
  original script cannot reproduce itself. Report the agreement count (e.g. "226/226 agree").
- **Trace every disagreement to a cause** rather than waving it away (example: three CI bounds off by
  0.001 → traced to a hard-coded `1.96` vs `qnorm(0.975)`; adopting the author's constant resolved it).

## 6. Live execution where possible
- If the original tool is available, **run the author's code end-to-end** on a clean session (delete
  `.RData`/`.Rhistory`/IDE cache first), then compare outputs to the manuscript.
- **Byte-level comparison** of regenerated outputs vs shipped outputs (CSVs, figure hashes, PDF
  renders). Note when a file is not byte-comparable (PDF timestamps, JPEGs, unseeded jitter) and
  why.
- **Distinguish load-bearing vs cosmetic:** a clean-session run that reproduces everything proves a
  committed `.RData` is not load-bearing. Verify before calling it a hazard.
- If you must make the code run, make **lossless, documented edits only** (comment a hard-coded
  `setwd`, remove an unused archived dependency) and state exactly what you changed and that no
  number changed.

## 7. Check beyond the numbers — prose, figures, and internal consistency
- **Prose vs table mismatches:** diff the Discussion/Results text against the tables (example: "50.4%"
  in text vs 0.509 in Table 1; misattributed percentages; a denominator that switches mid-clause).
- **Directional claims:** verify every sentence that states a direction against the model's sign
  (example: two concluding sentences stated the opposite of their model; one compared a group to
  itself).
- **Arithmetic that "cannot be true":** an SD equal to the mean on a bounded count
  variable, a "32% reduction" that no arithmetic produces, an inverted
  significance wording (p=0.473 "well below" thresholds).
- **Denominators:** check what each percentage is relative to (example: a table divided by 42 although only
  39 were classified).
- **Stale artifacts:** shipped output files / `.Qmd`/`.html` older than their source; hard-coded
  constants from an older render; README describing a package that was not shipped.
- **Privacy:** scan public data for PII (IP addresses, geolocation, emails, postcodes, long numbers).
  A regex sweep of free-text fields is a real, reportable check (example: full IP addresses for every
  respondent). Give the details only to the editor. Public files only ask the authors to check the
  shared data for identifying information.

## 8. Self-audit for internal consistency (before finishing)
Re-read your own report and resolve every one of:
- Do any of my recomputed values **contradict my own verdicts**? (Example: partial η²
  values seemed to confirm a discrepancy, but the paper used classical η². That was a false
  positive.)
- Does every ⚠ have a **cause and a suggested fix**? Does every ➖ have a **concrete reason**?
- Are my **severity labels** justified by impact on the **primary** (not just secondary) results?
- Did I re-run the headline stats on **corrected** data — or explicitly list it as a next step?
- Is the **version/environment** gap accounted for wherever a "discrepancy" appears?

## 9. Severity rubric (by impact on conclusions, not by fix annoyance)
- **P0 blocker:** shipped code fails to run / primary input missing / a reported number cannot be
  true / a primary DV is wrong.
- **P1 high:** a primary statistic or primary DV not reproducible; primary analysis code missing;
  a self-contradictory or impossible reported value.
- **P2 medium:** a secondary result not exactly reproducible; prose-vs-table or label
  contradiction; misdescribed method; missing documentation that blocks verification.
- **P3 low:** hygiene — paths, README drift, lockfile, naming, typos, archive cruft.
- **Missing files:** data for a main result missing is P0 (data and code both missing is one P0, not
  two). Data there but code missing is P1. Restricted data are at most P3 if the reason is documented
  and a synthetic dataset or an access route exists. If this rubric and the table in
  `CHECK_RUNBOOK.md` Step 4c ever differ, the table wins.
- Note when a "blocker" is a **figure-only script** with no effect on primary inference, so the
  severity isn't overstated.

## 10. Output format (match the house style)
- **Header:** engine, rules, audit date, package, mode (static / live / reimplementation), host env.
- **Bottom line:** severity-count table (P0/P1/P2/P3) + one-paragraph verdict.
- **Independent reimplementation table:** script | re-implements | manuscript exhibit/claim | status.
- **Numerical reproducibility:** one table per exhibit (Quantity | Manuscript | Reimplementation |
  Verdict), with the ✅/≈/⚠/➖ legend.
- **Findings:** grouped P0→P3, each with: what, evidence (exact numbers + file:line), why it matters,
  suggested fix. Use `ADV-001`, `ADV-002`, … ids.
- **"What this package already does right"** (honest positive findings).
- **"What this audit does not guarantee"** (scope limits, tool gaps, untested items).
- **Artifacts on disk** (scripts, logs, intermediates, recovered files, JSON reports).
- **Console log** with `==== START/END (status: OK) ====` markers, kept as evidence.
- **JSON artifacts:** `architecture_report.json`, `risk_register.json`, `advisory_plan.json`
  (remediation). Every entry in `risk_register.json` has `id`, `severity`, `title`, `evidence` and
  `status` (`open`, `resolved` or `rejected`). Closed entries also have `resolved_on`, `resolved_by`
  and `resolution`. An entry without a status counts as open.

## 11. Provenance and environment hygiene
- **Verify the package version you audited is the current one** (check OSF/GitHub modification dates
  against the manuscript version; diff stale vs current snapshots — example: the local copy was
  stale, the same-day download matched v3).
- **Pin and record the environment** (`sessionInfo()`, `renv.lock`, `requirements.txt`). Flag
  version drift between fit-time and render-time (example: brms 2.21.0 at fit vs 2.23.0 cited).
- **Note dependency risks:** archived/CRAN-removed packages, undeclared namespace calls,
  deprecated packages (forward-compat caution vs real blocker).
- **Provenance chain:** ship/confirm the full chain raw → processed → analysis → exhibit, and that
  cited background numbers trace to the original study.

## 12. Cross-check (when two independent audits exist)
- Map findings **side by side**; separate **convergent** (factual) from **divergent** (method) points.
- For every divergence, decide which side is correct and **why** — usually the one whose value
  matches the paper's **own reported numbers/df**.
- Treat a "discrepancy" that only appears under a **non-default formula** (partial η², uncorrected
  F) as a **false positive** until the paper's actual convention is confirmed.
- Credit the stronger **evidence chain** (raw-source trace + recovered file > summary-vs-summary),
  and the deeper **reimplementation** (encompassing-prior BF > "cannot verify").
- List the **shared gaps** (e.g. neither re-ran on corrected data) as the natural next step.

---

### Quick pre-flight (paste this before a run)
> Follow `REPRO_STANDARDS.md` for this reproducibility check. Scope: [list folders/repo].
> Do §1 (claim inventory) and save the list before checking anything. Trace every summary value to
> the most primitive source and check the unit of analysis of every central test (§2). State all
> conventions up front (§3). Recompute in a second language
> (§5). Run the author's code live if the tool is available (§6). Check prose, figures, and internal
> consistency (§7). Self-audit for internal contradictions before finishing (§8). Use the house
> output format (§10) and the P0–P3 rubric (§9).
