# ReproAI re-check (claude): Veer & Fiala v2, comment on Björkman Nyqvist, Jayachandran & Zipfel (2024)

**Engine:** Claude Sonnet 5.5 in Claude Code · **Date:** 2026-11-25 · **Prompter:** L. Röseler
**Submitted v2:** manuscript dated 2026-10-29 (SocArXiv 7qgtj_v2), revised Stata file `mothersvoice reproduction and robustness - main results only_revised.do`, AEA registry PDF.
**Previous check:** `ReproAI\R2 Veer\` (2026-10-12, v1): Python reimplementation of BJZ24 Tables 1–4, all reproduce exactly; Table 5 not reproducible (V2 data).
**Mode:** static review + partial independent reimplementation. **No Stata is installed on this machine, so no `.do` file was executed.** The previous Python reimplementation (`ReproAI/reproduce/`) was reused for one new check (Table 20).

## Bottom line

| Severity | Count | Character |
|---|---|---|
| P0 | 0 | |
| P1 | 1 | Table 5 (child health) cannot be reproduced from public data; V1 of the data (which allowed it) is no longer publicly available |
| P2 | 2 | Preregistration claim (registered after trial start); the headline Table-4 finding (WCommHN raises meat/fish spending) is not significant in the untrimmed specification (Table 20), while the wording in the abstract/Conclusion stays general |
| P3 | 3 | Remaining abbreviated variable names in the second `.do` file; Dataverse and Nature reference details; terminology |

## 1. The variable-name "typo" (request 8)

| Check | Result |
|---|---|
| Diff old vs revised `.do` (CRLF-normalised) | **One line changed** (line 1774): `EEotherfr … EEw_otherfr` → `EEotherfru … EEw_otherfru`. Nothing else differs. |
| Do the variables exist? | Yes. Lines 1735–1744 create `EE`+`otherfru` and `EEw_`+`otherfru` inside the same do-file loop; no other variable starts with `EEotherfr`. |
| Authors' claim | Plausible: with `set varabbrev on` (Stata default) a unique prefix is accepted. The error our earlier AI-led run reported therefore most likely came from an environment where variable abbreviation was switched off (or from a variable collision in that run); **this could not be reproduced here without Stata**. |
| Status | Resolved for the revised file (names are now explicit). The second file in the OSF archive, `mothersvoice computational replication - main results and appendices.do`, still contains the abbreviated names at lines 867 (and equivalents) in the copy we hold (v1); please check that the OSF version is also updated. |

## 2. Table 5 and Dataverse V1/V2 (request 10)

* Dataverse versions (API): **V1 released 2024-02-24; V2 released 2026-04-17**; the V2 version note is empty.
* Our v1 check (2026-10-12) found that V2 `child_level_mcm.dta` (22,308 rows) **has no `birthdate` column**; the code needs it for the birth-year/month construction in Table 5. This answers "which variable is absent".
* The manuscript says that V1 "is no longer publicly available" (Data, Materials and Code Availability; footnote 2) and gives no reason.
* **Consequence:** Table 5 was reproduced from a data version that is no longer public, so R2 cannot verify it. Recommendation: state in the article that Table 5 was reproduced from V1 and could not be reproduced from V2; handling editor to decide on the Code Works badge scope.
* Date of access of V1 and V2 by the authors: not stated.

## 3. v2 robustness tables: partial independent check (request 4)

v2 Table 20 (no trimming of the food-expenditure outcomes; changes cumulative: sharpened q-values, imputed ASTE, ~45 irregular observations removed, baseline controls removed) shows for meat/fish expenditure: WCommHN 84.560 (SE 90.084), WHN −58.913 (94.474), MHN −77.831 (87.865), N = 4,993, all insignificant.

Our reimplementation (`ReproAI_claude/check_table20_*.py`, same Stata-mirroring routines as the October check) of **no trimming, no baseline control** (without the 45-observation removal and ASTE re-imputation, which were not reimplemented) gives meat/fish WCommHN 106.99 (90.93), WHN −55.20 (94.08), MHN −78.56 (87.68), N = 5,034, also insignificant; the pattern, SEs and signs agree, the coefficients differ by the amount expected from the omitted data-cleaning steps. Verdict: **qualitatively reproduced, not numerically reproduced.** The base case (1% trimming, with baseline control) reproduces BJZ24 Table 4 as in the October check.

Reading of the result: without trimming, the WCommHN effect on meat/fish spending (the basis of BJZ24's finding 4) is no longer significant (p = .24 to .29 in our two variants). v2 states this in Section 3.5.3 ("erases the effect… except in the case where no trimming is used") and in the Conclusion, so the text is now consistent with the tables; wording such as "narrowly crosses the 5% significance level" (q = 0.051, Section 3.1) and "somewhat sensitive" remains, and alpha is not defined (see assessment).

## 4. What was not checked

* Any `.do` file execution (no Stata). The revised file was only diffed and read.
* v2 Tables 2–34 other than the directional Table 20 check (not reimplemented: sharpened q-values, imputation, irregular-observation removal).
* BJZ24 Tables 1–4 were **not re-run** in this round; the October 2026 reproduction is carried over (the shipped data and all code lines other than line 1774 are unchanged).
* V1 data and the Table 5 results based on it (not available).
* The original paper's numbers beyond what the October check compared.

## 5. Findings

| ID | Sev. | Finding |
|---|---|---|
| ADV-V2-001 | P1 | Table 5 not reproducible from public data; V1 is no longer public. |
| ADV-V2-002 | P2 | AEA RCT registry: initial registration **2013-09-18**, trial start **2012-08-01** (registry PDF), i.e. registered after the start; the manuscript calls it a "pre-registration" and says no discrepancies were found though no analysis plan exists. |
| ADV-V2-003 | P2 | Untrimmed specification (Table 20): WCommHN on meat/fish expenditure not significant. |
| ADV-V2-004 | P3 | OSF archive still holds a `.do` file with abbreviated variable names (second file). |
| ADV-V2-005 | P3 | Dataverse citation lacks "Harvard Dataverse, V2, UNF:6:iO0NzQv8lRa/+xl0fv7epg==" (website's recommended citation). |
| ADV-V2-006 | P3 | Brodeur et al. (2026): Crossref title is "Reproducibility and robustness of economics and political science research", Nature 652(8108), 151–156 (manuscript: different title, "151—-156", "and et al."). |
