# Editorial Initial Check Assessment: Submission 007

- **Manuscript:** *Too Soon to Dismiss? A Reanalysis of Forster and Neugebauer (2024) Highlighting the Role of Effect Heterogeneity in Evaluating Factorial Surveys*
- **Authors:** Benjamin Schimke (University of Wuppertal), Silvia Annen & Melanie Hochmuth (University of Bamberg)
- **Article:** [https://doi.org/10.17879/replicationresearch-2026-9580](https://doi.org/10.17879/replicationresearch-2026-9580) (Replication Research, 2026, vol 2; article type **Reproduction**; discipline Sociology; CC BY 4.0)
- **Data:** [https://osf.io/x2tcp](https://osf.io/x2tcp) (original study's replication package, CC BY 4.0) | **Code:** [https://osf.io/qac86](https://osf.io/qac86) (reanalysis.do, no license set)
- **Original study:** Forster, A., & Neugebauer, M. (2024). *Sociological Science, 11*, 886–906. https://doi.org/10.15195/v11.a32
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-04-22; stage when checked: Published). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: published Replication Research article (https://doi.org/10.17879/replicationresearch-2026-9580), CC BY 4.0; preprint SocArXiv v3 https://doi.org/10.31235/osf.io/zk2ar.

Badges on the published article: Open Data, Open Code, Numerical Reproduction (AI-checked), Open Review Report. (This is a published Reproduction; no cover letter was supplied with the check package.)

---

## 1. Scope and summary

This is a **Reproduction / reanalysis** of Forster and Neugebauer (2024), a preregistered validation study that combined a correspondence field experiment (FE; 3,002 fictitious applications to real apprenticeship vacancies, Feb–Nov 2022) with a parallel factorial survey (FS; 480 employers, 3,840 vignette evaluations) on the German apprenticeship market. The original study concluded that FSs do not predict real-world hiring behaviour. The reanalysis uses the original study's publicly available data to challenge that broad conclusion on two grounds:

- **Sample selection.** Restricting the FE to the employers who also participated in the FS shrinks the FE–FS discrepancy for the dropout effect from 0.078 (full) to 0.032 (restricted) — a **59% reduction** — and a formal test of the remaining difference is non-significant (F(1, 479) = 0.48, p = 0.490). The retained and excluded FE employers also differ systematically in overall invitation propensity (Table 1).
- **Effect heterogeneity.** Theoretically motivated (labour-queue / statistical-discrimination) heterogeneity by occupational field (electronics, laboratory, administration, media) qualifies the aggregate FE–FS comparisons for both the educational (Figure 1) and ethnic-background (Figure 2) effects. The reanalysis is explicit that it does **not** establish equivalence, and that the field-specific subsamples are too small to treat non-significance as convergence.

The manuscript is unmasked, follows the R2 template, and includes CRediT, COI, funding, AI-use and Social Impact & Responsibility statements. The reanalysis itself is transparently not preregistered (the original study was).

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 3 P2 / 3 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_007.R](ReproAI%20check/verify_007.R), [verify_234.R](ReproAI%20check/verify_234.R), [verify_34.R](ReproAI%20check/verify_34.R).

**License / data-use terms (Step 2b):** OSF x2tcp (data) is CC BY 4.0 (license id `563c1cf88c5e4a3877f9e96a`); OSF qac86 (reanalysis code) has **no license set**. No restriction on automated/AI processing or redistribution for the data; the code's re-use terms are undefined until a license is added (ADV-003).

**Verification mode:** Stata is not installed in this environment. The authors' `reanalysis.do` (OSF qac86) was reimplemented from first principles in R 4.6.1 with a manual design matrix and Stata-matching covariance estimators (cluster-robust `G/(G-1)*(N-1)/(N-K)`; HC1 `N/(N-K)`; Wald F via `pf(F, 1, df_r)` with df_r = G−1). Factor coding matches Stata exactly (education base = 2, field base = 1, experiment base = 0; FE dropout recoded 0→2 / 1→3). The design column for education level 1 is collinear (the FE has only levels 2/3) and is dropped where aliased.

Every reported statistic reproduces **exactly**:

| Section | Result | Verdict |
|---|---|---|
| 1. Restricted-sample test | FE full = 0.028, FE restricted = −0.018, FS = −0.050; diff = −0.032, F(1, 479) = 0.48, p = 0.490; full diff = −0.078, F(1, 3001) = 10.48, p = 0.001; **59.2% reduction** | **EXACT** |
| 2. Table 1 | Abitur only 0.505(0.014)/0.646(0.031)/−0.141/16.87/p<0.001; Abitur+college 0.540(0.014)/0.632(0.030)/−0.092/7.87/p=0.005; German 0.558(0.014)/0.673(0.030)/−0.115/12.08/p<0.001; Turkish 0.488(0.014)/0.603(0.031)/−0.116/11.41/p<0.001 | **EXACT** |
| 3. Figure 1 (dropout AMEs) | electronic FE=−0.008(0.039)/FS=0.001(0.046) p=0.883; lab FE=0.011(0.050)/FS=−0.120(0.052) p=0.061; admin FE=0.032(0.027)/FS=−0.062(0.026) p=0.014; media FE=0.065(0.038)/FS=−0.016(0.043) p=0.153 | **EXACT** |
| 3. Model fit (footnote 5) | F(25, 3001) = 5.61, p < 0.001, R² = 0.022, adjR² = 0.019, N = 6842, G = 3002 | **EXACT** |
| 4. Figure 2 (migration AMEs) | electronic FE=−0.166(0.039)/FS=−0.075(0.034) p=0.083; lab FE=−0.045(0.050)/FS=0.012(0.036) p=0.361; admin FE=−0.037(0.027)/FS=0.013(0.018) p=0.144; media FE=−0.055(0.038)/FS=0.005(0.025) p=0.191 | **EXACT** |

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label swap:* not applicable — the reanalysis consumes the original study's cleaned `validation_*.dta` rather than transforming raw data. The factor coding was re-derived and matches Stata exactly.
2. *Semantically wrong model spec:* none. The pooled models include all covariates of the separate FE/FS models interacted with the experiment indicator, with FS-only covariates (SES, achievement) set to base in the FE observations, so the point estimates equal the published FE/FS estimates and the Wald test targets exactly their difference.
3. *Stale artifacts:* the reanalysis depends on the original package's folder layout and re-creates the pooled dataset only if missing; no README or pinned Stata environment (ADV-004).
4. *Method note on every non-reproduced value:* none — every value was reproduced exactly; there are no rounding-level discrepancies.

---

## 3. Preregistration vs. reported study

**RegCheck.app** ([regcheck/regcheck_report.html](regcheck/regcheck_report.html); psychology dimension set; private): **no preregistration detected** in the manuscript (status `no_preregistration`). This is correct: the reanalysis is exploratory and the manuscript states "None of the analyses underlying this manuscript were preregistered."

The **original** study (Forster & Neugebauer 2024) was preregistered, and the reanalysis faithfully reproduces the original's design and reported estimates (FE full = 0.028, FE restricted = −0.018, FS = −0.050, and the Table S7/S17 model specifications). Because this is a secondary reanalysis of published data, no new registration is required; the exploratory nature is transparently disclosed (ADV-005).

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Degrees of freedom (ADV-001, P2):** the Table 1 Wald tests (16.87, 7.87, 12.08, 11.41) and the Figure 1/2 FE–FS comparisons are reported without df (the figure notes give only a p-value). Report each as F(1, 3001) = … (or F(1, 479) for the restricted sample). Report the Section 1 test as F(1, 479) = 0.48 (currently only "a difference of 0.032 with a p-value of 0.490").
2. **95% confidence intervals (ADV-002, P2):** none are reported numerically for the central effects. Add CIs for the four Table 1 predicted-probability differences, the field-specific AMEs in Figures 1–2 (currently shown only as CI error bars), and the Section 1 FE–FS difference.
3. **APA p-value style (ADV-001/002, minor):** p-values use leading zeros (`p < 0.001`, `p = 0.005`) instead of APA style (`p < .001`, `p = .005`). Three-decimal precision is used throughout ✓.
4. **Code and data licenses (ADV-003, P2):** add a license to OSF qac86 (e.g. CC BY 4.0) and state the data (CC BY 4.0) and code licenses and the data-use/automated-processing/redistribution terms in the Availability statement.
5. **Code documentation (ADV-004, P3):** add a README for the reanalysis (folder layout, Stata 17, dependencies) and make the do-file create the tables/figures folders if absent.
6. **Report the Figure 2 model fit (ADV-006, P3):** the do-file computes F(22, 3001) = 6.22, R² = 0.021, adjR² = 0.018 but the manuscript reports only the Figure 1 fit; report it for symmetry.

### LATER: for the handling editor and reviewers
- The educational-composition proxy (Table 2, official BIBB statistics on new apprentices with HEEQ) is acknowledged as only an approximate indicator of applicant-pool composition; the manuscript already states this limitation clearly.
- The low (~16%) FS response rate and the possibility of unobserved differences between responding and non-responding employers are discussed.
- The field-specific subsamples are small; the reanalysis explicitly cautions against reading non-significant FE–FS differences as equivalence.

### MET
CRediT; COI; funding; AI-use statement; unmasked manuscript; data (CC BY 4.0) and code public and live; exact reproduction of all reported statistics; reference list complete and consistent; 0 retractions; 0.6% text overlap (green); Social Impact & Responsibility section substantive; original study's design faithfully reproduced.

---

## 5. Automated screening

- **MetaCheck (remote server + GROBID XML):** StatCheck found no t/F errors; no imprecise p-values; 2 non-significant p-values (p = 0.883 electronic, p = 0.153 media dropout) are appropriately framed as "no statistically detectable difference"/"do not indicate meaningful differences" (not equivalence); the 1 F-test flagged as lacking an effect size (F(25, 3001) = 5.61) actually has R²adj = 0.019 reported alongside; repository check finds 0 R/Python (6 Stata), no pinned environment, 22 stray OS files, 0 READMEs, 27/28 data columns documented; 2/3 Psych-DS items present.
- **ChetaMeck (filtered):** funding and COI detected; data openly available; no preregistration (correct); 0 retractions, 0 miscitations, 0 PubPeer comments; its "5 orphan citations" are line-wrap false positives (manual cross-check confirms all 28 references cited and all citations listed).
- **PlagCheck:** 0.6% text overlap across 3 sources (Europe PMC & OpenAlex, 120 phrases).
- **check_links.py:** 21 of 22 checked URLs/DOIs live (HTTP 200), incl. the published article DOI, both OSF projects, both Zenodo records and all reference DOIs; 7 publisher bot-blocks (403/406/429) on valid pages.
- **Reference consistency (manual):** all references cited, all citations listed.

---

## 6. What I did NOT check

- **Editorial Board's commercial plagiarism screening** (e.g. Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **The original study's internal analyses** (beyond the specific estimates the reanalysis quotes) were not re-run; only the reanalysis' four sections were verified.
- **The original study's preregistration** was not retrieved and compared in detail (the reanalysis is not preregistered; RegCheck.app correctly returned no_preregistration).
- **Table 2 official-statistics figures** (Kroll, Schmidt & Uhly 2025; Bundesagentur für Arbeit) were taken as given from the manuscript, not independently re-extracted.
- **The Bundesagentur-für-Arbeit statistics URL** is truncated in the reference list entry; it resolves but was not followed to the exact interactive-statistics page.
- **Stata** was not available, so the authors' `reanalysis.do` was reimplemented in R rather than executed verbatim.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The reanalysis is computationally reproducible (exact), well-reasoned, transparently exploratory, and unmasked for R2's open peer review. The requested changes concern statistical reporting precision (degrees of freedom on the Wald tests and Figure 1/2 comparisons, numeric 95% CIs, APA no-leading-zero p-values, the Section 1 F test and the Figure 2 model fit), licensing of the reanalysis code, and code documentation. Once these are addressed, proceed to open peer review (Option B); the LATER items (composition-proxy caveat, response rate, field-specific power) are already discussed by the authors and can be handled by the reviewers.
