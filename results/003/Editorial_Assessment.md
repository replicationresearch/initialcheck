# Editorial Initial Check Assessment: Submission 003

- **Manuscript:** *Educational Systems and the Trade-Off between Labour Market Allocation and Equality of Educational Opportunity. A replication of Bol and van de Werfhorst (2013)*
- **Author:** Claudia Traini (Postdoctoral Researcher, Institute of Sociology, Chair for Social Stratification and Survey Methodology, Free University of Berlin)
- **Preprint:** [https://doi.org/10.31235/osf.io/7h5nq_v1](https://doi.org/10.31235/osf.io/7h5nq_v1) (SocArXiv, HTTP 200)
- **Data, code:** [https://osf.io/n3crx](https://osf.io/n3crx) (**No license**)
- **Original study:** Bol, T., & van de Werfhorst, H. G. (2013). *Comparative Education Review, 57*(2), 285–308.
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-02-25; stage when checked: With author (Pre-Review revision)). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: SocArXiv 7h5nq v1, 2026-02-24 (https://doi.org/10.31235/osf.io/7h5nq_v1; newer posting of osf.io/2nwft); no licence, so no full text is redistributed here.

No badges were requested; the manuscript contains no transparency statements. The manuscript is unmasked (single author, affiliation on p. 1), so it is suitable for R2's open peer review.

---

## 1. Scope and summary

This is a **computational reproduction and replication** of Bol and van de Werfhorst (2013), which constructed an index of tracking for 29 countries and used two-step country-level regressions to link it to (a) social-origin inequality in educational attainment (OE) and (b) the educational gradient in occupational attainment (ED). Using the authors' own country-level dataset, Claudia Traini argues that the original conclusions rest on two errors:

1. **Omitted-variable bias at the country level.** The original models did not control for the political orientation of policy makers (a confounder of both tracking/vocational orientation and the outcomes). The replication adds a measure of political orientation from the ParlGov database (1900–1935).
2. **Inadequate correction for an estimated dependent variable.** Because OE and ED are themselves estimated (second-step coefficients from micro-level models), the residuals have a sampling-error component. The original used WLS; the replication uses OLS with heteroscedasticity-consistent (HC3) standard errors for OE (where sampling error is small and homogeneous) and **Feasible Generalized Least Squares (Lewis & Linzer 2005)** for ED (where sampling error is large and heterogeneous).

With these corrections, the index of tracking is **no longer statistically significantly** associated with OE or ED, so the replication does **not** support the existence of the labour-market-allocation / equality-of-opportunity trade-off. The manuscript fits R2's scope well (replication of an influential, widely cited study).

- **OE (new, Table 4):** M1 tracking β = 0.02, SE = 0.01, p ≈ .11; M2 β = 0.03, SE = 0.02, p ≈ .08. **Not significant.**
- **ED (new, Table 4):** M1a β = 0.30, SE = 0.13, p ≈ .03; M1b β = 0.37, SE = 0.15, p ≈ .02; M2 β = 0.30, SE = 0.20, p ≈ .14. **M1a/M1b significant, M2 not significant** — the author correctly notes that M2's loss of significance may be due to the 18-country (vs 23) sample, not the added controls.

The original results are reproduced first (Tables 2 and 3), and the author notes in footnote 6 that the discrepancy between the original and the replication is due to a mistake in the original authors' syntax.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 2 P2 / 3 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_003.py](ReproAI%20check/verify_003.py), [verification_results.json](ReproAI%20check/verification_results.json), [risk_register.json](ReproAI%20check/risk_register.json).

**License / data-use terms (Step 2b):** OSF n3crx is **"No license"** (licence id 563c1cf88c5e4a3877f9e965; copyright holder "Traini Claudia", 2026), i.e. default all-rights-reserved; **redistribution is not permitted**. The dataset contains only aggregate country-level second-step coefficients (no micro data, no human-subjects privacy risk), but the absence of an open licence blocks reuse and is a gap for R2's open-science requirements. **Because of the licence, this results package deliberately does not publish the manuscript PDF, the GROBID XML, or an annotated manuscript.**

**Verification mode:** Stata is not installed on the audit machine, so every model was recomputed from first principles in Python (numpy/scipy) using the authors' shipped `Bol&vanDEwerf.dta` and `replication.do`. The authors' `README.log` (captured Stata output) was cross-checked.

**All reported statistics reproduce exactly:**

| Model | Reproduced (β, SE, R², N) | Manuscript |
|---|---|---|
| Table 2, OE M3 (WLS) | 0.025 (0.014), 0.11, 23 | 0.02 (0.01), 0.11, 23 |
| Table 2, OE M4 (WLS) | 0.038 (0.033), 0.37, 19 | 0.04 (0.03), 0.37, 19 |
| Table 3, ED M5 (WLS) | 0.388 (0.156), 0.27, 23 | 0.39 (0.16), 0.27, 23 |
| Table 3, ED M6 (WLS) | 0.405 (0.180), 0.58, 22 | 0.40 (0.18), 0.58, 22 |
| Table 4, OE M1 (HC3) | 0.025 (0.015), 0.11, 23 | 0.02 (0.01), 0.11, 23 |
| Table 4, OE M2 (HC3) | 0.029 (0.016), 0.14, 23 | 0.03 (0.02), 0.14, 23 |
| Table 4, ED M1a (FGLS) | 0.298 (0.132), 0.21, 23 | 0.30 (0.13), 0.21, 23 |
| Table 4, ED M1b (FGLS) | 0.367 (0.150), 0.28, 18 | 0.37 (0.15), 0.28, 18 |
| Table 4, ED M2 (FGLS) | 0.302 (0.196), 0.38, 18 | 0.30 (0.20), 0.38, 18 |

- **Lewis & Linzer expected R²** = 0.741 (1 − 0.1425/0.55), reported as 0.74. ✓
- **Leave-one-country-out robustness** reproduces the manuscript narrative: OE M2 becomes significant only when **France** or **Switzerland** is dropped; ED M1a loses significance when **Austria, Belgium, Czech Republic, Denmark, Germany, Norway, Slovakia or Spain** is dropped; ED M1b when **Austria, Czech Republic or Norway** is dropped; ED M2 becomes significant when the **Netherlands or Turkey** is dropped.
- **Interpretation confirmed:** OE M1/M2 not significant (p = .11 / .08); ED M1a/M1b significant (p = .03 / .02); ED M2 not significant (p = .14).

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* Not applicable in the usual sense — the shipped dataset is already the country-level second-step coefficients; there is no raw micro data to re-derive them from. The micro-level first step is taken as given (manuscript footnote 5) and labelled as such (ADV-004).
2. *Semantically wrong model spec:* The specifications in the manuscript match `replication.do` exactly (OE M1/M2 = HC3; ED M1a/M1b/M2 = Lewis & Linzer FGLS). The only mismatch is terminology: the manuscript calls the OE standard errors "Efron heteroscedastic standard errors" but the code uses Huber-White **HC3** (`vce(hc3)`); HC3 reproduces the reported SEs exactly (HC0 would give 0.0140/0.0149) (ADV-003).
3. *Stale artifacts:* The Table 4 values match `README.log` (the author's captured Stata output) and are reproduced independently; no stale/mismatched artifact was found.
4. *Method note on non-reproduced values:* The only non-reproduced inputs are the first-step micro-level coefficients (`oe2_coef`, `ed3_coef`), which cannot be recomputed because the raw micro data are not shipped (footnote 5); taken as given and clearly labelled.

---

## 3. Preregistration vs. reported study

**No preregistration detected.** RegCheck.app scanned the manuscript and found no preregistration reference, so no comparison was run. This is a replication of an already-published study, so a preregistration is not required by R2; however, the manuscript should note its absence explicitly (a short "this replication was not preregistered" line). The design and estimator choices are described and are consistent with the code, so there is no design/analysis discrepancy to reconcile.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Transparency statements (missing):** Add (a) a **funding** statement, (b) a **conflict-of-interest** declaration, (c) a one-line **ethics** note (no approval required for a secondary analysis of published aggregate data), (d) an **AI-use** statement, and (e) the R2 **21-word transparency statement** (sample-size determination, all data exclusions, all manipulations, all measures).
2. **Data and code availability:** Add a **Data and Code Availability** statement citing the OSF repository (`https://osf.io/n3crx`) and put it under an **open licence** (currently "No license"). The manuscript currently does not cite the repository at all, and several results are reported as **"available upon request"** (the OLS R² = 0.40 on p. 9 and the boltracking robustness models on p. 10) although the code/data are shipped and reproducible.
3. **Statistical reporting precision (APA / R2):**
   - Report **3-decimal p-values** — the tables use only asterisks (`* p < .05, ** p < .01, *** p < .001`).
   - Report **degrees of freedom and t statistics** for all coefficients (none are given).
   - Add **95% CIs** for the ED models (the OE CIs are in the text but not in Table 4).
   - **The OE M2 CI lower bound is incorrect:** the manuscript reports β = 0.03, 95% CI = [−0.04, 0.062]; recomputing with β = 0.029, SE = 0.016, df = 18, t = 2.10 gives **CI = [−0.004, 0.062]**. The upper bound is right; the lower bound should be −0.004, not −0.04.
   - Add a **formal comparison** against the original effect (e.g. a small-telescopes or equivalence test) rather than only a narrative.
4. **Social Impact & Responsibility:** There is **no such section**. Add one that engages concrete policy/societal relevance (e.g. implications of tracking and vocational specificity for educational inequality and labour-market allocation, and the validity of the tracking index for comparative research) and sample/design representativeness (23/22 countries, the restricted 18-country ED sample, the exclusion of non-European countries for the political-orientation measure).
5. **References and links:** Fix the APA formatting inconsistencies and the **duplicated Döring & Manow (2018)** entry; add volume/page info where missing (Heisig & Matthewes 2021; Furuta 2020; Long & Ervin 2000); add a DOI for Bol & van de Werfhorst (2013). Footnote 10's `http://www.thijsbol.com/documents/bw-educsysdata-v4.xlsx` returns **HTTP 404** — update or remove it. The bare preprint DOI `10.31235/osf.io/7h5nq` returns 404; cite the versioned `7h5nq_v1`.
6. **Code portability:** `replication.do` contains a hardcoded `cd "/Users/claudiatraini/..."` and an empty `cd ""`; make it runnable (relative/parameterised path) and document the Stata version and run order.
7. **Manuscript labelling:** The manuscript calls the OE standard errors "Efron heteroscedastic standard errors"; state explicitly that **Huber-White HC3** was used (matching `vce(hc3)`), so readers can reproduce them.

### LATER: for the handling editor and reviewers
- The **micro-level omitted-variable bias** is not addressed (footnote 5: the exact micro dataset is no longer available); the two-step OE/ED coefficients are therefore taken as given. This is a real limitation of a replication that relies on the original authors' second-step coefficients and is worth flagging to reviewers.
- The **M1a vs M1b comparison** (23 vs 18 countries) and the M2 loss of significance: the author already notes the possibility that the 18-country sample drives the null; reviewers may want a power/equivalence discussion.
- The **political-orientation measure** (ParlGov, 1900–1935, seat-weighted cabinet average) is a 1900–1935 indicator applied to 2008 outcomes; the temporal gap and the measurement of "political orientation of policy makers" are worth reviewer scrutiny.
- The **tracking index validity** conclusion (that the index "failed its predictive validity test") is broad; reviewers may want the narrower claim (the index is not associated with OE/ED under these specifications) separated from the broader index-validity claim.

### MET
Unmasked manuscript (suitable for open peer review); full computational reproducibility (exact); estimator choice clearly justified; leave-one-out robustness reported and reproduced; preprint live; data and code present on OSF; 0 retractions; reference list complete (every citation listed, every reference cited).

---

## 5. Automated screening

- **MetaCheck (local R):** StatCheck found no t/F-test errors; the non-significant results (OE M1/M2, ED M2) are appropriately interpreted as null; repository check flags that no OSF repository is cited and no pinned software environment.
- **ChetaMeck (filtered):** no funding statement (red), no COI statement (red), no preregistration, no repository found, data openly available, 0 retractions, 0 PubPeer comments on cited references.
- **PlagCheck:** open-corpus (Europe PMC & OpenAlex, 120 phrases): **1.3% text overlap across 4 sources**, all unrelated to the manuscript (generic phrase overlap, e.g. an OECD-health and a biomedicine-education article); no source is in the reference list.
- **Links:** preprint live at `10.31235/osf.io/7h5nq_v1` (HTTP 200); ParlGov DOI `10.7910/DVN/F0YGNC` resolves (202); `thijsbol.com/...bw-educsysdata-v4.xlsx` returns **404**; SAGE DOIs return bot-blocking 403 on valid pages.
- **Reference consistency (manual):** all references cited, all citations listed; formatting issues noted above.

---

## 6. What I did NOT check

- **Editorial Board's commercial plagiarism screening** (e.g. Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **The first-step micro-level models** (individual-level OE and ED regressions): cannot be checked because the raw micro data are not shipped (footnote 5); the second-step coefficients are taken as given.
- **The original Bol & van de Werfhorst (2013) numbers** were taken from the manuscript (Tables 1–3) and verified against the author's own `replication.do`/`README.log`; the underlying original article was not independently re-run.
- **The index-of-tracking construction** (factor analysis of the three indicators) and the **ParlGov political-orientation aggregation** were not recomputed from source; the country-level `tracking` and `pol` variables were taken as given.
- **Pixel-level figure content** (Figures 1 and 2) was not regenerated; only the underlying statistics were verified.
- **The reporting guideline** (e.g. JARS/APA) is not stated, so compliance with a specific guideline was not assessed.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The study is a valuable, fully reproducible replication of an influential article, and it fits R2's scope well. The requested changes concern transparency statements (funding, COI, ethics, AI-use, 21-word statement), data/code availability (cite the OSF repository, use an open licence, and report the "available upon request" results), APA statistical precision (3-decimal p-values, df and t statistics, CIs for ED, and the incorrect OE M2 CI lower bound), a substantive Social Impact & Responsibility section, reference/link cleanup, and code portability. The manuscript is unmasked and the replication reproduces exactly, so these are documentation and reporting items rather than computational concerns. Once addressed, proceed to open peer review (Option B); the LATER items (micro-level omitted-variable bias, the 18-country ED sample, the political-orientation measure, and the tracking-index validity claim) can be handled by the reviewers.

> **Licence note:** because the OSF project is under "No license" (redistribution not permitted), this package does not include the manuscript PDF, the GROBID XML, or an annotated manuscript. The manuscript is published on SocArXiv (https://doi.org/10.31235/osf.io/7h5nq_v1), where it can be read.
