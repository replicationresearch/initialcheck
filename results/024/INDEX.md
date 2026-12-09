# Initial Check Outputs — Shinskey (R1) conceptual replication of Slaughter & Boh (2001)

Generated 2026-11-19 for the initial editorial assessment of
*"Decalage in Infants' Search for a Person Versus an Object in a Delayed Response Task"*
(Dr Jeanne L Shinskey, Royal Holloway, University of London).

> **Version assessed.** This check was re-run against the **tracked-changes DOCX**
> (`Decalage in Search for Person vs Object unblinded R1.docx`, changes resolved to
> their accepted/final state) as the authoritative latest manuscript, superseding the
> blinded submitted PDF. The DOCX resolves two points from the earlier PDF-based check:
> the manuscript now contains a **Lay Summary** and a **"Social Impact and Responsibility"**
> section, and it **names the institution** (Royal Holloway, University of London).

> **Second check (2026-12-08).** The author then submitted a **pre-review revision**
> that addresses the points below and provides the previously-unavailable SPSS output
> (with syntax) and a retrospective G\*Power protocol. This second check is recorded in
> **§9** of `Editorial_Assessment.md` (reproducibility assessment + a combined
> resolution table that maps each initial finding to its status after revision). The
> author's revision files are in the `Pre-Review Revision\` subfolder. Key outcome: the
> analysis code and output are now available (output-level reproducibility is checkable)
> and the reported statistics were verified, but the **participant-level data remain
> unavailable** (consent not obtained) and **three Table 2 correlation errors** were
> found (see §9.2).

## Contents

| File | What it is |
|---|---|
| `Initial Checks _ R2 (blank template).docx` | Unmodified copy of the editorial template (for reference). |
| `Initial Checks _ R2 (FILLED).docx` | The completed Initial Editorial Assessment Form (all tables filled, + summary for authors). |
| `Editorial_Assessment.md` | The narrative editorial assessment, including the desk-stage signal and an explicit list of what was **not** checked. §9 records the second (pre-review revision) check. |
| `Email_to_authors.txt` | Two ready-to-use author emails: **Option A** (send back, numbered changes before peer review) and **Option B** (assign to an associate editor, findings + assessment). |
| `OUTCOMES.html` | **Single-page summary** of the whole check: links to the manuscript + every check report, a one-line result for each check, the desk-stage signal, and the two author email templates. Open this first. |
| `summaries.json` | The one-line summaries used by `build_outcomes.py` to make `OUTCOMES.html`. |
| `metacheck_run\` | The metacheck (remote server), ChetaMeck and plagiarism reports + GROBID XML / console log / pipeline JSON. Open the `.html` reports in a browser. |
| `ReproAI check\` | The ReproAI reproducibility assessment report (`REPROAI_REPORT.html`) and its machine-readable artifacts (risk_register / architecture_report / advisory_plan.json). |
| `ANNOTATED_manuscript.html` | The manuscript with the findings highlighted inline and a comment panel. |
| `findings.json` | The per-submission inputs for the form filler (status + comment for every row, plus the author summary). |
| `Pre-Review Revision\` | The author's revision materials (accepted/tracked manuscript, cover letter, SPSS output `.spv` + HTML export `AUSGABE.htm`, G\*Power protocol, supplementary materials) — reviewed in §9. |
| `Synthetic data\` | A **synthetic** dataset (no real participant data; consent not obtained) built reproducibly (seed `20241208`) solely from the published/SPSS summary statistics so the author and reviewers can verify the analysis pipeline. Includes `SYNTHETIC_DATA_GENERATION.html` (method + target-vs-achieved), `synthetic_data.csv` (22 rows, 31 AQS items), `generate_synthetic.py`, `verify_synthetic.py`, `synthetic_data.R` (base R verification/re-analysis script), `synthetic_data_spss.sps`, and `synthetic_targets.py`. Reproduces all behavioural, descriptive, item/theme, and Cronbach's alpha results to SPSS printed precision, and matches the corrected Table 2 Spearman matrix closely. |

## How the checks were run

- **metacheck / ChetaMeck:** the tracked-changes DOCX (changes accepted) converted to
  PDF and then TEI XML via GROBID, and checked with the hosted metacheck server
  (`https://metacheckserve.metacheck.src.surf-hosted.nl`, v0.4.4.25) and the Python
  ChetaMeck engine.
- **Plagiarism / text overlap:** compared the manuscript against open full texts
  in Europe PMC / OpenAlex — 0.0% overlap (green).
- **ReproAI:** the study has **no participant-level data** (parental consent for
  data sharing was not obtained) and **no analysis code** (SPSS), and was not
  preregistered. No independent re-analysis was possible; the assessment verified
  the internal consistency of the reported statistics, the correctness of the
  references (CrossRef), and the replication classification.
- **References / URLs:** all 40 reference DOIs verified against CrossRef (correct);
  8 have a malformed DOI prefix. The cover letter's preprint DOI
  (10.5281/zenodo.24321381) returns HTTP 404 (broken).
- **Manuscript text:** the accepted DOCX text was inspected; a stray/misplaced
  citation block opens the Participants section, and the demographics sentence has
  a copy-edit issue ("was73% White-British").

## Explicitly NOT checked (see Editorial_Assessment.md §7)

- Editorial Board's own plagiarism screening (Grammarly); an automated
  text-overlap check WAS run instead (0.0% overlap, green).
- Problematic Paper Screener, PubPeer author screening.
- ReproCrowd certification bundle (not produced; ReproAI report provided instead).
- The actual data and code (not available) — no independent re-analysis of the
  reported results was performed; only internal consistency was verified.
- The original study's (Slaughter & Boh, 2001) individual-level data (not
  available); the Fisher's exact direction comparison was checked as a 2×2 table
  on the reported counts only.
- The prior Infancy reviews (`Infancy reviews.pdf` is 0 bytes / empty).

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
