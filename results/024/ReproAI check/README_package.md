# ReproAI check package — R2 Shinskey

Package: `R2 Shinskey`
Audit date: 2026-11-19
Engine: opencode (DeepSeek-V4-Flash), rules `REPRO_STANDARDS.md`

## What this is

A conceptual replication (LeBel et al. 2018) of Slaughter & Boh (2001),
*Decalage in infants' search for mothers versus toys demonstrated with a
delayed response task* (*Infancy*, 2(3), 405–413), by Dr Jeanne L Shinskey
(Royal Holloway, University of London). The study tests whether the reported
"positive decalage" (longer search persistence for a person than an object)
generalises to an unfamiliar woman vs. a person-sized unfamiliar object. It
found the opposite — negative decalage (object > person).

**Manuscript assessed:** the tracked-changes DOCX
(`Decalage in Search for Person vs Object unblinded R1.docx`, changes resolved
to their accepted/final state) — the authoritative latest version. The blinded
submitted PDF was superseded.

## Verdict

**NOT independently reproducible.** There is **no participant-level data**
(parental consent for public data sharing was not obtained) and **no analysis
code** (SPSS), and the study was not preregistered. The results therefore
cannot be independently recomputed. What was verified:

- Internal consistency of every reported statistic (Wilcoxon, McNemar,
  Fisher's exact, sign test, effect sizes) — all consistent, EXCEPT the
  Table 2 correlation p-values appear one-tailed (SHK-003).
- All 40 reference DOIs are correct (CrossRef) — with a malformed DOI prefix
  in 8 (SHK-006).
- The replication classification and the comparison with the original study.

## Files

- `REPROAI_REPORT.html` — the full human-readable report.
- `risk_register.json` — machine-readable findings (P1/P2/P3).
- `architecture_report.json` — package/design metadata and data/code status.
- `advisory_plan.json` — recommended actions and the recommended decision.

## Findings summary

| ID | Severity | Title |
|---|---|---|
| SHK-001 | P1 | No participant-level data (consent not obtained) |
| SHK-002 | P1 | No analysis code (SPSS) |
| SHK-003 | P2 | One-tailed correlation p-values (Table 2) |
| SHK-004 | P2 | Retrospective + incomplete power analysis |
| SHK-005 | P3 | Broken preprint DOI (10.5281/zenodo.24321381) |
| SHK-006 | P3 | Reference DOI formatting errors |
| SHK-008 | P3 | Misplaced/duplicated citation block (Participants section) |

Note: the earlier "Social Impact / lay summary absent" finding (SHK-007) no
longer applies — the DOCX manuscript now contains a Lay Summary and a
"Social Impact and Responsibility" section.

## Recommended decision

**BORDERLINE_SCOPE_OR_TRANSPARENCY.** The submission is within R2 scope (a
conceptual replication) but the no-data/no-code constraint means the results
cannot be independently verified, which is central to a reproducibility-focused
journal. The author is transparent about all constraints; the statistical
reporting issues (SHK-003/004) are addressable before review.
