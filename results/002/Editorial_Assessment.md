# Editorial Initial Check Assessment: Submission 002

- **Manuscript:** *No evidence of differences between hierarchical versus distinction relations in self-based ACT exercises: A critical reanalysis of Foody et al. (2013) and Foody et al. (2015)*
- **Author:** Ian Hussey (University of Bern; ORCID 0000-0001-8906-7559)
- **Preprint:** [https://doi.org/10.31234/osf.io/ab7de_v5](https://doi.org/10.31234/osf.io/ab7de_v5) (PsyArXiv v5, HTTP 200)
- **Data, code:** [https://osf.io/ztd8n](https://osf.io/ztd8n) (CC BY 4.0) | [https://github.com/ianhussey/verification_foody_et_al_2013](https://github.com/ianhussey/verification_foody_et_al_2013)
- **Original studies:** Foody, M., Barnes-Holmes, Y., Barnes-Holmes, D., & Luciano, C. (2013). *International Journal of Psychology, 13*(3), 373–388 (no DOI); Foody, M., Barnes-Holmes, Y., Barnes-Holmes, D., Rai, L., & Luciano, C. (2015). *The Psychological Record, 65*(2), 231–243. https://doi.org/10.1007/s40732-014-0103-2
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek V4 Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-02-03; stage when checked: Copy-Editing). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: PsyArXiv v5 (https://doi.org/10.31234/osf.io/ab7de_v5).

Badges requested by the authors: Open Data, Open Code. (Badges as stated in the author's own public GitHub repository, whose `communication/` folder contains the submission and response letters posted by the author; that folder was not copied into this package. No confidential editorial material was used.)

---

## 1. Scope and summary

This is a **single-author critical reanalysis (computational reproduction)** of two closely related studies. Foody et al. (2013) claimed that a "hierarchy" self-as-context ACT exercise (you contain your thoughts) reduced experimentally induced distress more than a "distinction" exercise (you are not your thoughts), and is frequently cited as evidence for ACT's Self-as-Context concept and for the ACT–RFT link. Foody et al. (2015) is an extension/replication that typically goes uncited. The author shows that the 2013 claim is not supported by the reported analyses (only one of three RM-ANOVA interaction effects was significant, and the RM-ANOVA design does not test the claim), and then reanalyzes both studies using summary statistics. The reanalysis fits the journal's scope well: it is a critical reanalysis of highly cited work (134 citations, top 1% of psychology articles) whose conclusions are widely reproduced in textbooks and handbooks.

- **Data:** No raw participant data exist (the first author of Foody et al. 2013 reported the dataset is gone). The reanalysis is built from published summary statistics: 2013 means extracted from figures via WebPlotDigitizer and cross-validated against change scores (all within ±0.6 on a 0–100 scale), 2013 SDs recomputed from reported error bars, and 2015 means/SDs taken from Table 2.
- **Analysis:** Independent two-sample Welch's t-tests with Hedges' g (95% and 98.33% CI) at the post-intervention time point, Morris (2008) baseline-adjusted g, a pooled "distress" outcome, and a 14-specification multiverse (4 outcomes × 2 baseline control × 2 familywise-error correction; the pooled outcome is never Bonferroni-corrected).
- **Result:** Under every analytic choice in both studies, the confidence intervals include zero — there is no evidence that the hierarchy condition outperforms the distinction condition.

The manuscript is unmasked, includes a CRediT statement, a declared conflict of interest (Dermot Barnes-Holmes was the author's PhD supervisor; shared co-authorship with the journal's editor via the Replication Database), a "not supported by funding" statement, a "No AI was used" statement, and explicitly states the analyses were not preregistered.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 1 P2 / 4 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_002.py](ReproAI%20check/verify_002.py), [verify_002.R](ReproAI%20check/verify_002.R).

**License / data-use terms (Step 2b):** OSF ztd8n and the preprint (PsyArXiv v5) are **CC BY 4.0**. No clause restricts automated/AI processing or redistribution. **No raw participant data** are shipped (by design); no privacy/re-identification risk.

**Verification modes:**
1. **Live run of the authors' code (R 4.6.1).** All seven R Markdown files (2013 & 2015 processing/analysis, multiverse) were purled and sourced. The run completed with exit code 0 and no errors (only masked-package warnings for cowplot/patchwork/lubridate). Both `data_processed.csv` files and all ten `tables/*.csv` were regenerated **byte-for-byte** (identical to the shipped versions).
2. **Independent reimplementations** (Python 3.12 and R 4.6.1, from the means/SDs in the processed data). Both recompute the two-sample Welch's t-tests, Hedges' g (95% and 98.33% CI), Morris baseline-adjusted g and the pooled outcome, and both reproduce the author's `table_1.csv` and `table_3.csv` exactly (all values match to < 0.02).

**Method notes on every value:** no numeric discrepancy was found in the reanalysis itself. The only discrepancy is a manuscript *reporting* error (ADV-001), which does not affect any computed number.

**Central claim verified:** all 14 multiverse specifications in each study have confidence intervals that include zero. Example (reproduced exactly): anxiety, controlling for baseline, no Bonferroni → g = −0.22, 95% CI [−0.88, 0.43].

**Reporting checks reproduced independently:** Holm-corrected 2013 interaction p-values (.45, .33, .04) → **.66, .66, .12**; FPR = 1 − (1 − .05)³ = **14.3%**; implied power of 18/group, two-sided, 80% → **d = 0.961** (manuscript: 0.96); power at d = 0.96 = .799.

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* not applicable — no raw per-participant data are shipped; the reanalysis is built from summary statistics that are themselves re-derived from the original papers (documented and cross-validated).
2. *Semantically wrong model spec:* checked. The Welch's t-test / Hedges' g / Morris adjustment use the same convention as the manuscript (pooled-with-equal-weight SD, bias-corrected g); sign convention (positive = hierarchy reduces distress more) verified.
3. *Stale artifacts:* none — all shipped tables and processed CSVs are reproduced exactly by the current code.
4. *Method notes:* see above.

**Data provenance:** the author contacted all authors of Foody et al. (2013); the first author reported the dataset no longer exists. This is transparently disclosed.

---

## 3. Preregistration vs. reported study

**Not applicable.** The manuscript states: "None of the analyses reported in this article were preregistered." RegCheck.app auto-detected the OSF *supplementary-materials* file (osf.io/6wz3p), which is **not a preregistration**. The comparison is therefore not applicable; the supplementary-materials file was used only to verify the original studies' reported p-values (see §5).

**RegCheck.app** ([regcheck/regcheck_report.html](regcheck/regcheck_report.html); Jamie Cummins et al.; psychology dimensions; private): 9 dimensions, **1 potential deviation, 1 consistent, 7 unclear** — reflecting that the compared document is a supplementary-materials file, not a preregistration. No action required.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Reported p-values inconsistency (ADV-001, P2):** the manuscript gives the Foody et al. (2013) interaction p-values differently in two passages. "Hypothesis and claims" says *stress p = .04; anxiety p = .45; discomfort p = .33*, while "How to interpret the results" says *stress p = .04; discomfort p = .45; anxiety p = .33* (quoting pp. 381–382). The original (Supplementary Materials I) reports **discomfort F(2, 33) = .81, p = .45; anxiety F(2, 33) = 1.14, p = .33; stress F(2, 33) = 3.46, p = .04**. The second passage is correct; the first swaps anxiety and discomfort. Correct the first passage (the Holm-corrected set is unchanged, but the reader is given contradictory mappings).
2. **APA statistical precision:**
   - *p*-values: three decimals are used throughout ✓ (with `p < .001` below .001).
   - *df*: the original studies' RM-ANOVA df are given in Supplementary Materials I but not in the main text; adding them improves precision.
   - **95% CIs:** the effect sizes with CIs are presented only graphically (multiverse figures). Please add the numeric 95% CIs for at least the central effects in the text (values in §2).
   - **Formal comparison:** a formal original-vs-replication effect comparison is not needed here (the claim is null-vs-null), but the null-vs-null framing is fine.
3. **Social Impact & Responsibility:** the section is stronger than a generic conclusion — it engages the societal relevance (ACT is widely disseminated; the superiority claim has influenced clinical training/practice; patients in distress are the indirectly affected and vulnerable party) and carefully bounds the claim. Please add a short sentence on sample representation (both original studies used small, non-clinical adult samples) and generalisability limits.
4. **References and text cleanup:** two references lack full details (Simonsohn et al. 2015 is cited as an SSRN working paper, no journal/volume; several OUP Oxford Handbook chapters share the same parent DOI); 2 references are not cited in the text (orphan flags are line-wrap artefacts). All reference links resolve.

### LATER: for the handling editor and reviewers
- The critical-reanalysis nature means the original studies' methodology (small samples, no control condition, ad hoc VAS measures) is the substantive critique; this is already the manuscript's main argument and needs no further action at desk stage.
- Whether the two studies (2013 and 2015) should be treated as a genuine replication pair, and the interpretation of the 2015 "somewhat support" abstract language, is a substantive point for reviewers.

### MET
Unmasked manuscript; CRediT; COI; funding; AI-use statement; explicit non-preregistration; preprint live (CC BY 4.0); open data and code with exact reproduction; all 10 tables regenerated byte-for-byte; multiverse null result robust; 0 retractions; 4.0% text overlap (legitimate quotation); all links live.

---

## 5. Automated screening

- **MetaCheck (local R):** StatCheck found no errors; the only "funding statement detected" flag is a false positive of "This research was not supported by funding."; 42 references (40 cited, 2 not cited, 5 orphan flags are line-wrap artefacts); 2 PubPeer-commented references (Gomide et al. 2024, Roseler et al. 2024); 0 retractions; repository check could not download OSF file links for ztd8n (Malformed input to URL).
- **ChetaMeck (filtered):** 9 p-values, 7 non-significant correctly interpreted; 0 miscitations; declared COI detected; no actual F-test errors.
- **PlagCheck:** 4.0% overlap across 7 sources (120 of 287 phrases; Europe PMC & OpenAlex). 3.1% from sources not in the reference list — dominated by Source 2 (Foody 2013 "Bridging the Gap", 2.0%, not in the reference list) and Source 1 (Foody et al. 2013, 2.9%, direct quotes, in the reference list). Low overlap, legitimate quotation.
- **check_links.py:** all checked URLs/DOIs resolve (HTTP 200), incl. preprint, OSF ztd8n and 6wz3p. Sage, APA, OUP, Wiley, Taylor & Francis and Annual Reviews pages return bot-blocking 403 on valid articles; the Gelman blog redirects to statmodeling.stat.columbia.edu. No broken links.
- **Reference consistency (manual):** all references cited, all citations listed (orphan flags are line-wrap artefacts).

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Original-study background numbers** (the original Foody et al. 2013 sample size, effect sizes, and the 2015 Table 2 means/SDs) were taken as given from the original papers and the author's extraction, not re-extracted independently from the original figures.
- **Pixel-level figure content:** Figures 1–3 of the original studies and the manuscript's multiverse figures were not regenerated pixel-wise; the underlying statistics were verified.
- **Raw data / re-identification:** no raw participant data exist, so no privacy audit was possible.
- **The original studies' ethics approvals** were not re-assessed (not part of this critical reanalysis).

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** This is a rigorous, transparent, fully reproducible critical reanalysis of highly cited work, and it is squarely within scope. The requested changes are minor and mostly reporting: (1) correct the inconsistent reporting of the 2013 interaction p-values (anxiety/discomfort swapped in one passage); (2) add numeric 95% CIs for the central effects (and df for the reported test statistics); (3) add a sentence on sample representation/generalisability to the Social Impact & Responsibility section; (4) tidy a few reference details. Once these are addressed, proceed to open peer review (Option B). The Open Data and Open Code badges are justified.
