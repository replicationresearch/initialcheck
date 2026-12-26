# R2 Initial Editorial Check

A repeatable, auditable **initial editorial screen** for submissions to
*Replication Research* (R2), run before a manuscript goes to open peer review.

Each submission is screened across five automated/agentic layers plus a structured
25-item TOP 2025 / R2 editorial checklist:

| Logo | Engine | Scope |
| :---: | :--- | :--- |
| <img src="assets/checks/metacheck.png" alt="MetaCheck" height="36"> | **MetaCheck** | R package / hosted ScienceVerse server: statistical reporting (`statcheck`, exact *p*-values, non-significant *p* framing, marginal-significance phrasing, power, ethics detection). |
| <img src="assets/checks/chetameck.png" alt="ChetaMeck" height="36"> | **ChetaMeck** | Python reimplementation via GROBID TEI-XML: reference consistency and CrossRef accuracy, RetractionWatch screening, PubPeer reference lookup, miscitations, open-practices detection, and URL inventory. |
| <img src="assets/checks/plagcheck.png" alt="PlagCheck" height="36"> | **PlagCheck** | Licence-free open-corpus similarity check across Europe PMC and OpenAlex full texts (plus optional local PDF folders) with 9-word phrase search and 6-word shingle overlap. |
| <img src="assets/checks/regcheck.png" alt="RegCheck.app" height="36"> | **RegCheck.app** | [Jamie Cummins et al.](https://github.com/JamieCummins/regcheck): detects preregistrations (OSF registrations, attached protocol files, AsPredicted PDFs, clinical trial IDs) and runs dimension-by-dimension preregistration-vs.-manuscript comparison via `https://regcheck.app/api/v1/compare`. |
| <img src="assets/checks/reprocrowd.png" alt="ReproCrowd" height="36"> | **ReproCrowd** | [FORRT ReproCrowd](https://github.com/forrtproject/reprocrowd-app), three checks: **Computational** runs the authors' code and compares every selected reported result (verdicts labelled *Judged by AI* unless a person reviewed them); **Descriptive** compares the described methods with the scripts (advisory); **Recreation** rebuilds the analysis from the methods and raw data, first blind, then with documented revisions. Imported with `_tools/import_reprocrowd.py`. |

Submissions checked before ReproCrowd used **ReproAI**, an agent-run check following
[`REPRO_STANDARDS.md`](REPRO_STANDARDS.md); their `ReproAI check/` folders are still read
by the tools.

### Checklist Item Status Labels (`findings.json`)

| Label | Form Symbol | Meaning |
| :--- | :---: | :--- |
| `MET` | ✅ | Criterion is already satisfied at initial check. |
| `REVISE` | ⚠️ | Revise **before peer review** (pre-review / desk-stage author revision; Option A). The comment names what blocks the review. |
| `LATER` | ⏳ | Revise **during peer review** (flagged for Associate Editor & reviewers; Option B). Reviewers can work without it. |
| `NOT CHECKED` | ➖ | Optional manual Editorial Board check not run by the automated pipeline. |
| `N/A` | ➖ | Not applicable to the submission's article type or study design. |

Severity (P0 to P3), status and desk-stage signal follow fixed tables
([`CHECK_RUNBOOK.md`](CHECK_RUNBOOK.md) Step 4c). An AI agent runs the check and
writes the texts. The assessment and the emails say so, and the editors decide.

The pipeline outputs a populated Word assessment form
(`Initial Checks _ R2 (FILLED).docx`), a structured `Editorial_Assessment.md`,
ready-to-send correspondence templates (`Email_to_authors.txt`: Option A for
pre-review author revisions and Option B for Associate Editor assignment), an
inline-highlighted `ANNOTATED_manuscript.html`, and a single-page `OUTCOMES.html`
landing report published via GitHub Pages.

## Templates & Core Files

- [`TEMPLATE_Initial_Check_Report.html`](TEMPLATE_Initial_Check_Report.html) —
  **standalone, data-free checklist and report template** (with illustrative
  examples across all 5 engines, all 25 checklist rows, RegCheck.app output &
  setup notice, and Option A/B email templates; contains zero real author data).
- [`Initial Checks _ R2 (blank template).docx`](Initial%20Checks%20_%20R2%20(blank%20template).docx) &
  [`Initial Checks _ R2 (blank template).pdf`](Initial%20Checks%20_%20R2%20(blank%20template).pdf) —
  the blank v2.0 25-item editorial form (machine-fillable via `_tools/fill_form.py`).
- [`CHECK_RUNBOOK.md`](CHECK_RUNBOOK.md) — full standard operating procedure.
- [`REPRO_STANDARDS.md`](REPRO_STANDARDS.md) — reproducibility audit standards: the
  reference for manual follow-up on ReproCrowd findings, and the standard behind
  the older ReproAI results.
- [`AGENTS.md`](AGENTS.md) & [`prompt.txt`](prompt.txt) — instructions and starter
  prompt for a coding agent running the pipeline.
- `_tools/` — reusable Python scripts (`run_checks.py`, `run_regcheck.py`,
  `check_links.py`, `import_reprocrowd.py`, `fill_form.py`, `build_outcomes.py`, `annotate_manuscript.py`,
  `build_site.py`, `filter_ref_consistency.py`, `run_ref_consistency.py`) plus
  `findings_template.json`, `NOT_CHECKED.md`, and `check_release.py`, which tests a
  result folder before it is published.
- `config.example.json` — machine-specific configuration template (copy to
  git-ignored `config.json`).
- `results/<submission-id>/` — one self-contained folder per checked submission.

## Quick Start & RegCheck.app Setup

1. Copy the configuration template:
   ```bash
   cp config.example.json config.json
   ```
   Set `metacheck_dir` in `config.json` to the [manuscriptchecker](https://github.com/replicationresearch/manuscriptchecker)
   directory with `pipeline.py` and `config.py`. Use local paths appropriate
   for your system. Keep credentials outside version control.
2. **Configure `RegCheck.app` (strongly recommended):**
   - Sign in at <https://regcheck.app/login>, open **Profile**, and generate an API
     key (`rc_live_...`).
   - Save it in `config.json` under `"regcheck_api_key"` (or export
     `REGCHECK_API_KEY` in your environment). Defaults (`"regcheck_dimension_set":
     "psychology"`, `"regcheck_visibility": "private"`) can be adjusted in
     `config.json` or via CLI flags.
   - **What happens without an API key:** The rest of the pipeline still runs, and
     `_tools/run_regcheck.py` injects a prominent **"RegCheck.app API Key Setup
     Required"** banner into `regcheck/regcheck_report.html`, `OUTCOMES.html`, the built
     site page, and console output explaining that automated preregistration
     comparison was skipped and how to enable it.
3. **Set up ReproCrowd** for the reproducibility check: install the desktop app from
   the [ReproCrowd releases](https://github.com/forrtproject/reprocrowd-app/releases)
   (or use its `rc` CLI) and sign in to one supported coding CLI (Claude Code, Codex,
   OpenCode or Antigravity). See `CHECK_RUNBOOK.md` Step 3, including what differs
   on Windows (no OS sandbox; Recreation blinding recorded as unverified).
4. Point your coding agent (or run the commands in `CHECK_RUNBOOK.md`) at a
   submission folder or preprint/repository URL. The check writes
   `results/<submission-id>/` and tests it with `_tools/check_release.py`. If the
   prompt asks for publication, it pushes to `main`, which triggers
   `.github/workflows/pages.yml`.

## Testing the tools

Run the synthetic tests from the repository root with Python 3.12. They
block network calls and use temporary output directories. Node runs the
draft-editing test when available.

```bash
python -m pip install markdown==3.11.4 python-docx==1.2.0 requests==2.34.2
python -m unittest discover -s tests -v
```

## Browse Live Reports

- **Live archive:** <https://www.replicationresearch.org/initialcheck/>
- **Blank/worked HTML template:** <https://www.replicationresearch.org/initialcheck/TEMPLATE_Initial_Check_Report.html>
- **Per-submission report:** `https://www.replicationresearch.org/initialcheck/<submission-id>/`

## Credits & Related Resources

- **Zenodo archive (citeable form & pipeline):** Müller, M., Röseler, L., &
  Wallrich, L. (2026). *Initial Editorial Assessment Form and Automated Screening
  Pipeline (Replication Research)* (v2.0). Zenodo. <https://doi.org/10.5281/zenodo.17911972>
- **RegCheck.app:** Jamie Cummins et al. — <https://regcheck.app>
  ([source](https://github.com/JamieCummins/regcheck)).
- **MetaCheck:** René Bekkers, Lisa DeBruine, Daniel Lakens et al. —
  <https://github.com/scienceverse/metacheck> (<https://doi.org/10.59350/x5h3c-54450>).
- **ChetaMeck & PlagCheck runner:** <https://github.com/replicationresearch/manuscriptchecker>.
- **R2 Synthetic Data Generator** (for submissions where raw participant data cannot
  be shared publicly): <https://www.replicationresearch.org/synth/>
  ([source](https://github.com/replicationresearch/synth)).
- **TOP 2025 Guidelines:** Grant et al. (2025) — <https://doi.org/10.31222/osf.io/nmfs6_v2>.
- **R2 Journal Description:** Röseler et al. (2025) — <https://doi.org/10.5281/zenodo.17241396>.
- **GROBID** (PDF-to-TEI parsing), **CrossRef**, **RetractionWatch**, **Europe PMC**,
  and **OpenAlex**.

## License

[CC BY 4.0](LICENSE).
