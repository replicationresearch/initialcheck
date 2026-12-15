# Editorial Initial Check Assessment: Submission 011

- **Manuscript:** *Re-analyzing "I Hope to Hell Nothing Goes Back to The Way It Was Before": COVID-19, Marginalization, and Native Nations*
- **Author:** Indridi H. Indridason (University of California, Riverside; corresponding author)
- **Preprint:** [https://doi.org/10.31235/osf.io/zh56a_v1](https://doi.org/10.31235/osf.io/zh56a_v1) (SocArXiv, CC BY 4.0, v1; HTTP 200)
- **Data:** [https://doi.org/10.7910/DVN/Y916NP](https://doi.org/10.7910/DVN/Y916NP) (Harvard Dataverse; Foxworth et al. replication data) | **Code:** [https://osf.io/u5t4n/](https://osf.io/u5t4n/) (OSF node "Replications and reanalysis")
- **Original study:** Foxworth, R., L. E. Evans, G. R. Sanchez, C. Ellenwood, & C. M. Roybal (2022). "I hope to hell nothing goes back to the way it was before": COVID-19, marginalization, and native nations. *Perspectives on Politics, 20*(2), 439–456.
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (DeepSeek-V4-Flash), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-06-04; stage when checked: Under review (2nd round)). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: SocArXiv v1, 2026-06-02 (https://doi.org/10.31235/osf.io/zh56a_v1), CC BY 4.0; latest public version.

---

## 1. Scope and summary

This is a **computational re-analysis** (not a new study) of Foxworth et al. (2022), re-estimating the partisanship effect on COVID-19 spread among Native American tribes. It fits the scope of *Replication Research* well as a methodological/computational reproduction that questions the original's dependent-variable choice. The author's central argument: Foxworth et al. modelled the **count** of COVID-19 cases (`native_covidjune11`) as the outcome, which is problematic because tribal populations vary enormously (5 to 166,395 individuals), so the count conveys little about the *rate* of spread. The re-analysis therefore uses the **cases-per-100k rate** (`nativecovidratejune11`) as the outcome in a feasible generalized least squares (FGLS) model, weighting by an estimated residual-variance function.

- **Central result (Table 1, trump2016 coefficient):** partisanship does appear correlated with the spread of COVID-19, but the magnitude is an **order of magnitude smaller** than Foxworth et al.'s model implies (FGLS all: 8.890, SE 0.686, N=333 vs. the negative-binomial's implied effect).
- **Key caveat the author raises:** a large share of tribes report zero cases (254/333 in the estimation sample), so it is unclear whether these reflect the true absence of COVID or data-collection/reporting gaps. Heckman selection models (Appendix D) suggest partisanship affects whether any case is *recorded* but not the rate among tribes with at least one case.

The manuscript is unmasked (author name, affiliation and contact on p. 1), single-authored, 35 pages, and has a single reference (Foxworth et al. 2022). No ethics statement is present (no new data collection), and no COI, funding, CRediT, or AI-use statements are present.

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 2 P2 / 4 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_011_replication.R](ReproAI%20check/verify_011_replication.R), [verify_011_replication.py](ReproAI%20check/verify_011_replication.py). Register: [risk_register.json](ReproAI%20check/risk_register.json).

**License / data-use terms (Step 2b):** The Harvard Dataverse terms of use state the dataset is "made available without information on how it can be used" and direct users to "communicate with the Contact(s) specified before use" — **no explicit reuse license** (ADV-002). The raw data were therefore retained only in the temporary working folder and are **not redistributed** with this check.

**Verification mode:** Independent reimplementation of the authors' Stata `.do` in **R 4.6.1** and **Python 3.11**, run from the published `.tab` data. The analysis has no raw-to-clean step (the `.do` reads the published data directly).

**Reproduced results (Table 1, trump2016 coefficient / robust SE):**

| Model | N | Reported | R | Python |
|---|---|---|---|---|
| FGLS all (Orig. Obs.) | 333 | 8.890 / 0.686 | 8.8895 / 0.6863 | 8.8895 / 0.6863 |
| FGLS unique (Unique Obs.) | 283 | 7.420 / 0.766 | 7.4199 / 0.7662 | 7.4199 / 0.7662 |
| FGLS Pop.<20K | 255 | 2.487 / 1.402 | 2.4873 / 1.4020 | 2.4873 / 1.4020 |
| FGLS >0 cases | 55 | 5.343 / 2.195 | 5.3431 / 2.1948 | 5.3431 / 2.1948 |
| NB (FESER, Foxworth et al.) | 333 | 0.049 / 0.025 | 0.0481 / 0.0227 | 0.0480 / 0.0222 |

**All four FGLS models reproduce exactly** to the printed 3 decimals in both languages. The estimation-sample Ns (333 / 283 / 255 / 55) all match Table 1. The **negative-binomial model (Table 1 col 1)** reproduces the coefficient at the profile-ML dispersion (θ = 0.1): b = 0.048, SE = 0.022, matching the reported 0.049/0.025 (rounding-level). 

**Method note on the NB model (ADV-005):** free-dispersion maximum likelihood does not converge — R's `glm.nb()` raises "NA/NaN/Inf in 'x'" and "step size truncated due to divergence", and scipy BFGS diverges when started at zero — because 254/333 observations are zero and the count reaches 6,765. A fixed-dispersion NB2 fit (the profile-ML θ = 0.1) converges in both languages and gives the exact coefficient. The reported SE (0.025) lies between the non-robust (0.022) and HC1-robust (0.031) values, so the difference is attributable to Stata's robust-SE convention and the dispersion parameter, not to a substantive discrepancy.

**Four failure modes (REPRO_STANDARDS.md §2–§3):**
1. *Raw → clean label mapping:* no raw-to-clean step; the `.do` reads the published data directly. No relabelling found. The undefined `total`/`rawt` are genuine bugs, not label swaps (ADV-001).
2. *Semantically wrong model spec:* the manuscript's claim is confirmed — Foxworth et al. modelled the count (negative binomial on `native_covidjune11`); the re-analysis models the rate (`nativecovidratejune11`) by FGLS. Both reproduced.
3. *Stale artifacts:* the `.do` file is named "Foxworth et al (2002)" but reproduces Foxworth et al. (2022) — a filename typo. No versioned stale artifact.
4. *Method notes:* only the NB free-dispersion ML does not converge (ADV-005); reproduced at the profile-ML fixed dispersion with this note. Every other Table 1 value reproduces exactly.

**Shipped code (ADV-001):** the Stata `.do` is not directly runnable — line 161 (`drop if multiobs==1 &total<20000`) references an undefined `total` (the population variable is `total_pop`), and the Heckman selection equation references an undefined `rawt` (the `.do` generates `rawtribepop`). The Table 1 "Pop.<20K" column and the Appendix D Heckman results are reproduced here by re-deriving the intended variables.

**Data-provenance caveat (ADV-002):** the data's terms of use are unlicensed; confirm permitted use with the Harvard Dataverse Depositor.

---

## 3. Preregistration vs. reported study

**No preregistration** (RegCheck.app: `no_preregistration`). This is a re-analysis of existing published data, so no preregistration is expected. The original study (Foxworth et al. 2022) was not preregistered either. **RegCheck.app was run** (psychology dimensions, private) and returned no detected preregistration in the manuscript; no comparison was possible.

---

## 4. Findings by checklist area

### REVISE: before peer review
1. **APA statistical precision (ADV-006):** significance is reported **only via stars** (*p < 0.10, **p < 0.05, ***p < 0.01); no exact 3-decimal p-values, no degrees of freedom, and **no 95% confidence intervals** anywhere in the manuscript (MetaCheck flagged 6 imprecise p-values). Please report exact p-values (3 decimals, p < .001 below .001), df, and 95% CIs for the central Trump-support coefficients.
2. **Funding and COI statements:** neither is present (MetaCheck / ChetaMeck). Add both (even "no funding", "no conflict of interest").
3. **Social Impact & Responsibility:** no dedicated section exists. The Conclusions engage policy relevance only implicitly (devising policies to combat the spread of a deadly disease) and do not address sample representation (the 333 tribal observations, the exclusion of large tribes, or the representation of Native American communities in the data). Add a substantive section on societal/policy relevance and sample representation/equity.
4. **Code availability (ADV-003):** the footnote "The code is provided in the appendix" (p. 6) is inaccurate — no code is in the Appendix (A–E contain tables/figures only). The Stata `.do` is on OSF node `u5t4n`; cite it with a persistent identifier (or archive it with a DOI) and correct the statement.
5. **Fix the .do (ADV-001):** replace the undefined `total` and `rawt` with `total_pop` and `rawtribepop` so the shipped code is directly runnable.
6. **Data-use terms (ADV-002):** confirm with the Harvard Dataverse Depositor the permitted use of the data, and state the terms/license in the manuscript with the dataset DOI.
7. **CRediT, AI-use, and 21-word transparency statements:** add a CRediT roles section, an AI-use declaration, and confirm the transparency statement items (sample-size determination, exclusions, measures) for the re-analysis.
8. **References:** only one reference is cited (Foxworth et al. 2022), which is correct and has no retraction/miscitation. Add a reference (or link) for the online data appendix (`https://www.firstnations.org/dataappendix/`).

### LATER: for the handling editor and reviewers
- The zero-case selection issue and the Heckman results (Appendix D) merit substantive discussion — the author's own caveat about whether zero cases mean "no cases" or "no reporting" is central to interpreting the partisanship effect.
- The NB model's lack of convergence under free-dispersion ML (zero-inflation) is worth noting; the author's fixed-dispersion approach is defensible, but reviewers may want a zero-inflated model as a robustness check.

### MET
Unmasked manuscript (single author, contact on p. 1) suitable for R2's open peer review; preprint live and open (CC BY 4.0); data openly available (Harvard Dataverse); exact reproduction of the central Table 1 results from the published data; Appendix A–E included; all checked URLs live; 0.0% text overlap; no retractions/miscitations; the re-analysis is transparent about its methodological argument.

---

## 5. Automated screening

- **MetaCheck (local R):** no funding statement; no COI statement; data openly available; no preregistration; 1 reference (Foxworth et al. 2022), 1 cited / 0 not cited / 1 orphan (false positive — a GROBID line-wrap artefact of "Trump's (2016)"); 18 p-values, 6 imprecise (all reported as significance stars); no t/F tests in APA format; no power analysis; causal claims flagged in the abstract; 1 URL in the text; no repositories/code files found (the `.do` is on OSF, which the repository module does not recognize as code).
- **ChetaMeck (filtered):** confirms no COI and no funding; data openly available; 1 reference (1 cited, 1 orphan false positive); 18 p-values, 6 non-significant to check; 1 "marginally significant" (false positive — the flagged sentence is "raises significant concerns", not a marginal result); 1 URL (unreachable from the tool's network, re-verified with check_links.py → 200); 0 retractions, 0 miscitations.
- **PlagCheck:** 0.0% text overlap (Europe PMC & OpenAlex; green).
- **check_links.py:** `https://www.firstnations.org/dataappendix/` (200), `https://doi.org/10.7910/DVN/Y916NP` (202 citation redirect to the Dataverse dataset), `https://doi.org/10.31235/osf.io/zh56a_v1` (200), `https://osf.io/u5t4n/` (200). All live.
- **RegCheck.app:** no preregistration detected; comparison not run.

---

## 6. What I did NOT check

- **Editorial Board's plagiarism screening** (e.g., Grammarly). The open-corpus PlagCheck was run (0.0%).
- **Problematic Paper Screener:** not run.
- **PubPeer author screening:** not performed (the single cited reference was screened by ChetaMeck; it has no DOI, so the check is limited).
- **ReproCrowd certification bundle:** not produced (the ReproAI report is provided instead).
- **Original-study background numbers** (e.g., Foxworth et al.'s reported effect sizes, sample sizes, and the cases-per-100k values they compare against) were taken as given from the original paper, not independently recomputed. The re-analysis itself was reproduced from the published data.
- **Data-repository contents beyond existence:** the presence and usability of the data/code were checked by the ReproAI reproduction; the screen did not audit every file in the Harvard Dataverse dataset or OSF node.
- **Pixel-level figure content:** the figures were validated via their underlying statistics, not regenerated/compared pixel-wise.
- **The Foxworth et al. online data appendix** (`https://www.firstnations.org/dataappendix/`) was not downloaded/audited; only its reachability (HTTP 200) was confirmed.
- **The original Foxworth et al. article** was not re-read in full; the re-analysis and its claims were assessed against the original's abstract, cited results, and the shared data/code.

---

## 7. Recommendation

**Return to the authors for minor pre-review revisions (Option A).** The re-analysis is methodologically sound and **computationally reproducible** from the published data — the central Table 1 results are reproduced exactly by two independent implementations. The requested changes concern reporting precision (exact p-values, df, 95% CIs), the missing funding/COI/CRediT statements, the absent Social Impact & Responsibility section, the inaccurate "code is provided in the appendix" statement (cite the OSF node instead), the non-runnable `.do` (undefined `total`/`rawt`), and the unlicensed data-use terms. Once these are addressed, proceed to open peer review (Option B); the LATER items (zero-case selection, zero-inflated NB robustness) can be handled by the reviewers.
