# Editorial Initial Check Assessment: Submission 029

- **Manuscript:** *Mental Self-Rotation During Passive Whole-Body Rotation: A Replication of van Elk & Blanke (2014)*
- **Authors:** Sarah Schnyder, Gerda Wyssen & Matthias Ertl (University of Bern; University of Lucerne; corresponding author: Sarah Schnyder)
- **Preprint:** [https://doi.org/10.31234/osf.io/eb87d_v2](https://doi.org/10.31234/osf.io/eb87d_v2) (PsyArXiv, HTTP 200)
- **Data, code, materials:** [https://osf.io/y9xga](https://osf.io/y9xga) (CC BY 4.0) | **Preregistration:** [https://osf.io/a3zqm](https://osf.io/a3zqm) (registered 2024-02-12)
- **Original study:** van Elk, M., & Blanke, O. (2014). *Psychological Research, 78*, 18–27. https://doi.org/10.1007/s00426-013-0486-8
- **Assessment date:** 2026-12-14
- **Check performed by:** Claude Code (Claude Opus 5.5), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

Badges requested by the authors: Open Data, Open Materials, Open Code, Preregistered, Code Works. (The cover letter was used only to confirm the preprint DOI and is not published.)

---

## 1. Scope and summary

This is a **preregistered close replication** of van Elk and Blanke (2014) and fits the scope of *Replication Research* well. Twenty students performed an own-body (mental self-rotation) task while being rotated in yaw on a VR chair (Yaw2) with a head-mounted display; one figure was shown during each acceleration and each deceleration phase (10 blocks × 28 rotations; 11,200 trials). The replication success criterion (registration item 77-82) is a chair-direction × mental-rotation-direction interaction (congruency effect) during acceleration.

- **Acceleration:** F(1, 19) = 13.86, p = .001, partial η² = .42 (original F(1, 17) = 7.7, partial η² = .31). **Replicated.**
- **Deceleration:** F(1, 19) = 0.01, p = .938 (original: no interaction). **Replicated null.**
- **Extension (preregistered as exploratory):** three-way interaction with phase, F(1, 19) = 5.40, p = .031; LMM congruency × phase F(1, 8978.3) = 5.96, p = .015.

The manuscript follows the StaRT template, is unmasked, and includes ethics approval (Bern, No. 2023-10-11), CRediT, COI, funding, AI-use and 21-word transparency statements.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 4 P2 / 6 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_029.py](ReproAI%20check/verify_029.py), [verify_029.R](ReproAI%20check/verify_029.R), [lmm_random_slopes_029.R](ReproAI%20check/lmm_random_slopes_029.R).

**License / data-use terms (Step 2b):** OSF y9xga is CC BY 4.0; stimuli CC BY 4.0. No restriction on automated/AI processing or redistribution. The consent form promises anonymised storage but does not explicitly mention public deposit (ADV-009).

**Verification modes:**
1. **Live run of the authors' code (R 4.6.1).** `processing.Rmd` regenerates `data_processed_chair.csv` (11,200 × 11) and `data_processed_survey.csv` identically (`all.equal` TRUE). `analysis_real_data.Rmd` stops at the first `ggsave("../plots/...")` because `plots/` is not shipped; once the folder is created it runs end-to-end (8.7 min) and reproduces Tables A1–A6 and Table 7, including the Kenward-Roger LMM in Table A4.
2. **Independent reimplementations from the raw TSV files** (Python first-principles RM-ANOVA with Mauchly/Greenhouse-Geisser; R with afex/lme4/emmeans). All 35 ANOVA effects, all M/SD values in the text, Table 7, error rates (2.72% / 0.16%), 0° RT (551/158 ms), demographics, strategy (73.10%) and OSIQ (3.37 / 2.64) reproduce.

**Method notes on every non-reproduced value (rounding only):** Table A3 mental rotation direction F = 0.4947 (printed 0.50); Table A3 rotational phase partial η² = .6546 (printed .66); Table A5 colour cue × chair partial η² = .3048 (printed .31); age SD = 1.53 (printed 2). Identical in Python, afex and the authors' own rstatix output, so these are rounding slips, not data or analysis issues.

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* re-derived from the raw image codes and verified against the stimulus PNGs (`L90` = figure facing left with its left hand towards the viewer, a CCW turn seen from above; `R90` = CW), Figure 1 and the analysis code. **The analysis coding is correct, but the codebook defines `mental_rotation_direction` and `percent_strategy_used` for avatar rotation, the opposite strategy, which would invert "congruent" for anyone re-using the data (ADV-001).**
2. *Semantically wrong model spec:* the spatial-compatibility "response hand" equals the coloured hand on the analysed (correct) trials, so cue × hand is a valid S-R compatibility test. The LMM has no by-participant random slopes for congruency/phase (ADV-008); with slopes the conclusions hold (congruency × phase F(1, 35.1) = 4.50, p = .041).
3. *Stale artifacts:* the rendered HTML files match the Rmd timestamps (2026-12-07); the codebook lacks the 2026 columns `colored_hand`/`color_cue`, and the README dates from 2024 (ADV-001, ADV-005).
4. *Method notes:* see above.

**Data provenance (ADV-003):** the software's own correctness column marks 2,771/5,600 deceleration trials (49.5%, chance level) but only 187/5,600 acceleration trials as incorrect. The authors' recomputation (pressed button = coloured hand) is correct (~97% accuracy in both phases), which shows that stimulus and response are aligned in the log. However, the bug is undocumented in the manuscript and README. Deceleration also shows a 70 ms CW > CCW main effect (partial η² = .73) that is absent during acceleration and in the original. Together, these warrant a short confirmation from the platform logs that deceleration-phase stimulus onset and RT timing are correct for both chair directions.

**Robustness (not in the manuscript):**

| Check | Acceleration congruency | Deceleration congruency |
|---|---|---|
| Effect, incongruent − congruent (ms, 95% CI) | 14.89 [6.52, 23.27], dz = 0.83 | 0.34 [−8.80, 9.48], dz = 0.02 |
| Outlier rule on correct, responded trials only | F(1, 19) = 17.88, p < .001 | F(1, 19) = 0.03, p = .874 |
| Excluding 3 participants with < 50% instructed strategy (incl. one at 5%) | F(1, 16) = 12.08, p = .003 | F(1, 16) = 0.03, p = .855 |
| LMM with random slopes (singular fit) | t(65.9) = −3.63, p < .001 | t(31.2) = −0.36, p = .722 |

Original vs replication effect: dz 0.65 vs 0.83, z = 0.49, p = .627; partial η² .31 [.02, .56] vs .42 [.09, .63]. Small-telescopes d33 of the original = 0.38. Exact power of N = 20 for partial η² = .31 is .79.

---

## 3. Preregistration vs. reported study

Registration: OSF a3zqm, "Replication Recipe (Brandt et al., 2014): Pre-Registration", registered 2024-02-12 (ethics approval October 2023; raw data uploaded 2024-07-29). **The manuscript does not report the data-collection period**, so readers cannot confirm from the paper that the registration preceded data collection.

**RegCheck.app** ([regcheck/regcheck_report.html](regcheck/regcheck_report.html); Jamie Cummins et al.; psychology dimensions; private): 9 dimensions, **5 potential deviations** (inclusion/exclusion criteria, manipulated variables, measured variables, statistical models, transformations), **3 consistent** (hypotheses, data source, sample size), **1 unclear** (missing data). Direct verification against the registration and the code:

| Item | Registration | Reported / code | Disclosed in Table 8? |
|---|---|---|---|
| Hypothesis and success criterion | Congruency effect during acceleration | Same | n/a (consistent) |
| Sample size | N = 20 (power .80) | N = 20; exact power .79 | n/a |
| Design | "The same design will be used" (77-25) | Alternating CW/CCW chair order; fixed 2500 ms constant-speed/no-movement phases | **No** (only in Table 2 as deviations from the original) |
| 180° stimuli | Implied by "same design" | Omitted | Yes, in Table 2 (relative to the original) |
| Outlier rule | "exceeding the participant's mean by more than 2 SD ... the same way as in the original study" (77-78) | Computed on all non-0° trials incl. error and no-response trials (omissions logged as 3000 ms); applied two-sided (377 slow + 2 fast outliers) | **No** (basis mentioned only as deviation from the original) |
| 0°, error, no-response exclusions | Not registered | Excluded | **No** |
| 2 × 2 × 2 phase ANOVA | "explorative" (77-80) | Reported in the Abstract and introduced as "As preregistered" | Exploratory status not stated |
| LMM on log RT; spatial-compatibility ANOVAs | Not registered | Added | Yes (Table 8) |
| Strategy, OSIQ, demographics | Not registered | Reported descriptively | Not needed (descriptive) |
| Terminology changes | | "chair direction" → chair rotation direction, etc. | Yes (Section 2.5) |

The authors' statement in Section 2.5 that the terminology changes "do not affect the design or analyses" is accurate. Table 8 is incomplete regarding the design and exclusion deviations listed above. None of them changes the conclusions (see robustness table).

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Codebook (ADV-001, P2):** correct the definitions of `mental_rotation_direction` and `percent_strategy_used` (self-rotation, not avatar rotation); add `colored_hand` and `color_cue`, including the 135° mirror rule and the 90° convention.
2. **Table 8 and preregistration framing (ADV-002, P2):** add the alternating chair order and fixed 2500 ms phases, the outlier-rule basis and two-sidedness, and the exclusion of 0°/error/no-response trials; label the three-way ANOVA "preregistered exploratory"; report the data-collection period.
3. **Correctness recoding and deceleration timing (ADV-003, P2):** document the phase-specific bug in the raw `response` column, and confirm from the platform logs that deceleration-phase onset/RT timing is correct for both directions. Discuss the deceleration-only CW > CCW main effect in that light.
4. **APA statistical precision (ADV-006, ADV-007):**
   - *p*-values: three decimals are used throughout ✓ (the original's "p < .05" is a quotation).
   - *df*: the text reports both df ✓, but Appendix Tables A1–A6 show only the denominator df and do not state the Greenhouse-Geisser correction.
   - **95% CIs:** none are reported for the central effects. Please add them (values in Section 2).
   - **Formal comparison:** "the effect size in our experiment was about the same as in the original" needs a test (e.g., dz comparison z = 0.49, p = .627, or a small-telescopes test).
   - Correct the three rounding slips and the age SD; Table 6 "Tails: one" is inappropriate for omnibus F tests; the exact power is .79.
   - The phase-difference claim is formally tested (three-way interaction, LMM) ✓.
5. **Materials and code (ADV-004, ADV-005, ADV-010):** report the 3000 ms response window (180 responses > 1500 ms) and its treatment; ship or create `plots/` in the analysis script; update the README (run order, runtime, R/package versions); make `https://gitlab.com/rehalab/mpc/` public or archive the version used.
6. **Privacy / consent (ADV-009):** confirm that the consent covers public OSF deposit; consider sequential IDs instead of participant codes (with age, gender, education and testing order; N = 20 with 4 men).
7. **Social Impact & Responsibility:** Section 4.3 mainly restates that replications make the literature more reliable. It should engage concrete societal relevance (e.g., people with vestibular dysfunction, older adults, rehabilitation, VR/motion-platform use) and sample representation (20 young, right-handed, mostly female psychology students; currently only discussed under Limitations).
8. **Template tables and references:** Table 3 uses "same" (not an allowed closeness category), leaves Remuneration as "-" and Language without description (Lausanne vs Bern); the Table 6 "Calculation" column links to the preregistration rather than the analysis script; add the DOI for Brandt et al. (2014; 10.1016/j.jesp.2013.10.005); Schöne et al. (2026) is labelled "[Preprint]" but has a Brain Communications DOI; align the replication reference year in Table 1 with the cited preprint version.

### LATER: for the handling editor and reviewers
- LMM random-effects structure (ADV-008): add by-participant slopes for congruency/phase or justify their omission.
- Strategy compliance: three participants reported using the instructed self-rotation strategy in < 50% of trials (one in 5%). Since the implied rotation direction is defined by that strategy, a sensitivity analysis (our check: the result holds) or a discussion would help.
- Power analysis based on the original's partial η² (a likely overestimate); the replication has power .79 for the original effect and about 33% for d33 = 0.38.
- Descriptive SDs in the text are computed across participant × cell means rather than across participants.
- Theoretical interpretation of the deceleration null (time constants vs acceleration–velocity direction) and the alternating, predictable chair order as a possible anticipation confound.

### MET
Ethics approval and consent; CRediT; COI; funding; AI-use statement; unmasked manuscript and 21-word statement; preprint live; open raw and processed data, code and stimuli (CC BY 4.0) with exact reproduction; preregistration public; Appendix tables and QQ plots; 0 retractions; 0.0% text overlap; reference list complete.

---

## 5. Automated screening

- **MetaCheck (local R):** StatCheck found no errors; 1 imprecise p-value (the original's "p < .05"); "p = .00" is a GROBID artefact of "η²p = .00"; repository check flags the GitLab mpc repository and no pinned R environment. The hosted MetaCheck server refused the 5.4 MB PDF (connection closed), so the local R package was used.
- **ChetaMeck (filtered):** funding/COI detected; data openly available; 0 retractions, 0 miscitations, 0 PubPeer comments; its "3 possible F-test errors" are false positives (every test recomputed); its link check ran during a transient DNS outage.
- **PlagCheck:** 0.0% overlap (120 phrases, Europe PMC & OpenAlex).
- **check_links.py:** 16 of 20 checked URLs/DOIs live (HTTP 200), incl. preprint, preregistration, OSF project and original article; 3 bot-blocked 403s on valid pages; GitLab mpc requires sign-in.
- **Reference consistency (manual):** all references cited, all citations listed.

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Original-study numbers** (F(1, 17) = 7.7, η²p = .31, N = 18, and the WebPlotDigitizer values used in Figures 4–5) were taken as given from the manuscript, not re-extracted from van Elk and Blanke (2014).
- **Pixel-level figure content:** Figures 4, 5 and Appendix B were not regenerated pixel-wise; their underlying statistics were verified.
- **Hardware timing:** chair motion profiles, VR display latency and the PlatformCommander/mpc synchronisation could not be verified from the package (see ADV-003).
- **Consent / ethics documents** were read only for data-sharing terms, not reviewed in full.
- **The simulated-data folder for the preregistration** was not re-run.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The study is a well-documented, preregistered, fully reproducible close replication. The requested changes concern documentation (codebook, README, correctness recoding, response window), preregistration disclosure (complete Table 8, exploratory label, data-collection dates), a short timing confirmation for the deceleration phase, APA precision (95% CIs, formal effect comparison, df, rounding), and a more substantive Social Impact & Responsibility section. Once these are addressed, proceed to open peer review (Option B); the LATER items can be handled by the reviewers. The requested Code Works badge looks justified once the `plots/` folder issue is fixed.
