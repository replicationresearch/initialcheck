# Editorial Initial Check Assessment: Submission 016

- **Manuscript:** *The Different Meanings of Response Variability: A Preregistered Replication and Extension*
- **Authors:** Moritz Leistner (corresponding), Laura Balcerzak, Moritz Erhardt, Anne Wiedenroth, Eunike Wetzel & Daniel Leising (TU Dresden)
- **Preprint:** [https://doi.org/10.23668/psycharchives.22643](https://doi.org/10.23668/psycharchives.22643) (PsychArchives v2, CC BY-SA 4.0, HTTP 200)
- **Data, code, materials:** in the PsychArchives supplementary files (data, R code, SoSciSurvey import, ethics approval) | **Preregistration:** [https://osf.io/tkqdh](https://osf.io/tkqdh) (registered 2024-06-23; OSF registration k9p5j)
- **Original study:** Baird, H. M., et al. (2017). *Journal of Research in Personality.* https://doi.org/10.1016/j.jrp.2016.10.006
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_BUT_SEND_BACK_FOR_DATA_AND_CODE**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-10-08; stage when checked: Pre-Review Revision (second pre-review revision)). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: PsychArchives v2 (https://doi.org/10.23668/psycharchives.22643; newer version of 10.23668/psycharchives.22555), CC BY-SA 4.0.

---

## 1. Scope and summary

This is a **preregistered conceptual replication and extension** of Baird et al. (2017) and fits the scope of *Replication Research* well. Sixty-seven German-speaking adults (71 recruited) completed the same questionnaire under four within-person response instructions in a single laboratory session: two truthful conditions (T1, T2), an overtly careless condition (OC), and a covertly careless condition (CC), with experimenter-rated adherence and four questionnaire-based careless-responding indicators (attention-check accuracy, fake-adjective accuracy, longstring, page time).

- **RQ1 (response variability generalizes across measures):** six preregistered corrected item-set cross-measure correlations, mean r = .40 (T1) and .45 (T2); self-other r = .64 (T1) / .60 (T2) is the largest. The corresponding strict Baird-style correlations average r = .20 and .26. **Replicated** (conceptually; Baird et al. reported r = .40–.47).
- **RQ2 (do careless-responding indicators distinguish truthful from careless responding?):** the indicators discriminate T from OC; discrimination of CC is substantially weaker, as preregistered. Adherence-confirmed analyses are primary; intention-to-treat analyses are also reported.
- **Extension (exploratory):** overall raw item-set F(1.48, 97.70) = 22.43, p < .001, partial η² = .254; strict Baird F(1.90, 125.23) = 7.50, p = .001, η² = .102; T1–T2 stability item-set r = .92, strict r = .83.

The manuscript is unmasked, includes ethics approval (ID 2025-10/96), CRediT, COI, funding and AI-use statements, and shares the data, R code, SoSciSurvey import and ethics approval in the supplementary files.

---

> **Coordinator verification of ADV-001 (Claude Opus 5.5, 2026-12-16).** Independently re-checked with an item-order-free test (`ReproAI check/coordinator_check_ipip_swap_016.R`): 62 of 67 clean participants could be matched uniquely to their raw SoSciSurvey record via the T1 and T2 Mini-IPIP blocks; for all 62, the clean `IPIP_OC` values are contained in raw block IV05 (which the authors' SPSS syntax renames to CC) and the clean `IPIP_CC` values in raw IV06 (renamed to OC). The codebook labels both blocks identically, so the authors must confirm which mapping is correct; either the clean file or the syntax is mislabelled for the Mini-IPIP block.

## 2. ReproAI computational audit (1 P0 / 1 P1 / 2 P2 / 4 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_016.R](ReproAI%20check/verify_016.R), [verify_016.py](ReproAI%20check/verify_016.py).

**License / data-use terms (Step 2b):** the preprint is CC BY-SA 4.0. No clause restricts automated/AI processing or redistribution of the code; the raw human-subjects data are not redistributed here.

**Verification modes:**
1. **Live run of the authors' code (R 4.6.1, `CR_LONGSTRING_ORDER=legacy`).** `Data Analysis R Script.R` runs end-to-end; `99_reproducibility_checks.csv` is all TRUE. It reproduces every reported value: N = 67, age M = 28.5373 / SD = 12.7521, T1–T2 itemwise r = 0.7491, personwise r = 0.86, overall raw item-set F = 22.4320, strict Baird F = 7.4958, T1-OC AUC = 0.8769, T1-CC strict Baird AUC = 0.3679.
2. **Independent reimplementations from the raw SoSciSurvey export** (R 4.6.1 `verify_016.R`; Python 3.12 `verify_016.py`). Both reproduce the six preregistered corrected item-set cross-measure correlations and the Table 5 Mini-IPIP condition means, and both confirm the label swap below.

**P0 — DATA-LABEL ERROR (ADV-001).** The shipped clean data file's **Mini-IPIP OC and CC columns are swapped** relative to the authors' own RENAME and to every other block. In `SPSS syntax.sps`, the authors rename `IV05 -> IPIP_CC` and `IV06 -> IPIP_OC`, matching the questionnaire-group→condition mapping (G2 = CC, G3 = OC). But in `Clean_data_sheet.xlsx`, `IPIP_CC` carries raw `IV06` (OC) and `IPIP_OC` carries raw `IV05` (CC). I verified this by tracing **every** clean participant back to its raw SoSciSurvey record (match key: age, gender, education, job, condition order; the two identical-key cases were disambiguated by the IPIP_T1 pattern): the opposite mapping is perfect (0 mismatches), while the authors' own RENAME mapping has 764 (R) / 800 (Py) mismatches. T1 (`IV01`) and T2 (`IV07`) match perfectly (0), and all other blocks (Self/roles, Others/targets, neutral-object attitudes) correctly follow the RENAME (CC = Gruppe 2, OC = Gruppe 3).

**Impact of the swap:** the Mini-IPIP-specific condition values are reversed.

| Value | As reported (Table 5) | Correct |
|---|---|---|
| Mini-IPIP item-set mean, OC | 1.16 | 1.03 |
| Mini-IPIP item-set mean, CC | 1.03 | 1.16 |
| Mini-IPIP strict Baird, OC | .816 | .851 |
| Mini-IPIP strict Baird, CC | .851 | .816 |
| Equal-weight overall raw item-set composite, OC | −0.39 | −0.54 |
| Equal-weight overall raw item-set composite, CC | −0.09 | +0.01 |

The overall repeated-measures F and η² are **invariant** to a condition relabel and so are unchanged (F(1.48, 97.70) = 22.43), as are the RQ1 T-only correlations. This is why the authors' script and every automated numeric check reproduce the manuscript. However, any Mini-IPIP-based AUC that contrasts OC vs CC (or the strict Baird Mini-IPIP values) is **reversed in meaning**.

**P1 — ethics timing (ADV-002).** The manuscript states the study and confirmatory analyses were preregistered before data collection on 23 Jun 2024 and reports ethics ID 2025-10/96. The approval letter (University of Bamberg, dossier 2025-10/96) is dated **"Bamberg, den 13.11.2025"**, ~17 months after the preregistration. The manuscript does not report the data-collection period, so a reader cannot confirm whether data collection began before or after the approval.

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label swap:* **checked and FOUND** (ADV-001, P0): the clean file's Mini-IPIP OC/CC columns are swapped relative to the authors' own RENAME and to every other block, verified by tracing every participant to its raw record in both R and Python.
2. *Semantically wrong model spec:* checked; the repeated-measures ANOVAs, Greenhouse-Geisser corrections, ROC implementation and equal-weight composites reproduce the manuscript; no evidence of a wrong model specification. The strict Baird-style reliability limitation is acknowledged (ADV-008).
3. *Stale artifacts:* checked; the authors' R script reproduces all current values; no stale-artifact evidence. The R script reads the shipped data files, so it inherits the ADV-001 swap.
4. *Method notes:* no non-reproduced numeric values were found; the only substantive issue is the ADV-001 label swap, which is invisible to numeric checks because it reverses only the OC/CC pair.

---

## 3. Preregistration vs. reported study

Registration: OSF tkqdh, registered 2024-06-23 (OSF registration k9p5j, file "Meanings of Response Variability.pdf"). **The manuscript does not report the data-collection period.**

**RegCheck.app** ([regcheck/regcheck_report.html](regcheck/regcheck_report.html); Jamie Cummins et al.; psychology dimensions; private): 9 dimensions, **7 potential deviations** (hypotheses, inclusion/exclusion criteria, sample size, measured variables, statistical models, transformations, missing data), **1 consistent** (manipulated variables), **1 unclear**. Direct verification against the registration and the code:

| Item | Registration | Reported / code |
|---|---|---|
| Manipulated variables | Four randomized within-person response instructions | Same (consistent) |
| Sample size | Attempt n = 70; power n = 68 (RQ1), 48 (RQ2) | 71 recruited, 67 complete-case (one below the RQ1 power target, disclosed) |
| Item time | Listed among the careless-responding indicators | **Not reported** (only page time reported) |
| Liking / knowing | Preregistered exploratory analyses | **Not reported** ("not reported in the present Method and Results") |
| Variability correction | Partial out the item-set mean | Adds a **squared-mean (quadratic)** term |
| ROC implementation | Two randomly composed test samples | Summaries over **2,000 balanced allocations** |
| Careless-responding indicators | Attention-check accuracy, fake-adjective accuracy, longstring, page time | Adds **response variability** as an indicator; adds itemwise/personwise response-correspondence analyses |
| Agree_2 wording | "rechthaberisch" | Varied as "rechthaberisch"/"egoistisch" across blocks; excluded |

The strict Baird-style reconstruction, the repeated-measures ANOVAs and the repeated-allocation implementation are disclosed as exploratory in the manuscript's "Non-preregistered Analyses". The manuscript is therefore transparent about the main additions, but a single complete deviations-from-preregistration table is still missing, and the omitted item-time and liking/knowing analyses should be stated explicitly.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Data-label error (ADV-001, P0):** correct the clean data file's Mini-IPIP OC/CC swap (re-derive `IPIP_OC` from raw `IV06`, `IPIP_CC` from raw `IV05` per the authors' RENAME), re-run the analysis, and correct Table 5 (Mini-IPIP OC = 1.03, CC = 1.16; strict Baird OC = .851, CC = .816) and any OC-vs-CC Mini-IPIP contrasts/AUCs. Confirm the equal-weight overall OC/CC composites (corrected OC = −0.54, CC = +0.01). Explain why the swap occurred in the SoSciSurvey import.
2. **Ethics timeline (ADV-002, P1):** report the exact data-collection period and clarify when approval was sought and granted relative to the start of data collection and to the 23 Jun 2024 preregistration (the approval letter is dated 13 Nov 2025). If data collection preceded approval, address this explicitly.
3. **Deviations from the preregistration (ADV-003):** add a complete table listing the repeated-allocation ROC change, the squared-mean correction, the added response-variability and response-correspondence analyses, and the Agree_2 wording change; state that the preregistered item-time and liking/knowing analyses are not reported (or report them in the supplement).
4. **APA statistical precision (ADV-004):** report *df* for each correlation; add 95% CIs for the central correlations and the AUCs (the within-person bootstrap CIs are already computed and could be reported); add a formal comparison of the RQ1 correlations to Baird et al. (2017) (currently descriptive: average r vs the original r = .40–.47). p-values are already to three decimals and GG-corrected df are given for the ANOVAs ✓.
5. **References (ADV-005):** cite Wetzel et al. (2016b), resolve the "Id (2025)" orphan citation, verify the flagged DOIs (most are publisher bot-blocking), and confirm the Heynicke et al. publication year (2021 vs 2022).

### LATER: for the handling editor and reviewers
- **Strict Baird-style reliability (ADV-008):** report per-component item counts and, if feasible, a reliability estimate for the strict Baird-style scores (the authors already acknowledge the fewer-items limitation).
- The strict Baird-style reconstruction is exploratory; its interpretation and the reason it reverses the OC/CC direction relative to the item-set operationalization would benefit from discussion.

### MET
Ethics statement (present); CRediT; COI; funding; AI-use statement; unmasked manuscript with corresponding author on the front page; preregistration public (OSF tkqdh / k9p5j, HTTP 200); preprint live (PsychArchives, CC BY-SA, HTTP 200); data, R code, SoSciSurvey import and ethics approval in the supplementary files; exact reproduction of all reported values by the authors' script; 0 retractions; 0.1% text overlap; substantive Social Impact & Responsibility section; key URLs live.

---

## 5. Automated screening

- **MetaCheck (remote server, GROBID XML):** Ethics Approval detected (statement present); Power Analysis flagged (1 detected, post-hoc); StatCheck found no errors in the t/F tests it detected; Exact P-Values: 9 detected, none imprecise; Non-Significant P: 1 flagged (strict-Baird F = 3.10, p = .051); effect sizes not checked by that module (no t/F detected).
- **ChetaMeck (filtered):** funding and COI detected, data openly available, 1 preregistration found, 0 retractions, 0 miscitations, 0 PubPeer comments. 19 references, 18 cited, 1 not cited (Wetzel et al., 2016b), 1 orphan in-text citation ("Id (2025)"), some reference inaccuracies; several DOIs 404/403 (mostly publisher bot-blocking). Its own StatCheck/effect-size modules reported "No detectable t- or F-tests."
- **PlagCheck:** 0.1% overlap across 1 source (Europe PMC & OpenAlex, 120 of 454 phrases).
- **Link check:** osf.io/tkqdh, osf.io/k9p5j and 10.23668/psycharchives.22643 all HTTP 200; reference DOIs resolve (e.g. 10.1037/pspp0000407, 10.1016/j.jrp.2016.10.006, 10.1016/j.jrp.2014.10.009 → 200); SAGE returns 403 on a valid page (publisher bot-blocking).

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Original-study numbers** (Baird et al., 2017, r = .40–.47 and the reported values) were taken as given from the manuscript, not re-extracted from the original paper.
- **The authors' SPSS syntax and raw data** were read for the raw→clean provenance trace; the SPSS output was not re-run (the R script reproduces the manuscript, which is the primary verification).
- **Ethics / consent documents** were read only for the data-sharing terms and the approval date, not reviewed in full.
- **Demographic covariates** and the exact instrument-specific scoring beyond the Mini-IPIP were not independently re-scored (the R script reproduces the manuscript values).
- **The SoSciSurvey import mechanism** was not inspected beyond the SPSS RENAME and the resulting column mapping.

---

## 7. Recommendation

**Return to the authors for data and code corrections before open peer review (Option A).** The study is a well-documented, fully reproducible, within-scope preregistered replication and extension; the RQ1 and RQ2 conclusions are unaffected by the finding below. However, the shipped clean data file has a **P0 data-label error** (the Mini-IPIP OC and CC columns are swapped relative to the authors' own RENAME and to every other block), which reverses the reported Mini-IPIP condition values (Table 5) and the equal-weight overall OC/CC composites, and there is a **P1 ethics-timing item** (approval dated 13 Nov 2025 vs preregistration 23 Jun 2024; data-collection period not reported). These must be corrected and clarified before the manuscript goes out for review. Once the data are corrected, the remaining items (preregistration-deviation table, APA precision on correlations/AUCs, references) are documentation-level. The requested Code Works badge is justified once the data-label error is fixed.

The desk-stage signal is **WITHIN_SCOPE_BUT_SEND_BACK_FOR_DATA_AND_CODE**.
