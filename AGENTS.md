# AGENTS.md — Instructions for the coding agent

This repo holds the **R2 ("Replication Research") initial editorial check**: a
repeatable, auditable screen run on every submission to the journal *Replication
Research* before it goes to peer review. You are the agent that runs the screen
and publishes the result.

> A human editor will hand you a **submission** (an external path or URL to the
> manuscript + its data/code — e.g. an OSF project, a Zenodo record, a preprint,
> or a local folder). Your job: run the whole check, write the results under
> `results/<submission-id>/`, and push them. A GitHub Action then rebuilds the
> site so the result is browsable online.

Read `CHECK_RUNBOOK.md` for the full SOP. This file is the short version.

---

## 0. One-time setup

1. Clone this repo.
2. Copy the config template and fill in your machine's paths:
   ```bash
   cp config.example.json config.json
   ```
   `config.json` is git-ignored. It holds `metacheck_dir`, `python`, `rscript`,
   `reproai_dir`, `metacheck_server`, `reproai_standards`, plus optional
   `regcheck_url`, `regcheck_api_key` (never commit keys),
   `regcheck_dimension_set`, and `regcheck_visibility`. Only `metacheck_dir`
   is strictly needed by the scripts; the rest are for the runbook commands.
3. Check you can import the metacheck pipeline:
   ```bash
   <python> _tools/run_checks.py --help
   ```
   This prints the usage (and confirms `metacheck_dir` resolves). It will exit
   with an error if `metacheck_dir` is missing.

Dependencies (all external, documented in `CHECK_RUNBOOK.md` §1):
- **metacheck** (R package) + **ChetaMeck** (Python) — via the metacheck venv.
- **GROBID** (a free server, auto-detected) — for PDF parsing.
- **RegCheck.app** ([Jamie Cummins et al.](https://github.com/JamieCummins/regcheck)) — API key in `config.json` (`regcheck_api_key`) or `REGCHECK_API_KEY` for automatic preregistration comparison (`_tools/run_regcheck.py`). If unset when running the check, tell the user clearly that setup is required and how it works (sign in at `https://regcheck.app/login` -> Profile -> `rc_live_...` -> `config.json` `"regcheck_api_key"`, or prompt via `request_secret` if supported).
- **ReproAI** reproducibility check + `REPRO_STANDARDS.md` (this repo).

---

## 1. The task prompt

The original prompt an editor uses is in `prompt.txt`. It tells you to:

- Run metacheck / ChetaMeck / plagiarism on the manuscript.
- Verify URLs + preregistration.
- Run the ReproAI reproducibility check (and go beyond "the code runs": look for
  the four failure modes in `REPRO_STANDARDS.md` §2–§3).
- Compare preregistration vs the reported study (if preregistered).
- Fill the editorial form (`Initial Checks _ R2 (blank template).docx`).
- Write the editorial assessment + the author email (send-back OR
  assign-to-associate-editor).
- **Clearly label everything you did not check.**
- Produce `OUTCOMES.html` (one-page summary) and `ANNOTATED_manuscript.html`.

---

## 2. Running a check for one submission

A submission is identified by a short **submission id** (e.g. `020`). You are
given the manuscript + data/code at an external path or URL.

1. **Work on a copy, never the originals.** Download/clone the submission into a
   temp working folder (e.g. `submission_tmp/`, git-ignored). Keep an untouched
   reference copy (`extracted/`).
2. **Create the result folder**:
   ```bash
   mkdir -p results/<submission-id>/
   ```
3. **Run the checks** following `CHECK_RUNBOOK.md` Steps 1–4, writing all reports
   into `results/<submission-id>/`:
   - `metacheck_run/` (metacheck + ChetaMeck + plagiarism HTML/JSON/XML;
     `metacheck_ref_consistency.html` is the reference-consistency report;
     `regcheck_report.html` + `regcheck_result.json` when `RegCheck.app` ran
     or when setup was missing)
   - **If `regcheck_result.json` has `"status": "skipped_no_api_key"`:** leave the
     generated setup-required notice in `regcheck_report.html` and
     `OUTCOMES.html`, record it under "What I did NOT check" in
     `Editorial_Assessment.md`, and tell the user prominently in your final
     reply that `RegCheck.app` API key setup is needed and how it works (auto-detects
     preregistrations and submits privately to `https://regcheck.app/api/v1/compare`
     once `regcheck_api_key` is added to git-ignored `config.json` or `REGCHECK_API_KEY`).
   - `ReproAI check/` (REPROAI_REPORT.html + JSON artifacts)
   - **Before using the authors' data/code** (Step 2b) verify the **license and
     any data-use terms** — especially anything that forbids automated/AI
     processing or redistribution. If a restriction blocks a check, record it as
     NOT CHECKED / "would require permission" and say why in the assessment.
4. **Fill the form** (Step 5): put `findings.json` in the result folder, then run
   `fill_form.py` to produce `Initial Checks _ R2 (FILLED).docx`.
5. **Write** `Editorial_Assessment.md` and `Email_to_authors.txt` (Step 6).
6. **Generate** `OUTCOMES.html` (Step 7) and `ANNOTATED_manuscript.html`
   (Step 8).
7. **Add the manuscript** (a preprint, so public): copy the manuscript PDF into
   `results/<submission-id>/` as `manuscript.pdf`.
8. Make sure a `findings.json` exists (title, submission id, date, the form rows
   and the `outcomes` summary sections) — `build_outcomes.py` reads it.

### Required files in `results/<submission-id>/`

| File | Meaning |
|---|---|
| `OUTCOMES.html` | One-page summary (the landing page) |
| `manuscript.pdf` | The submitted manuscript (public preprint) |
| `Editorial_Assessment.md` | The editor's written assessment |
| `Email_to_authors.txt` | Author email (Option A / Option B) |
| `findings.json` | Machine-readable findings (form rows + outcomes) |
| `summaries.json` | One-line result per check report |
| `Initial Checks _ R2 (FILLED).docx` | The filled editorial form |
| `ANNOTATED_manuscript.html` | Manuscript with findings highlighted |
| `metacheck_run/` | metacheck + ChetaMeck + plagiarism reports (plus `metacheck_ref_consistency.html` and `regcheck_report.html`) |
| `ReproAI check/` | ReproAI report + JSON artifacts |

---

## 3. Publish

The results are committed to git; the site is built automatically by GitHub
Actions.

```bash
git add results/<submission-id>/
git commit -m "initial check: <submission-id> (<title>)"
git push
```

On push, `.github/workflows/pages.yml` runs `_tools/build_site.py`, which scans
`results/` and regenerates the site. The result becomes browseable at:

```
https://www.replicationresearch.org/initialcheck/<submission-id>/
```

---

## 4. Rules

- **Never** modify the submitted originals or the blank template in place.
- **Never** commit raw data unless it is public / part of the package.
- Label everything you did **not** check (see `_tools/NOT_CHECKED.md`).
- Every non-reproduced value gets a method note (algorithm, numeric gap,
  judgment) — no bare "cannot verify".
- Keep the result folder self-contained and the `OUTCOMES.html` links working.
