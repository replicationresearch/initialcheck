# Initial Editorial Assessment — Klünter et al. (R2)

**Submission:** *Testing the reproducibility and robustness of "Cognitive causes of 'like me' race and gender biases in human language production"*
**Authors:** Marie Klünter, Rose Hörsting, Luca Leppert, Gina Reinhard & Elen Le Foll
**Journal:** *Replication Research* (R2)
**Submission ID:** — (to be confirmed in OJS)
**Proposed article type:** Computational reproduction + robustness checks (empirical)
**Assessment date:** 2026-11-26
**Assessor:** AI-assisted editorial screen (metacheck remote server + ChetaMeck + plagiarism/text-overlap check) and a live ReproAI reproducibility run (R 4.6.1).

> **Unresolved discrepancy.** This assessment, `findings.json` and the annotated manuscript disagree on two checklist rows: Author contributions (CRediT) and URL integrity. The handling editor should confirm these before relying on either.

> **Version assessed.** The blinded submitted PDF `R2_like_me_biases_1Sub.pdf` (26 pp.), plus the cover letter (`Cover Letter.docx`). The full reproduction report is Klünter et al. (2026), DOI 10.5281/zenodo.24470095. The original article under test is Brough et al. (2024), *Nature Human Behaviour* 8(9):1706–1715.

---

## 1. What the manuscript does (desk-stage classification)

- **Proposed article type:** Computational reproduction + robustness-check report of an already-published empirical study.
- **One-sentence summary:** The authors re-run the original raw data and R scripts of Brough et al. (2024) to test whether the reported "like me" race/gender bias effects are computationally reproducible, then probe their robustness (preregistered models for Studies 2 and 3, exclusion of two gender-neutral Chinese names in Study 4, ordered-factor coding of the me-likeness predictor, a stricter 6-s response-time cut-off).
- **Is it an empirical study?** **Yes — an empirical, computational reproduction.** It collects **no new data**, but it analyses real participant-level data (the original authors' shared data) and reports inferential statistics, models and robustness checks. Unlike a perspective, the standard reproducibility / data / code / preregistration checks **do apply** (and were run).
- **Fit with R2 scope:** **CLEARLY_WITHIN_SCOPE_FOR_REVIEW.** A transparent, well-executed computational reproduction of a high-impact *Nature Human Behaviour* article, with openly available data and code, is squarely within a replication-focused journal's remit. The headline result reproduces exactly. There are no desk-level scope or transparency blockers; the only pre-review point is a minor reporting error in one table (Table 5's N).

---

## 2. Administrative completeness (OJS)

| Item | Status | Notes |
|---|---|---|
| Ethical approval | ⚠️ BEFORE | **No explicit ethics statement.** The manuscript analyses existing (published) data and states it "did not collect new data", but does not state the ethics status. Metacheck (server) flagged that the paper "appeared to report data about people or animals that need an ethics statement, and lacked one." Add a brief statement that no new data were collected and this is a secondary analysis of the original authors' (approved) data, or that ethics approval was not required for this re-analysis. |
| Author contributions (CRediT) | ⚠️ BEFORE | A "Contribution Statement" is present and uses CRediT role terms, but it is a **single grouped sentence** rather than a formal per-author CRediT (Contributor Role Taxonomy) statement. Convert it to a formal CRediT statement listing each author's role(s) (a narrative statement may remain as a complement). |
| Conflicts of interest | ✅ Met | "The author(s) declare no conflict of interest associated with the publication of this manuscript." |
| Funding transparency | ✅ Met | "This study was partly funded by the German Science Foundation (DFG) via the the CRC 1252 'Prominence in Language'." |
| AI use statement | ✅ Met | "AI disclosure": GR/LL used ChatGPT (R code errors) and DeepL Write (wording); RH used Claude Opus 5.5 (grammar/refinement); all outputs critically reviewed; the remaining two authors used no AI. |

## 3. Study registration & reproducibility

The **reproduction itself is not preregistered** — the authors state this explicitly (Section 4.1: "we did not preregister our robustness checks"). This is transparent and is a known limitation, not a desk blocker.

The **original** Brough et al. study was **partly preregistered** (all links verified, HTTP 200):
- Study 1 — `osf.io/bfhrn` (06 Jun 2019)
- Study 2 — `osf.io/t928m` (10 Feb 2020)
- Study 3 (passives) — `osf.io/drb6f` (registered 2021-10-11; confirmed via OSF API)
- Agency, transitive — `osf.io/zp5d4` (10 Dec 2020)
- Agency, conjoined — `osf.io/rh9sd` (23 Nov 2020)
- Agency passive + Empathy — `aspredicted.org/7698v` (21 Nov 2023)
- Memory-naming secondary analysis — `aspredicted.org/jf9cn` (17 Nov 2023)
- Study 4 (Chinese) — **not** preregistered, and reported as such.

**Data and code availability (excellent):** original raw + processed data and R scripts on OSF (`osf.io/87vew`); the reproduction's data, scripts, Quarto documents, rendered HTML, the original paper and the reproduction report (v1/v2) on GitHub (`github.com/mariekluenter/like_me_study_reproduction`); the full reproduction report and the manuscript preprint on Zenodo. ChetaMeck's open_practices green flag ("Data are openly available") is correct here.

## 4. Manuscript contents & technical checks (metacheck / ChetaMeck)

| Item | Status | Notes |
|---|---|---|
| References | ✅ Met | 10 references, all verified against CrossRef / DOI resolution (Andringa & Godfroid 2020; Axt et al. 2025; Brough et al. 2024; Halpern 2026; Hausladen et al. 2025; Henrich et al. 2010; Hermann et al. 2025; Klünter et al. 2026 self-citation; Röseler et al. 2025; Ushey & Wickham 2023). ChetaMeck ref_consistency "red" (10 refs / 10 cited / 18 orphan) and ref_accuracy "yellow" are **GROBID parsing artifacts** — all 10 verified correct by hand. |
| Statistical reporting | ✅ Met (with a minor N error) | The reproduced statistics are internally consistent and match the live ReproAI re-run (memory task N = 22482, β = 0.020656 (0.004641), t(642) = 4.451, p = 1.008e-05; robustness β = 0.017077 (0.003973), t(613) = 4.298; Study 3 prereg models reproduce Table 3). ChetaMeck stat_check "red" (1 possible t/F error) is a **rounding artefact** (body text "t(642) = 4.5" vs Table 5 "t(642) = 4.451"); stat_p_exact "red" (1 imprecise p of 8) is a **false positive** — the flagged "p < .05" is a quotation of the original preregistration's inference criterion; stat_p_nonsig "yellow" (3 non-sig p) are the Study 3 race-model p-values (0.096/0.086/0.085), interpreted appropriately. **One genuine issue:** Table 5's robustness N = 12311 vs the shipped/actual N = 20674. |
| Effect size reporting | ✅ Met | β coefficients with SEs, marginal/conditional R², mean response times and the ms differences between conditions (Table 5) are all reported. ChetaMeck stat_effect_size "red" is a **false positive** (the tool did not parse the β/ms values, which ARE reported). |
| URL integrity | ✅ Met | All 19 URLs verified live (HTTP 200): OSF, the 7 preregistrations, GitHub, two Zenodo DOIs, Springer peer-review files, original article DOI. Minor: the cover letter cites `10.5281/zenodo.24470095` as "our preprint" (this is the full reproduction report) while the manuscript note cites `10.5281/zenodo.24526241` (the manuscript preprint); both resolve. |
| Retractions | ✅ Met | None found (no retraction warnings). |
| OSF / repository links | ✅ Met | OSF `87vew`, GitHub `mariekluenter/like_me_study_reproduction`, Zenodo ×2 — all resolve. |
| Supplementary materials | ✅ Met | Full reproduction report (Klünter et al. 2026), reproduction Quarto docs + rendered HTML, R/package version list and system info, reproduced datasets. |
| Manuscript text quality | ⚠️ BEFORE (minor) | Well-structured, thorough and transparent. **One genuine reporting error:** Table 5 reports N = 12311 for the memory robustness check, but the shipped reproduction output and a clean re-run both give N = 20674 (~92% of the 22482 original, consistent with the stated "91%"); β/SE/t/df/p/R² are identical, so only the reported N is wrong. Minor precision: body text "t(642) = 4.5, p < 0.001" vs Table 5 "t(642) = 4.451, p = 0.0000101"; Table 5 robustness "p = 0.00002" (one significant figure). Also the stated "91% of the trials analysed by authors" is inconsistent with the reported N = 12311 (~55%). |

## 5. Supplementary materials & publication transparency

| Item | Status | Notes |
|---|---|---|
| Open access (preprint) | ✅ Met | Manuscript preprint at `https://doi.org/10.5281/zenodo.24526241`; full reproduction report at `10.5281/zenodo.24470095`. Submitted to the open-access R2 journal (CC BY on acceptance). |
| Peer review transparency | ➖ N/A | Review-report publication decided at the editorial outcome. |
| Plagiarism check | ✅ Met (0.0%) | Automated text-overlap check: **0.0% overlap** across 1 source(s); 0.0% from sources not in the reference list; 120 phrases searched. No plagiarised passages (green). Editorial Board's own Grammarly screening not run. |
| Social impact & responsibility | ✅ Met | "Social Impact & Responsibility" section present, mindful of the historical misuse of race/gender findings, clarifying the reproduction confirms statistical robustness but not real-world impact, and noting the small samples limit generalisability. |
| Problematic Paper Screener | ➖ NOT CHECKED | Not run (no tool access). |
| PubPeer author screening | ➖ NOT CHECKED | Not performed. No PubPeer comments on cited refs. |

## 6. Submission-guideline compliance

The submission was checked against the R2 Submission Preparation Checklist and Author Guidelines. Most items are met; the points below are the ones to raise with the authors (see also the numbered "Before peer review" list in `findings.json`, mirrored in the author e-mail Option A).

| Guideline item | Status | Notes |
|---|---|---|
| Preprint on a non-commercial repository with DOI | ✅ Met | Manuscript preprint at Zenodo (`10.5281/zenodo.24526241`); full reproduction report at `10.5281/zenodo.24470095`. |
| Cover letter: preprint DOI | ⚠️ BEFORE | The cover letter cites `10.5281/zenodo.24470095` (the full reproduction report) as "our preprint"; the manuscript preprint is `10.5281/zenodo.24526241`. Cite the manuscript preprint DOI. |
| Cover letter: ≥2 reviewer suggestions | ✅ Met | Jessica Brough (original corresponding author); plus Ana Rita Sá Leite, Isabel Fraga Carou, Montserrat Comesaña. |
| Cover letter: list of applied-for badges | ⚠️ BEFORE | Mentions only "open data and open code" badges. The authors may also qualify for Open Materials, Code works and Reproductions (same data); the Preregistered badge does not apply (not preregistered). |
| Cover letter: reference to reporting guideline(s) | ⚠️ BEFORE | Not referenced. The manuscript says its structure is based on the Röseler et al. (2025) / FORRT reproduction-report template; reference this in the cover letter. |
| Cover letter: optional results-blind review request (reproductions only) | ➖ Optional | Not requested; offer it (this is a reproduction study). |
| Preregistration link / non-preregistration statement | ✅ Met | Reproduction not preregistered; the manuscript discloses this explicitly (Section 4.1). Original preregistrations linked. |
| Deviations from preregistration disclosed & discussed | ✅ Met | The authors extensively map and discuss the original study's preregistration deviations (Studies 2 & 3, rating studies, omnibus analyses). |
| Data, materials, code openly available & linked | ✅ Met | OSF + GitHub + Zenodo, linked in the manuscript. (Part of the original raw data for Studies 1–3 is unavailable — the original authors report a computer failure; the reproduction authors note this.) |
| Reproducibility instructions + link | ⚠️ BEFORE | The manuscript links the GitHub repo and the reproduction report, but there is no explicit link to simple reproduction instructions (e.g. a README/instructions page). Add one. |
| Not under review elsewhere / CC BY 4.0 / MIT code / CC-BY or CC-0 data / copyright retained | ➖ OJS | Standard submission declaration (completed in the submission system, not in the manuscript). |
| Authors agree with content, author order, CRediT, R2 policies | ➖ OJS | Standard submission declaration. |
| 'Social Impact & Responsibility' subsection | ✅ Met | Present. (No lay summary — optional.) |
| COI and funding statements | ✅ Met | Both present. |
| Ethics statement (if applicable) | ⚠️ BEFORE | No explicit statement. No new data were collected (secondary analysis of existing data); add a brief statement that no new data were collected / ethics approval not required for the re-analysis. |
| Legal right to publish figures/images/data; sources cited; no plagiarism | ✅ Met | The reproduction re-generates the original plots from data (not copied images); all 10 references verified correct; 0.0% text overlap. The authors should confirm rights at submission. |
| 21-word transparency statement | ⚠️ BEFORE | **Not present.** Add "We report how we determined our sample size, all data exclusions (if any), all manipulations, and all measures in the study." or a derivative. |
| File-drawer statement (empirical) | ⚠️ BEFORE | **Not present.** Add a declaration that the authors report all studies they carried out on this topic. |
| Connection to the authors of the original work | ⚠️ BEFORE | The manuscript describes not having contacted the original authors, but does not state explicitly whether/how the authors are connected to them. Add an explicit statement. |
| AI-use disclosure (model/version) | ✅ Met | "AI disclosure" names ChatGPT, DeepL Write, Claude Opus 5.5; all outputs reviewed; two authors used no AI. |
| Reproductions (same data): expands original analyses; no overlapping authorship | ✅ Met | The reproduction adds robustness checks (not a mere numerical reproduction); no overlap with the original author team. |

## 7. AI-led reproducibility assessment (ReproAI)

**Verdict: REPRODUCIBLE.** The reproduction's shipped data and code reproduce the reported numbers. A live R run (R 4.6.1) re-implemented the headline memory-naming-task model end-to-end from the shipped reproduction data (`studies1_2_3_memory_reproduction.csv`, 24862 × 21) and confirmed:

- **Headline claim (Table 5):** `lmer(log(rt) ~ LikeMeFeatureNumeric + (1+LikeMeFeatureNumeric|id))` gives **N = 22482, β = 0.020656 (0.004641), t(642) = 4.451, p = 1.008e-05, Marginal R² 0.001 / Conditional R² 0.287** — matching Table 5 exactly.
- **6-s robustness check:** β = 0.017077 (0.003973), t(613) = 4.298, p = 2.003e-05, R² 0.001/0.282 — reproduces, **but N = 20674** (not the manuscript's 12311).
- **Study 3 preregistered models (Table 3):** gender β = 0.283 (0.053), z = 5.329; gender (no event RE) β = 0.283 (0.044), z = 6.380; race β = 0.061 (0.035), z = 1.733; race (no event RE) β = 0.061 (0.036), z = 1.722 — all reproduce the reported values.

**Findings (P2–P3):**
- **KLU-001 (P2):** Table 5 reports N = 12311 for the memory robustness check; the shipped reproduction output and a clean re-run both give **N = 20674** (~92% of the 22482 original). The β/SE/t/df/p/R² all match — this is a **reporting error in the manuscript**, not a failure of the reproduction.
- **KLU-002 (P3):** The `.rds` model objects in `R2_Article/Rdata` (e.g. `model_gender_original_study3.rds`) load to a **different fit** than the reproduction's own rendered HTML and the manuscript's Table 3 values. The manuscript uses the current (HTML) values, so this is not an error in the paper, but the shipped artifacts are stale / version-mismatched. Recommend re-saving (or removing) them.
- **KLU-003 (P3):** Two Zenodo DOIs (reproduction report `24470095` vs manuscript preprint `24526241`). Both resolve; clarify in the cover letter.

**What the package does right:** the reproduction is fully transparent and well-packaged (mirrors original OSF data/scripts alongside `_reproduction` scripts, ships the original paper and the reproduction report); it faithfully documents its own obstacles (no README, repetitive/interactive preprocessing, hard-coded participant IDs, unreported versions, the Study 4 `TrialType` issue, one z-sign error, one unreproducible chi-square); and the prereg-vs-reported comparison is excellent (it maps each preregistration to the reported study and lists the deviations).

**Scope limits of this audit:** a focused screen of the primary claims (headline memory task, 6-s robustness check, Study 3 prereg models) rather than a full claim-by-claim audit. The original Study 1/2/4 models were not independently re-fit; the raw→clean mapping for all five studies was not exhaustively traced; the exact data frame behind the stale `.rds` artifacts was not reconstructed.

## 8. What I did NOT check (please treat accordingly)

- The Editorial Board's **plagiarism** screening (e.g. Grammarly). An automated text-overlap check WAS run (0.0% overlap) — see §5.
- **Problematic Paper Screener** run.
- **PubPeer author screening**.
- **Independent re-fit of the original Brough et al. Study 1/2/4 models** — I relied on the reproduction's own rendered HTML for the Study 3 original-model value; the primary claims (memory task, robustness, Study 3 prereg models) were re-run live.
- **The exact raw→clean data mapping for all five original studies** — the reproduction reports several non-reproducibility points of its own (the Study 4 `TrialType` issue, the memory preprocessing script's hard-coded participant IDs, the "critical sentence" median). I did not re-derive every statistic from raw per-trial data.
- **Original-study preregistration dates vs data-collection timestamps** beyond confirming the Study 3 passive preregistration (`drb6f`, 2021-10-11) matches the manuscript.
- **Whether the original authors' ethics approvals cover this re-analysis** — not verified; the manuscript should state its own ethics status (see §2).

## 9. Desk-stage signal

**CLEARLY_WITHIN_SCOPE_FOR_REVIEW.**

This is a transparently-reported, well-executed computational reproduction of a high-impact *Nature Human Behaviour* article. Data and code are openly available, the headline result reproduces exactly, and the authors honestly document every obstacle and deviation. The reproduction is squarely within *Replication Research*'s remit.

Recommended path: **send back with the listed corrections, then proceed to review** (Option A, with the Option B email as the alternative). The points to raise are largely guideline-compliance items (the 21-word transparency statement, a file-drawer statement, a formal CRediT statement, the cover-letter preprint DOI / badges / reporting-guideline reference, a reproducibility-instructions link, an ethics statement, and an explicit statement on the connection to the original authors) plus one concrete reporting error (Table 5's robustness N = 12311 vs 20674). None of these changes the reproduction's conclusions, and all are straightforward to address.

The main substantive issues for reviewers are the authors' three critical findings about the **original** paper: (1) no correction for multiple testing appears to have been applied; (2) the reported analyses for Studies 2 and 3 differ considerably from the preregistered ones, and the key multi-study omnibus analyses were not preregistered; and (3) the reported effects supporting the original paper's main claims are very small (the me-likeness predictor accounts for ~0.1% of variance) and this is not made sufficiently clear in the original article. The authors also request that the original corresponding author (Jessica Brough) be invited to review, and suggest Ana Rita Sá Leite, Isabel Fraga Carou or Montserrat Comesaña as independent reviewers.
