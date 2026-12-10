# R2 Initial Editorial Check

A repeatable, auditable **initial editorial screen** for submissions to
*Replication Research* (R2), run before a manuscript goes to peer review.

Each submission is checked for technical quality (references, statistics, effect
sizes, URLs, retractions, OSF links), text overlap / plagiarism, URL and
preregistration verification, faithfulness to the preregistration, and whether
the shipped code/data actually reproduces the reported numbers (ReproAI). The
output is a filled editorial form, a written assessment, an author email, an
annotated manuscript, and a single-page `OUTCOMES.html` summary.

## What's here

- `CHECK_RUNBOOK.md` — the standard operating procedure (the full how-to).
- `REPRO_STANDARDS.md` — the reproducibility-check standards (moved here from
  the ReproAI tool).
- `AGENTS.md` — short instructions for a coding agent that runs the check.
- `prompt.txt` — the original prompt an editor hands to the agent.
- `_tools/` — the reusable scripts (`run_checks`, `run_regcheck`, `check_links`,
  `fill_form`, `build_outcomes`, `annotate_manuscript`, `build_site`) + the
  `findings_template.json` and the `NOT_CHECKED.md` checklist.
- Automated preregistration comparison uses [RegCheck.app](https://regcheck.app)
  ([Jamie Cummins et al.](https://github.com/JamieCummins/regcheck)) via
  `_tools/run_regcheck.py` when `regcheck_api_key` is set in `config.json` (or
  `REGCHECK_API_KEY`).
- `Initial Checks _ R2 (blank template).docx` — the blank editorial form.
- `results/<submission-id>/` — one folder per checked submission, browsable.
- `config.example.json` — machine-specific paths (copy to `config.json`).
- `.github/workflows/pages.yml` — builds the browseable site from `results/`.

## License

[CC BY 4.0](LICENSE).

## Usage

See `AGENTS.md` (short) and `CHECK_RUNBOOK.md` (full).

Quick start for an operator:
1. `cp config.example.json config.json` and set your `metacheck_dir`.
2. Point your coding agent at this repo and at the submission (path or URL).
3. The agent runs the check, writes `results/<submission-id>/`, and pushes.
4. The result appears online (see below).

## Browse the results

The site lists every checked submission. After a push, GitHub Actions rebuilds
it from `results/`:

- https://www.replicationresearch.org/initialcheck/
- https://www.replicationresearch.org/initialcheck/<submission-id>/

(The GitHub Pages default is `https://replicationresearch.github.io/initialcheck/`;
the custom domain `www.replicationresearch.org/initialcheck/` is already wired up.)
