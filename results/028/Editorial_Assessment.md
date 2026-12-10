# Editorial Initial Check Assessment — Submission 028 (OJS 11860)

- **Manuscript:** *A Replication Study of Social Media Use and Internalizing Risk in the Post COVID-19 Era: Exploring Risk Factors Upstream in Emerging Adulthood*
- **Short running title in XML/cover page:** *Active Social Media Use with Familiar vs. Online-only Partners and Passive Social Media Use, Links to Internalizing Symptoms, and Upstream Internalizing Symptom Risk*
- **Authors:** Arabella Jones & Diana R. Samek (Auburn University; corresponding author: Diana R. Samek)
- **Preprint:** [https://doi.org/10.31235/osf.io/mzb8v_v1](https://doi.org/10.31235/osf.io/mzb8v_v1) (SocArXiv, CC BY 4.0, HTTP 200; manuscript DOCX only)
- **Assessment date:** 2026-12-10
- **Desk-Stage Signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

---

## 1. Scope & Summary of the Manuscript

This empirical **close replication and extension** of Schwartz et al. (2024, *Journal of Applied Developmental Psychology*, 92, 101643) fits *Replication Research*'s scope well. Whereas Schwartz et al. collected COVID-19 pandemic data (2021–2022) and linked active social media use (SMU) with online-only partners to internalizing symptoms (*r* = .22–.27) and loneliness (*r* = .48–.56), Jones and Samek examine Wave 2 post-pandemic survey data (Spring 2025, *N* = 141 emerging adults, 81.6% BIPOC, 53.9% female, 19.9% LGBTQ+, retention 141/195 = 72.3%) to test whether:
1. **Hypothesis 1 (Internalizing symptoms):** Active SMU with online-only partners remains more relevant to internalizing symptoms (GAD-7 + PHQ-8) than passive SMU or active SMU with familiar partners (**not supported**: bivariate *r* = .057, *p* = .503; regression *B* = 0.859, β = .066, *p* = .450, *n* = 139, *R*² = .005).
2. **Hypothesis 2 (Upstream dimensional risk factors):** Active SMU with online-only partners relates to negative affect, emotion dysregulation, poor sleep quality, and academic burnout (**supported across all four models**: online-only β = .227–.326, *p*s ≤ .010, while passive SMU and active SMU with familiar partners are non-significant throughout).

---

## 2. Dual-Language ReproAI Computational Audit (`0 P0 / 0 P1 / 5 P2 / 3 P3`)

Independent reimplementation in **base R 4.6.1** ([verify_028.R](ReproAI%20check/verify_028.R)) and **Python 3.12** ([verify_028.py](ReproAI%20check/verify_028.py)) against `Open access data.csv` (`141 × 211`) yielded **0 cross-language discrepancies** across every sample characteristic, scale reliability, descriptive, pairwise correlation, and regression coefficient:
- **Exact Table 1 reproduction:** All 8 variable *n*s (`139, 140, 139, 141, 140, 138, 135, 126`), means (`3.63, 2.82, 1.64, 12.70, 5.82, 13.54, 6.22, 46.29`), SDs, min/max ranges, and all 28 pairwise Pearson correlations match printed Table 1.
- **Exact Table 2–6 reproduction:** Every unstandardized *B*, *SE*, 95% CI, *t*, standardized β, *p*, and *R*² reproduces to printed precision (with unrounded DERS subscale means yielding Table 4's printed Intercept `10.838` vs. `10.840` from 2-decimal CSV subscales).
- **Exact Cronbach's α & clinical distributions:** All 17 reported scale/subscale αs + DERS 6-subscale α (`0.8535`), *r*(Anx_sum, PHQ_sum) = `0.7321` (*p* < .001), `int_sx` SPSS skewness (`1.0811`) / kurtosis (`0.4079`), and GAD-7 (`24.8% / 11.3% / 12.8%`) / PHQ-8 (`18.4% / 5.7%`) counts match identically.

### Key Findings Requiring Revision Before Open Peer Review (`P2` & `P3`)
1. **Unmasking Required for R2 Open Peer Review (`ADV-008`, `P3`):** *Replication Research* conducts **open peer review**, not masked/anonymous review. Authors must merge identifying names, Auburn University affiliations, COI, and funding statements from `Cover+page+with+identifying+info.docx` into the main manuscript and replace both `(masked for anonymous review)` placeholders in *Participants* with the institution/cohort location and full approving IRB name (plus explicit IRB approval/exemption and informed-consent wording).
2. **Pre-Reversed DERS Items vs. In-Place SPSS `RECODE` (`ADV-001`, `P2`):** The 11 reverse-coded DERS items (`DERS_1, 2, 6, 7, 8, 10, 17, 20, 22, 24, 34`) in `Open access data.csv` are already reverse-coded (`max |no-recode − CSV| = 0.005`). Running the shipped SPSS in-place `RECODE` double-reverses them, causing up to a `4.00`-point discrepancy on Awareness (*M* shifts from `2.61` to `3.39`).
3. **Non-Runnable `.docx` SPSS Syntax & Missing PSQI Component 2 (`ADV-002`, `P2`):** `SPSS code supplemental materials.docx` omits the PSQI Component 2 derivation (`rSleep_5a`, `latency`, `rLatency`), contains an empty `RELIABILITY /VARIABLES=` syntax error before the burnout alpha and a missing period on `correlations var=acad_eff_sum`, duplicates the final `int_sx` regression, lacks CSV import / Table 1 commands, and is packaged in `.docx` rather than plain-text `.sps`.
4. **Transposed SMCSQ Examples & Cronbach's αs (`ADV-003`, `P2`):** Methods swaps both the example items and αs between 7-item familiar partners (`active_sm_fam`, actual `α = .842 -> .84`, `M = 2.82`) and 6-item online-only partners (`active_sm_online`, actual `α = .905 -> .91`, `M = 1.64`). Data and regressions are **not** swapped.
5. **Undocumented SPSS `SUM()` Partial-Missingness & NegAffect Wording (`ADV-004`, `P2`):** Unprorated SPSS `SUM()` yields `DERS_full_scale_sum = 5.33` (2/6 subscales) and `burnout_total_sum = 16.0` (10/16 items) for `ID = 72761`, partial burnout for `IDs = 74779, 75220`, and 1 missing PHQ item for `ID = 71920`. Complete-case sensitivity models leave all substantive conclusions unchanged (Table 4 online β = `.314`, *p* < .001; Table 6 online β = `.324`, *p* < .001). Also, NegAffect prose says *"more than 3 items missing"* whereas SPSS uses `count_negaffect >= 3` (> 2 missing; 0 cases affected).
6. **PSQI Clinical Cutoff & Sleep Coding Notes (`ADV-005`, `P2`):** Results state *"66.0% met the cut-off for poor sleep quality (PSQ ≥ 5)"* (`93/141 = 65.96%`), whereas Buysse et al. (1989) and the authors' own SPSS `PSQI_cut` (`PSQI_sum gt 5`) give **`68/135 = 50.4%`** (`48.2%` of `141`). Also note `10` sleep efficiency values > 100% (`111%–133%`), decimal gaps (`64–65`, `74.9–75`, `84.9–85`; 0 cases affected), and unmapped `Sleep_1`/`Sleep_3` times (`IDs = 73255, 74302`).
7. **Editorial, Reporting, Reference & Repository Polish (`ADV-006`, `ADV-007`, `ADV-008`, `P3`):**
   - Deposit data, clean `.sps` syntax, and a demographic codebook (`gender` 0/1/2, `college` 1/2/3) in OSF/Zenodo with a persistent DOI (SocArXiv `mzb8v_v1` hosts only the manuscript DOCX).
   - Add a CRediT statement and complete 21-word transparency statement (plus note JARS-Quant in Disclosures).
   - Renumber second regression table from `Table 1.` to `Table 2.`, delete unperformed *"for females compared to males"* from Analysis Plan, report `p = .054` (`0.0535`) for passive vs. familiar `r = -.16`, clarify third-year denominator (`121/140 = 86.4%` vs `121/134 = 90.3%` enrolled), add `Terlizzi & Zablotsky (2024)` to References, fix `"Orben et al., 2020"` -> `"Orben, 2020"`, and clean minor typos (`"less that 65%"`, Awareness alpha quotes).

---

## 3. Automated Checks & Reviewer Suggestions

- **MetaCheck Server (`0.5.2.32`) & ChetaMeck (`0.6.3`):** `0/17` imprecise p-values; `3` non-significant p-values appropriately qualified; `0` retractions; `0` PubPeer reference flags.
- **Plagiarism / Text Overlap:** **1.5%** across 10 sources (`120/158` phrases searched across Europe PMC & OpenAlex, green), solely due to unexcluded scale anchors/DERS stems.
- **URL Check:** `22` HTTP 200 OK, `14` HTTP 403/202 bot-blocks on valid publisher pages, `0` dead 404 URLs (full Buysse 1989 DOI HTTP 200 OK).
- **RegCheck:** `no_preregistration` (consistent with Disclosures).
- **COI Note on Author-Suggested Reviewers (for AE/Editor only):** Authors suggested two reviewers (`David Schwartz` and `Catherine M. Herba`). Note that `David Schwartz` is first author of the replicated target study (`Schwartz et al., 2024`) and `Catherine M. Herba` is co-author of cited `Gingras et al. (2023)` — Associate Editor should weigh independence alongside domain expertise.

## 4. Recommendation

**Return to the authors for minor pre-review revisions (`Option A`)** covering unmasking for open peer review, persistent repository deposit + clean `.sps` syntax/codebook, SMCSQ & PSQI text fixes, DERS/SUM()/reference corrections, and CRediT/IRB wording. Once revised, the manuscript is ready to enter open peer review immediately (`Option B`).
