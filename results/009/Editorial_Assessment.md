# Initial Editorial Assessment — Kaicher, Markman, & Gwilliams (2026)

**Submission:** *Are Redundant Labels Helpful during Category Learning? Replication of Lupyan, Rakison, & McClelland (2007)*
**Authors:** Caroline Kaicher, Ellen M. Markman & Laura Gwilliams (Stanford University)
**Journal:** *Replication Research* (R2)
**Submission ID:** (OJS id to be assigned)
**Assessment date:** 2026-10-30
**Assessor:** AI-assisted editorial screen (metacheck v0.4.1.11 remote server + ChetaMeck v0.6.3 + plagiarism/text-overlap check v0.2.0 + **live R run** of the author's analysis on R 4.6.1)

> **Superseded files.** The e-mail templates (`Email_to_authors.txt`) and the filled Word form predate the live R run in §6. Where they say a live run was not possible, this assessment and `findings.json` are current: the live run reproduced every reported statistic.

---

## 1. What the manuscript does (desk-stage classification)

- **Proposed article type:** Close (direct) replication of Experiment 2 of Lupyan, Rakison, & McClelland (2007), *Psychological Science* 18(12):1077–1083.
- **One-sentence summary:** An online replication (N=76, 19 per condition) of Lupyan et al.'s (2007) category-learning task found **no significant Condition × Block interaction**, F(24, 648) = 0.235, *p* = 1.00, so the label-advantage effect did **not** reproduce; only a main effect of Condition was significant.
- **Original study targeted:** Lupyan, Rakison, & McClelland (2007), *Language is not Just for Talking: Redundant Labels Facilitate Learning of Novel Categories*, Psychological Science 18(12):1077–1083 (Experiment 2).
- **Fit with R2 scope:** CLEARLY_WITHIN_SCOPE_FOR_REVIEW. A close, transparent, preregistered replication of a previously published study, with data/code/prereg openly available. The conclusion (failure to replicate) is reported honestly, and the original author's comment is included.

---

## 2. Administrative completeness

| Item | Status | Notes |
|---|---|---|
| Ethical approval | ✅ Met | IRB of Stanford University, protocol #IRB-23274; Declaration of Helsinki stated. |
| Author contributions (CRediT) | ✅ Met | All 3 authors listed with full roles. No ORCIDs. |
| Conflicts of interest | ✅ Met | "The authors declare no conflict of interest." |
| Funding transparency | ✅ Met | Specific: L.G. (BRAIN Foundation A-0741551370, Whitehall Foundation 2024-08-043, Klingenstein Fund); NSF GRFP DGE-2146755. No funding stated for the lead author (project was a class assignment). |
| AI use statement | ❌ Not found | **No AI/LLM-use statement anywhere in the manuscript.** Add if the journal requires it. |

---

## 3. Study registration, data, & reproducibility

| Item | Status | Notes |
|---|---|---|
| Study registration | ✅ Met (verify timing) | OSF https://osf.io/rktc6/overview, "OSF-Standard Pre-Data Collection Registration", public, registered **2025-12-02**. ⚠️ Some Full-Sample raw-data files are dated **2025-12-01**, i.e. before the registration timestamp — confirm no data were collected before the preregistration was finalised. |
| Study protocol | ✅ Met | Full procedure, stimuli, labels, counterbalancing, and verification-trial differences from the original described. |
| Analysis plan | ✅ Met (preregistered) | Preregistered. But see §4.3 — the "mixed ANOVA" is implemented as OLS on cell means (no random participant effect). |
| Materials transparency | ✅ Met | PsychoPy/Pavlovia task, same YUFO stimuli and labels; experiment versions in the prereg; stimuli on OSF. |
| Data transparency | ✅ Met | Raw + processed data on OSF (DOI 10.17605/OSF.IO/XJFPU). Verified loadable (76 participants × 144 trials). |
| Analytic code transparency | ✅ Met (verified) | Analysis scripts shipped (`final_analyses.R`, `final_analyses_revisions.R`, `get_original_CIs.R`) + prereg code. **Key interaction reproduces exactly** (F(24,648)=0.235, *p*=1.00). Main-effect F-values differ slightly (see §6). |
| Data repository standards | ✅ Met | OSF project (DOI-assigning, FAIR); raw + processed + codebook + code + prereg. |

---

## 4. Preregistration vs. reported study (detailed comparison)

This is the core check requested. It compares the OSF preregistration (`Replication Report Pre-registration.qmd`, osf.io/rktc6) with the reported study (manuscript) and the shipped analysis code.

### 4.1 Was it preregistered?
**Yes.** Public OSF Standard Pre-Data Collection Registration, registered 2025-12-02, title "Lupyan et al. (2007) Replication". The registered analysis plan matches the preregistration `.qmd`.

### 4.2 Were deviations reported?
The manuscript states in §3.8: **"We did not deviate from the preregistration in any way."** This is **inaccurate/overstated**. Procedural differences from the **original** study (verification-trial placement, no repeat-motion, online vs in-person, screen size, keyboard vs gamepad) are correctly reported in the Methods. But the following **deviations from the preregistration** are present and **not** disclosed in §3.8.

### 4.3 Deviations / undiscussed differences identified

**A. Planned-comparison adjustment changed (analysis code).**
The preregistered code (`Replication Report Pre-registration.qmd`, "Confirmatory analysis") uses `adjust = "tukey"` for the two planned contrasts. Both final scripts (`final_analyses.R`, `final_analyses_revisions.R`) use `adjust = "sidak"`. The manuscript reports the resulting *p*-values (e.g. Location vs No Label *p* = .474) but does not state that the adjustment method differs from the preregistration. (This is the kind of model parameter — analogous to `variance.equal = TRUE` — that is set in code but not in the prereg.)

**B. Key analysis model is OLS on cell means, not a true mixed ANOVA.**
Both the prereg and the final code implement the "mixed ANOVA" (Condition between × Block within) as:
```r
acc.lm <- glm(mean_correct ~ condition * block, data = df.dat_clean_all_summary)
acc.av <- acc.lm %>% joint_tests()
```
on the participant × condition × block **means**. There is **no random effect for participant**, so the within-subjects factor Block is not modelled with a participant-level error term — it is an OLS regression that treats each participant×block mean as independent. The reported error df (648) confirm this (76×9 = 684 rows, minus 36 parameters). It is not a mixed-effects / repeated-measures ANOVA, despite the label. This is present in the prereg code too, so it is not strictly a *deviation*, but it is a discrepancy between the description and the implementation that reviewers should note.

**C. Ad-hoc data-cleaning rules not in the prereg (analysis code).**
The prereg specifies only: trials excluded if RT > 3 min; participants excluded if the same key is pressed > 90% of trials. The final scripts additionally:
- set `age == 7` to `NA` ("assuming this is a fluke since you must be over 18 to be on Prolific");
- recode gender, including treating the string `"make"` as `"M"` ("assuming this was a typo").
These are unregistered data-cleaning / assumption decisions. They are reasonable, but they are not in the prereg and are not mentioned in the manuscript.

**D. Unregistered exploratory analyses.**
The "Further results" section and the analysis scripts add analyses not in the prereg:
- pairwise contrasts of all four conditions;
- a **mixed-effects logistic regression** (`glmer(correct ~ condition + block + (1|participant) + (1|alien_stim))`) — suggested by the original author;
- Block treated as numeric in a re-done ANOVA — suggested by the original author;
- age as a covariate (`condition * block * age`) and the resulting Condition × Age interaction;
- median-split age-bin analyses and a younger-half analysis.
These **are** labelled "exploratory" / "further results" in the manuscript, which is good transparency. They are not in the prereg; that is acceptable for exploratory analyses, but it means §3.8's "no deviation" claim is contradicted.

**E. Verification-trial count discrepancy.**
The prereg says the replication gives "9 rather than 10" verification trials (implying the original had 10). The manuscript says the replication had 9 verification trials and "differs from the original study, which had **14** verification trials." So the prereg understated the original's verification-trial count and thus the size of the deviation (9 vs 14, not 9 vs 10). Also, the prereg says these are "not used in the main analysis of interest," which is consistent.

**F. Data-collection timing.**
Preregistration registered 2025-12-02; several Full-Sample raw-data files are dated **2025-12-01**. If these are data-collection timestamps, some data appear to have been collected **before** the registration was finalised. The manuscript does not disclose this. (Confirm against the OSF registration's actual data-collection window.)

### 4.4 Other minor issues
- **Power analysis error (also in the prereg):** "partial eta-squared of 0.07 … roughly translates to a partial Cohen's f of **0.87**" — mathematically incorrect (ηp² = 0.07 → *f* ≈ 0.27). The same paragraph also gives the correct non-partial *f* ≈ 0.264.
- **Table 6 mislabels** the pooled and written-vs-location tests as `t(8, 666)` and `t(8, 324)`; these are **F**-tests (F(8, 666), F(8, 324)).
- **Original-study *p*-value quoted imprecisely:** F(24, 568) = 1.66 is quoted as "*p* < .01", but the computed *p* ≈ .026 (so "*p* < .03" would be correct).
- **Main effect of Condition** is "*p* < .001" in the text but "*p* = .0002" in Table 6 (inconsistent precision).
- **Figure 5 caption** says the younger group is *n* = 40 ("42 years or less, n = 40"), while the text (and the age-covariate section) says *n* = 38. The caption's per-condition counts sum to 40.
- The interaction is reported as *p* = 1.00, which is unusual but correct given the tiny F.

---

## 5. Manuscript contents & technical checks (metacheck / ChetaMeck)

| Item | Status | Notes |
|---|---|---|
| References | ✅ Met | 31 refs, all cited. ChetaMeck's "9 orphan citations" is a GROBID parsing artifact (mangled author names). |
| Statistical reporting | ⚠️ Address before review | Statcheck flagged 7 "possible errors," most of which are (a) the original study's values being re-quoted (F(24,568)=1.66 "*p* < .01" → actual *p*≈.026) and (b) the sidak-adjusted contrast *p*-values being read as inconsistent by statcheck (e.g. t(648)=−1.094 → unadjusted *p*≈.274, reported .474). The real, fixable issues are the F/t mislabels in Table 6 and the p-value precision inconsistency (see §4.4). |
| Effect size reporting | ✅ Met | Partial η² + 95% CIs for the ANOVAs; Cohen's d + CIs for the contrasts; original effect sizes and CIs tabulated. |
| URL integrity | ✅ Met | All key URLs verified live (HTTP 200). |
| Retractions | ✅ Met | None found. |
| OSF / repository links | ✅ Met | Public, open. |
| Open practices | ✅ Met | Data and code openly available. |

---

## 6. Reproducibility check (ReproAI, live R run)

A full **live R run** of the author's analysis was performed on R 4.6.1 (the required packages emmeans, lme4, effectsize, etc. are installed). The author's pipeline (`final_analyses.R` / `_revisions.R`) was run end-to-end from the **76 raw CSVs** in `ReproAI\R2 Kaicher\exec_check\` (no analysis-logic edits; only the unused `codebookr` load dropped and the plotting blocks skipped). **Every statistic in the manuscript reproduces exactly at printed precision.**

- **Key interaction reproduces exactly:** Condition × Block F(24, 648) = 0.235, *p* = 1.00, ηp² = 0.009. ✅
- **Both main effects reproduce exactly:** Condition F(3, 648) = **6.774** (*p* = .0002, ηp² = 0.03); Block F(8, 648) = **7.341** (ηp² = 0.08). ✅
- **All follow-up analyses reproduce exactly:** the planned sidak contrasts (Auditory vs Written t(648) = 4.247, *d* = 0.459; Location vs No Label t(648) = −1.094, *d* = −0.118), the pooled F(8, 666) = 0.205 and written-vs-location F(8, 324) = 0.276 ANOVAs, the verification correlation *r*(55) = 0.468 and F(2, 54) = 1.105, and every exploratory analysis (block-as-numeric, age covariate F(3, 594) = 8.973, age-bin median split, younger-half t(324) = 3.98). ✅
- **Raw→clean provenance:** re-running `clean_data()` on the 76 raw CSVs regenerates the shipped `all_participants.csv` **byte-for-byte** on the join key (participant, condition, block, alien_stim, correct, trial — 0 mismatches), and the participant→condition mapping and per-participant row counts all match. ✅
- Sample/condition counts verified: 76 participants, 19 per condition, 9 blocks; overall accuracy by condition: No Label .68, Location .658, Written Label .641, Auditory Label .726.

**Note on the earlier Python reimplementation.** The best-effort Python check reported Condition ≈ **8.66** / Block ≈ **8.05**, which differed from the reported 6.774 / 7.341. That was a **standard Type II/III ANOVA vs `emmeans::joint_tests()` nuance** (Python computed a textbook ANOVA; the author uses `joint_tests()`). The live R run confirms the reported 6.774 / 7.341 are **correct** — the earlier Python discrepancy is **superseded**.

**Bottom line:** the primary result (no Condition × Block interaction) and **every** reported statistic are fully supported by the shipped data and reproduced exactly by a live run of the author's own code. The findings are all **statistical-reporting / documentation / model-specification** issues (see §4) — none affects the correctness of the shipped numbers.

---

## 7. What I did NOT check (please treat accordingly)

- The Editorial Board's own **plagiarism** screening (e.g. Grammarly). An automated text-overlap check WAS run (1.8% overlap, green) — see §5.
- **Problematic Paper Screener** run.
- **PubPeer author screening**.
- **Original-study (Lupyan et al., 2007) background numbers** (the Fs, ηp², and CIs quoted in Tables 3 & 5) — taken as given from the original paper, **not** independently recomputed (the `get_original_CIs.R` script reproduces the reported original CIs, but the underlying F-values were not re-derived).
- **ReproCrowd certification bundle** was not produced; the ReproAI reproducibility report is provided instead (see `ReproAI check\REPROAI_REPORT.html`).
- **Figure pixel content** was not regenerated (the figures were validated via their underlying statistics).
- **Data-collection-vs-preregistration timing** — I flagged the 2025-12-01 data files vs the 2025-12-02 registration, but did not confirm the actual collection window from the OSF registration.

---

## 8. Desk-stage signal

**CLEARLY_WITHIN_SCOPE_FOR_REVIEW.** This is a close, transparent, preregistered replication with open data/code and an honest failure-to-replicate conclusion. No desk-reject-level issues.

However, more points need addressing before peer review than is typical:
1. **Preregistration fidelity** — correct the "we did not deviate" claim and document the code deviations (sidak vs tukey; ad-hoc age/gender cleaning; the exploratory analyses; the 9 vs 14 verification-trial discrepancy).
2. **Analysis model** — clarify that the "mixed ANOVA" is an OLS on cell means (no random participant effect), or use a proper mixed-effects model for the primary analysis.
3. **Statistical reporting** — fix the F/t mislabels in Table 6, the p-value precision inconsistency, and the "p < .01" quote of the original F(24,568)=1.66.
4. **Add an AI-use statement** if required.
5. **Minor** — fix the power-analysis *f* = 0.87 error, the Figure 5 *n*=40/38 inconsistency, and confirm the data-collection-vs-registration timing.

Recommend either (a) sending back to the authors for these pre-review revisions, or (b) forwarding to an associate editor with these as the requested pre-review items.
