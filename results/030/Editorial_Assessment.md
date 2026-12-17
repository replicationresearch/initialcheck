# Initial Editorial Assessment — Submission 030 (Stage 1 Registered Report)

- **Title:** *Selecting Random Effects in Linear Mixed-Effects Models: Keep it Fittable – a Replication and Generalization of Matuschek et al. (2017)*
- **Authors:** Salome Li G. M. Keintzel (University of Kassel) & Constantin Tobias Alexander Wiegand (University of Basel), shared first authorship
- **Article Type:** Stage 1 Registered Report — Direct Replication and Generalization of a Simulation Study (Matuschek et al., 2017, *Journal of Memory and Language*, 94, 305–315)
- **Preprint DOI:** [10.5281/zenodo.25243456](https://doi.org/10.5281/zenodo.25243456) (CC BY 4.0, published 2026-12-16, verified HTTP 200)
- **Assessment Date:** 2026-12-17
- **Desk-Stage Signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW** *(Within scope — pre-review protocol, code, and reporting revisions needed before Stage 1 open peer review)*

---

## 1. Executive Summary & Fit with *Replication Research*

This Stage 1 Registered Report fits *Replication Research* very well. Matuschek et al. (2017) is one of the most widely cited methodological papers in psychology and psycholinguistics on selecting random-effects (RE) structures in linear mixed-effects models (LMMs), and replicating its simulation results while generalizing across higher-power (~80%) regimes, AND- vs. OR-backwards LRT rules, repetition-wise vs. method-wise deletion under non-convergence, the maximal fittable model, RE estimation bias and singularity, `lmerTest` Satterthwaite tests, `lmer()` vs. `refit()`, and AIC/BIC is directly aligned with R2's mission.

The manuscript is already **properly unmasked** for R2's open peer review, includes CRediT author contributions, conflict-of-interest, funding, and AI-use (DeepL Write) declarations, has a live CC BY 4.0 Zenodo preprint, shows **0.0%** open-corpus text overlap, and has **0** broken URLs or CrossRef-flagged retractions. However, because this is a **Stage 1 Registered Report of a pure simulation study**, reviewers need an unambiguously specified, executable protocol and public prototype code repository before In-Principle Acceptance (IPA). Our dual-language R 4.6.1 / Python 3.12 audit identified several concrete protocol, code, and calibration issues that are straightforward to resolve before sending the manuscript out for Stage 1 open peer review.

---

## 2. Automated Screening Summary

| Check | Engine / Version | Outcome |
|---|---|---|
| **MetaCheck** | Local R `metacheck` v0.4.1.8 (GROBID TEI XML) | Funding green; COI green; Ethics warned (add 1-sentence pure-simulation exemption note); Exact *p*-values flagged 2 planned threshold strings (`p < .05`, not empirical results); Repository Check found 0 links (confirming 6 `[Link to be inserted]` placeholders). |
| **ChetaMeck** | ChetaMeck v0.6.3 (filtered) | 31/31 references cited, 0 uncited (3 post-filter orphan strings are accent/umlaut splits for Litière, Van Smeden, Wünsch, R Core Team); COI & open practices green; 0 PubPeer reference comments; Reference accuracy + manual CrossRef check caught Neuhaus et al. year/typo (2012 -> 2011, `disucssion`) and Matuschek doubled DOI prefix. |
| **Plagiarism / Overlap** | PlagCheck (Europe PMC & OpenAlex, 120/268 phrases, seed 893836) | **0.0%** text overlap across 1 compared source (6,134 scored words of 6,753; 282 quoted words excluded). Green. |
| **RegCheck.app** | RegCheck.app API v1 | `no_preregistration` — expected for a Stage 1 Registered Report awaiting IPA before protocol registration. |
| **URL & Retraction Check** | Live HTTP + CrossRef API | 32/32 URLs/DOIs verified (22 HTTP 200 OK, 10 HTTP 403 publisher bot challenges, 0 broken 404s); 0/28 CrossRef DOIs flagged for retraction (supplementing unavailable local RetractionWatch DB). |

---

## 3. ReproAI Stage 1 Computational & Power-Pilot Audit

Because no Stage 2 simulation outputs exist yet, we audited the submitted `power_pilot.zip` (4 R scripts), executed the authors' exact `(50, 20)` power pilot (`n_sim = 1,000, seed = 666`) plus `(50, 50)` (`n_sim = 400`) and `(30, 10)` (`n_sim = 600`) in R 4.6.1 (`lme4 2.1.0`, `mgcv 1.9.4`), verified the Cholesky RE parameterization (`max |diff| = 0`), and independently verified exact analytical no-RS power in both R 4.6.1 and Python 3.12 (`0` discrepancies across `20` scalar comparisons). Reusable scripts (`verify_030_power.R`, `verify_030_analytical.py`) and JSON logs are published under `ReproAI check/`.

### 3.1 Critical Protocol & Code Findings (`0 P0 / 1 P1 / 5 P2 / 3 P3`)

1. **Missing Stage 1 repository & 6 `[Link to be inserted]` placeholders (`ADV-001`, P1):**
   Six links remain placeholders (pp. 1, 16, 18, 21), and `power_pilot.zip` contains only the small no-RS power-piloting grid search — not the archived Matuschek et al. (2017) script or prototype Stage 1 simulation/analysis scripts (AND/OR backward LRT, maximal fittable model, REML refit, `lmerTest` Satterthwaite, AIC/BIC). For a Stage 1 simulation Registered Report, reviewers need a live public repository (GitHub + Zenodo/OSF, open license, `README`, `renv.lock`) before IPA.
2. **Figure 1 swapped random-slope labels, asymmetric Step 2 branching & missing tie-breaking (`ADV-002`, P2):**
   - In **Figure 1 (p. 10)**, Step 3 (`RS-S vs no-RS`) is mislabeled *"Testing random slope for items"* and Step 4 (`RS-I vs no-RS`) is mislabeled *"Testing random slope for subjects"* — these two sub-labels are swapped (`RS-S` tests the subject slope; `RS-I` tests the item slope).
   - If Step 2 (`no-RE-cors vs RS-S AND no-RE-cors vs RS-I`) fails because exactly one LRT is significant (e.g., only `RS-I` is truly non-zero), Figure 1 unconditionally routes to Step 3 (`RS-S vs no-RS`) first, creating an order-dependent bias favoring `RS-S`. Specify symmetric branching (drop the non-significant slope and test the remaining one against `no-RS`).
   - On **p. 20**, the **maximal fittable model** picks the converging model with the most free parameters, but `RS-S` and `RS-I` have identical parameter counts (3 RE variances, 0 correlations). Define an explicit tie-breaking rule (e.g., higher log-likelihood / lower deviance or AIC).
3. **Live `lme4 2.1.0` singularity vs. warning-capture mismatch & compute budget (`ADV-003`, P2):**
   - Across our 2,000 live `lme4 2.1.0` simulation runs under `RS SD = 0`, maximal model `m1` had **`100.0%` singular fits in `(50, 20)`**, **`80.25%` in `(50, 50)`**, and **`99.83%` in `(30, 10)`** — yet `error_handling.R`'s `withWarnings()` recorded **`0.0%` warnings for `m1`** across all 2,000 runs (`all5_no_warning_rate = 100.0%` in `(50, 20)` and `(30, 10)`, `99.0%` in `(50, 50)` with 4/400 `max|grad|` warnings on `m3`).
   - Why? Modern `lme4` emits `boundary (singular) fit` as an R **`message`**, not a **`warning`**, so warning-only handlers silently miss every singular fit. Stage 1 must explicitly separate `lme4::isSingular(fit)` from optimizer convergence diagnostics (`fit@optinfo$conv$lme4$messages` and error returns), set a **maximum redraw cap** under repetition-wise deletion, specify a **parallel-safe RNG seed** (`L'Ecuyer-CMRG`), and note compute/parallelization plans (single-threaded `(50, 50)` took `2,128.9 s` for 400 runs, implying ~30 CPU-hours per 20,000-iteration `(50, 50)` scenario).
4. **Reproducibility defects in `power_pilot.zip` (`ADV-004`, P2):**
   - `power_simulation.R` and `powerPlot.R` call `here("public", "R", "power_pilot", ...)` and `here("public", "data", "power_pilot", ...)`, which fail immediately on the shipped zip layout (no `public/` folders, no `.Rproj`/`.here`, no `dir.create()`).
   - `power_simulation.R` only covers `(50, 20)` (omitting `(50, 50)` and `(30, 10)`, `.rds` outputs, `README`, `renv.lock`); `powerPlot.R` loads unused `library(Hmisc)`; and `simstats()` in `sim.R` dereferences `m$result` without `is.null()` guards (crashing on any error-returning fit).
5. **Table 1 analytical vs. GAM power calibration (`ADV-005`, P2):**
   For the balanced crossed `no-RS` DGM verified in `sim.R` (`C in {-0.5, +0.5}`, `N = 2 * Ns * Ni`, `sigma = 300 ms`), exact `SE(beta1) = 300 * sqrt(2 / (Ns * Ni))`:
   - `(50, 20, 25 ms)`: exact analytical **`.4616`** (matching Matuschek et al.'s `.46` on p. 7) vs. Table 1 `.49` (authors' exact `seed=666` R GAM `m5 = .4725`, 95% CI `[.4217, .5239]`).
   - `(50, 20, 37 ms)`: exact **`.7875`** (80% requires `37.59 ms`) vs. Table 1 `.80` (R GAM `m5 = .8061`, 80% at `36.73 ms`).
   - `(50, 50, 25 ms)`: exact **`.8380`** vs. Table 1 `.86` (R GAM `m5 = .8392` `[.7919, .8773]`).
   - `(30, 10, 25 ms)`: exact **`.1752`** vs. Table 1 `.17` (R GAM `m5 = .1907` `[.1440, .2481]`).
   - **`(30, 10, 65 ms)`**: exact **`.7561`** (paired-*t* `.7534`; 4.4 percentage points below `.80`! Exact 80% requires **`68.62 ms`**; R GAM `m5 = .7717` `[.7208, .8158]`, 80% at `67.48 ms`). Consider calibrating `(30, 10)` to `68` or `69 ms` (or reporting exact analytical power alongside GAM estimates) before locking Stage 1.
6. **Equations, scenario count, step size & Stage 2 replication benchmark (`ADV-006`, P2):**
   - Eq. (1) has `βo` instead of `β0`; Eq. (3) writes item REs as `(I_{0,s}, I_{1,s})^T` (subject subscript `s` instead of item subscript `i`); RS SD notation alternates between `τ1 = ω1` and `τ11 = ω11`.
   - `0` to `120` in steps of `0.006` (p. 17) produces **`20,001`** points (clarify `seq(0, 120, length.out = 20000)`).
   - Table 1's note (*"All scenarios are going to be simulated again with β1 = 0"*) implies 14 runs with two duplicate `β1 = 0` cells, whereas Figure 2 correctly lists **12 unique scenarios** (5 minimal + 7 maximal); p. 20 omits `β1 = 37` and `65/69 ms`.
   - Operationalize the p. 21 replication criterion against Matuschek et al. (2017): specify whether reference GAM curves are digitized from Matuschek's figures or re-generated from the archived code, and how `lme4` version differences (`1.1-13` vs. `2.1.0+`) will be handled.

---

## 4. R2 Editorial, Reference & Text Revisions

- **Ethics exemption & Stage 1 transparency/MCSE statement (`ADV-007`):** Add a 1-sentence ethics-exemption confirmation (pure simulation study, no human/animal subjects), a Stage-1-adapted transparency & Monte Carlo SE justification for `n_min = 10,000` / `n_max = 20,000` (at `p = .50`, `MCSE = 0.0050` / `0.0035`; at `p = .05`, `MCSE = 0.0022` / `0.0015`), and ensure the OJS cover letter lists >=2 reviewer suggestions, applied-for badges, and a simulation-study reporting guideline (e.g., ADEMP / Siepe et al., 2026).
- **Social Impact & Responsibility (`ADV-007`):** Expand p. 3 beyond the current 54-word general paragraph to address applied stakes of Type I error vs. power trade-offs in LMM-reliant domains (clinical, educational, cognitive/policy experiments) and generalizability limits of simulating a balanced 2-condition psycholinguistic design.
- **References (`ADV-008`):** Fix Matuschek et al. (2017) doubled DOI prefix (`https://doi.org/https://doi.org/...`) and lowercase `type i error`; verify/correct Neuhaus et al. to `2011` (`654–660`, fixing `disucssion`); fix `(Baird & Maxwell, 2016, e.g., )` on p. 16; clean BibTeX artifacts in Singmann & Kellen (`Taylor; Francis`), Wood (`Chapman; Hall/CRC`), Ushey & Wickham (`[Institution: ... Pages: 1.2.4]`), and Vandekerckhove et al. (`., 300–319`).
- **Text polish (`ADV-009`):** Fix p. 11 `Ni = 30` -> `Ni = 20`; replace German thousands separators (`10.000`, `20.000` -> `10,000`, `20,000`); change Figure 2 `replication-wise deletion` -> `repetition-wise deletion`; clean minor punctuation/typos on pp. 3, 9, 11, 13, 15, 20, and 22.

---

## 5. What Was NOT Checked

Per R2's initial-check transparency standard, the following were **not** checked at desk stage:

1. **Full Stage 2 simulation outputs and results:** Not applicable at Stage 1 Registered Report submission (only `power_pilot.zip` and exact analytical power for Table 1 were verified live).
2. **Cover letter:** No cover-letter file was present in the local submission folder (`030 Keintzel`), so reviewer suggestions, applied-for open-science badges, and reporting-guideline declarations could not be verified directly.
3. **Commercial plagiarism database:** Only open-access scholarly corpora (Europe PMC & OpenAlex via PlagCheck) were searched; paywalled publisher text and non-open theses/books were not searched.
4. **Local RetractionWatch database:** ChetaMeck's local RetractionWatch file was unavailable during this run (supplemented by direct CrossRef API retraction-metadata checks on 28/29 unique DOIs: 0 retractions).
5. **Problematic Paper Screener & manual PubPeer author lookup:** Neither tool was run by the automated check (ChetaMeck checked cited references on PubPeer with 0 hits; manual screening of submitting authors remains an Editorial Board option).
6. **Archived Matuschek et al. (2017) Wayback Machine code & Stage 1 prototype pipeline:** Not accessible because all six repository links remain `[Link to be inserted]`.
