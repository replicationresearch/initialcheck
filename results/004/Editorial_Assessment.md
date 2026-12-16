# Editorial Initial Check Assessment: Submission 004

- **Manuscript:** *Reproduction and Replication of an Adversarial Stylometry Experiment*
- **Authors:** Haining Wang, Patrick Juola & Allen Riddell (Indiana University / Duquesne University; corresponding author: Haining Wang)
- **Published:** Replication Research (R2), 2026, vol. 2, [https://doi.org/10.17879/replicationresearch-2026-9414](https://doi.org/10.17879/replicationresearch-2026-9414) (CC BY 4.0)
- **Preprint:** [https://arxiv.org/abs/2208.07395v2](https://arxiv.org/abs/2208.07395v2) (arXiv, CC BY-NC-SA 4.0)
- **Data, code, materials:** [https://doi.org/10.5281/zenodo.21908139](https://doi.org/10.5281/zenodo.21908139) (v1.0.1; code ISC, RJ corpus CC0)
- **Original study:** Brennan, M., Afroz, S., & Greenstadt, R. (2012). *ACM Transactions on Information and System Security, 15*(2), 8. https://doi.org/10.1145/2382448.2382450
- **Assessment date:** 2026-12-15
- **Check performed by:** Claude Code (Claude Opus 5.5), prompted by Lukas Röseler
- **Desk-stage signal:** **WITHIN_SCOPE_MINOR_REVISION_BEFORE_REVIEW**

> **AI-generated assessment.** This assessment was produced by an AI coding agent following the standardized R2 initial-check procedure. It is not the editorial verdict. It provides an additional basis for judging easy-to-check criteria (e.g., whether an ethics statement exists). The editorial team does not act on any of it without having read the entire article independently of this assessment.

> **Retrospective check.** Run on 2026-12-15 with the current pipeline and model setup (DeepSeek V4 Flash, reviewed by Claude Opus 5.5) following the current standardized procedure, after the submission had passed the desk stage (submitted 2026-03-04; stage when checked: Published (2026-08-14)). It was not part of the desk assessment, was not sent to the authors at that stage and did not inform the editorial decisions so far. Version checked: published Replication Research article (https://doi.org/10.17879/replicationresearch-2026-9414), CC BY 4.0; preprint arXiv 2208.07395v2.

Badges: Open Code, Open Materials, Open Data ([https://doi.org/10.5281/zenodo.21908139](https://doi.org/10.5281/zenodo.21908139)); Numerical Reproduction (AI-checked) ([https://doi.org/10.5281/zenodo.21807707](https://doi.org/10.5281/zenodo.21807707)); Open Review Report ([https://doi.org/10.5281/zenodo.21807854](https://doi.org/10.5281/zenodo.21807854)).

---

## 1. Scope and summary

This is a **reproduction and replication** of Brennan et al. (2012), the seminal study of adversarial stylometry (defenses against authorship attribution), and fits the scope of *Replication Research* well. The authors (a) reproduce the original experiment using the original Extended Brennan–Greenstadt (EBG) corpus (45 MTurk authors) and (b) replicate it with a new Riddell–Juola (RJ) corpus from an online field experiment (65 participants: 21 control, 27 obfuscation, 17 imitation). The replication adds round-trip machine translation (Google Translate) as a fourth strategy and corrects oversights in the original design.

- **Reproduction (EBG):** polynomial-SVM (writeprints-static) accuracy 82.1% given 40 candidates (10-fold CV), "virtually identical to the accuracy reported in the original study"; obfuscation and imitation reduce accuracy toward/below chance.
- **Replication (RJ):** control 30.2% @20 candidates vs chance 5%; obfuscation drives SVM accuracy to 4.3% @20 candidates (below the 5% chance rate); imitation 19.4% @15; round-trip translation is the least effective but still meaningful.
- **Table 3:** all 38 pairwise treatment-vs-control comparisons significant at padj < .001; Cohen's d 0.51–6.89 (SVM); logistic regression qualitatively identical (all d > 0.5); RoBERTa exploratory (not formally tested).

The manuscript follows the R2 template, is unmasked, and includes IRB approval (Indiana University No. 1806940835), CRediT, COI, funding (NSF 1814425), AI-use and transparency statements. No study was preregistered (disclosed).

---

## 2. ReproAI computational audit (0 P0 / 0 P1 / 3 P2 / 5 P3)

Full report: [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html). Scripts: [verify_004.py](ReproAI%20check/verify_004.py). Registers: [verification_results.json](ReproAI%20check/verification_results.json), [risk_register.json](ReproAI%20check/risk_register.json).

**License / data-use terms (Step 2b):** Zenodo bundle code is ISC, RJ corpus/metadata/materials CC0; the published article is CC BY 4.0. No restriction on automated/AI processing or redistribution. The EBG corpus is correctly identified as third-party and not redistributed. Pre-existing writing samples were processed to remove PII; metadata.csv holds only self-reported gender, age bracket, task duration, collection date and exclusion notes.

**Verification modes:**
1. **Live run of the authors' code (Python 3.8, bundled v1.0.1 train.py).** A fresh run with seed 42 and the bundled polynomial SVM reproduces every RJ (replication) accuracy value in Table 2/3 within Monte Carlo noise. The output is identical under scikit-learn 1.0.2 (pinned) and 1.3.2, so the version gap is not a cause of any discrepancy.
2. **Independent reimplementation (verify_004.py)** from the raw corpora (writeprints-static features, poly SVM, seed 42) — confirms the same values.

**Numerical reproducibility (RJ, replication):** all 24 Table 2/3 cells reproduce within Monte Carlo noise. Largest deviations are at the 5-candidate cells where the per-run variance is highest (obfuscation −1.64 pp; control −0.92 pp; backtranslation_de_ja +1.30 pp).

**Method note on the one non-exact value (EBG, reproduction):** the fresh run gives **80.25%** at 40 candidates vs the reported **82.1%** (the authors' archived mean is 82.07%). The 1.8 pp gap is not explained by the scikit-learn version (1.0.2 and 1.3.2 both give 80.25%) or by the sampling method (sorted vs set-based `random.sample` both give ~80.3%). It is consistent with a corpus difference: the public Anonymouth EBG corpus yields 699 genuine training samples and ~7,642 words/author, whereas Table 1 reports 8,727 words/author (~12% less). This is a provenance note, not a code error, and does not change the qualitative conclusion (the reproduction confirms the original high-accuracy finding and the decline under attacks).

**Findings (P0–P3):**
- **P2 — ADV-001:** EBG reproduction is 80.25% vs 82.1% @40; likely a corpus version/word-count discrepancy (7,642 vs 8,727 words/author). Recommend stating the exact EBG corpus version/commit and the source discrepancy.
- **P2 — ADV-002:** The Table 3 inferential statistics (Mann-Whitney U, Wilcoxon signed-rank, Cohen's d) are not in the shipped code bundle — only the accuracy distributions (their input) are archived. Recommend adding a script that recomputes them.
- **P2 — ADV-003:** References use a non-APA (ACM/humanities) style; R2 requires APA 7th. This also causes the ChetaMeck reference-accuracy parser mismatches.
- **P3 — ADV-004:** Manuscript reports SVM gamma = 0.001; the shipped code uses gamma = 0.0001 (both yield the same accuracy, so no result changes).
- **P3 — ADV-005:** The pinned pydantic 1.8.2 conflicts with spacy 3.0.8's pydantic<1.9; a clean install of the pinned set fails. pydantic 1.10.11 was used.
- **P3 — ADV-006:** No 95% CIs on the central effects (Table 3 accuracy reductions and Cohen's d).
- **P3 — ADV-007:** Social Impact & Responsibility section does not address sample representation (MTurk, English-language crowd).
- **P3 — ADV-008:** One reference shows a year mismatch against its CrossRef record (DOI 10.1515/popets-2016-0021: 2012 vs 2016).

**What this package already does right:** the RJ (replication) is fully reproducible; the headline result (obfuscation drops SVM accuracy below the 5% chance rate at 20 candidates) is robustly confirmed; the result is robust to the scikit-learn version; data (RJ corpus CC0, metadata.csv) and study materials are openly shared; EBG is correctly not redistributed; exact code/data commits are recorded (FROZEN_COMMITS.txt); the v1.0.1 sort fix makes the sampling deterministic and reproduces the RJ results; the cfeec8 exclusion is handled by the code and matches the manuscript.

**What this audit does not guarantee:** the Table 3 inferential statistics were not recomputed from code (no script provided); the exact EBG corpus the authors analysed was not confirmed; the RoBERTa and Koppel-512/logistic-regression models were not re-run (GPU/time); the adequacy of the PII redaction in the pre-existing samples was not verified.

---

## 3. Preregistration vs reported study (no preregistration)

The authors state "None of the reported studies were preregistered" (p. 18). This is a reproduction/replication of a published study rather than a new hypothesis test, so the absence of preregistration is consistent and transparently disclosed. RegCheck.app detected no preregistration links and was not run (status `no_preregistration`). The transparency statement reports how sample size was determined, all data exclusions, all manipulations and all measures; the file-drawer statement reports all reproduction/replication studies and analyses carried out for the manuscript.

---

## 4. Automated manuscript screening (MetaCheck, ChetaMeck, PlagCheck, links)

- **MetaCheck/ChetaMeck:** 1 p-value found and precise (no imprecise p-values); no t/F tests detected (the results are accuracy percentages, so StatCheck has no t/F tests to evaluate); data openly available; COI and funding statements present; 0 retractions, 0 miscitations, 0 PubPeer comments; no preregistration found.
- **Reference consistency (RED)** — the 4 "orphan citations" are a parser false positive: Overdorf and Greenstadt (2016) and Chung et al. (2024) are both in the reference list; "Than (2012)" and "St (2019)" are line-wrap artefacts.
- **Reference accuracy (YELLOW)** — most entries show an author/title mismatch with CrossRef because the reference list uses a non-APA style; one DOI shows a real year mismatch (10.1515/popets-2016-0021: 2012 vs 2016).
- **PlagCheck (Europe PMC & OpenAlex, 120 phrases):** 0.0% text overlap across 0 sources (green).
- **Links:** all 7 main-text URLs/DOIs resolve — Zenodo 21908139 (data/code), 21807707 (AI numerical-reproduction certificate), 21807854 (open review report), arXiv 2208.07395v2, github.com/psal/anonymouth, pypi.org/project/writeprints-static, github.com/psal/jstylo.

---

## 5. APA statistical precision and editorial standards

**Statistical reporting.** Table 3 reports Cohen's d (0.51–6.89 for the SVM) and Bonferroni-adjusted p-values (all 38 comparisons padj < .001) with formal one-sided Mann-Whitney U and Wilcoxon signed-rank tests — this is good. No degrees of freedom apply (nonparametric tests), and p-values are reported as p < .001 (APA-acceptable). Gaps:
- No 95% CIs for the central effects (the accuracy reductions and Cohen's d).
- The Table 3 test statistics/effect sizes are not computed by any script in the code bundle.
- The reported gamma (0.001) differs from the code (0.0001) — a parameter mismatch that does not change any result.

**Social Impact & Responsibility.** The section engages concrete societal/policy relevance well: privacy and anonymity for whistleblowers and journalists, an explicit dual-use consideration ("we expect their net effect to strengthen privacy"), and a concrete safety caveat (third-party online translation services introduce metadata-leakage/traffic-monitoring risks; high-risk users should use offline tools and avoid online APIs in adversarial settings). It does not, however, address sample representation (MTurk-recruited, English-language writing) — add a brief note on the sample and its implications for generalising the defenses.

**Open peer review unmasking.** The manuscript is unmasked (author names, affiliations and corresponding author on p. 1), suitable for R2 open peer review; the open review report is published on Zenodo (10.5281/zenodo.21807854).

---

## 6. Revisions requested before open peer review

1. **References:** convert the reference list to APA 7th edition (initials, ampersand before the last author, italicised title, DOI as https://doi.org/...) and verify the year of DOI 10.1515/popets-2016-0021 (2012 vs 2016).
2. **Effect sizes:** add 95% CIs for the Table 3 Cohen's d and the accuracy reductions.
3. **Table 3 tests:** add a script that recomputes the Mann-Whitney U / Wilcoxon / Cohen's d from the accuracy distributions so the Table 3 statistics are fully reproducible.
4. **EBG provenance:** state the exact EBG corpus version/commit you analysed; note the training-length discrepancy (8,727 vs 7,642 words/author) so the 82.1% reproduction is fully traceable.
5. **Social Impact & Responsibility:** add a sample-representation note (MTurk, English-language crowd) and its implications for generalising the defenses.
6. **Parameter:** align the reported gamma (0.001) with the code (0.0001).
7. **Environment:** provide an installable pinned environment (the pinned pydantic 1.8.2 is not installable with spacy 3.0.8).

---

## 7. What I did NOT check

- The RoBERTa (GPU) and Koppel-512/logistic-regression models were not re-run.
- The Table 3 inferential statistics were not recomputed from code (no script provided).
- The exact EBG corpus version the authors analysed was not confirmed.
- The adequacy of the PII redaction in the pre-existing writing samples was not verified.
- "Run through Problematic Paper Screener" and manual PubPeer screening of the submitting authors were not performed (see findings.json).

**Sources for this assessment:** [ReproAI check/REPROAI_REPORT.html](ReproAI%20check/REPROAI_REPORT.html), [ReproAI check/verification_results.json](ReproAI%20check/verification_results.json), [ReproAI check/risk_register.json](ReproAI%20check/risk_register.json), [metacheck_run/](metacheck_run/), [regcheck/](regcheck/), [summaries.json](summaries.json), [findings.json](findings.json).
