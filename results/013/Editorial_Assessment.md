# Editorial Initial Check Assessment: Submission 013

- **Manuscript:** *No evidence for Nonconscious Goal Pursuit in Novel Environments: A Replication of Eitam et al.'s (2008) Experiment 2*
- **Authors:** Jason M. Prenoveau & Matthew W. Kirkhart (Loyola University Maryland; corresponding author: Jason M. Prenoveau)
- **Preprint:** [https://doi.org/10.31234/osf.io/2wpqe_v1](https://doi.org/10.31234/osf.io/2wpqe_v1) (PsyArXiv, HTTP 200)
- **Data, code, materials:** [https://osf.io/edcr7](https://osf.io/edcr7) (CC0 1.0) | **Dataset:** [https://osf.io/br2id/overview](https://osf.io/br2id/overview) (CC0 1.0)
- **Original study:** Eitam, B., Hassin, R. R., & Schul, Y. (2008). Nonconscious goal pursuit in novel environments: The case of implicit learning. *Psychological Science, 19*, 261–267. https://doi.org/10.1111/j.1467-9280.2008.02078.x
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-09-03; stage when checked: Under review (1st round)). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: PsyArXiv v1 (https://doi.org/10.31234/osf.io/2wpqe_v1).

Badges requested by the authors: Open Data, Open Materials, Open Code, Preregistered. (This is an RPP-era replication; the manuscript does not request a Code Works badge.)

---

## 1. Scope and summary

This is a **direct replication** of Eitam, Hassin, and Schul's (2008) *Psychological Science* Study 2 ("Unintentional Learning"), run as part of the Reproducibility Project: Psychology (Open Science Collaboration, 2015). The authors tested whether nonconscious goal priming (an achievement word-search) facilitates implicit learning on a serial reaction time (SRT) task. The replication used the original authors' materials (translated from Hebrew to English) and achieved .80 power for the original effect size (d = .451; N = 158 analysed, 79 per condition).

The primary result is a clear **null** — the goal-primed group did not learn more than the control group; the direction was actually reversed:

- **SRT learning:** goal priming M = −22.3 (SD = 51.3) vs control M = −33.1 (SD = 52.1), t(156) = 1.318, p = .189, d = −0.21 (original d = 0.45). **Not replicated.**
- **Repeated-measures ANOVA (preregistered additional analysis):** condition F(1, 156) = 0.85, p = .359; block F(2, 312) = 20.14, p < .001; condition × block F(2, 312) = 0.88, p = .416. **No interaction.**
- **But implicit learning itself was replicated:** fixed vs random contrast F(1, 156) = 45.35, p < .001, η²p = .23 — both groups learned the sequence.

The manuscript follows the StaRT template, is unmasked, and includes IRB approval (Loyola University Maryland), CRediT, COI, funding and 21-word transparency statements.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 2 P2 / 6 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Script: [verify_013.R](ReproAI%20check/verify_013.R).

**License / data-use terms (Step 2b):** OSF project edcr7 and its children (br2id Dataset, 7sau3 Study Materials, 7fmjt Analysis Audit) are **CC0 1.0 Universal** (verified via the OSF API) — no attribution, no copyright restriction, no clause against automated/AI processing or redistribution. The preprint is CC BY 4.0. **However, the manuscript does not state any data/code license** (Section 3.6 only says "There are no limits to sharing").

**Verification mode:** The authors' analyses were run in SPSS, which is not available here. Every reported statistic was therefore **independently recomputed in R 4.6.1** (haven/ez) from the public per-participant aggregate dataset (osf.io/br2id). All reproduce exactly.

**Method notes on non-reproduced values:** none — every reported statistic reproduced. The only differences are (a) the manuscript reports d = −0.21 while the recomputation gives +0.21 (sign convention; the shared RPP audit script uses the opposite convention too), and (b) the descriptive M/SD quoted for the 4-SD exclusion criterion (M = −33.4, SD = 72.5) matches a 160-case pre-exclusion pool rather than the 158 analysed participants (recomputed M = −27.7, SD = 51.8).

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* **cannot be checked.** Only per-participant aggregates (206 × 84) are shared — there is no trial-level raw data. The aggregation (correct-response-only selection, block averaging, error/omission handling) is taken on trust from the shared SPSS syntax (ADV-003).
2. *Semantically wrong model spec:* the reported ANOVA is a **2 (condition) × 3 (test block)** design (df 2, 312), but it is described and preregistered as a **2 (condition) × 2 (block type: fixed vs random)** (ADV-001). The two random blocks were kept separate rather than averaged. Conclusions are unaffected either way (no interaction).
3. *Stale artifacts:* none — all reported statistics reproduce from the public data.
4. *Method notes:* see above.

**Robustness / sensitivity:** not applicable in the usual sense (the primary result is a null and all analyses reproduce); the preregistered ANOVA was confirmed as the authors' own planned additional analysis.

---

## 3. Preregistration vs. reported study

The study is part of the Reproducibility Project: Psychology, and the OSF project edcr7 (Replication Recipe) is public. **The registration was archived 2015-07-13, i.e. after data collection (10/2013–04/2014)**; the methods document (Intro_and_Methods) was uploaded 2014-10-08. The manuscript does not report the data-collection period, so readers cannot confirm from the paper that the preregistration preceded data collection.

**RegCheck.app** ([regcheck/regcheck_report.html](regcheck/regcheck_report.html); Jamie Cummins et al.; psychology dimensions; private; compared against the Intro_and_Methods methods doc): 9 dimensions, **8 potential deviations**, **1 consistent** (hypotheses), **0 unclear**. Deviations include: follow-up email collection of age/gender; technical-problem exclusions and correct-response-only selection (not preregistered); oversampling 206 and selecting the first 79 usable per condition; one participant given extra training blocks after a task restart; the median-based learning index; the three-level test-block analysis; and the missing overall motivation MANOVA.

Direct verification against the data and shared SPSS syntax confirms all reported statistics. Key discrepancies:

| Item | Preregistration | Reported / data | Note |
|---|---|---|---|
| Hypothesis and design | NCGP primes → greater implicit learning; 2 × 2 ANOVA (block type: fixed vs random) | Same hypothesis; ANOVA run on 3 test blocks (df 2, 312) | ADV-001 |
| Sample size | 158 (79/group), power .80 | 158 analysed; 206 collected, first 79 usable per condition used | Disclosed; selection rule not preregistered |
| Motivation MANOVA | "An overall MANOVA also was conducted" | Not reported — only four separate t-tests | ADV-002 |
| Exclusions | Awareness + 4-SD learning | Adds technical-problem exclusions, correct-response-only | Disclosed in Section 2.2 |

The preregistered overall motivation MANOVA is the main omission (ADV-002); the 2 × 2 vs 2 × 3 ANOVA description is the main inconsistency (ADV-001).

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **ANOVA design (ADV-001, P2):** report the repeated-measures ANOVA as a 2 (condition) × 3 (test block) design (and state that the two random blocks were entered separately), or rerun and report the preregistered 2 × 2 (random blocks averaged). Give both if the 2 × 2 is reported.
2. **Motivation MANOVA (ADV-002, P2):** report the preregistered overall motivation MANOVA, or state clearly that it was not run and why.
3. **Data availability (ADV-003, ADV-005):** state that only per-participant aggregates are shared (no trial-level raw data) and that the aggregates were produced by the shared SPSS syntax; add a data/code availability statement naming the CC0 1.0 Universal license.
4. **Code (ADV-004):** align the sign convention of the learning score in the shared RPP audit script (RPP_edcr7.R uses RB12Mean − FSMean, the opposite of the manuscript) or note the difference explicitly.
5. **APA statistical precision (ADV-006):**
   - *p*-values: three decimals throughout ✓ (the original's "p = .07", ".067", ".077" are quotations).
   - *df*: reported on all test statistics ✓, but the ANOVA reports uncorrected df (2, 312) while Mauchly's W = .937, p = .006 is significant — report the Greenhouse-Geisser-corrected df (1.88, 293.39).
   - **95% CIs:** reported for the central effect in Table 3 (replication d = 0.21, 95% CI [−.10, .52]; original d = 0.45, 95% CI [.02, .88]) ✓.
   - **Formal comparison:** the claim that the effect was not replicated is supported by the null; a formal original-vs-replication comparison (e.g. small-telescopes) would strengthen it, but the null is unambiguous.
   - Two boundary claims are imprecise: "all ts(156) < 1.71" (R1Correct t = 1.7103) and "all ts(156) < 1.25" (R2Mean t = 1.2501). The interaction p = .42 is given to only 2 decimals (p = .416).
6. **Descriptive reporting (ADV-007):** the M/SD quoted for the 4-SD exclusion criterion (M = −33.4, SD = 72.5) is for a 160-case pre-exclusion pool, not the 158 analysed participants (recomputed M = −27.7, SD = 51.8). Clarify.
7. **Median learning result (ADV-006):** described in the Analysis Plan but never reported in Results — report it or state it was not reported.
8. **References (ADV-008):** Evans, T. R. (2024) is listed but never cited — cite it or remove it.
9. **Social Impact & Responsibility:** Section 1.1 is a single short paragraph that reads as a general disclaimer. It should engage concrete societal/policy relevance (e.g. what a null result means for the use of goal priming in marketing, education, or phishing/security contexts) and sample representation (young US undergraduates, 74.8% female, mean age 19.65 — currently only discussed in the Evaluation).

### MET
IRB approval and informed consent; CRediT; COI; funding statement; unmasked manuscript and 21-word statement; preprint live; open data/code/materials (CC0 1.0) with exact reproduction; preregistration public; Appendix/reaction file; 0 retractions; 0.2% text overlap; reference list complete (except the uncited Evans entry).

---

## 5. Automated screening

- **MetaCheck (local R):** StatCheck flagged 3 "possible errors" in t/F tests — all **false positives** (the prep = .92 value in the quoted original result was misread as a p value; F(1, 156) = 0.85 read as p = .358 vs the reported .359; F(2, 312) = 0.88 read as p = .4158 vs the reported .42). 1 imprecise p value ("p > .10" in the Gamble quotation); 13 non-significant p values appropriately interpreted as nulls.
- **ChetaMeck (filtered):** funding/COI detected; data openly available; 1 preregistration found; 0 retractions, 0 miscitations, 0 PubPeer comments. Reference consistency: 10 cited, 2 not cited, 6 orphan citations — the orphan flags are GROBID name-mangling artefacts, but Evans, T. R. (2024) is genuinely never cited.
- **PlagCheck:** 0.2% overlap (120 of 302 phrases, Europe PMC & OpenAlex) across 3 sources.
- **check_links.py:** osf.io/edcr7 200, osf.io/br2id/overview 200, preprint doi 200, Brandt et al. (2014) doi 200, Gamble et al. (2014) doi 200; Eitam et al. (2008) doi 403 (SAGE bot-block on a valid page).
- **Reference consistency (manual):** all 12 references well-formed with DOIs; all cited sources listed; Evans, T. R. (2024) is the only uncited entry.

---

## 6. What I did NOT check

- **The authors' SPSS code** was not executed — SPSS is not available in this environment. All statistics were independently recomputed in R; the .sps/.spv were read and the analysis structure was confirmed, but not run.
- **Editorial Board's commercial plagiarism tool** (e.g. Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Trial-level raw data:** none exist in the public package, so raw → clean could not be traced (ADV-003).
- **Original-study numbers** (d = .451, t(84) = 2.09, prep = .92, and the demographic values) were taken as given from the manuscript, not re-extracted from Eitam et al. (2008).
- **Pixel-level figure content:** Figure 1 was not regenerated pixel-wise; its underlying statistics were verified.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The study is a well-documented RPP replication that reproduces exactly from the public data; the primary null is clear and appropriately interpreted. The requested changes concern documentation and reporting: the ANOVA design description (2 × 3 vs preregistered 2 × 2), the unreported motivation MANOVA, the data/code license statement and the no-trial-level-data caveat, the audit-script sign convention, the Greenhouse-Geisser-corrected df and the median learning result, the 4-SD criterion M/SD base and two boundary "all ts <" claims, the uncited Evans, T. R. (2024) reference, and a more substantive Social Impact & Responsibility section. Once these are addressed, proceed to open peer review (Option B). Note that the OSF registration is post-hoc relative to data collection, so the authors should clarify the preregistration timing.
