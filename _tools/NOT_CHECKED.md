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
- **ReproCrowd certification bundle** — not produced (the ReproAI reproducibility
  report is provided instead).
- **Original-study background numbers** (e.g. the original sample size, effect
  sizes, and descriptive values the authors compare against) — taken as given from
  the original paper, not independently recomputed.
- **Pixel-level figure content** — figures are validated via their underlying
  statistics, not regenerated/compared pixel-wise.
- **Demographics / person-level claims** that are not in the shipped data (e.g.
  age/sex, exclusions) — not verifiable from the package.
- **Data-repository contents beyond existence** — the presence and usability of
  data/code are checked by the ReproAI reproducibility check, but the screen does
  not audit every file.
- **Raw→clean semantic label correctness is NOT assumed.** Where a package ships a
  raw export and a "clean" file, the ReproAI check re-derives the mapping by value
  and cross-checks the condition/block/timepoint labels against ≥2 independent
  sources (author syntax/RENAME, questionnaire pages, log/randomiser output); it
  does not take the clean file's labels as given. This is the same discipline as
  `REPRO_STANDARDS.md` §2.
