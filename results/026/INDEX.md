# Initial Check Outputs — Klünter et al. (R2)

Generated 2026-11-26 for the initial editorial assessment of
*"Testing the reproducibility and robustness of 'Cognitive causes of 'like me' race and gender biases in human language production'"*
(Marie Klünter, Rose Hörsting, Luca Leppert, Gina Reinhard & Elen Le Foll).

> **Version assessed.** The blinded submitted PDF
> (`Submission\R2_like_me_biases_1Sub.pdf`). This is a **computational reproduction +
> robustness-check** of Brough et al. (2024), *Nature Human Behaviour* 8(9):1706–1715,
> DOI 10.1038/s41562-024-01943-3. It is an **empirical** reproduction (no new data
> collected; analyses real participant-level data), so the standard reproducibility /
> data / code / preregistration checks are all applicable (and were run).

## Contents

| File | What it is |
|---|---|
| `Initial Checks _ R2 (blank template).docx` | Unmodified copy of the editorial template (for reference). |
| `Initial Checks _ R2 (FILLED).docx` | The completed Initial Editorial Assessment Form (all tables filled, + summary for authors). |
| `Editorial_Assessment.md` | The narrative editorial assessment, including the desk-stage signal, the ReproAI verdict, and an explicit list of what was **not** checked. |
| `Email_to_authors.txt` | Two ready-to-use author emails: **Option A** (send back, minor changes before peer review) and **Option B** (assign to an associate editor, findings + assessment). |
| `OUTCOMES.html` | **Single-page summary** of the whole check: links to the manuscript + every check report, a one-line result for each check, the desk-stage signal, the editorial summary sections, and the two author email templates. Open this first. |
| `summaries.json` | The one-line summaries used by `build_outcomes.py` to make `OUTCOMES.html`. |
| `metacheck_run\` | Remote metacheck report + ChetaMeck + plagiarism reports + GROBID XML / console log / pipeline JSON. Open the `.html` reports in a browser. |
| `ReproAI check\` | ReproAI reproducibility report (`REPROAI_REPORT.html`) + machine-readable findings (`risk_register.json`) + package architecture (`architecture_report.json`). |
| `ANNOTATED_manuscript.html` | The manuscript with the findings highlighted inline and a comment panel. |
| `findings.json` | The per-submission inputs for the form filler (status + comment for every row, plus the author summary and the `outcomes` summary sections). |

## How the checks were run

- **metacheck (remote server)** + **ChetaMeck:** the manuscript PDF converted to TEI XML
  via GROBID, and checked with the hosted metacheck server
  (`https://metacheckserve.metacheck.src.surf-hosted.nl`) and the Python ChetaMeck engine.
- **Plagiarism / text-overlap:** compared the manuscript against open full texts in
  Europe PMC / OpenAlex — **0.0% overlap** (green). No local PDF folder / API email was
  supplied, so this ran online-only.
- **ReproAI (live R run, R 4.6.1):** cloned the reproduction repo
  (`github.com/mariekluenter/like_me_study_reproduction`), re-ran the headline
  memory-naming-task model end-to-end from the shipped reproduction data, loaded the
  Study 3 preregistered model objects, and compared everything to the manuscript and to
  the reproduction's own rendered HTML. **Verdict: REPRODUCIBLE** (headline result
  reproduces exactly; two P2/P3 findings). See `ReproAI check\REPROAI_REPORT.html`.
- **URLs / preregistrations:** all 19 URLs in the main text verified live (HTTP 200);
  the 7 original-study preregistration links resolve; the Study 3 passive preregistration
  (`drb6f`) registered 2021-10-11, matching the manuscript.
- **References:** all 10 references verified against CrossRef / DOI resolution.
- **Preregistration-vs-reported comparison:** the reproduction itself is not
  preregistered (disclosed); the original study was partly preregistered, and the
  authors map each preregistration to the reported study and list the deviations
  (Studies 2 & 3 reported analyses differ from prereg; the main omnibus analyses were
  not preregistered). See `Editorial_Assessment.md` §3/§5.
- **Submission-guideline compliance:** checked against the R2 Submission Preparation
  Checklist and Author Guidelines (21-word transparency statement, file-drawer statement,
  formal CRediT, preprint DOI/badges/reporting guidelines, reproducibility
  instructions, ethics statement, connection to the original authors). See
  `Editorial_Assessment.md` §6.

## Explicitly NOT checked (see Editorial_Assessment.md §7)

- Editorial Board's own plagiarism screening (Grammarly); an automated
  text-overlap check WAS run instead (0.0% overlap, green).
- Problematic Paper Screener, PubPeer author screening.
- Independent re-fit of the original Brough et al. Study 1/2/4 models (relied on the
  reproduction's own rendered HTML for the Study 3 original-model value; the primary
  claims were re-run live).
- The exact raw→clean data mapping for all five original studies (the reproduction
  reports several non-reproducibility points of its own, e.g. the Study 4 `TrialType`
  issue and the memory preprocessing script's hard-coded participant IDs).
- Original-study preregistration dates vs data-collection timestamps beyond confirming
  the Study 3 passive preregistration (2021-10-11) matches the manuscript.
- Whether the original authors' ethics approvals cover this re-analysis (the manuscript
  should state its own ethics status).

## Reusable tooling & runbook

- **`R2 Initial Check\CHECK_RUNBOOK.md`** — step-by-step instructions for running
  this whole check on any submission.
- **`R2 Initial Check\_tools\run_checks.py`** — one command to run metacheck +
  ChetaMeck + plagiarism.
- **`R2 Initial Check\_tools\check_links.py`** — verify the manuscript's URLs and
  fetch the preregistration date.
- **`R2 Initial Check\_tools\build_outcomes.py`** — generate `OUTCOMES.html`.
- **`R2 Initial Check\_tools\fill_form.py`** + **`findings.json`** — fills the
  editorial form from a config file.
- **`R2 Initial Check\_tools\annotate_manuscript.py`** — generate
  `ANNOTATED_manuscript.html`.
- **`R2 Initial Check\_tools\NOT_CHECKED.md`** — the standard "what I did not
  check" list.
