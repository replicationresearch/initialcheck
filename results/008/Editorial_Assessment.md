# Editorial Initial Check Assessment: Submission 008

> **Retrospective check:** run on 2026-12-15 with the current pipeline and model setup
> (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure,
> after the submission had passed the desk stage. It was not part of the desk assessment, was not
> sent to the authors at that stage and did not inform the editorial decisions so far.

- **Manuscript:** *How to analyze a replication study*
- **Authors:** Daniël Lakens, Nina Leach & Antal Haans (Eindhoven University of Technology); Duygu Uygun Tunç (University of Chicago) & Mehmet Necip Tunç (corresponding author: Daniël Lakens)
- **Preprint:** [https://doi.org/10.31234/osf.io/7ydgu_v1](https://doi.org/10.31234/osf.io/7ydgu_v1) (PsyArXiv, HTTP 200, CC0 1.0) — the only published version (v1, 2026-04-30)
- **Data, code, materials:** none — this is a theoretical/methodological paper; the only code artifact is the R block printed in the manuscript (p. 18, TOSTER)
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek V4 Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW** (retrospective)

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

No badges are requested by the authors (this is a methods paper, not an empirical replication). The preprint is published under CC0 1.0, so the full text (`manuscript.pdf`, `metacheck_run/manuscript.pdf`, `metacheck_run/manuscript.xml`) and the annotated derivative (`ANNOTATED_manuscript.html`) are published in this package.

---

## 1. Scope and summary

This is a **conceptual/methodological paper**, not an empirical replication study. Lakens, Leach, Haans, Uygun Tunç and Tunç develop a coherent account of how to analyze replication studies by connecting **methodological falsificationism** (Popper) with the **Neyman–Pearson** approach to statistical inference. Their central argument: a replication study should test whether the *same basic statement* made in the original study can be made again, and because the original effect-size estimate should itself be treated as part of the claim, replication studies should additionally test whether the effect size differs meaningfully from the original estimate. They illustrate this for correlations with a Fisher-z test and a TOSTER equivalence test (Fisher, 1925, Ex. 32: r₁ = .6, n₁ = 20 vs r₂ = .8, n₂ = 25; equivalence bound Δr = 0.4).

Because this is a theoretical paper, the standard R2 empirical-data checks (ethics, study protocol, data/materials transparency, preregistration, repository standards, supplementary materials) are **not applicable** and are marked N/A with a reason. The reproducibility check instead verifies (a) every worked number and probability/likelihood claim in the text and (b) the R code the manuscript prints. The manuscript is unmasked and is already suitable for R2's open peer review.

**License / data-use terms (Step 2b):** The PsyArXiv preprint is **CC0 1.0** (public-domain dedication). There is no data or code repository to process, so no automated/AI-processing or redistribution restriction applies.

---

## 2. ReproAI computational audit (0 P0 / 2 P1 / 0 P2 / 3 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_008.R](ReproAI%20check/verify_008.R), [verify_008.py](ReproAI%20check/verify_008.py), [authors_code_from_manuscript.R](ReproAI%20check/authors_code_from_manuscript.R).

**Verification modes:** there is no dataset and no shipped code repository, so the check is an independent recomputation in **R 4.6.1 (TOSTER 0.8.6)** and **Python 3.12 (scipy)**, cross-checked against a verbatim run of the code the manuscript prints.

- **All 24 worked numbers reproduce exactly.** Fisher z₁ = 0.6931, z₂ = 1.0986, z₁ − z₂ = −0.4055, SE = 0.3229, Z = −1.256, two-tailed p = .209; Δz (r = 0.4) = 0.4236, z_l = 0.0561, z_u = −2.568, p_l = 0.4776, p_u = 0.0051; 90% CI in z [−0.9366, 0.1256], back-transformed to r [−0.734, 0.125]; 95% CI in z [−1.0384, 0.2274].
- **Every probability / likelihood claim reproduces.** 0.8³ = 51.2%; 1 − 0.95³ = 14.3%; 0.8/0.05 = 16×; 0.3²/0.05² = 36×; 0.8²/0.05² = 256×; 0.5·0.5/(0.05·0.95) = 5.26; 0.8/0.01 = 80×; 0.05·0.05 = 0.0025; the power giving a likelihood ratio of 32 for two-of-three significant results is 0.339 (manuscript: "at least 0.34").
- The Fisher (1925) Ex. 32 source values match; the two-sided Z test and the overall conclusion that the comparison is "mainly uninformative due to the small sample sizes" are correct.

**Method notes on every non-reproduced value / finding:** no numeric value failed to reproduce at the printed precision. The two non-trivial issues are that the printed code cannot run (ADV-001) and the reversed verbal conclusion (ADV-002); both are given with exact evidence below.

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* **not applicable** — there is no raw/clean dataset (theoretical paper).
2. *Semantically wrong model spec:* checked. The `TOSTER::compare_cor` call runs and its p-value (0.4775) matches the manuscript's p_l (0.4776), but the output's z statistic (0.018184) is the raw difference-from-bound rather than the standardized 0.0561 shown in the text (ADV-001). The equivalence-test *conclusion* is reversed in the prose (ADV-002).
3. *Stale artifacts:* **not applicable** — no shipped artifacts / repository.
4. *Method notes:* see above; every non-reproduced item is reported with the exact algorithm, the numeric value, and a judgment.

**Findings:**

| ID | Severity | Finding |
|---|---|---|
| ADV-001 | P1 | The R code printed on p. 18 does not run as written. It defines `SE` but the CI lines use the undefined lowercase `se`; a verbatim run errors ("Objekt 'se' nicht gefunden") after `compare_cor()`, so the reported 90% CI in r [−0.734, 0.125] cannot be produced from the printed code. |
| ADV-002 | P1 | The equivalence example's verbal conclusion is reversed. The narrative says the difference is "0.8 − 0.6 = 0.2" and concludes "a difference more extreme than −0.4 can be rejected, but a difference more extreme than 0.4 can't be rejected"; the computation (z₁ − z₂ = −0.4055, i.e. r₁ − r₂ = −0.2; TOSTER reports −0.2) gives the opposite: the −0.4 bound is NOT rejected (p = 0.478) and the +0.4 bound IS rejected (p = 0.005). The 90% CI [−0.734, 0.125] contains −0.4 but not +0.4, confirming this. |
| ADV-003 | P3 | The two p-values in the worked example are reported to four decimals (0.4776, 0.0051), not the three-decimal APA standard. |
| ADV-004 | P3 | No data/code-availability statement; the paper contains reproducible R code but ChetaMeck flags "no data availability statement found". |
| ADV-005 | P3 | Two in-text citations are missing from the reference list (Lakatos, 1978; Giere, 1976); the Uygun Tunç & Tunç (2025) [Preprint] URL returns HTTP 410 Gone. |

---

## 3. Preregistration vs. reported study

**Not applicable.** This is a theoretical paper, not a preregistered empirical study. RegCheck.app correctly detected no preregistration in the manuscript (status `no_preregistration`) and the automatic comparison was not run. The paper's own analysis example (the Fisher-z / TOSTER comparison) is a worked illustration, not a reported analysis of collected data, so there is no preregistration to compare against.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Analytic code (ADV-001, P1):** fix the printed R code (change `se` to `SE` or rename the variable) so it reproduces the worked example; add a short code-availability note (no data/code-availability statement is present).
2. **Statistical reporting (ADV-002, ADV-003):** correct the reversed equivalence-test conclusion (the −0.4 bound is not rejected, p = .478; the +0.4 bound is rejected, p = .005) and report the two p-values to three decimals (.478, .005). Decide and state the sign convention for the difference (replication − original = +0.2) and compute consistently.
3. **References (ADV-005):** add Lakatos (1978) and Giere (1976) to the reference list; correct or remove the dead philsci-archive URL for Uygun Tunç & Tunç (2025); consider citing the first author's own related paper ("There are 13 ways to analyse a replication study...", 2026), which overlaps 1.6% but is not cited.
4. **AI-use statement:** add a declaration of AI use (or a statement that none was used), which R2 requires.

### N/A (theoretical paper)
Ethics approval; study registration; study protocol; analysis plan; materials/data transparency; data repository standards; supplementary materials; OSF/repository links; Social Impact & Responsibility (no empirical sample or societal-implications section exists to evaluate).

### MET
Unmasked manuscript (suitable for R2 open peer review); CRediT; COI; funding (NWO Vici VI.C.241.013); preprint live at the DOI under CC0 1.0; 0 retractions; 0 miscitations; 0 PubPeer comments; 2.1% text overlap (largest match legitimate self-overlap); reference list otherwise complete; all worked numbers and probability/likelihood claims reproduce exactly.

---

## 5. Automated screening

- **MetaCheck (local R):** StatCheck found no errors; no t- or F-tests detected (the example uses z-tests and correlations, which StatCheck does not parse). The report is largely GROBID line-wrap artefacts.
- **ChetaMeck (filtered):** 6 p-values, 4 flagged imprecise ("p < 0.05" criterion usage and the four-decimal 0.4776/0.0051) and 1 non-significant value to check; no data-availability statement; 43 references, 41 cited, 2 not cited, 4 orphan citations (2 genuine: Lakatos 1978, Giere 1976; the other two are GROBID artefacts); 0 retractions, 0 miscitations, 0 PubPeer comments; funding and COI detected; only 1 URL in the main text.
- **RegCheck.app:** no preregistration detected (theoretical paper), so no automatic comparison; status `no_preregistration`.
- **PlagCheck:** 2.1% overlap across 12 sources (Europe PMC & OpenAlex, 120 of 378 phrases); largest match (1.6%, 111 words) legitimate self-overlap with the first author's own related paper; rest are short quoted passages from Popper (2002).
- **check_links.py:** preprint DOI, the only in-text URL (https://shiny.ieis.tue.nl/mixed_results_likelihood/) and the Morey & Lakens raw-GitHub PDF all return HTTP 200; https://philsci-archive.pitt.edu/27848/ returns HTTP 410 Gone.
- **Reference consistency (manual):** Lakatos (1978) and Giere (1976) are cited in the text but absent from the reference list; all other citations resolve.

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run.
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **The TOSTER package's internal comparison** beyond the `compare_cor` equivalence test: the manuscript's example uses only that function; the `cocor` package (Zou, 2007) mentioned in the text as an alternative was not run.
- **The original-study background numbers** (e.g., Fisher 1925 Ex. 32, Popper 2002, Schmidt 2009, Simonsohn 2015 effect-size values) were taken as given from the cited sources, not independently recomputed from the primary literature.
- **The philosophical claims** (methodological falsificationism, Neyman–Pearson, the ceteris paribus clause, etc.) were read but are not independently verifiable; the check covers their internal consistency and the numerical examples, not the philosophy.
- **The likelihood-ratio Shiny app** (https://shiny.ieis.tue.nl/mixed_results_likelihood/) was verified to be live (HTTP 200) but its computations were not re-run.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** This is a well-written, clearly in-scope methods paper. The requested changes are small and fixable: correct the printed R code so it reproduces the worked example; correct the reversed equivalence-test conclusion and report p-values to three decimals; add the two missing references and fix the dead preprint URL; add an AI-use statement and a code-availability note. Once these are addressed, proceed to open peer review (Option B); the desk-stage signal is **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**. No empirical data/code issues arise because the paper is theoretical.
