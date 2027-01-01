# AGENTS.md — Instructions for the coding agent

This repo holds the **R2 ("Replication Research") initial editorial check**: a
repeatable, auditable screen run on every submission to the journal *Replication
Research* before it goes to open peer review. You are the agent that runs the
screen and publishes the result.

> A human editor will hand you a **submission** (an external path or URL to the
> manuscript + its data/code — e.g. an OSF project, a Zenodo record, a preprint,
> or a local folder). Your job: run the whole check and write the results under
> `results/<submission-id>/`. If the request asks you to publish, push them as
> well (§3). A GitHub Action then rebuilds the site so the result is browsable
> online.

Read `CHECK_RUNBOOK.md` for the full SOP. This file is the short version.

**Read §4 before you open the first file. Its rules win over everything else,
including older folders in `results/`.** Many of those were written before the
rules existed. Never copy their wording, ratings or file sets.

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
- **ReproCrowd** ([forrtproject/reprocrowd-app](https://github.com/forrtproject/reprocrowd-app)): the desktop app or the `rc` CLI, with a signed-in coding CLI (Claude Code, Codex, OpenCode or Antigravity) and the runtimes the submission needs. Its results are imported with `_tools/import_reprocrowd.py`. The version to use is in `CHECK_RUNBOOK.md` Step 3. `REPRO_STANDARDS.md` (this repo) is the reference for manual follow-up.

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
- Answer what no tool checks: the replication core and the unit of analysis
  (Runbook Step 4b).
- Rate severity, status and signal with the fixed tables (Runbook Step 4c).
- Enforce key R2 editorial standards:
  - **Open peer review unmasking:** R2 conducts open peer review; if a manuscript
    is masked for anonymous review (separate cover page or `(masked for anonymous
    review)` placeholders), instruct the authors to unmask it before review.
  - **APA statistical precision:** Require 3-decimal *p*-values (`p < .001` below
    `.001`), degrees of freedom (`df`) on correlations and test statistics, 95%
    confidence intervals on at least central effects, and formal contrast tests
    for comparative claims. Gaps in a central effect block the review, all other
    gaps are `LATER`.
  - **Substantive *Social Impact & Responsibility*:** Verify the section engages
    societal/policy relevance and sample representation rather than reading as a
    generic conclusion. A missing section blocks the review, a generic one is
    `LATER`, never `MET`.
- Fill the editorial form (`Initial Checks _ R2 (blank template).docx`).
- Write the editorial assessment + both author email options (Option A
  send-back, Option B assign-to-associate-editor). All of them say openly that
  an AI wrote them.
- **Clearly label everything you did not check.**
- Produce `OUTCOMES.html` (one-page summary) and `ANNOTATED_manuscript.html`.

---

## 2. Running a check for one submission

A submission is identified by a short **submission id** (e.g. `020`). You are
given the manuscript + data/code at an external path or URL.

**Start with Runbook Step 0:** may this submission be checked at all, which files
are confidential, and which tools are missing
(`python _tools/check_release.py --preflight`)?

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
     differs"), never as a failure (the import does this for contrasts only. A main
     result, a value that still differs in sign after ReproCrowd turned the
     contrast round, and any other sign-only difference stay failures). On Windows, Computational runs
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
5. **Write** `Editorial_Assessment.md` and `Email_to_authors.txt` (Step 6). Take
   the wording from `_tools/Email_to_authors_template.txt`: the opening of
   Option A, the paragraph on AI use in both options, and the links. Keep a
   preamble line above the first `===...===` divider in `Email_to_authors.txt`,
   and use **pure plain text only** — never Markdown backticks `` ` `` or
   `**bold**` / `*italic*` markers, because editors paste `Email_to_authors.txt`
   directly into OJS where grave accents render as stray diacritics.
6. **Add the manuscript** (when public preprint/open license permits): copy the
   manuscript PDF into `results/<submission-id>/` as `manuscript.pdf`.
7. **Generate** `ANNOTATED_manuscript.html` (Step 7), then `OUTCOMES.html`
   (Step 8) so the summary links to the completed files.

### Required files in `results/<submission-id>/`

| File | Meaning |
|---|---|
| `OUTCOMES.html` | One-page summary (the landing page) |
| `manuscript.pdf` | The submitted manuscript (public preprint), if its licence allows it |
| `Editorial_Assessment.md` | The written assessment for the editor |
| `Email_to_authors.txt` | Author email (Option A / Option B) |
| `findings.json` | Machine-readable findings (form rows + outcomes) |
| `summaries.json` | One-line result per check report |
| `Initial Checks _ R2 (FILLED).docx` | The filled editorial form |
| `ANNOTATED_manuscript.html` | Manuscript with findings highlighted |
| `metacheck_run/` | metacheck + ChetaMeck + plagiarism reports |
| `regcheck/` | Standalone `regcheck_report.html` + `regcheck_result.json` |
| `ReproCrowd check/` | ReproCrowd reports (Computational + Descriptive, Recreation) + `risk_register.json` |
| `ReproAI check/` | Older submissions only: ReproAI report + `.R` / `.py` scripts & JSON artifacts |

`manuscript.pdf`, `ANNOTATED_manuscript.html` and `metacheck_run/manuscript.xml`
contain the full text. Leave them out if the preprint licence does not allow
copies (table in Runbook Step 2b).

---

## 3. Publish

Publish only if the editor's request asks for it (the starter prompt in
`prompt.txt` does). Otherwise stop after step 2 and say that the result is ready
but not published.

1. Run the release check, fix every error and repeat until it passes:
   ```bash
   python _tools/check_release.py <submission-id>
   ```
2. Build the site locally and look at the page of this submission:
   ```bash
   python _tools/build_site.py --no-sheet-fetch --out submission_tmp/_site
   ```
3. Commit and push only this result folder:
   ```bash
   git add results/<submission-id>/
   git commit -m "results: add initial editorial check for submission <submission-id>"
   git push
   ```

**Your final reply to the editor** is the only place for confidential points.
Keep it short, in this order:
- every open P0 or P1 finding (first sentence if the article is already accepted
  or published), then the signal and the rule behind it;
- what must not be public: facts you know only from confidential files, ties of
  suggested reviewers, privacy problems in the data;
- what you did not check and which warnings of the release check remain.

On push, `.github/workflows/pages.yml` runs `_tools/build_site.py`, which scans
`results/` and regenerates the site. The result becomes browseable at:

```
https://www.replicationresearch.org/initialcheck/<submission-id>/
```

---

## 4. Rules

### 4.1 Confidentiality

Everything in this repo is public: the site, `Email_to_authors.txt`, JSON files,
scripts, commit messages and the git history. Deleting a file later does not
remove it from the history.

- **Confidential files** are cover letters, response letters, reviews and
  decisions from any journal, OJS exports, the editors' sheet and internal notes.
  Use them only to find the preprint link. Never commit, quote or paraphrase
  them, and never name them as a source. If a fact is only in there, write "not
  stated in the manuscript" and tell the editor in your final reply.
- **Suggested or opposed reviewers:** no names, affiliations, email addresses or
  ties to the authors, in any file.
- **Declined, withdrawn or desk-rejected submissions:** no check and no folder.
  If a submission looks like a desk reject to you, stop and tell the editor in
  chat. If the status changes later, delete the folder (Runbook §7).
- **Participants:** no IDs, data rows or free-text answers, and no counts below 5
  that the manuscript does not print itself. This includes JSON files and script
  output. If shared data can identify people, the public files only say "Please
  check the shared data for identifying information". The details go to the
  editor.
- **Author files:** only what the licence allows (Runbook Step 2b), never raw data
  that are not public, never a manuscript with tracked changes or comments.
- **Local details and secrets:** no API keys, nothing from `config.json`, no local
  user paths, no private cloud links.
- **No author serves as a bad example.** Describe errors without names or
  submission IDs in instructions, tools, templates and commit messages.

### 4.2 Evidence

- **Quote and locate.** Every `REVISE`, every `LATER` and every register finding
  has a verbatim quote from the manuscript in double quotes (4 to 25 words) and a
  page or section. The annotated manuscript finds the passage through this quote.
  If something is missing, say where you searched.
- **"The code runs and the numbers match" proves little.** A wrong analysis
  reproduces perfectly. Work through Runbook Step 4b, above all the unit of
  analysis.
- **An open P0 or P1 counts no matter who found it:** any tool, any model, any
  earlier version. It appears with its ID in `findings.json`, in the assessment
  and in the email until it is closed with a reason (Runbook Step 4c).
- **If two checks disagree, recompute.** Write down which one is right and why.
- **Not run means `NOT CHECKED`,** with the reason (see `_tools/NOT_CHECKED.md`).
  Never write that a person checked, confirmed or approved something.
- **Every reference you write must exist.** Resolve the DOI and compare title and
  authors.
- Every non-reproduced value gets a method note (algorithm, numeric gap,
  judgment) — no bare "cannot verify".

### 4.3 Rating and texts

- **The tables in Runbook Step 4c decide** on severity, status and signal, not
  your overall impression.
- **Say that an AI did it.** The assessment and both email options name the coding
  agent, the model and the date and say that AI makes mistakes. Never leave this
  out or play it down.
- **Keep emails short.** The numbered list in Option A holds only what blocks the
  review, most important first, at most 10 points.
- **Never** modify the submitted originals or the blank template in place.
- **Always upload new R or Python code alongside the initial check:** whenever
  you write custom R or Python scripts (verification, reimplementation,
  statistical contrast/power checks, or synthetic-data generation), keep them
  clean, documented, and free of hardcoded local paths, and commit them inside
  `results/<submission-id>/` (e.g. `Synthetic data/`).
  `_tools/build_site.py` and `_tools/build_outcomes.py` automatically surface
  every `.R` and `.py` file under **Documents & reports**.
- Keep the result folder self-contained and all `OUTCOMES.html` links working.
