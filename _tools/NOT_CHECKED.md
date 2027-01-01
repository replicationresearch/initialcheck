# Standard "What I did NOT check" list (R2 initial editorial screen)

Paste this into the editorial assessment and adjust for the specific submission.
These checks are the ones the initial editorial screen does **not** perform, so
they must be labelled clearly and, where relevant, handed to the handling editor.

- **Confirmation by a person** — an AI agent wrote this check. No person has
  confirmed it yet (see "Editor sign-off" in the assessment).
- **Checks that failed or could not run** — name each one with the reason (e.g. no
  Stata licence, restricted data, server down). The rows they cover are
  `NOT CHECKED`. *(Remove this item if everything ran.)*
- **Editorial Board's plagiarism screening** (e.g. Grammarly) — the automated
  editorial screen runs its own licence-free text-overlap check (plagcheck,
  open full texts + optional local-PDF folder), but the Board's own screening
  is not part of this screen.
- **Automated RegCheck.app preregistration comparison** *(remove this item if
  `regcheck_result.json` shows `"status": "completed"`)* — not run when no
  `REGCHECK_API_KEY` / `config.json` `"regcheck_api_key"` is configured; requires
  one-time API key setup from `https://regcheck.app/login` (see `regcheck_report.html` / `OUTCOMES.html`).
- **Problematic Paper Screener** — not run (no access to the tool).
- **PubPeer author screening** — not performed.
- **ReproCrowd results not reviewed by a person** — the Computational verdict is
  labelled *Judged by AI*: its mappings, repairs and blockers were made by a
  model and not reviewed (remove this item if the verdict was endorsed and says
  *Judged by a person*). Results ReproCrowd could not check are listed in its
  reports under "What was not checked".
- **ReproCrowd archive and publication** — no shareable archive, Zenodo deposit
  or package-database submission was made during the initial check.
- **Original-study background numbers** (e.g. the original sample size, effect
  sizes, and descriptive values the authors compare against) — taken as given from
  the original paper, not independently recomputed.
- **Pixel-level figure content** — figures are validated via their underlying
  statistics, not regenerated/compared pixel-wise.
- **Demographics / person-level claims** that are not in the shipped data (e.g.
  age/sex, exclusions) — not verifiable from the package.
- **Data-repository contents beyond existence** — the presence and usability of
  data/code are checked by the ReproCrowd checks, but the screen does not audit
  every file.
- **Raw vs processed data** — Recreation starts from the raw data; no check
  compares the shipped processed files with the raw data, so a wrong
  condition/block label in a "clean" file is caught only if it changes a
  recreated result (see `REPRO_STANDARDS.md` §2 for a manual check).
- **Figures awaiting a visual check** — ReproCrowd compares figures only after a
  person attests them; unattested figures stay unchecked.
- **Code changed after the manuscript** — the code is run as currently deposited;
  differences caused by later revisions of the deposit are not separated
  automatically (compare the deposit's modification dates with the manuscript).
- **Privacy scan of the shared data** (e.g. IP addresses, free-text identifiers)
  — not automated; only the data-use terms are read (Step 2b).
