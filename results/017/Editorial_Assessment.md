# Initial Editorial Assessment (revision): Veer & Fiala (v2, 2026)

**Submission:** *A comment on "A Mother's Voice: Impacts of Spousal Communication Training on Child Health Investments"* (reproduction and robustness of Björkman Nyqvist, Jayachandran & Zipfel 2024, *J. Dev. Econ.*; prepared for the Institute for Replication)
**Version checked:** v2 manuscript dated 2026-10-29 (SocArXiv 7qgtj_v2), revised `.do` file, AEA registry PDF. Previous check of v1: 2026-10-12.
**Assessment date:** 2026-11-25 · **Assessor:** Claude (Sonnet 5.5), prompted by L. Röseler.
**Engines:** metacheck remote server, ChetaMeck v0.6.3, plagcheck v0.2.0, OSF/Dataverse/Crossref/DataCite APIs, Python reimplementation (partial). **No Stata on this machine.**

---

## 1. Summary

A computational reproduction and robustness analysis (Stata-only package, Harvard Dataverse DOI 10.7910/DVN/QLRMBX) of a randomized trial in rural Uganda. The authors report that BJZ24's main results (Tables 1–5) reproduce and are robust to sharpened q-values, imputation of missing ASTE components, removal of irregular observations, removal of baseline controls and alternative relationship measures, with one exception (no trimming of the food-expenditure outcomes). The submission is within scope as a reproduction; the discipline question (economics, therefore possibly JCR) is still open.

## 2. The 12 pre-screening requests: status in v2

| # | Request | Status | Evidence |
|---|---|---|---|
| 1 | Discipline / JCR | **Open (editor decision)** | v2 page 1 still prints "JEL codes: J12, J13, O12" and states no discipline. To be settled between the editors and the authors. |
| 2 | Open-materials badge | **Done** | Request removed; now Open Code + Code Works. |
| 3 | R2 terminology | **Partly** | Social Impact text fixed. Remaining: keyword "robustness replication"; section title "3 Robustness Replication"; "code files used for the replication of BJZ24" (Data, Materials and Code Availability). ("Replication package" is fine.) |
| 4 | Significance language / alpha | **Partly** | "narrowly crosses the 5% significance level" (q = 0.051) remains; alpha is not defined anywhere ("alpha" does not occur). "Marginally insignificant" and "withstood our robustness checks" were revised: Social Impact now says "withstood… in all but one of the specifications"; Section 3.5.3 and Conclusion state that without trimming the WCommHN effect on meat/fish disappears. Table 20 (untrimmed): meat/fish WCommHN 84.56 (SE 90.08), not significant. |
| 5 | Social Impact in main body | **Done** | Now Section 1.1 in the Introduction. |
| 6 | AEA URL | **Resolved** | URL works (HTTP 200 on 2026-11-25, both `/history/38544` and `/trials/73`); PDF of the registry page supplied; full URL in the text (line-wrapped in the PDF). See new point on registration timing below. |
| 7 | q-values table-wise | **Done** | Section 3.1: tables = groups of related outcomes corresponding to BJZ24's five conclusions. (The intro calls it "24 outcomes with 6 tests each"; the family definition is a design choice, now explained.) |
| 8 | `EEotherfr`/`EEw_otherfr` | **Resolved by code; authors dispute "error"** | Revised `.do` differs in exactly one line (1774) with the full names. Variables `EEotherfru`/`EEw_otherfru` are created in the same file and the abbreviations are unique prefixes, so the authors' explanation (Stata abbreviation) is plausible; the failure seen in the AI run most likely stems from an environment where abbreviation is off. Not verifiable without Stata. The second `.do` file in the OSF archive still has the abbreviations (v1 copy). |
| 9 | Dataverse citation | **Partly** | Entry is "Replication Data for: …, https://doi.org/10.7910/DVN/QLRMBX". The website's recommended citation is: Björkman Nyqvist, Jayachandran, Zipfel, 2024, "Replication Data for: …", https://doi.org/10.7910/DVN/QLRMBX, Harvard Dataverse, V2, UNF:6:iO0NzQv8lRa/+xl0fv7epg== [fileUNF]. Version/UNF are missing; V1 is not cited although used. |
| 10 | Why V1 is gone | **Partly** | The manuscript only says that V1 "is no longer publicly available" and gives no reason. Dataverse API: V1 released 2024-02-24, V2 released 2026-04-17, no version note. Missing variable (from our v1 check): `birthdate` in `child_level_mcm.dta`. Access dates of V1/V2 not stated. |
| 11 | DOIs | **Done** | 6 references, all with DOIs (checked in Crossref/DataCite: all resolve and match, details below). |
| 12 | Typos | **Done** | "Transparency", "children's" (no "chilren's"), "set of of" and "led" corrected (text search). |

## 3. New points in v2

1. **Registration timing.** The authors' PDF shows the AEA registry entry AEARCTR-0000073 with initial registration **2013-09-18** and trial start **2012-08-01**: it was registered after the trial started and contains no pre-analysis plan. The manuscript calls it a "pre-registration" and says "we did not find any discrepancies between the pre-registration and the article". Please describe it neutrally.
2. **Table 5 depends on a data version that is no longer public.** The manuscript says that V1 of the data "is no longer publicly available", and V2 lacks `birthdate`, so R2 cannot verify Table 5. Suggest: state in the article that Table 5 was reproduced from V1 and cannot be reproduced from V2, and give access dates; the handling editor should decide whether this affects the Code Works badge for Table 5.
3. **Conflict of interest.** The report is "prepared for the Institute for Replication"; the corresponding author is affiliated with the Institute for Replication and is a coauthor of the cited Nature paper (Brodeur et al., 2026). The declaration says "no competing interests"; please declare the commission/affiliation.
4. **Abstract vs Table 20.** The abstract says results are robust to q-values, controls and an alternative relationship measure and "successfully computationally reproduce the paper's main claims", while finding 4 (meat/fish spending) does not survive removing the trimming (Section 3.5.3). The text states it; the abstract does not mention trimming.
5. **AI statement** sits in the Transparency Statement ("ChatGPT-5 was used to help produce the code"); R2 wants a separate AI Use Statement with tool and version.
6. **References.** Six references, all exist and resolve. Brodeur et al. (2026): Crossref title "Reproducibility and robustness of economics and political science research", *Nature* 652(8108), 151–156; the manuscript gives a different title, pages "151—-156" and "and et al." Dataverse citation: see request 9.
7. **Remaining language.** "Robustness Replication" / "replication of BJZ24" (see request 3); "somewhat sensitive" (Section 3.5.3).

## 4. Technical checks

| Check | Result |
|---|---|
| metacheck server v0.4.4.40 | no imprecise p-values; no t/F tests detected (not applicable to coefficient tables) |
| ChetaMeck v0.6.3 | 30 p-values, none imprecise; 6 references, all cited ("7 orphan citations" = parsing); 4 URLs; "no funding statement" is a false positive; no retractions, no PubPeer comments |
| Plagiarism (plagcheck v0.2.0) | LOW: 4.4% overlap across 35 sources (734 local PDFs + open full texts; 120 of 380 phrases searched online), all outside the reference list; largest match 2.3% = textbook boilerplate sentence repeated in the authors' table notes. No plagiarised passages. |
| URLs | all key URLs HTTP 200; Dataverse DOI resolves (HTTP 202 landing page); AEA registry works from our machine |
| References | all 6 exist; DOIs correct (Crossref/DataCite) |

## 5. Reproducibility (ReproAI, claude): `ReproAI_claude\REPROAI_REPORT_claude.md`

Mode: static review plus partial independent reimplementation; **no Stata executed**.
- Revised `.do` vs previous: one line changed (variable names).
- BJZ24 Tables 1–4: carried over from the October check (Python reimplementation, all reproduce exactly); not re-run now because data and code are otherwise unchanged.
- Table 5: not reproducible from V2 (missing `birthdate`).
- Table 20 (untrimmed): independently re-estimated; qualitatively reproduced (meat/fish: WCommHN 106.99 (90.93) without baseline control, v2 reports 84.56 (90.08) with additional cleaning steps not reimplemented): numerically **not** exact.
- Findings: 1 P1 (Table 5 depends on V1), 2 P2 (registration timing; untrimmed Table 4), 3 P3.

## 6. What I did NOT check

- **Execution of any Stata file** (no Stata); the claim that unique-prefix abbreviations work in Stata is from the authors/standard behaviour, not tested here.
- v2 Tables 2–34 beyond the directional Table 20 check; the sharpened q-values were not recomputed.
- BJZ24 Tables 1–4 were not re-run in this round (October 2026 result carried over).
- V1 data and the Table 5 results based on it (V1 not available).
- The original BJZ24 paper's numbers beyond the October comparison.
- The Editorial Board's own plagiarism screening (Grammarly); Problematic Paper Screener; PubPeer author screening; ReproCrowd bundle.
- Whether the preprint v2 (SocArXiv) is identical to the submitted v2 PDF.
- Claim support for the 6 references (only existence/metadata).

## 7. Desk-stage signal

**WITHIN_SCOPE, editor decision needed on (a) discipline/JCR referral and (b) handling of Table 5, which depends on V1.** Most of the 12 requests were addressed; the remaining items (alpha/significance language, Dataverse citation, registration wording, COI declaration, terminology, V1 explanation in the text) are minor and can be done in a second quick revision or during review. Recommended: if the editor accepts the interdisciplinary rationale, assign to an associate editor with Option B below; otherwise send back with Option A.
