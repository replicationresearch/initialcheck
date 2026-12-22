# AGENTS.md — Instructions for the coding agent

This repo holds the **R2 ("Replication Research") initial editorial check**: a
repeatable, auditable screen run on every submission to the journal *Replication
Research* before it goes to open peer review. You are the agent that runs the
screen and publishes the result.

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
   `reprocrowd_rc`, `metacheck_server`, plus optional
   `regcheck_url`, `regcheck_api_key` (never commit keys),
   `regcheck_dimension_set`, and `regcheck_visibility`. Only `metacheck_dir`
   is strictly needed by the scripts; the rest are for the runbook commands.
3. From the repository root, use the pipeline environment to check the
   configured `metacheck_dir` and imports. The help command only prints usage.
   ```bash
   python -c "import sys; sys.path.insert(0, '_tools'); import run_checks; run_checks.load_pipeline()"
   ```

Dependencies (all external, documented in `CHECK_RUNBOOK.md` §1):
- **metacheck** (R package / ScienceVerse server) + **ChetaMeck** (Python) + **PlagCheck** — via the metacheck venv.
- **GROBID** (a free server, auto-detected) — for PDF parsing.
- **RegCheck.app** ([Jamie Cummins et al.](https://github.com/JamieCummins/regcheck)) — API key in `config.json` (`regcheck_api_key`) or `REGCHECK_API_KEY` for automatic preregistration comparison (`_tools/run_regcheck.py`). If unset when running the check, tell the user clearly that setup is required and how it works (sign in at `https://regcheck.app/login` -> Profile -> `rc_live_...` -> `config.json` `"regcheck_api_key"`, or prompt via `request_secret` if supported).
- **ReproCrowd** ([forrtproject/reprocrowd-app](https://github.com/forrtproject/reprocrowd-app)): the desktop app or the `rc` CLI, with a signed-in coding CLI (Claude Code, Codex, OpenCode or Antigravity) and the runtimes the submission needs. Its results are imported with `_tools/import_reprocrowd.py`. The version to use is in `CHECK_RUNBOOK.md` Step 3 (not pinned yet). `REPRO_STANDARDS.md` (this repo) is the reference for manual follow-up.

---

## 1. The task prompt

The starter prompt an editor uses is in `prompt.txt`. It tells you to:

- Run metacheck / ChetaMeck / plagiarism / RegCheck.app on the manuscript.
- Verify URLs + preregistration.
- Run the three ReproCrowd checks (Computational first, then Descriptive and
  Recreation) and import them with `_tools/import_reprocrowd.py`
  (`CHECK_RUNBOOK.md` Step 3).
- Compare preregistration vs the reported study (if preregistered, combining
  `RegCheck.app` output with direct script/protocol verification).
- Enforce key R2 editorial standards:
  - **Open peer review unmasking:** R2 conducts open peer review; if a manuscript
    is masked for anonymous review (separate cover page or `(masked for anonymous
    review)` placeholders), instruct the authors to unmask it before review.
  - **APA statistical precision:** Require 3-decimal *p*-values (`p < .001` below
    `.001`), degrees of freedom (`df`) on correlations and test statistics, 95%
    confidence intervals on at least central effects, and formal contrast tests
    for comparative claims.
  - **Substantive *Social Impact & Responsibility*:** Verify the section engages
    societal/policy relevance and sample representation rather than reading as a
    generic conclusion.
- Fill the editorial form (`Initial Checks _ R2 (blank template).docx`).
- Write the editorial assessment + the author email (Option A send-back OR
  Option B assign-to-associate-editor).
- **Clearly label everything you did not check.**
- Produce `OUTCOMES.html` (one-page summary) and `ANNOTATED_manuscript.html`.

---

## 2. Running a check for one submission

A submission is identified by a short **submission id** (e.g. `020`). You are
given the manuscript + data/code at an external path or URL.

1. **Work on a copy, never the originals.** Download/clone the submission into a
   temp working folder (e.g. `submission_tmp/<id>/`, git-ignored). On Windows,
   run `Unblock-File` on copied `.docx` files and set `$w.AutomationSecurity = 3`
   with a timeout when converting `.docx -> .pdf` via headless Word COM so
   Protected View never hangs.
2. **Create the result folder**:
   ```bash
   mkdir -p results/<submission-id>/
   ```
3. **Run the checks** following `CHECK_RUNBOOK.md` Steps 1–4, writing all reports
   into `results/<submission-id>/`:
   - `metacheck_run/` (metacheck + ChetaMeck + plagiarism HTML/JSON/XML;
     `metacheck_ref_consistency.html` is the reference-consistency report)
   - `regcheck/` (`regcheck_report.html` + `regcheck_result.json` when `RegCheck.app` ran
     or when setup was missing)
   - **If `regcheck_result.json` has `"status": "skipped_no_api_key"`:** leave the
     generated setup-required notice in `regcheck_report.html` and
     `OUTCOMES.html`, record it under "What I did NOT check" in
     `Editorial_Assessment.md`, and tell the user prominently in your final
     reply that `RegCheck.app` API key setup is needed and how it works (auto-detects
     preregistrations and submits privately to `https://regcheck.app/api/v1/compare`
     once `regcheck_api_key` is added to git-ignored `config.json` or `REGCHECK_API_KEY`).
   - `ReproCrowd check/` (written by `_tools/import_reprocrowd.py`:
     `original_code/report.html` for Computational + Descriptive,
     `recreation/report.html`, and `risk_register.json`). Run all three checks;
     Computational is the priority. Report its verdict as ReproCrowd gives it,
     labelled **Judged by AI** (a substantive verdict, not "inconclusive" and not
     "machine-confirmed"); report Recreation's first blind attempt and the
     outcome after informed revisions, with the blinding status; mention a
     contrast printed with the opposite sign only softly ("sign convention
     differs"), never as a failure (the import does this for contrasts only; any
     other sign-only difference stays a failure). On Windows, Computational runs
     without an OS sandbox and Recreation's blinding is recorded as
     `unverified`. The import copies the reports by default (R2 requires a
     public preprint).
   - **Before using the authors' data/code** (Step 2b) verify the **license,
     privacy/re-identification risks, and any data-use terms** — especially
     anything that forbids automated/AI processing or redistribution. When
     human-subjects consent prevents public raw-data sharing, recommend or verify
     a synthetic dataset (e.g. via <https://www.replicationresearch.org/synth/>,
     placed under `results/<submission-id>/Synthetic data/`).
4. **Fill the form** (Step 5): put `findings.json` in the result folder (`"summary"`
   must be a JSON list of paragraphs ending with `Desk-stage signal: ...`), then
   run `fill_form.py` to produce `Initial Checks _ R2 (FILLED).docx`.
5. **Write** `Editorial_Assessment.md` and `Email_to_authors.txt` (Step 6,
   following `_tools/Email_to_authors_template.txt`; keep a preamble line above
   the first `===...===` divider in `Email_to_authors.txt`, and use **pure plain
   text only** — never Markdown backticks `` ` `` or `**bold**` / `*italic*`
   markers, because editors paste `Email_to_authors.txt` directly into OJS where
   grave accents render as stray diacritics). Open Option A with:
   `Thank you for submitting "[Title]" to Replication Research. Your [replication type] of [Author (Year)] fits the journal's scope well. We have completed our initial editorial assessment (for details see https://zenodo.org/records/18229852) and would like you to revise the following points before we send it out for peer review. Please submit your revised manuscript alongside a point-by-point response letter in the journal system and update the preprint accordingly. I understand that this is quite a long list, please do not hesitate to reach out if anything is unclear.`
6. **Add the manuscript** (when public preprint/open license permits): copy the
   manuscript PDF into `results/<submission-id>/` as `manuscript.pdf`.
7. **Generate** `ANNOTATED_manuscript.html` (Step 7), then `OUTCOMES.html`
   (Step 8) so the summary links to the completed files.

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
| `metacheck_run/` | metacheck + ChetaMeck + plagiarism reports |
| `regcheck/` | Standalone `regcheck_report.html` + `regcheck_result.json` |
| `ReproCrowd check/` | ReproCrowd reports (Computational + Descriptive, Recreation) + `risk_register.json` |
| `ReproAI check/` | Older submissions only: ReproAI report + `.R` / `.py` scripts & JSON artifacts |

---

## 3. Publish

The results are committed to git; the site is built automatically by GitHub
Actions.

```bash
git add results/<submission-id>/
git commit -m "results: add initial editorial check for submission <submission-id>"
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
- **Never** commit unpublished raw data, private cover letters, or suggested
  reviewers' private email addresses.
- Label everything you did **not** check (see `_tools/NOT_CHECKED.md`).
- Every non-reproduced value gets a method note (algorithm, numeric gap,
  judgment) — no bare "cannot verify".
- **Always upload new R or Python code alongside the initial check:** whenever
  you write custom R or Python scripts (verification, reimplementation,
  statistical contrast/power checks, or synthetic-data generation), keep them
  clean, documented, and free of hardcoded local paths, and commit them inside
  `results/<submission-id>/` (e.g. `Synthetic data/`).
  `_tools/build_site.py` and `_tools/build_outcomes.py` automatically surface
  every `.R` and `.py` file under **Documents & reports**.
- Keep the result folder self-contained and all `OUTCOMES.html` links working.
