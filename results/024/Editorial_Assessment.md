# Initial Editorial Assessment — Shinskey (R1)

**Submission:** *Decalage in Infants' Search for a Person Versus an Object in a Delayed Response Task*
**Author:** Dr Jeanne L Shinskey (Department of Psychology, Royal Holloway, University of London)
**Journal:** *Replication Research* (R2)
**Submission ID:** — (to be confirmed in OJS)
**Assessment date:** 2026-11-19
**Assessor:** AI-assisted editorial screen (metacheck remote server + ChetaMeck + plagiarism/text-overlap check + ReproAI reproducibility assessment)

> **Note on the version assessed.** This assessment was re-run against the **tracked-changes DOCX** (`Decalage in Search for Person vs Object unblinded R1.docx`, with changes resolved to their accepted/final state) as the authoritative latest manuscript, rather than the blinded submitted PDF. The DOCX resolves two points from the earlier PDF-based check: it now contains a **Lay Summary** and a **"Social Impact and Responsibility"** section, and it **names the institution** (Royal Holloway, University of London) instead of a placeholder. It also explicitly discloses the study's provenance (2011–2012 undergraduate project), the non-preregistration, and the retrospective power analysis.

> **Two checks, same submission.** Sections 1–8 record the **initial check** of the R1 manuscript (2026-11-19). Section 9 records a **second check** of the author's **pre-review revision** (2026-12-08), which addresses the initial check's points and provides the previously-unavailable SPSS output. §9 also gives a combined resolution table that maps each initial finding to its status after revision.

> **Superseded files.** The badges in `ANNOTATED_manuscript.html` and the ReproAI `risk_register.json` still show the initial check. Where they differ, §9 and `findings.json` are current.

---

## 1. What the manuscript does (desk-stage classification)

- **Proposed article type:** Conceptual replication (LeBel et al. 2018 taxonomy) of a previously published study.
- **One-sentence summary:** The study tests whether the "positive decalage" (a search-persistence advantage for a person over an object) reported by Slaughter and Boh (2001) generalises to an unfamiliar woman vs. a person-sized unfamiliar object; it finds the opposite (negative decalage), which the author interprets via attachment/motivation rather than a general person-permanence advantage.
- **Original study targeted:** Slaughter, V., & Boh, W. (2001). *Decalage in infants' search for mothers versus toys demonstrated with a delayed response task*. Infancy, 2(3), 405–413. doi:10.1207/S15327078IN0203_8.
- **Fit with R2 scope:** BORDERLINE_SCOPE_OR_TRANSPARENCY. It is a genuine conceptual replication and is transparently reported, but the participant-level data and analysis code are **not available** and the study was **not preregistered**, so the results cannot be independently verified. This is a central concern for a reproducibility-focused journal.

---

## 2. Administrative completeness (OJS)

| Item | Status | Notes |
|---|---|---|
| Ethical approval | ✅ Met | Approved by the Department of Psychology Ethics Committee at Royal Holloway, University of London and conformed to the Declaration of Helsinki; informed consent obtained. Now stated explicitly in the manuscript (Participants section) — the institution is named (no longer a "XXXX" placeholder). Metacheck ethics check: green. Cover letter notes the original 2011 approval email is no longer available (application retained). |
| Author contributions (CRediT) | ⚠️ BEFORE | Only in the cover letter (single author; "order of authorship is not applicable"). No CRediT/contribution statement in the manuscript body. Add to the manuscript. |
| Conflicts of interest | ⚠️ BEFORE | Only in the cover letter ("The author declares no conflicts of interest"). No COI statement in the manuscript (ChetaMeck flagged correctly). Add to the manuscript. |
| Funding transparency | ⚠️ BEFORE | Only in the cover letter ("unfunded undergraduate research project"). No funding statement in the manuscript (ChetaMeck flagged correctly). Add to the manuscript. |
| AI use statement | ⚠️ BEFORE | Only in the cover letter (ChatGPT GPT-6 used for manuscript revision and to generate Figure 1; appropriately qualified). No AI-use statement in the manuscript. Add to the manuscript. |

## 3. Study registration & reproducibility

| Item | Status | Notes |
|---|---|---|
| Study registration | ✅ Met (transparent) | Not preregistered (data collected 2011–2012, before preregistration became established). Clearly disclosed. No preregistration link (correctly, none exists). |
| Study protocol | ✅ Met | Design, stimuli (curtained tables, 67×67×63 cm teddy bear, female assistant), procedure (practice + test trials, delay escalation 3→5→8→10 s) and scoring are described in detail. |
| Analysis plan | ✅ Met (not preregistered) | Analyses enumerated: non-parametric delay comparisons, failure-type McNemar tests, AQS correlation matrix (Table 2), Fisher's exact direction comparison. No prospective plan. |
| Materials transparency | ✅ Met | Materials described; the adapted 31-item AQS questionnaire is provided in full in the Appendix (themes + reverse-scored items). |
| Data transparency | ⚠️ BEFORE (key) | **Participant-level data are NOT available** — parental consent for public data sharing was not obtained. The author is transparent (in the cover letter; the manuscript body has no data-availability statement), but the results cannot be independently verified. This is the central limitation for R2. |
| Analytic code transparency | ⚠️ BEFORE (key) | **No analysis code** (all analyses in SPSS). Cannot be independently checked. |
| Data repository standards | ➖ N/A | No data/code repository exists (data not shared, no code). No OSF/Dataverse/Zenodo deposit. |

## 4. Manuscript contents & technical checks (metacheck / ChetaMeck)

| Item | Status | Notes |
|---|---|---|
| References | ✅ Met (formatting) | 40 references; all DOIs verified against CrossRef and correct. Minor: 8 have a malformed DOI prefix (`https://doi.org/https://doi.org/...` for 7; Diamond 1985 has `https://doi.org/DOI: 10.2307/1130099`). ChetaMeck "30 not cited / 12 orphan" is a GROBID parsing artifact. |
| Statistical reporting | ⚠️ BEFORE | **Table 2 correlation p-values appear one-tailed** (each ≈ half the two-tailed value, df = 20; e.g. Sociability r = .31 reported as p = .080, two-tailed p = .160), though the Table 2 note states "two-tailed". Direction not stated. Other reported statistics are internally consistent (Wilcoxon Z = 2.34 → p = .019, r = .55; McNemar person exact p = .004, φ = .59; Fisher's exact p < .001, OR = 33.8). StatCheck: no t/F tests (non-parametric). |
| Effect size reporting | ✅ Met | r = .55, φ = .59, r ≈ .79 (original study), correlation coefficients. Means/SDs plus medians/IQRs (added per reviewer feedback). |
| URL integrity | ⚠️ BEFORE | **Preprint DOI in the cover letter (10.5281/zenodo.24321381) does not resolve (HTTP 404); no matching Zenodo record.** Manuscript body contains no URLs. Reference DOIs resolve. |
| Retractions | ✅ Met | None found (no retraction warnings). |
| OSF / repository links | ➖ N/A | No OSF or data/code repository links. |
| Supplementary materials | ✅ Met | Appendix provides the full adapted AQS questionnaire. No data/code supplement (none available). Figures 1–2 in text. |
| Manuscript text quality | ⚠️ BEFORE | A duplicated/misplaced citation block opens the Participants section (stray "(Bell, 1970; … Slaughter & Boh, 2001)" before "Twenty-four 1-year-old infants…"), and the demographics sentence reads "The sample was73% White-British" (missing space) and "At least one parent with a university degree in 64% of families" (ungrammatical). |

## 5. Supplementary materials & publication transparency

| Item | Status | Notes |
|---|---|---|
| Open access (preprint) | ⚠️ BEFORE | Cover letter cites a Zenodo preprint (10.5281/zenodo.24321381) that does not resolve. Submitted to the open-access R2 journal (CC BY 4.0 on acceptance). |
| Peer review transparency | ➖ N/A | Review-report publication decided at outcome. (Prior Infancy reviews could not be read — `Infancy reviews.pdf` is 0 bytes.) |
| Plagiarism check | ✅ Met (0.0%) | Automated text-overlap check: 0.0% overlap across 0 sources; effectively no plagiarised passages (green). Editorial Board's own Grammarly screening not run. |
| Social impact & responsibility | ✅ Met | The manuscript now includes a "Social Impact and Responsibility" section and a Lay Summary, consistent with the cover-letter statement. |
| Problematic Paper Screener | ➖ NOT CHECKED | Not run (no tool access). |
| PubPeer author screening | ➖ NOT CHECKED | Not performed. No PubPeer comments on cited refs. |

## 6. AI-led reproducibility assessment (ReproAI / ReproCrowd)

The **ReproAI** assessment was performed against the submitted package (`ReproAI\R2 Shinskey`, engine opencode/DeepSeek-V4-Flash, rules REPRO_STANDARDS.md, audit 2026-11-19), re-run on the tracked-changes DOCX. Full report: `ReproAI check/REPROAI_REPORT.html` in this folder.

**Bottom line:** **NOT independently reproducible.** No participant-level data (parental consent for public data sharing was not obtained) and no analysis code (SPSS), so the study's central results cannot be recomputed. **0 P0 / 2 P1 / 2 P2 / 3 P3.**

Findings:
- **P1** SHK-001: no participant-level data — results cannot be independently reproduced.
- **P1** SHK-002: no analysis code — analytic reproducibility cannot be verified.
- **P2** SHK-003: Table 2 correlation p-values appear **one-tailed** (each ≈ half the two-tailed value), despite the Table 2 note stating "two-tailed"; affects the "marginally significant" framing of r = .31, p = .080.
- **P2** SHK-004: power analysis is retrospective (disclosed) and incomplete (no alpha level, no effect-size metric).
- **P3** SHK-005: preprint DOI 10.5281/zenodo.24321381 broken (404) — cited in the cover letter only.
- **P3** SHK-006: 8 reference DOIs have a malformed DOI prefix.
- **P3** SHK-008: misplaced/duplicated citation block at the start of the Participants section (plus minor "was73%" copy-edit).
- ~~P3 SHK-007~~ (no longer applies): the manuscript now includes the "Social Impact & Responsibility" section and the Lay Summary.

**Verified (static):** internal consistency of every reported statistic (Wilcoxon, McNemar, Fisher's exact, sign test, effect sizes); correctness of all 40 reference DOIs against CrossRef; replication classification and the comparison with the original study.

> Note: the ReproCrowd certification bundle (myst.yml / pixi / Snakefile / notebooks / certificate) was **NOT** produced. The ReproAI report above is provided instead of a ReproCrowd certificate. No data/code package was available to certify.

---

## 7. What I did NOT check (please treat accordingly)

- The Editorial Board's **plagiarism** screening (e.g. Grammarly). An automated text-overlap check WAS run (0.0% overlap) — see section 5.
- **Problematic Paper Screener** run.
- **PubPeer author screening**.
- **The actual data and code** — neither is available. No independent re-analysis of the reported results was possible; only the internal consistency of the reported statistics was verified.
- **The original study's (Slaughter & Boh, 2001) individual-level data** — not available; the Fisher's exact direction comparison was checked as a 2×2 table on the reported counts only.
- **The Infancy reviews** — `Infancy reviews.pdf` is 0 bytes (empty/corrupt), so the prior-review context was not available.
- **The manuscript's reported means/SDs and the AQS correlations** — these cannot be recomputed without the participant-level data (only the internal consistency of the p-values was checked).

---

## 8. Desk-stage signal

**BORDERLINE_SCOPE_OR_TRANSPARENCY.**

The submission is a genuine, well-reasoned conceptual replication that is within R2's remit, and the author is transparent about the provenance (an undergraduate project from 2011–2012, retrospectively framed as a replication), the retrospective power analysis, the non-preregistration, and the AI-use. The DOCX version resolves the earlier completeness concerns (Lay Summary, Social Impact & Responsibility section, named institution) but introduces a minor manuscript-quality issue (a stray/misplaced citation block in the Participants section). However, the **participant-level data and analysis code are not available**, so the results cannot be independently verified — a central concern for a reproducibility-focused journal.

Recommended path: **Option A (send back to the author)** to address the addressable points (add the declaration sections to the manuscript, fix/correct the preprint DOI, clarify the one-tailed correlation p-values, complete the power-analysis reporting, fix the reference DOI formatting, and remove the stray citation block / copy-edit the demographics line). In parallel, the handling editor should weigh whether the no-data/no-code constraint is acceptable for R2 given that the results cannot be independently verified; if it is, proceed to review with the data-unavailability limitation as explicit reviewer context. If the journal requires verifiable data/code for replications, this would be a desk-reject candidate.

---

## 9. Pre-Review Revision re-check (2026-12-08)

> **Second check of the same submission (024).** The author resubmitted a revised manuscript with tracked changes, a response-to-editor cover letter, a complete SPSS output (`.spv`, with syntax), a retrospective G\*Power protocol, and supplementary materials (Tables S1–S2). This section records the re-check and combines it with the initial check (§1–§8, dated 2026-11-19).

### 9.1 What was provided / changed

The author addressed essentially all addressable points from the initial check and went further:

- **Declaration sections** added to the manuscript (between the SIR statement and the References): *Funding and Conflicts of Interest*, *Data, Materials and Code Availability*, *Use of Artificial Intelligence*, and *Social Impact and Responsibility*.
- **One-tailed vs. two-tailed correlation p-values** corrected. The author explains the discrepancy: the text had retained the original *one-tailed* p-values, while Table 2 (added for the reviewers) used *two-tailed* values. The text was updated so all AQS correlations are now reported **two-tailed** (see §9.2).
- **Preprint DOI** corrected to `10.5281/zenodo.24848860`. This resolves (DataCite confirms a valid, findable record — v2 of `10.5281/zenodo.24848859`, CC BY 4.0, issued 2026-12-05) and replaces the broken DOI flagged in the initial check.
- **Reference DOI formatting** fixed (no more doubled `https://doi.org/` prefixes or `DOI:` prefixes).
- **Stray citation block** at the start of the Participants section removed; the section now begins "Twenty-four 1-year-old infants were recruited…".
- **Copy-editing**: the demographics line was rewritten ("The sample was 73% White-British…"); the `was73%` typo is gone.
- **Power analysis** fully reported: a complete retrospective G\*Power protocol is supplied (see §9.4).
- **Data correction**: the author re-examined the AQS-derived scoring and found a reverse-scoring issue in 3 of 31 items (1 in Proximity/Balance, 2 in Sociability). The analyses were re-run; this changed the Sociability correlations (the author notes the Sociability–person-search correlation became much smaller). This is disclosed transparently.

### 9.2 Reproducibility: the SPSS output (previously could not be assessed)

The initial check could not assess reproducibility because no analysis code was available. The author has now supplied `SPSS output with syntax.spv` (a binary SPSS Viewer file, 157 KB) containing the **full syntax and output** for all analyses, in the order they appear in the Results.

The SPSS syntax confirms the analyses used and the reporting choices:

- `EXAMINE …` (descriptives, percentiles, normality) for the delay variables.
- `NPAR TESTS /WILCOXON=PersHidDelFail WITH ObjHidDelFail (PAIRED)` — the primary within-participant comparison (matches the reported Wilcoxon Z = 2.34, p = .019, two-tailed, r = .55; the raw Z = -2.342 is present in the output binary).
- `CROSSTABS /TABLES=Study BY Direction /STATISTICS=CHISQ RISK /METHOD=EXACT` — the Fisher's exact comparison with Slaughter & Boh.
- Two `CROSSTABS … /STATISTICS=MCNEMAR /METHOD=EXACT` — the failure-type analyses (no-search vs. incorrect search).
- Two `NPAR TESTS /M-W= … BY Order(1 2)` — the condition-order checks.
- Six `RELIABILITY /MODEL=ALPHA` blocks — full 31-item alpha plus the five AQS themes (Proximity/Balance, Differential Response to Parent, Positive Affect, Sociability, Endurance).
- `NONPAR CORR /VARIABLES=QProxM QDiffM QAffM QSocM QEndM ObjHidDelFail PersHidDelFail /PRINT=SPEARMAN TWOTAIL NOSIG FULL /MISSING=PAIRWISE` — Table 2 correlations, **Spearman's rho, two-tailed**.
- `DESCRIPTIVES` for the AQS subscale means/SDs.

**Resolution of the initial check's "one-tailed" concern:** the SPSS output uses `…SPEARMAN TWOTAIL` and the Table 2 note states "ρ = Spearman's rho … two-tailed." The correlations are Spearman, computed two-tailed. This matches the author's correction and resolves the flagged inconsistency. (Note: the initial check had inferred Pearson's r from the manuscript; the actual statistic is Spearman's rho, which is appropriate for the non-normal delay data.)

**Data-level reproducibility.** The SPSS output references the raw data only by **local paths** (not shared), e.g.:
- `C:\Users\urjt156\…\PersonPerm Search + Q-set data.sav`
- `C:\Users\urjt156\…\PersonPerm data for Fisher's exact test.sav`
- `C:\Users\Jeanne\…\PersonPerm Search + Q-set data corrected 2026-12-05.sav`

The participant-level data are still not available (parental consent for public sharing was not obtained, per the cover letter). The **analysis code (syntax) and the results are now available**, so output-level reproducibility is checkable, but **full independent recomputation from the raw data remains impossible**. This is the central remaining limitation.

**Verification against the exported output.** The full output was exported to HTML (`AUSGABE.htm`) and reviewed against the manuscript's reported values. The reported statistics are confirmed:

- **Wilcoxon signed-rank:** Z = −2.342, asymptotic two-tailed p = .019, N = 22; ranks 13 object-longer / 5 person-longer / 4 ties. Reported r = .55 matches Z/√18 = .552 (the number of non-tied pairs); Z/√22 = .50, so the manuscript should state which N it used.
- **Descriptives (delay):** Object M = 11.41 (SD = 18.270, Mdn = 4.00, Q1 = .00, Q3 = 8.50); Person M = 2.77 (SD = 4.800, Mdn = .00, Q1 = .00, Q3 = 3.50). Confirmed, including the quartiles.
- **Fisher's exact (Study × Direction):** exact two-sided p < .001; OR = 33.8 (95% CI [3.46, 330.62]); counts 13/1 (Slaughter & Boh) vs 5/13 (present). Confirmed.
- **McNemar:** Object exact p = 1.000; Person exact p = .004. Confirmed. (Both reduce to a binomial sign test on 11/22 and 4/22.)
- **Cronbach's alphas:** full 31-item .65, Proximity .30, Differential Response .50, Positive Affect .62, Sociability .62, Endurance −.41. Confirmed.
- **Two-tailed:** the syntax uses `TWOTAIL`, the table rows are labelled "Sig. (2-tailed)", and the footnote reads "Correlation is significant at the 0.01 level (2-tailed)."

**Three errors in Table 2.** Cross-checking Table 2 against the SPSS correlation matrix reveals three discrepancies (the delay results are unaffected; none changes the conclusion that no AQS–delay correlation is significant):

| Table 2 cell | Manuscript | SPSS (ρ, p) | Issue |
|---|---|---|---|
| Person delay × Sociability | .626 | .263, p = .238 | **Transcription error** — .626 is neither the coefficient nor a p-value; should read .26. |
| Positive Affect × Proximity | .62\*\* | −.618\*\*, p = .002 | **Wrong sign** — the *only* negative significant correlation (a large negative association between two AQS themes). |
| Endurance × Proximity | .18 | −.180, p = .435 | **Wrong sign.** |

The remaining Table 2 correlations match SPSS to two decimals (e.g. Person delay × Proximity = −.22 [SPSS −.215]; Sociability × Object delay = −.23 [SPSS −.225]). The three significant correlations are all among the AQS themes themselves (Proximity × Positive Affect −.618; Differential Response × Sociability .685; Positive Affect × Sociability .548) — the AQS–search correlations are all non-significant, consistent with the text.

**Data-file inconsistency.** The Nov-26 analyses (Explore, Wilcoxon, Fisher, McNemar, Mann-Whitney) use the uncorrected `PersonPerm Search + Q-set data.sav`, while the Dec-5 analyses (all Reliability runs, NONPAR CORR, DESCRIPTIVES) use the corrected `…data corrected 2026-12-05.sav`. The reverse-scoring correction concerned only the AQS-derived items, so the search-performance variables are unaffected; the delay results and the AQS results were nevertheless computed on different data files, and the SPSS output does not demonstrate that the corrected file would reproduce the same delay results.

**Other caveats.**
- Missing data: one participant is missing QEndM (N = 21 for every Endurance correlation, as the note states); two participants are missing data on the full / Proximity / Sociability scales, so the full-scale alpha (N = 20) is not based on all 22 infants. The Table 2 note mentions only the Endurance missingness.
- Endurance α = −.41 reflects a negative inter-item correlation (−.204) on a 2-item scale (SPSS flags that this violates reliability-model assumptions). The manuscript notes the negative alpha but not its cause.
- Proximity α = .30 is below any conventional threshold; four of the six alphas are low, so the author's caution about the null AQS correlations is warranted.
- The delay variables are heavily tied (11–13 infants at 0 s), so the Mann-Whitney exact p-values are "not corrected for ties" (the asymptotic Spearman p-values are tie-corrected).

### 9.3 Combined resolution table (Check 1 → Check 2)

| Initial-check finding (2026-11-19) | Status after revision (2026-12-08) |
|---|---|
| 1. Declaration sections (funding, COI, data availability, AI-use, CRediT) missing from the manuscript | **Resolved** for funding / COI / data availability / AI-use (added to the manuscript). CRediT / author-contribution statement still absent (single author; cover letter states "order of authorship is not applicable"). |
| 2. Preprint DOI `10.5281/zenodo.24321381` broken | **Resolved** — corrected to `10.5281/zenodo.24848860` (valid, findable; v2; CC BY 4.0; 2026-12-05). Caveat: the record is registered as a *Preprint*, and its metadata does not list the SPSS output/code files, so the "Open Code" badge claim needs verification. |
| 3. Table 2 correlation p-values appear one-tailed | **Resolved** — text corrected to two-tailed; SPSS `SPEARMAN TWOTAIL`; Table 2 note "ρ = Spearman's rho … two-tailed." |
| 4. Power analysis retrospective; no alpha level or effect-size metric | **Resolved** — full G\*Power protocol supplied (see §9.4). Still retrospective (disclosed). |
| 5. Reference DOI formatting (malformed prefixes) | **Resolved** — no doubled `https://doi.org/` or `DOI:` prefixes remain. |
| 6. Stray citation block at Participants start | **Resolved** — removed. |
| 7. Minor copy-editing (`was73%`, grammar) | **Resolved** — corrected. |
| 8. `Infancy reviews.pdf` was 0 bytes (prior reviews unreadable) | **Partially addressed** — the prior-review PDF is still 0 bytes, but the author's point-by-point response to the Infancy reviewers is now included in the cover letter (Part 3). |

### 9.4 Power analysis (G\*Power protocol)

The protocol is a **retrospective** (post-hoc) analysis, as disclosed. It reports:

- **Primary within-participant comparison** (approximated as a repeated-measures ANOVA, within factors, 2 measurements, N = 22, α = .05, f = 0.35): achieved power ≈ 0.88 at a rep-measures correlation of .5 (0.75 at r = .3; 0.98 at r = .7). Critical F(1, 21) = 4.325.
- **Correlational analyses** (exact bivariate-normal model, two-tailed, α = .05, power = .80, N = 22 / 21): minimum detectable |r| ≈ **0.556** (N = 22; 0.567 at N = 21).

This is an appropriate transparency addition: it makes explicit that the study was powered to detect only large correlations (|r| ≥ ~.56), so the null AQS–search correlations must be read as underpowered. The author acknowledges this and the variable internal consistency of the AQS themes.

### 9.5 Remaining items

- **Participant-level data still not available** (consent not obtained). Output/code-level reproducibility is now possible; data-level recomputation is not. The editor must decide whether this is acceptable for R2 (see §9.6).
- **Table 2 contains three correlation errors** (see §9.2): Person delay × Sociability is shown as `.626` but should be `.263` (transcription); Positive Affect × Proximity is shown as `.62**` but should be `−.618**` (wrong sign); Endurance × Proximity is shown as `.18` but should be `−.180` (wrong sign). The author should correct these. The negative significant correlation between the Proximity and Positive Affect themes (−.618) also changes the picture of the AQS theme intercorrelations and should be reflected in the text.
- **Wilcoxon effect-size r** — the reported r = .55 uses N = 18 (non-tied pairs); Z/√22 = .50. State which N was used.
- **Table 2 note** — should mention the two infants dropped from the full-scale / Proximity / Sociability alphas, and explain the negative Endurance alpha (a 2-item scale with a negative inter-item correlation).
- **"Open Code" badge** — verify the SPSS output/syntax is actually downloadable from the Zenodo record `10.5281/zenodo.24848860` (the record is registered as a Preprint).
- **CRediT / author-contribution statement** — still not in the manuscript (single author).
- **Data files** — confirm the corrected `.sav` was used consistently for the AQS analyses (the delay analyses used the uncorrected file).

### 9.6 Desk-stage signal (revisited)

The signal remains **BORDERLINE_SCOPE_OR_TRANSPARENCY**, but the balance has improved. The author has resolved all the addressable transparency issues (declarations, one-tailed p-values, preprint DOI, references, stray text, copy-editing) and supplied the analysis code (SPSS syntax) and output. The remaining limitation is the **unavailable participant-level data**, which is a consent constraint rather than a transparency failure. Whether this is acceptable for a reproducibility-focused journal is now the key editor decision: proceed to review with the data-unavailability limitation as explicit reviewer context, or treat the no-data constraint as disqualifying for replication verification.

### 9.7 Revision files provided

The author's revision materials are in the `Pre-Review Revision/` subfolder:

- [SPSS output (HTML export)](Pre-Review%20Revision/AUSGABE.htm) — the complete SPSS output, incl. syntax.
- [SPSS output (.spv)](Pre-Review%20Revision/SPSS%20output%20with%20syntax.spv) — the SPSS Viewer file (requires SPSS).
- [Manuscript with changes tracked (.docx)](Pre-Review%20Revision/Manuscript%20with%20changes%20tracked.docx)
- [G\*Power protocol (.rtf)](Pre-Review%20Revision/GPower%20protocol.rtf)
- [Supplementary materials (.docx)](Pre-Review%20Revision/Supplementary%20Materials.docx)

### 9.8 Synthetic dataset (pipeline verification without raw data)

Because participant-level data cannot be shared (parental consent was not obtained in 2011–2012), a reproducible **synthetic dataset** (22 rows, 31 AQS items; fixed NumPy seed `20241208`) was constructed solely from the published and SPSS summary statistics so the author, editors, and reviewers can run the SPSS and R analysis pipelines end-to-end without exposing any real participant data.

- **Verification status:** Reproduces all 201 non-Spearman primary SPSS targets to exact printed precision (**63/63** behavioural, descriptive, normality, Wilcoxon, McNemar, Mann–Whitney, and Fisher targets; **20/20** theme means/SDs; **86/86** item-level means/SDs across *N* = 20, 21, 22; **32/32** reliability statistics including all 6 Cronbach's alphas, all 6 standardized alphas, scale means, scale variances, and Endurance *r* = −.204). All 21 Table 2 Spearman pairs match the verified SPSS matrix in `AUSGABE.htm` within |Δρ| ≤ 0.0064 (mean |Δρ| = 0.0024).
- **Important label:** Contains zero real participant data and provides no independent empirical information beyond the summary statistics used to generate it; awaiting author confirmation/approval before any public companion sharing.

Files in `Synthetic data/`:

- [Synthetic dataset — generation & verification](Synthetic%20data/SYNTHETIC_DATA_GENERATION.html)
- [Synthetic dataset (CSV)](Synthetic%20data/synthetic_data.csv)
- [Synthetic data — R analysis & verification script](Synthetic%20data/synthetic_data.R)
- [Synthetic data — SPSS syntax](Synthetic%20data/synthetic_data_spss.sps)
- [Synthetic data — generator (Python)](Synthetic%20data/generate_synthetic.py)
- [Synthetic data — verification script](Synthetic%20data/verify_synthetic.py)
- [Synthetic data — target statistics](Synthetic%20data/synthetic_targets.py)
