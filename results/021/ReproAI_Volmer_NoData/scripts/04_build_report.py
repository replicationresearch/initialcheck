"""Builds ../../REPROAI_REPORT.html and ../../risk_register.json from the audit results (ReproAI house style).
Run: python -I 04_build_report.py"""
import json, os, html, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, ".."))          # ReproAI_Volmer_NoData
OUTDIR = os.path.abspath(os.path.join(BASE, ".."))         # Initial Check Outputs
res = json.load(open(os.path.join(BASE, "audit_results.json"), encoding="utf8"))
rows = res["rows"]
e = html.escape

TITLE = "ReproAI check (claude): no data/code available - internal-consistency audit only"
FINDINGS = [
 dict(id="ADV-001", severity="P0", title="No data, code or analysis script shared: reproducibility NOT ASSESSABLE",
  detail="The submission folder contains only the manuscript (DOCX/PDF) and an ethics letter. The only linked repository is OSF registration ajrnm (has_data=false, has_analytic_code=false, has_materials=false, storage empty, no components, wiki = abstract). The second OSF link, 3xab8, is a private project (HTTP 401). No Zenodo/GitHub/OSF hit for the title or authors (Zenodo, GitHub, OSF title/description/user searches; Volmer's and Muller's public OSF nodes are unrelated). P0 by the house rubric ('primary input missing') - it blocks the reproducibility check; it is an availability finding, not evidence of an error. Verdict: NOT ASSESSABLE: no data or code shared.",
  evidence="osf_snapshot/ajrnm_registration_api.json; console_log_osf.txt (200/200/200/200/200/401/401/404)",
  fix="Deposit the cleaned data (incl. the codings of both coders, the survey export with the exclusion flags) and the analysis script (SPSS syntax / R) on OSF/Zenodo; state software and versions; make 3xab8 public or remove the link."),
 dict(id="ADV-002", severity="P1", title="Headline claim rests on unregistered, post hoc DVs; the registered DV is null",
  detail="Abstract: 'we found effects on support for interventions, indicating that women-focused descriptions increase support for different types of interventions'. The registered H3b/H2b DV (support for women-targeted relative to organisation-targeted interventions, Table A.32) is null: F(1,501)=0.56, p=.453, eta2p=.001 (recomputed OK). The two significant focus effects are on two DVs created after an exploratory factor analysis (Sum_Int_women_org: F=8.31, p=.004; Total_Int_Scale: F=6.19, p=.013). These are overall-support levels, not 'different types'; the authors themselves write they 'cannot determine which specific measures participants supported'. Exploratory recompute from Tables A.33/A.35: the focus effect sits in male participants (t(501)=2.76, p=.006 and 2.70, p=.007) and is absent in women (p=.22 / .49) - an interaction-type pattern the paper does not test (interaction p=.209/.117). No alpha or multiplicity statement.",
  evidence="Abstract; Results 'Conceptual Analysis' / 'Analysis of ... Women and Situation'; Tables A.32, A.34, A.36; scripts/01_consistency_audit.py blocks C and D",
  fix="Label the two sum-score analyses exploratory in Abstract/Results/Discussion; report the registered DV as the primary H2b test; drop 'different types'; state alpha and the number of tests; report the focus effect within participant gender as exploratory."),
 dict(id="ADV-003", severity="P1", title="Preregistered analysis ('same analysis as the original') not what was run; no deviations section",
  detail="Registration item27: 'We will use the same analysis as the original study' (robust 20%-trimmed-mean ANOVA + one-sample tests). Run: parametric Type III 2x2 ANOVA, justified post hoc by ANOVA robustness although the authors state non-normality and heteroskedasticity (no test statistics given). Disclosed in Method ('Unlike the original ...'), but the same paragraph claims to parallel the 'analytical approach'; there is no 'Deviations from the preregistration' section, and no robust sensitivity analysis. Table 1 asserts a 'higher confirmatory status' for the replication. See Prereg_Comparison.md (24-row table).",
  evidence="osf_snapshot/ajrnm_registered_meta.json item26-28; manuscript Method, Results intro, Table 1 rows 'Preregistration', 'Statistical approach'",
  fix="Add a deviations table (registered vs run, reason, effect on conclusions) and report the registered (robust) analysis, or explain why it was not run."),
 dict(id="ADV-004", severity="P2", title="Six of eight exclusion categories (311 of 745 cases) are post hoc; 'fraud' criterion (n=210) undefined",
  detail="Registered exclusions: language level, failed control questions, missing gender. Post hoc: <3 years experience (52), age-experience plausibility (10), duration=-1 (21), fraud (210), diverse gender (11), non-responses (7). The fraud rule removes 16.8% of recruits (42% of the final N) and is not described. Arithmetic is internally consistent (745 = sum; 1250-745 = 505; 59.6%). 25 (explanations) and 29 (interventions) further participants have no codable statement (Table A.4) without a stated reason; 'do nothing' participants, excluded in the original (n=46/81), were retained (df=475) - disclosed only in Table 1.",
  evidence="Method 'Selection Criteria'; Table 1 row 'Exclusion criteria'; Table A.4; registration item26",
  fix="Define the fraud criterion and who/when it was applied; give a flow diagram with registered vs post hoc exclusions; report main results with registered exclusions only."),
 dict(id="ADV-005", severity="P2", title="Preregistration link points to a private project; 'materials in the preregistration' is untrue; tails claim not registered",
  detail="Method and Table 1 cite osf.io/3xab8 (private source project of the registration; /nodes/3xab8/ = 401, /registrations/3xab8/ = 404); the registration itself is osf.io/ajrnm (cited in the s2.5 table and the citation row). The Method states all materials are 'in the preregistration' - the registration has no files and its wiki is only the abstract. Table 1 states 'One-tailed for directional hypotheses' - not registered, and the reported F tests are two-sided (the one-sample tables carry one-sided CIs in A.9/A.14 but a two-sided CI in A.29).",
  evidence="osf_snapshot/*; Method; Table 1; Tables A.9, A.14, A.29 (CI bounds recomputed: A.9 lower .1629 = one-sided t.95; A.29 -.5899/-.3982 = two-sided)",
  fix="Cite ajrnm consistently; upload materials; state tails and alpha; use one CI convention."),
 dict(id="ADV-006", severity="P2", title="'Item difficulty index' is a scaled mean (M/3*100), takes an impossible negative value, and is described with ability-test wording",
  detail="All ten pi values in Table 2/A.18 match M/3*100 (e.g. Mentoring .95/3*100 = 31.67; Gender Quotas -0.01/3*100 -> -0.40 via the unrounded M=-.012). A difficulty index is defined on 0-100 ((M-min)/(max-min)*100 would give 65.8 for Mentoring and 49.8 for Quotas). A negative value is impossible under that definition, and the text calls quotas/preferential hiring 'difficult to solve' and the range 31.67-55.44 'good to excellent', which is ability-test language misapplied to an attitude scale. Also 'sum score' (A.33/A.35) is the item MEAN (8-item mean 10.94/8 = 1.3675 vs 1.3688 reported).",
  evidence="Table 2 / A.18; Results 'Descriptive Statistics and Item Characteristics'; scripts/01_consistency_audit.py block E (20 pi checks: M/3*100 matches 10/10; standard formula 0/10)",
  fix="Report item M, SD and corrected item-total r only; drop 'difficulty' wording or use (M+3)/6; call the scores means."),
 dict(id="ADV-007", severity="P2", title="Section 4.2: 'descriptive results showed no trend in the predicted direction' is contradicted by Tables A.11 and A.31",
  detail="Explanation focus: women-focused M=.248 vs men-focused M=.182 (difference +.065, d=.09) - predicted direction. Relative support: -.465 vs -.526 (+.061, d=.06) - predicted direction. Only intervention focus is flat/opposite (-.183 vs -.174). Table 1's own justification column concedes 'explanations and the support difference score point descriptively in the predicted direction'. The text claim also leans on power: the sentence argues low power alone cannot explain the null; with 2 of 3 DVs in the predicted direction that argument is not available.",
  evidence="Tables A.11, A.16, A.31; s4.2; Table 1 last column; audit block D",
  fix="Replace by the actual pattern (small, non-significant effects in the predicted direction for 2 of 3 DVs) and report CIs for the focus effects."),
 dict(id="ADV-008", severity="P2", title="Coding statistics do not reconcile (938 vs 939; Table A.6 Ns sum to 725; coder labels inconsistent)",
  detail="Text: 480 participants made 939 codable statements; Table A.5 prints 938 with a footnote saying 'a total sum score of 939'. Table A.6 N-valid for focus statements 1-9 sums to 725 (statement 1: N=382 although 479 participants have >=1 statement), a gap of 213 vs 938; Table A.7 sums to 819 vs 821 (gap 2). A plausible cause is that code 0 (neither/ambiguous) cells are treated as missing in the kappa table, but then the kappas exclude the ambiguous category. Appendix C assigns coding to coders 2 and 3 (coder 1 only segments); Table A.6/A.7 are labelled 'Coder 1_Coder 2' and analyses 'use Coder 1'. Kappa .95-1.00 (all recomputed as printed text OK) after 'discussing and resolving discrepancies': unclear whether pre- or post-resolution.",
  evidence="Results Hypothesis 1/2a; Tables A.4-A.7; Appendix C; audit block A",
  fix="Provide the statement-level coded file; fix labels; report kappa before resolution and the treatment of code 0."),
 dict(id="ADV-009", severity="P2", title="Analyses and counts mentioned only in the Discussion (no method, table or number)",
  detail="(a) 'Reanalyses of the original studies' (Study 2 H2a effect not significant without metaphor conditions); (b) 'almost one-fifth' of participants mentioned a quota; (c) male open responses 'appeared consistent with' reactance; (d) factor structure 'similar to the original'. None is documented in Methods/Results/Appendix; (a) is used to explain the failed replication. Original-study numbers could not be verified (SAGE returned HTTP 403).",
  evidence="s4.2; s Practical Implications",
  fix="Report each analysis with data source and numbers, or remove; mark as exploratory."),
 dict(id="ADV-010", severity="P3", title="Reporting hygiene and leftover text",
  detail="(1) Method text uses original hypothesis numbers ('To test Hypothesis 2 ...', 'Hypothesis 3a') inside H1/H2a sections; the H2a section says 'general tendency in their explanations' (copy-paste). (2) Results cite 'Table 2' for the rotated factor loadings; they are Table 3. (3) Table 2 rows carry three discrimination values although only two columns are labelled (rit_2, rit_1; Hiring Process Review row has two). (4) 'RStudio (Version 4.6.1)' - 4.6.1 is an R version; appendix tables look like SPSS (German 'Konstanter Term') and R output ('Residuals', 'inf'); software/versions undocumented. (5) Table 1 justification column contains text about 'the replication text' that is not in the manuscript ('labels eta2p .01-.02 and .06-.08 as large and d=.30 as trivial'; the text says 'small') - looks like leftover commentary from another draft or source. (6) Data collection 'March 2023' (s4.2) vs '2022/2023' (Table 1). (7) Normality/heteroskedasticity asserted without any test statistics. (8) Figure 1: y-axis label and error-bar definition missing; plotted means match Table A.35 (1.49/1.39/.95/.51: OK). (9) Appendix images of coded examples contain 2016 UK statements from the original materials (not this sample); Appendix C contains untranslated German instructions. (10) Ethics letter PDF: creation date 2023-02-03 vs letter date 2023-02-04, plus a non-rendered text string 'den 30.01.2021' (template residue). (11) A near-Heywood ML solution: quota loading .986 (communality >=.97), so 'factor 2' is essentially one item. (12) Initial eigenvalue shares (52.95%/10.81%) and the quoted 38.37%/19.16% (rotated) come from different columns of Table A.20.",
  evidence="manuscript text; docx word/media/image1-7; ethics PDF metadata",
  fix="Tidy; document software; remove stray commentary."),
]
sev = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
for f in FINDINGS: sev[f["severity"]] += 1
vc = res["summary"]

def table(headers, rws):
    h = "".join(f"<th>{e(str(x))}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rws)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"

def sym(v): return {"OK": "&#9989;", "DISCREPANT": "&#9888;", "INFO": "&#10133;", "NOT_COMPARABLE": "&#10133;", "NA": "&#10133;"}.get(v, v)
def blk(prefix): return [r for r in rows if r["block"].startswith(prefix)]
def cnts(rs):
    return f"{sum(1 for r in rs if r['verdict']=='OK')} OK / {sum(1 for r in rs if r['verdict']=='DISCREPANT')} discrepant / {sum(1 for r in rs if r['verdict'] not in ('OK','DISCREPANT'))} info"
blocks = [("A flow", "A. Participant flow and subgroup counts (arithmetic)"), ("B one-sample", "B. One-sample tests (t, d, CIs)"),
          ("C", "C. 2x2 ANOVAs: rebuilt from cell n/M/SD and recomputed from reported F/df"), ("D", "D. Marginal means, Table 1 d conversions, direction claims"),
          ("E", "E. Item table, scale means, Cronbach alpha, Table 2"), ("F EFA", "F. Factor-analysis tables"), ("G", "G. Original-study figures (UNVERIFIED, internal only)")]
cover = table(["Block", "Checks", "Result"], [[e(t), str(len(blk(p))), cnts(blk(p))] for p, t in blocks])

def detail_rows(rs, only_issue=False):
    out = []
    for r in rs:
        if only_issue and r["verdict"] == "OK": continue
        out.append([e(r["quantity"]), e(str(r["reported"])), e(str(r["recomputed"])), sym(r["verdict"]), e(r["note"])])
    return out
issue_rows = [r for r in rows if r["verdict"] != "OK" and not r["block"].startswith("E item difficulty") or (r["block"].startswith("E item difficulty") and r["verdict"] == "DISCREPANT")]
key_ok = [r for r in rows if r["verdict"] == "OK" and (r["block"] in ("B one-sample",) or ("cond" in r["quantity"] and "F(1" in r["quantity"]) )]

fh = ""
for sv, label in [("P0", "P0 - blocker"), ("P1", "P1 - high"), ("P2", "P2 - medium"), ("P3", "P3 - low")]:
    fs = [f for f in FINDINGS if f["severity"] == sv]
    if not fs: continue
    fh += f"<h3>{label}</h3>"
    for f in fs:
        fh += (f"<h4>{f['id']} - {e(f['title'])}</h4><p>{e(f['detail'])}</p><p><strong>Evidence:</strong> {e(f['evidence'])}</p>"
               f"<p><strong>Suggested fix:</strong> {e(f['fix'])}</p>")

today = "2026-11-02"
doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(TITLE)}</title>
<style>
  body {{ font-family: Calibri, Arial, sans-serif; max-width: 980px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; line-height: 1.55; }}
  h1 {{ font-family: Cambria, Georgia, serif; font-size: 1.6rem; }}
  h2 {{ font-family: Cambria, Georgia, serif; font-size: 1.3rem; margin-top: 2rem; border-bottom: 1px solid #e3e8ed; padding-bottom: 0.25rem; }}
  h3 {{ font-family: Cambria, Georgia, serif; font-size: 1.1rem; margin-top: 1.5rem; }}
  h4 {{ font-size: 1rem; margin-bottom: 0.2rem; }}
  hr {{ border: none; border-top: 1px solid #e3e8ed; margin: 2rem 0; }}
  a {{ color: #00769c; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: 0.88rem; }}
  th, td {{ border: 1px solid #ccc; padding: 5px 7px; text-align: left; vertical-align: top; }}
  th {{ background: #eef1f4; }}
  code {{ font-family: Consolas, monospace; background: #f2f2f2; padding: 0 3px; border-radius: 2px; }}
  blockquote {{ background: #f6f8fa; border-left: 4px solid #00769c; margin: 1rem 0; padding: 0.5rem 1rem; }}
  .warn {{ background: #fff4e5; border-left: 4px solid #d98200; }}
</style>
</head>
<body>
<h1>{e(TITLE)}</h1>
<p><strong>Submission:</strong> <em>Replication of Comparative Framing in the Workplace: Who Is Seen as Liable for Gender Inequality?</em> (Volmer, G&ouml;ritz, Baranzew, Illies &amp; M&uuml;ller; replication of Bruckm&uuml;ller &amp; Braun, 2020; WiSoPanel, N = 505).<br>
<strong>Engine:</strong> Claude (Sonnet 5.5) acting as ReproAI auditor &middot; <strong>rules:</strong> <code>ReproAI/REPRO_STANDARDS.md</code> &middot; <strong>audit date:</strong> {today}<br>
<strong>Mode:</strong> <strong>static, no data/code: internal-consistency audit only.</strong> Every number below is recomputed from the manuscript's own Appendix A tables (Python 3.12 / SciPy {e(res.get('scipy',''))}, cross-checked in R 4.6.1). <strong>No reproduction of any analysis from raw data was possible, and none is claimed.</strong><br>
<strong>Originals:</strong> untouched; work in <code>Initial Check Outputs/ReproAI_Volmer_NoData/</code>.</p>
<hr />
<h2>Bottom line</h2>
<table><thead><tr><th>Severity</th><th>Count</th></tr></thead><tbody>
<tr><td><strong>Total findings</strong></td><td><strong>{len(FINDINGS)}</strong></td></tr>
<tr><td>P0 - blocker</td><td>{sev['P0']}</td></tr><tr><td>P1 - high</td><td>{sev['P1']}</td></tr><tr><td>P2 - medium</td><td>{sev['P2']}</td></tr><tr><td>P3 - low</td><td>{sev['P3']}</td></tr></tbody></table>
<blockquote class="warn"><p><strong>Reproducibility verdict: NOT ASSESSABLE: no data or code shared.</strong> The registration (osf.io/ajrnm) holds no files; the other linked OSF project (3xab8) is private; no Zenodo/GitHub/OSF deposit was found. This is itself a finding for the author email (ADV-001).</p></blockquote>
<blockquote><p><strong>Internal consistency is good at the arithmetic level and weak at the inferential/reporting level.</strong> Of {res['n']} recomputations from the printed appendix tables, {vc.get('OK',0)} agree at printed precision (all five 2x2 ANOVAs, rebuilt from cell sizes, means and SDs, reproduce every Type III SS, F, p and eta2p; all one-sample t, d, CIs; flow arithmetic 1250 &rarr; 505; scale means, alpha, EFA tables). {vc.get('DISCREPANT',0)} checks are discrepant and {vc.get('INFO',0)+vc.get('NOT_COMPARABLE',0)} informational/not comparable. The problems are: the headline claim in the Abstract rests on unregistered post hoc DVs while the registered DV is null (ADV-002); the registered analysis was not the one run and there is no deviations section (ADV-003); six of eight exclusion categories (n=311 of 745) are post hoc and the 210-case fraud rule is undefined (ADV-004); a mis-specified 'item difficulty index' with an impossible negative value (ADV-006); a text claim of 'no trend in the predicted direction' that Tables A.11/A.31 contradict (ADV-007); coding counts that do not reconcile (ADV-008). Consistency of the printed tables with each other does not show that the underlying data are correct: that requires the data.</p></blockquote>
<hr />
<h2>1. Data / code availability (Part 1)</h2>
{table(["Source searched", "Result"], [
 ["Submission folder", "manuscript DOCX/PDF, ethics letter PDF; no data, no code"],
 ["OSF registration <code>ajrnm</code> (API v2)", "public, registered 2023-02-12, <code>has_data/has_analytic_code/has_materials = false</code>; osfstorage empty; no linked nodes/components; wiki = abstract"],
 ["OSF <code>3xab8</code>", "<code>/nodes/3xab8/</code> 401 (private), <code>/registrations/3xab8/</code> 404; it is the <code>registered_from</code> source project of ajrnm. Contents unknowable."],
 ["OSF <code>zvktc</code> (original Study 2 registration)", "public registration, no files; wiki short description (not part of the replication)"],
 ["Author OSF profiles (M&uuml;ller <code>6unz4</code>, Volmer <code>bpwam</code>)", "public nodes unrelated (replication of Geers &amp; Lassiter; LeA project); only ajrnm relates to this study"],
 ["Zenodo, GitHub, OSF title/description search, Crossref (title)", "no matching deposit or preprint"],
 ["Original paper (SAGE, OA)", "HTTP 403 to automated fetch; original numbers UNVERIFIED"]])}
<h2>2. Preregistration vs reported study (summary; full table in <code>Prereg_Comparison.md</code>)</h2>
<ul><li>Public registration ajrnm, 2023-02-12 (Replication Recipe template); ethics 2023-02-04 matches the Ethical Statement; data collection &quot;March 2023&quot; (authors' statement; no raw timestamps).</li>
<li>Registered: three hypotheses (original H2, H3a, H3b), N&ge;100, three exclusion rules, &quot;same analysis as the original&quot;. Not registered: DV construction, tails, alpha, coding procedure, factor analysis, sum scores, five of the eight exclusion categories (plus the 'diverse' substitute), the parametric ANOVA.</li>
<li>Authors' statements inaccurate: 'paralleling ... analytical approach'; preregistration = osf.io/3xab8 (private); 'materials ... in the preregistration' (none there); one-tailed testing (not registered/used).</li></ul>
<h2>3. Recomputation summary (statcheck-style)</h2>
<p>Conventions stated up front: a value is OK if it equals the recomputation at the precision printed (tolerance: half a unit of the last digit, widened where inputs are rounded); p from reported F/df with F's rounding range; eta2p = F/(F+df2); Type III SS in a 2x2 design from the unweighted-means contrast L&sup2;/&Sigma;(c&sup2;/n); d CIs by exact noncentral-t inversion; Cronbach alpha from item SDs, corrected item-total r and scale variance if item deleted; &quot;discrepant&quot; thresholds not met by rounding.</p>
{cover}
<h3>Discrepant / informational recomputations (method note for each)</h3>
{table(["Quantity", "Reported", "Recomputed", "", "Method note / judgement"], detail_rows(issue_rows))}
<p><strong>Reading the notes.</strong> The two p-values that initially differed in the third decimal (A.17 focus p=.961 vs .964 from F=.002; A.32 sex .928 vs .929 from F=.008) are rounding artefacts of F printed to three decimals and are counted OK (p-range from F&plusmn;.0005 contains the reported p). The 'pi' rows: the paper's values equal M/3*100 for 10/10 items (so the arithmetic is reproducible); the problem is the definition (ADV-006). Original-study chi-square p-values (block G) are reported by the original without df (robust WRS2 statistics), so p cannot be tied to chi2(1): they are labelled NOT_COMPARABLE/UNVERIFIED, not 'checked'.</p>
<h3>Key reproduced statistics</h3>
{table(["Quantity", "Reported", "Recomputed", "", "Note"], detail_rows([r for r in rows if r['verdict']=='OK' and (r['block']=='B one-sample' and ('t' in r['quantity'] or 'd =' in r['quantity'])) or (r['verdict']=='OK' and r['block']=='C ANOVA' and 'rebuilt from cell stats' in r['quantity'] and ('cond' in r['quantity']))]))}
<h3>Figure / image check (DOCX <code>word/media</code>, 7 images)</h3>
{table(["Image", "Content", "Check"], [["image1.png", "Figure 1: estimated marginal means, Total_Int_Scale by focus x gender", "Plotted means read as 1.49/1.39 (women), .95/.51 (men) = Table A.35 (1.4873, 1.3867, .9522, .5067) and the in-text values. OK. Error-bar type and y-axis label not given in the figure/caption."],
 ["image2/4/6.jpg", "Excel screenshots of coded open responses (own explanations / interventions, columns no_s, f_s1, f_s2, no_int, cat_int1-3)", "Appear to be from the replication sample (German-context answers, e.g. 'since the wall came down'). Example rows: no_s=2 with f_s1=0, f_s2=2 (image4); no_int=3 with cat_int=2,2,3 and no_int=2 with 3,3 (image6) - consistent with the Appendix C scheme (0/1/2 focus; 1-4, 9 categories). Three or four rows only; cannot be tied to the 480/476 analysed cases."],
 ["image3.jpg", "Coded interventions example (colour-coded text)", "Same rows as image6 without code columns; consistent."],
 ["image5.jpg, image7.jpg", "'Examples of typical statements' tables (explanations; interventions)", "Examples contain 2016 UK-context statements ('still in this position is 2016'); they are the original paper's illustrations, not this sample. No numbers to check."]])}
<h2>4. Findings (for the authors)</h2>
{fh}
<h2>5. What the four 'code runs but is wrong' failure modes mean here</h2>
{table(["Failure mode (CHECK_RUNBOOK Step 3)", "Status"], [["Raw-to-clean label/mapping swap", "Not assessable: no raw or clean data. Hypothesis/condition labelling in the tables is internally consistent (condition 1 = women-focused, c_0001 coding in A.1: mean 1.48 = 240/505 men-focused)."],
 ["Model-spec / quantity trap", "Not assessable without code. From tables alone: DV signs are consistent with their definitions (difference score negative = system-focused; A.31 mean -.4941 = mean of 4 women items minus mean of 4 organisation items, recomputed -.495); error df match n-4 for all five ANOVAs."],
 ["Stale/version-mismatched artefacts", "Not assessable (no shipped files). The DOCX is dated 2026-11-01 and carries one co-author comment (A. G&ouml;ritz, 2026-11-01, wording of 'participant gender'); no tracked changes. Ethics PDF metadata: see ADV-010."],
 ["Method note on every non-reproduced value", "Done: see the discrepant-recomputation table and findings."]])}
<h2>6. What was not checked / what this audit does not guarantee</h2>
<ul>
<li>Any value from raw data: no data, no code. 'Internally consistent' means the printed tables agree with one another and with the text, not that they are correct.</li>
<li>The coded statements, inter-rater kappas (only the printed text range was checked against the printed kappas), difference-score construction, the exclusions' actual application, normality/heteroskedasticity claims, KMO/Bartlett chi-square values (not recomputable without the correlation matrix; only df = 45 checked), factor loadings (only rounding, sum-of-squares plausibility and a quota/preferential-hiring correlation identity checked), eta2p/d CIs for the ANOVA effects.</li>
<li>The original paper (HTTP 403): its numbers, d/chi2 values, N's, 'do nothing' exclusion counts and the claim that its factor structure was similar are unverified; block G is a plausibility check only.</li>
<li>The private OSF project 3xab8 and any preregistration detail not in the public registration; data-collection timestamps; the panel provider's records; the 'fraud' classification; the Editorial Board's plagiarism screen, Problematic Paper Screener and PubPeer (out of scope).</li>
<li>Software/version drift: the manuscript's 'RStudio 4.6.1' vs SPSS-style appendix output could not be resolved.</li>
</ul>
<h2>7. Artifacts on disk</h2>
<ul>
<li><code>scripts/01_consistency_audit.py</code> (276 recomputations; writes <code>audit_results.json</code>); <code>console_log.txt</code></li>
<li><code>scripts/02_r_crosscheck.R</code> (R 4.6.1 second-language p/eta2p/t/d check); <code>console_log_R.txt</code> (==== START/END (status: OK) ====)</li>
<li><code>scripts/03_osf_availability.py</code>; <code>console_log_osf.txt</code>; <code>osf_snapshot/</code> (registration API JSON, registered_meta, wiki)</li>
<li><code>scripts/04_build_report.py</code> (this report + <code>risk_register.json</code>); <code>../Prereg_Comparison.md</code></li>
</ul>
</body></html>
"""
open(os.path.join(BASE, "REPROAI_REPORT.html"), "w", encoding="utf8").write(doc)
reg = dict(engine="Claude Sonnet 5.5 (ReproAI auditor)", rules="ReproAI/REPRO_STANDARDS.md", audit_date=today,
           package="R2 Volmer (no data/code shipped)", mode="static internal-consistency audit; NOT ASSESSABLE for reproducibility",
           reproducibility_verdict="NOT ASSESSABLE: no data or code shared",
           severity_scheme="P0 blocker / P1 high / P2 medium / P3 low",
           summary=dict(total=len(FINDINGS), **sev), recomputation_counts=vc, n_recomputations=res["n"], findings=FINDINGS)
json.dump(reg, open(os.path.join(BASE, "risk_register.json"), "w", encoding="utf8"), ensure_ascii=False, indent=2)
# convenience copies in the Outputs root (the brief asks for the two files in ReproAI_Volmer_NoData; keep a single source)
print("built", len(doc), "bytes", sev)
