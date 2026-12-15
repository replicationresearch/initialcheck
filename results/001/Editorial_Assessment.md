# Editorial Initial Check Assessment: Submission 001

- **Manuscript:** *Perceptual Decoys Do Not Reliably Bias Choice: Boundary-Condition Evidence*
- **Authors:** Daniela Ibarra & Gaurav Suri (Department of Psychology, San Francisco State University; corresponding author: Daniela Ibarra,
- **Preprint:** [https://doi.org/10.1101/2025.11.02.686051](https://doi.org/10.1101/2025.11.02.686051) (bioRxiv, v2, CC-BY 4.0, HTTP 200)
- **Data, code, materials:** [https://osf.io/qwkx6](https://osf.io/qwkx6) (**no license** - all rights reserved) | **Preregistration:** [https://osf.io/6spdn](https://osf.io/6spdn) (registered 2024-11-05, public)
- **Original study:** Parrish, A. E., Evans, T. A., & Beran, M. J. (2015). *Journal of Comparative Psychology, 129*(2), 109-119. https://doi.org/10.1037/a0039069 (Experiment 2; rhesus macaques)
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2025-11-15; stage when checked: With author (1st revision)). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: bioRxiv v2, 2026-01-26 (https://doi.org/10.1101/2025.11.02.686051), CC BY 4.0.

Badges requested by the authors: not stated in the manuscript. (No cover letter was provided; the preprint DOI and the OSF links were taken from the manuscript.)

---

## 1. Scope and summary

This is a **preregistered close/conceptual replication** of Parrish, Evans, and Beran (2015, Experiment 2), which demonstrated the decoy (asymmetric dominance) effect in rhesus macaques on a perceptual rectangle-selection task. The authors test whether that perceptual decoy effect generalizes to humans (N = 50 SFSU undergraduates; 400 trials each; 20,000 trials). A within-subjects 3 (baseline, congruent, incongruent) × 2 (tall vs wide orientation) × 4 (binned difficulty) design was used; the decoy was set to 75% of the area of its same-orientation counterpart.

The core result is a null/boundary condition:

- **Decoy selection:** the decoy was selected **1/20,000 times (0.005%)** - it was essentially never a viable choice.
- **Accuracy (n = 42):** the condition main effect F(1.83, 74.86) = 1.15, p = .318 and the three-way interaction F(4.22, 173.10) = 1.51, p = .198 are non-significant. Level × condition F(3.90, 159.92) = 4.36, p = .002; orientation F(1, 41) = 33.21, η²G = .157 (tall > wide).
- **Level 1 only:** congruent vs baseline t(41) = 3.36, p = .002 and incongruent vs baseline t(41) = 3.35, p = .002 (accuracy improved with a decoy present on the hardest trials); congruent vs incongruent t(41) = -0.75, p = .456.
- **Response time (n = 47):** correct trials condition F(1.74, 80.01) = 55.21, p < .001, η²G = .067 (slower with a decoy); incorrect trials F(1.90, 87.17) = 4.93, p = .010; the outcome × condition interaction F(1.97, 90.44) = 1.45, p = .241.

The manuscript is unmasked and includes ethics approval (IRB 2024-582), a competing-interests statement, funding statement, CRediT roles, an AI-use statement, and the preregistration/data/code availability. It does not follow the R2 StaRT template and lacks a standalone 21-word transparency statement; the relevant details are given in the Data Analysis section.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 2 P2 / 4 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_001.py](ReproAI%20check/verify_001.py), [verify_001.R](ReproAI%20check/verify_001.R).

**License / data-use terms (Step 2b):** OSF qwkx6 is public but has **no license** (all rights reserved). The manuscript/preprint is CC-BY 4.0, so the article text is redistributable, but the data, code and materials carry no reuse terms. This is a Data Repository Standards finding. Only numeric participant IDs (1-50) and trial-level variables are shared; no direct identifiers found.

**Verification modes:**
1. **Live run of the authors' code (R 4.6.1).** `Decoy.R` was run against the "Data for R" sheet of `MegafileTestTrials.xlsx` (exported to CSV as the Reproducibility Statement instructs). It reproduces the main 3×2×4 accuracy RM-ANOVA (n = 42), all 12 level×condition t-tests, all orientation×condition and orientation×level t-tests, the two-way outcome×condition RM-ANOVA, the separate correct/incorrect condition ANOVAs and all paired follow-up t-tests (n = 47).
2. **Independent reimplementations** (R with afex/effectsize; Python with numpy/pandas/scipy). Both reproduce every F, df, p, generalized η² and d_z value, and the two languages agree with each other and with the authors' output.

**Method notes on every non-reproduced value:** none. Every reported statistic reproduced exactly.

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* re-derived from the trial-level variables and verified against Decoy.R and the Reproducibility Statement. **The mapping is correct** (congruent decoy matches the large orientation, incongruent matches the small, baseline has no decoy). Baseline trials are coded `Decoy_Orientation` = NaN rather than 'None' as documented (ADV-003), a documentation mismatch, not a label swap.
2. *Semantically wrong model spec:* every ANOVA and t-test was re-specified from the data and reproduces the reported statistics exactly; no model-specification error found.
3. *Stale artifacts:* the in-script APA comment in Decoy.R (lines ~1185-1188) reports F(1.80, 88.27) = 60.46 / F(1.92, 92.18) = 5.66 instead of the actual F(1.74, 80.01) = 55.21 / F(1.90, 87.17) = 4.93 (ADV-001).
4. *Method note on non-reproduced values:* none.

**Key boundary condition (not in the manuscript as such):** the decoy was selected 1/20,000 times (0.005%), so the study is best read as a boundary-condition demonstration rather than a test of a conventional decoy effect.

---

## 3. Preregistration vs. reported study

Registration: OSF 6spdn, "Decoy Effect in a Perceptual Discrimination Task: Insights into Decision Bias", registered 2024-11-05 (public; OSF Preregistration template). **The manuscript does not report the data-collection period**, so readers cannot confirm from the paper that the registration preceded data collection.

**RegCheck.app** ([regcheck/regcheck_report.html](regcheck/regcheck_report.html); Jamie Cummins et al.; psychology dimensions; private): 9 dimensions, **4 potential deviations**, **5 consistent** (hypotheses, data source, sample size, measured variables, transformations), **0 unclear**:

| Dimension | Registration | Reported / code | Consistent? |
|---|---|---|---|
| Hypotheses | Directional decoy-effect predictions (accuracy + RT, condition × outcome interaction) | Same; the null result does not change the hypothesis | ✓ |
| Data source | SFSU students via SONA, PsychoPy | Same | ✓ |
| Sample size | 50 participants | 50 recruited; analysed n = 42 / 47 | ✓ |
| Inclusion/exclusion | Missing/incomplete data excluded; 70% practice threshold | Adds **±3 SD casewise outlier removal** (manuscript: "Outlier treatment was not pre-registered") and **listwise participant exclusion** for missing within-subject cells | ✗ |
| Manipulated variables | Condition × orientation × 4 binned levels; decoy **each dimension 75%** (→56.25% area) | Decoy set to **75% of area**; baseline offsets not in paper excerpts | ✗ |
| Statistical models | Registered accuracy and RT ANOVAs + paired follow-ups | Adds **exploratory orientation-by-level** paired tests (α = .0125) and **Greenhouse-Geisser** corrections | ✗ |
| Missing data | Missing/incomplete data excluded | Excludes timed-out trials as registered, but also excludes participants listwise (afex) | ✗ |
| Measured variables / transformations | Accuracy, RT, decoy-selection %, binned levels | Same; binned levels match | ✓ |

**Direct verification (against the code and the manuscript):** the registered principal ANOVAs and paired follow-ups are reported; the added orientation-by-level analysis is explicitly labelled exploratory in the manuscript; the outlier treatment is explicitly stated as not preregistered; the listwise participant exclusion (afex `aov_ez`) is not described in the registration. The decoy-size wording difference (each dimension 75% vs 75% of area) is the one clear registration-vs-paper discrepancy in the stimulus definition; the implemented stimulus (75% of area) matches the paper. None of these changes the conclusions, and the authors' own disclosure ("outlier treatment was not pre-registered") is accurate.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Data license and repository standards (ADV-002, ADV-003):** add an open license (e.g. CC BY 4.0) to the OSF repository qwkx6 and provide a codebook/variable documentation; align the `Decoy_Orientation` baseline coding ('None' vs NaN) between the Reproducibility Statement and the data.
2. **APA statistical precision (ADV-004):**
   - *p*-values: three decimals are used ✓; *df* reported on the t-tests ✓.
   - **95% CIs:** none for the central effects. Please add them (values in Section 2/ReproAI report).
   - **Formal comparison:** the "no reliable decoy effect" conclusion rests on non-significance. Please add a formal comparison to the original macaque effect (e.g., a small-telescopes test) or an equivalence bound so the null is interpretable.
   - Effect sizes missing on 14 of 27 tests (ChetaMeck). Add them.
3. **Sample-size justification (ADV-005):** the a priori analysis is based on d_z = 4.40 (the largest within-subjects effect reported in the original), giving N = 3. Please justify the sample with a plausible effect size or a minimum effect of interest and report the achieved power/sensitivity for a realistic effect.
4. **Preregistration disclosure (ADV-006):** clarify the decoy-size definition (75% of area) in the registration and Methods; report the data-collection period; and state clearly in a deviations note that the ±3 SD outlier treatment and the listwise participant exclusion were not preregistered (the manuscript already notes the outlier treatment).
5. **CRediT / AI contributor:** ChatGPT-5 is listed as a CRediT contributor (Formal Analysis; Writing - review and editing). Please list only the human authors in CRediT and keep the AI use in the AI-use statement.
6. **Code portability (ADV-002):** make the `Decoy.R` path relative and ship the exported CSV (or an export script); update the stale in-script APA comment.
7. **Social Impact & Responsibility:** the section is two generic sentences. Please expand it to address concrete societal/policy relevance (e.g., consumer and market choice, robustness of context effects in real decisions) and the representativeness of the sample (50 SFSU undergraduates).

### LATER: for the handling editor and reviewers
- **Boundary-condition interpretation:** because the decoy was selected 0.005% of the time, the study cannot test a conventional decoy effect; discuss whether the null reflects a genuine absence or the non-viability of the decoy, and the role of the wide stimulus spacing (the manuscript's own hypothesis).
- **Equivalence/power:** the null is uninterpretable without an equivalence bound or a small-telescopes test relative to the original effect.
- **Level-1-only effect:** the only significant accuracy contrasts are at Level 1 (hardest trials); consider whether this is a boundary or a sparsity-driven finding, and how the multiple-comparison correction (α = .017 for the level×condition tests) handles it.
- **Reaction-time main effect:** condition slowed response times (correct F(1.74, 80.01) = 55.21), which is worth interpreting alongside the accuracy null.

### MET
Ethics approval (IRB 2024-582) and informed consent; competing interests; funding statement; AI-use statement; unmasked manuscript; preprint live (CC-BY 4.0); open data/code/materials (though unlicensed); preregistration public; exact computational reproduction; 0 retractions, 0 miscitations, 0 PubPeer comments; 0.2% text overlap; all key URLs live.

---

## 5. Automated screening

- **MetaCheck (hosted server, GROBID XML):** Ethics approval OK; Power Analysis "check"; **StatCheck found no errors**; Exact P-Values no problems (35 p-values, none imprecise); 14 non-significant p values to frame; 14 of 27 tests missing effect sizes; repository check flags the unlicensed OSF repository; 0 retractions.
- **ChetaMeck (filtered):** funding, COI and AI-use statements detected; data openly available; 2 preregistrations referenced; 0 retractions, 0 miscitations, 0 PubPeer comments. Its **"12 possible t/F errors" are false positives** (sentences reporting several test statistics; the official MetaCheck StatCheck is clean and every test was recomputed exactly); its link-check 404s are GROBID DOI-truncation artefacts.
- **PlagCheck:** 0.2% overlap (120 phrases, Europe PMC & OpenAlex), across 1 source not in the reference list.
- **check_links.py:** all three key URLs/DOIs live (HTTP 200): preprint DOI (→ bioRxiv v2), preregistration, and data/code OSF project.
- **Reference consistency (automated):** 23 references, 22 cited, 1 uncited, 6 orphan flags; these are parser artefacts (GROBID DOI truncation, line-wrap). A manual cross-check is recommended (no concrete error confirmed).

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Original-study numbers** (the Parrish et al. (2015) macaque effect, d_z = 4.40, and the value-based decoy literature) were taken as given from the manuscript, not re-extracted from the original article.
- **Data-collection period:** not reported in the manuscript, so the preregistration (2024-11-05) could not be confirmed to precede data collection.
- **The value-based decoy literature** cited in the Introduction was not independently verified.
- **The PsychoPy experiment files** were not re-run; the analysis was verified against the exported trial data.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The study is a well-documented, preregistered, fully reproducible close/conceptual replication that reports an important null/boundary condition. The requested changes concern data licensing and documentation (add a license and codebook to the OSF repository), statistical precision (95% CIs, a formal original-vs-replication comparison, effect sizes, a plausible power justification), preregistration disclosure (decoy-size definition, data-collection dates, not-preregistered outlier treatment), the CRediT/AI contributor listing, code portability, and a more substantive Social Impact & Responsibility section. Once these are addressed, proceed to open peer review (Option B); the LATER items (boundary-condition interpretation, equivalence/power, the Level-1-only effect) can be handled by the reviewers. The study is in scope and the computational reproducibility is exemplary.
