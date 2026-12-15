# Editorial Initial Check Assessment: Submission 012

- **Manuscript:** *Debunking decreases mistaken causal inferences: A direct replication of Irving et al. (2022)*
- **Authors:** Dhruv Aggarwal, Keyi Zhang & James E. Bartlett (School of Psychology and Neuroscience, University of Glasgow)
- **Published article:** [https://doi.org/10.17879/replicationresearch-2026-10085](https://doi.org/10.17879/replicationresearch-2026-10085) (Replication Research, vol 2, CC BY 4.0)
- **Data, code, materials:** [https://osf.io/jpxbu](https://osf.io/jpxbu) (CC BY 4.0) | **Original study data:** [https://osf.io/ps98w/overview](https://osf.io/ps98w/overview) (Irving et al.)
- **Original study:** Irving, D., Clark, R. W. A., Lewandowsky, S., & Allen, P. J. (2022). Correcting statistical misinformation about scientific findings in the media: Causation versus correlation. *Journal of Experimental Psychology: Applied, 28*(1), 1–9. https://doi.org/10.1037/xap0000408
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW** (retrospective: signal for the checked version; not used at the desk stage)

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-07-24; stage when checked: Published). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: published Replication Research article (https://doi.org/10.17879/replicationresearch-2026-10085), CC BY 4.0; preprint https://doi.org/10.31234/osf.io/am6rg_v1.

This is a **retrospective check** of an article already published in *Replication Research* (stage = "published"). The check was performed on the published version (the latest PsyArXiv preprint v3 has been migrated to the journal article).

---

## 1. Scope and summary

This is a **direct replication** of Irving et al. (2022) and fits the scope of *Replication Research* well. Participants (N = 129; 65 correction / 64 no-correction, recruited on Prolific 8–9 June 2023) read a fictitious news article one sentence at a time (continuous influence paradigm). In the correction group the article included a quote from the study's author warning they only demonstrated a correlational, not causal, link; in the no-correction group the author could not be reached for comment. The two primary DVs are the summed number of mistaken causal inferences and the summed number of correlational inferences (coded from open text, 0–5).

- **Causal inferences (H1):** no-correction M = 2.06 (SD = 1.15) vs correction M = 1.28 (SD = 1.13). Bayesian one-sided t-test BF10 = 308.69; mean difference 0.74, 95% HDI [0.34, 1.13]; δ = 0.65, 95% HDI [0.29, 1.00]; PS 0.69 [0.59, 0.77]. **Replicated** (δ 0.65 vs original 0.64).
- **Correlational inferences (H2):** correction M = 0.75 (SD = 1.02) vs no-correction M = 0.16 (SD = 0.44). BF10 = 1212.41; mean difference 0.56, 95% HDI [0.29, 0.84]; δ = 0.72 [0.36, 1.08]; PS 0.70 [0.61, 0.79]. **Signal detected, inconsistent with the original** (δ 0.72 vs original 1.27, smaller effect size).

The manuscript follows the R2/StaRT template, is unmasked, and includes ethics approval (Glasgow MVLS, Ref 200220281), CRediT, COI, funding, AI-use and open-research statements. It is **not preregistered** (MSc dissertation turnaround) — stated explicitly.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 1 P2 / 5 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_012.py](ReproAI%20check/verify_012.py), [verify_012.R](ReproAI%20check/verify_012.R).

**License / data-use terms (Step 2b):** OSF jpxbu is CC BY 4.0 (the article and data are under a CC-BY-4.0 licence). No restriction on automated/AI processing or redistribution. Data are de-identified (Prolific IDs A601–A730; no direct identifiers). Consent and ethics approval are reported in the manuscript.

**Verification modes:**
1. **Independent Python reimplementation** (first-principles; recomputes descriptives, the raw→clean trace, the frequentist Welch t-tests/Cohen's d, the bounded-scale check, and the demographics).
2. **Independent R reimplementation** (BayesFactor `ttestBF`, `bayestestR::describe_posterior`, `effectsize::p_superiority`, plus loading the shipped brms `.rds` models and `emmeans` predicted probabilities).

**Every primary result reproduces exactly.** Causal BF10 = 308.69, δ = 0.65 [0.29, 1.00], mean difference 0.74 [0.34, 1.13], PS 0.69 [0.59, 0.77]; correlational BF10 = 1212.41, δ = 0.72 [0.36, 1.08], mean difference 0.56 [0.29, 0.84], PS 0.70 [0.61, 0.79]. The original-study comparison values reproduce (causal BF10 = 279.34, δ 0.64 [0.29, 0.995]; correlational BF10 = 1.36e9, δ 1.27 [0.90, 1.66]). The exploratory brms logistic models (informed priors) reproduce the fixed effects, odds ratios and per-group predicted probabilities. Inter-rater agreement reproduces (47/50 = 94%, Kappa 0.638).

**Method note (the only non-exact-value caveat is the version provenance, not a reproduced number):** no reported statistic failed to reproduce, so no value required a numeric method note. The one provenance caveat is ADV-001 (brms version drift).

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* re-derived the condition from the raw Qualtrics randomiser (`FL_9_DO`) and cross-checked it against the clean file's labels for every participant; recomputed the DV totals as sums of `Coding_final.csv` and matched. **The labels are correct**; the only inconsistency is cosmetic — the clean CSV uses `"No Correction"` (space) while the Qmd code and manuscript use `"No-correction"`/`"no-correction"` (hyphen), which would give a re-user NA if they joined on the hyphenated label (ADV-002).
2. *Semantically wrong model spec:* the primary one-sided Bayesian t-tests reproduce exactly; the exploratory brms logistic models were loaded from the shipped `.rds` objects and the extracted estimates match; an independent frequentist Welch t-test in a second language confirms the direction and magnitude.
3. *Stale artifacts:* the same-day OSF download matches the reported values (no stale local copy). The one provenance note is the brms version drift (ADV-001): the models were fitted across at least three brms versions (2.20.4, 2.21.0, 2.23.0), most of them 2.21.0, not the single 2.23.0 cited.
4. *Method notes:* none required (all values reproduced).

**Data provenance (ADV-001, P2):** the manuscript's "R Packages" section cites brms 2.23.0. Reading the shipped `.rds` model objects: `Logistic_model1-4.rds` and `Irving_Logistic_model1/2.rds` report brms 2.21.0 (rstan 2.32.6), `Irving_normal_model.rds` reports 2.20.4 (rstan 2.32.3), and only `Model1/Model2.rds` report 2.23.0 (rstan 2.32.7). This is a reproducibility-reporting note, not a substantive error: the fitted objects and the reported statistics are internally consistent, and the numbers reproduce.

---

## 3. Preregistration status

The study is **NOT preregistered**. The authors state this explicitly and honestly in the Transparency and Openness section: *"This study was not pre-registered as we collected the data as part of an MSc dissertation project and we missed the opportunity due to the short turnaround of projects. The lack of pre-registration is a limitation of our study as we cannot verify our sampling plan, but our reproducibility checks demonstrated our analyses precisely followed the original study."*

**RegCheck.app** detected the **original** Irving et al. (2022) preregistration (OSF `ps98w`, "Correcting Misinformation Preregistration.docx", registered 2019-06-20) that the manuscript references, but the comparison did not complete (status `error`) because the OSF file-download endpoint (Oracle Cloud Storage) was unreachable from this machine at check time (connection refused). The OSF API confirms the file exists (22,300 bytes; sha256 matches the URL). Because the replication is not itself preregistered, this original-study comparison is not a required check for this submission; the network failure does not affect the replication's own results.

Since the study is not preregistered, there is no preregistration-vs-reported-study deviation to assess. The authors instead provide a full reproducibility report of Irving et al. and note that their analyses precisely followed the original study.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **Version provenance (ADV-001, P2):** the manuscript cites brms 2.23.0, but most shipped model objects were fitted on brms 2.21.0 (and the Irving normal model on 2.20.4). Add a pinned environment (e.g. `renv.lock`) or state the actual per-model brms/rstan versions, and consider refitting the two 2.23.0 models on 2.21.0 (or vice versa) so all objects share one version.
2. **Condition label spelling (ADV-002, P3):** normalise the label to one spelling across the clean CSV (`"No Correction"`), the Qmd (`"No-correction"`) and the manuscript (`"no-correction"`), and regenerate the data/codebook from the same source.
3. **Statistical reporting (ADV-004, P3):** the central effects carry Bayesian HDIs and the probability of superiority carries a 95% CI ✓. Please add 95% CIs for the raw descriptive mean differences (M = 2.06 vs 1.28; M = 0.75 vs 0.16) and, if the frequentist cross-check is reported, for the Cohen's d values (our values: causal d = 0.69, correlational d = 0.76).
4. **References (ADV-005, P3):** confirm the R-package software-list citations are acceptable to the journal style (they are standard R-Markdown output); check the two Zenodo DOIs (tidybayes 10.5281/zenodo.1308151; The Turing Way 10.5281/zenodo.15213042) that are not matched in CrossRef, and the Turing Way DOI.
5. **URL integrity (ADV-006, P3):** the manuscript's own links are all live (R2 DOI 200; OSF jpxbu 200; OSF ps98w 200). The original Irving et al. APA DOI returns a publisher bot-block (403), not a dead link. Optionally re-run the RegCheck.app comparison against the original Irving preregistration if the design is to be compared.

### LATER: for the handling editor and reviewers
- The study is not preregistered; the authors could not independently verify their sampling plan (they acknowledge this). For a direct replication this is acceptable, but reviewers may wish to consider the sampling-plan uncertainty.
- The one-sided (directional) primary tests mean the BF10 values are not directly comparable to a two-sided test; the authors correctly state the null represents the opposite effect-size space.
- The "signal detected, inconsistent with the original" label for the correlational outcome (δ 0.72 vs 1.27) is honest; the replication succeeded but with a smaller effect size on this outcome.

### MET
Ethics approval and consent; CRediT; COI; funding; AI-use statement; unmasked manuscript; published open access (CC BY 4.0); open data, code, materials and model objects with exact reproduction; inter-rater agreement reported; 0 retractions; 0.3% text overlap; substantive Social Impact & Responsibility; reference list complete (0 retractions).

---

## 5. Automated screening

- **MetaCheck (local R):** StatCheck found no detectable t- or F-tests in APA format (the study uses Bayesian one-sided tests and effect sizes); 0 p-values detected; repository check flags no pinned R environment.
- **ChetaMeck (filtered):** funding/COI detected; data openly available; 0 retractions, 0 miscitations, 0 PubPeer comments; no preregistration among the OSF links. Reference consistency: 65 references, 51 cited, 14 not cited (mostly the R-package software list), 5 orphan citations (GROBID line-wrap artefacts). Power analysis: 5 detected, completeness not fully verifiable.
- **PlagCheck:** 0.3% overlap (120 phrases, Europe PMC & OpenAlex; 6 sources).
- **check_links.py:** R2 DOI 200, OSF jpxbu 200, OSF ps98w 200; the Irving et al. APA DOI returns 403 (publisher bot-block).
- **Reference consistency (manual):** 0 retractions; two Zenodo DOIs not matched in CrossRef.

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run (0.3% overlap).
- **Automated RegCheck.app preregistration comparison** — the study is **not preregistered**, so no comparison applies. RegCheck.app did auto-detect the *original* Irving et al. preregistration but the comparison did not complete due to a transient network error downloading the file (Oracle Cloud Storage unreachable). This is documented in `regcheck_report.html` / `regcheck_result.json`.
- **Problematic Paper Screener:** not run (no access to the tool).
- **PubPeer author screening:** not performed (cited references were screened by ChetaMeck).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Original-study background numbers** (e.g., Irving et al.'s descriptive values, δ values and sample size) were taken as given from the manuscript, not re-extracted from the original paper. (The Irving comparison values quoted in the manuscript were reproduced from the shipped `Irving_data.csv`, but the original publication itself was not re-read.)
- **Pixel-level figure content:** Figures 1–5 were not regenerated pixel-wise; their underlying statistics were verified.
- **Qualtrics .qsf / PDF materials:** the exact survey rendering was not re-run in Qualtrics; the raw data and coding were verified.
- **Consent / ethics documents** were read only for data-sharing terms, not reviewed in full.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The study is a clean, fully reproducible direct replication of a preregistered original, with open data, code and materials under CC BY 4.0, and a substantive Social Impact & Responsibility section. The requested changes are documentation/provenance items: pin or correctly state the brms version(s) used to fit the models, normalise the condition-label spelling, add 95% CIs for the raw mean differences, confirm the R-package reference style and two Zenodo DOIs, and optionally re-run the RegCheck.app comparison against the original Irving preregistration. The honest and explicit acknowledgment of the lack of preregistration (with the reason and the mitigating reproducibility report) is good practice. Once these minor items are addressed, the article is suitable for open peer review (Option B).
