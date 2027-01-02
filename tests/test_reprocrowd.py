"""ReproCrowd import, on small synthetic reproduction folders (no real package content)."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lxml import html

from support import ToolTest
import annotate_manuscript as annotate
import build_site
import check_icons
import check_release
import import_reprocrowd as rc
from report_inputs import report_files

QUOTE = "A sentence quoted verbatim from the paper"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        path.write_text(data, encoding="utf-8")
    else:
        path.write_text(json.dumps(data), encoding="utf-8")


def package_meta(track):
    return {"name": track, "resources": [],
            "reprocrowd": {"track": track, "written_by": {"name": "ReproCrowd", "version": "9.9.9"}}}


def claim(tid, status, **kw):
    return dict({"target_id": tid, "status": status, "judged_by": "Judged by AI"}, **kw)


def row(tid, status, expected, reproduced, description, note=None):
    out = {"target": tid, "status": status, "expected_text": expected, "reproduced_text": reproduced,
           "description": description, "type": "number"}
    return {**out, "note": note} if note else out


def outcome(matched, total, partial=0, run="succeeded"):
    statuses = ["match"] * matched + ["partial"] * partial + ["deviation"] * (total - matched - partial)
    return {"run_status": run, "matched": matched, "within": 0, "total": total,
            "statuses": {f"T{n:03}": s for n, s in enumerate(statuses, 1)} if run == "succeeded" else {}}


class ReproCrowdTests(ToolTest):
    def paper(self, name="paper", original=True, recreation=True, verdict=True):
        folder = self.root / name
        write(folder / "paper.json", {"schema_version": "1", "packages": {
            "original_code": "original_code", "recreation": "recreation"}})
        oc, rec = folder / "original_code", folder / "recreation"
        if original:
            write(oc / "datapackage.json", package_meta("original_code"))
            write(oc / "report.html", '<a href="../recreation/report.html">Recreation</a> <a href="verdict.json">v</a>'
                  ' <a href="evidence/execution.json">e</a> <img src="outputs/figures/T1.png"> <a href="gone.json">x</a>'
                  ' <a href="https://example.org/">web</a> <a href="#top">top</a>')
            write(oc / "evidence" / "execution.json", {"runs": []})
            write(oc / "outputs" / "figures" / "T1.png", "png")
            if verdict:
                write(oc / "verdict.json", {
                    "policy": "reprocrowd-verdict/4", "judged_by": "Judged by AI", "run_complete": True,
                    "required_scripts": 1, "failed_required_scripts": 0, "confined": False,
                    "claim_determinism_status": "identical", "package_status": "partial_reproduction",
                    "reason": "At least half of the checked results reproduced.", "total_targets": 12,
                    "counts": {"verified": 4, "verified_within_rounding": 1, "different_specification": 2,
                               "unverifiable_blocked": 2, "failed_verification": 5},
                    "provenance_counts": {"unmodified_author_code": 6, "approved_change": 2},
                    "basis": {"created_at": "2030-01-02T03:04:05Z"},
                    "claims": [
                        claim("T001", "verified"),
                        claim("T002", "failed_verification", reason="Did not reproduce in this environment.",
                              observed_raw="0.52"),
                        claim("T003", "failed_verification", reason="Did not reproduce in this environment.",
                              observed_raw="-0.31"),
                        claim("T004", "unverifiable_blocked", blocker_code="not_computed_by_code",
                              reason="not_computed_by_code: No script runs the power analysis."),
                        claim("T005", "different_specification",
                              reason="Computed differently from the paper: The code uses 90% intervals."),
                        claim("T006", "different_specification",
                              reason="Computed differently from the paper: Same as T005."),
                        claim("T007", "unverifiable_blocked", blocker_code="no_mapping",
                              reason="no_mapping: No extraction mapping says where this result is."),
                        claim("T008", "unverifiable_blocked", blocker_code="contrast_direction_unclear",
                              reason="contrast_direction_unclear"),
                        claim("T010", "failed_verification", reason="Did not reproduce in this environment."),
                        claim("T011", "failed_verification", reason="Did not reproduce in this environment."),
                        claim("T012", "failed_verification", reason="Did not reproduce in this environment."),
                        claim("T013", "verified"),
                    ]})
                write(oc / "comparison.json", {"rows": [
                    row("T002", "deviation", "0.45", "0.52  (0.52)", "Group difference estimate"),
                    row("T003", "deviation", "0.31", "-0.31  (-0.3104)", "Contrast A vs B"),
                    row("T004", "missing", "80", None, "Planned sample size"),
                    row("T005", "deviation", "0.10", "0.08", "CI lower bound"),
                    row("T006", "deviation", "0.30", "0.33", "CI upper bound"),
                    # a reversed contrast's interval: paper [0.25, 0.67], code [-0.673, -0.245]
                    row("T010", "deviation", "0.25", "-0.67  (-0.6731)", "Contrast A vs B: lower bound"),
                    row("T011", "deviation", "0.67", "-0.25  (-0.2454)", "Contrast A vs B: upper bound"),
                    # same size, opposite sign, but not a contrast: stays a failure
                    row("T012", "deviation", "0.30", "-0.30  (-0.3012)", "Correlation of age and score"),
                    # ReproCrowd read the code's contrast the other way round and matched it
                    row("T013", "match", "0.40", "0.40  (0.4012)", "Effect of C on D",
                        note="The code prints this contrast the other way round (D_0 - D_1)."),
                ]})
            write(oc / "descriptive.json", {
                "advisory_notice": "Advisory model assessment.", "summary": "Checked 3 reported analyses: "
                "1 consistent, 1 differs, 1 unclear. More text.",
                "counts": {"consistent": 1, "differs": 1, "unclear": 1, "not_found_in_code": 0},
                "coverage": {"complete": True}, "provenance": {"model_used": "model-x"},
                "shared_differences": [{"id": 1, "dimension": "sample", "paper_says": "All participants.",
                                        "code_does": "Drops incomplete cases.", "affected_analyses": ["D01", "D02"],
                                        "paper_evidence": [{"quote": QUOTE}]}],
                "reported_analyses": [
                    {"id": "D01", "title": "Main model", "status": "consistent", "dimensions": []},
                    {"id": "D02", "title": "Robustness model", "status": "differs",
                     "differing_dimensions": ["parameter_model"], "summary": "Different covariates.",
                     "dimensions": [{"dimension": "parameter_model", "status": "differs",
                                     "paper_says": "Adjusts for age.", "code_does": "Adjusts for age and sex.",
                                     "paper_evidence": [{"quote": QUOTE}]}]},
                    {"id": "D03", "title": "Exploratory test", "status": "unclear", "summary": "Cannot tell."},
                ],
                "data_corrections": [{"description": "One age value is set to missing.",
                                      "question": "Was this reported?", "paper_disclosure": "Not described."}],
                "code_only": [{"id": "C01", "kind": "variant", "title": "Extra subset", "description": "Also run."},
                              {"id": "C02", "kind": "step", "title": "Plot", "description": "Routine."}],
            })
        if recreation:
            write(rec / "datapackage.json", package_meta("recreation"))
            write(rec / "report.html", '<a href="../original_code/report.html">Computational</a>')
            write(rec / "attempts.json", {"attempts": [
                {"number": 1, "kind": "first", "frozen": True, "blinding_status": "unverified", "changes": [],
                 "outcome": outcome(3, 6, partial=1)},
                {"number": 2, "kind": "revision", "frozen": False, "blinding_status": "not_blinded",
                 "outcome": outcome(5, 6), "changes": [
                     {"basis": "ambiguity", "targets": ["T001"], "note": "Used listwise deletion. Details."},
                     {"basis": "departure", "targets": ["T002"], "note": "Used a one-tailed test."},
                     {"basis": "correction", "targets": ["T003"], "note": "Fixed a typo in the script."}]},
            ]})
            write(rec / "comparison.json", {"rows": [
                row("T001", "match", "1.2", "1.2", "Mean"),
                row("T004", "deviation", "-0.25", "0.25  (0.2512)", "Condition A vs B effect"),
                row("T005", "deviation", "2.5", "3.1", "Odd value"),
            ]})
        return folder

    def run_import(self, *args):
        out = self.root / "results" / "001"
        out.mkdir(parents=True, exist_ok=True)
        rc.main([*map(str, args), str(out)] if args else [])
        return out, json.loads((out / rc.CHECK_DIR / "risk_register.json").read_text(encoding="utf-8"))

    def by_title(self, register, start):
        hits = [f for f in register["findings"] if f["title"].startswith(start)]
        self.assertEqual(len(hits), 1, [f["title"] for f in register["findings"]])
        return hits[0]

    def test_full_import(self):
        folder = self.paper()
        out = self.root / "results" / "001"
        write(out / "summaries.json", {"ReproCrowd check/recreation/report.html": "Editor's own line"})
        printed = io.StringIO()
        with redirect_stdout(printed):
            rc.main([str(folder), str(out)])
        self.assertIn("summaries.json keeps its existing line for ReproCrowd check/recreation/report.html",
                      printed.getvalue())
        dest = out / rc.CHECK_DIR
        reg = json.loads((dest / "risk_register.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["engine"], "ReproCrowd 9.9.9")
        self.assertEqual(reg["source"], "ReproCrowd reproducibility")
        self.assertEqual(reg["audit_date"], "2030-01-02")
        self.assertEqual(reg["judged_by"], "Judged by AI")
        self.assertEqual(sorted(reg["reports"]), ["ReproCrowd check/original_code/report.html",
                                                 "ReproCrowd check/recreation/report.html"])
        for rel in reg["reports"] + ["ReproCrowd check/original_code/verdict.json"]:
            self.assertTrue((out / rel).is_file(), rel)
        self.assertIn("../recreation/report.html", (dest / "original_code" / "report.html").read_text())
        for rel in ("evidence/execution.json", "outputs/figures/T1.png"):
            self.assertTrue((dest / "original_code" / rel).is_file(), rel)
        self.assertEqual(reg["dead_links"], ["original_code/report.html -> gone.json"])

        # Computational: verdict as recorded, not regraded
        head = self.by_title(reg, "Computational: Partially reproduced (Judged by AI)")
        self.assertEqual(head["severity"], "P2")
        self.assertIn("5 of 10 checked results reproduced, 5 did not, 4 not checked", head["title"])
        self.assertIn("3 results counted as not reproduced differ only in sign convention", head["detail"])
        hard = self.by_title(reg, "Did not reproduce: Group difference estimate")
        self.assertEqual(hard["severity"], "P2")
        self.assertEqual(hard["targets"], ["T002"])
        # reversed contrasts (failed or matched by ReproCrowd) are one soft note, never a failure
        sign = self.by_title(reg, "Sign convention differs for 4 results")
        self.assertEqual((sign["severity"], sign["targets"]), ("NOTE", ["T003", "T010", "T011", "T013"]))
        unclear = self.by_title(reg, "Check the contrast direction of 1 result")
        self.assertEqual((unclear["severity"], unclear["targets"]), ("NOTE", ["T008"]))
        self.assertIn("matched 1 result after reading the code's contrast the other way round: T013", sign["detail"])
        self.assertEqual([f["targets"] for f in reg["findings"] if f["title"].startswith("Did not reproduce")],
                         [["T002"], ["T012"]])
        flipped = self.by_title(reg, "Did not reproduce: Correlation of age and score")
        self.assertEqual(flipped["severity"], "P2")
        self.assertIn("Only the sign differs from the paper, and the result is not described as a contrast",
                      flipped["detail"])
        self.assertEqual(reg["checks"]["computational"]["contrast_direction_unclear"], 1)
        spec = self.by_title(reg, "Computed differently from the paper: The code uses 90% intervals.")
        self.assertEqual(spec["targets"], ["T005", "T006"])
        self.assertEqual(self.by_title(reg, "Not checked (not computed by the authors' code)")["severity"], "P3")
        self.assertEqual(self.by_title(reg, "Not checked (no mapping")["severity"], "NOTE")
        self.assertEqual(self.by_title(reg, "Authors' code ran without an OS sandbox")["severity"], "NOTE")

        # Descriptive
        self.assertEqual(self.by_title(reg, "Paper and code differ (sample)")["severity"], "P2")
        differs = self.by_title(reg, "Paper and code differ (parameters/model): Robustness model")
        self.assertIn("Adjusts for age and sex.", differs["detail"])
        self.assertEqual(self.by_title(reg, "Unclear whether the code matches the paper: 1 analysis")["severity"], "P3")
        self.assertEqual(self.by_title(reg, "Data correction in the code")["severity"], "P2")
        self.assertIn("Extra subset", self.by_title(reg, "1 analysis or variant in the code")["detail"])
        self.assertNotIn(QUOTE, json.dumps(reg))

        # Recreation: blind and final outcome, revisions by basis
        rec = self.by_title(reg, "Recreation: first attempt (blinding unverified): 3 of 6 matched (1 more close, but not matching)")
        self.assertIn("after 1 informed revision: 5 of 6 matched", rec["title"])
        self.assertEqual(rec["severity"], "P3")
        self.assertIn("1 result differs only in sign convention", rec["detail"])
        self.assertIn("T005 (Odd value)", rec["detail"])
        self.assertNotIn("T004 (Condition A vs B effect)", rec["detail"])
        self.assertEqual(self.by_title(reg, "Recovering results needed a departure")["severity"], "P2")
        self.assertEqual(self.by_title(reg, "Methods leave a choice open: Used listwise deletion.")["severity"], "P3")
        self.assertEqual(self.by_title(reg, "Recreation corrected its own coding error")["severity"], "NOTE")

        severities = [f["severity"] for f in reg["findings"]]
        self.assertEqual(severities, sorted(severities, key=rc.SEVERITY_ORDER.index))
        self.assertEqual(reg["summary_counts"]["total"], len(reg["findings"]))
        self.assertEqual(len({f["id"] for f in reg["findings"]}), len(reg["findings"]))

        summaries = json.loads((out / "summaries.json").read_text(encoding="utf-8"))
        self.assertEqual(summaries["ReproCrowd check/recreation/report.html"], "Editor's own line")
        line = summaries["ReproCrowd check/original_code/report.html"]
        self.assertTrue(line.startswith("Computational: Partially reproduced (Judged by AI)"))
        self.assertIn("5 did not, 4 not checked (3 of those 5 only in sign convention)", line)

    def test_rounding_tie_is_low(self):
        folder = self.paper()
        path = folder / "original_code" / "verdict.json"
        verdict = json.loads(path.read_text())
        for c in verdict["claims"]:
            if c["target_id"] == "T002":
                c["reason"] += (" Differs at the precision the output prints: it may stand for any value from 0.505 to "
                                "0.515, of which only the tie 0.505 could round to the paper's 0.51.")
        write(path, verdict)
        out, reg = self.run_import(folder)
        tie = self.by_title(reg, "Check rounding: 1 result the code prints with too few digits")
        self.assertEqual((tie["severity"], tie["targets"]), ("P3", ["T002"]))
        self.assertEqual([f["targets"] for f in reg["findings"] if f["title"].startswith("Did not reproduce")],
                         [["T012"]])

    def edit(self, folder, name, change):
        path = folder / "original_code" / name
        data = json.loads(path.read_text())
        change(data)
        write(path, data)

    def test_last_digit_differences_are_low(self):
        """Cut-off digits and rounded limits are P3; real differences, whole numbers and main results are not."""
        cases = {"T101": ("6.3", "6.367"), "T102": ("< 1.71", "1.7103"), "T103": ("52.8 %", "52.9"),
                 "T104": ("19", "19.6"), "T105": ("-0.21", "-0.1"), "T106": ("0.085", "0.0855"), "T107": ("0.45", "n/a")}
        folder = self.paper()
        self.edit(folder, "verdict.json", lambda d: d["claims"].extend(
            claim(t, "failed_verification", reason="Did not reproduce.", observed_raw=raw) for t, (_, raw) in cases.items()))
        self.edit(folder, "comparison.json", lambda d: d["rows"].extend(
            row(t, "deviation", paper, raw, "Some estimate") for t, (paper, raw) in cases.items()))
        out, reg = self.run_import(folder)
        near = self.by_title(reg, "Check rounding: 3 results less than one unit of the last digit off")
        self.assertEqual((near["severity"], near["targets"]), ("P3", ["T101", "T102", "T106"]))
        single = [f["targets"][0] for f in reg["findings"] if f["title"].startswith("Did not reproduce")]
        self.assertTrue({"T103", "T104", "T105", "T107"} <= set(single))
        out, reg = self.run_import(folder, "--main", "T101")
        main = next(f for f in reg["findings"] if f.get("targets") == ["T101"])
        self.assertEqual(main["severity"], "P1")

    def test_verdict_is_low_when_only_rounding_fails(self):
        def only_rounding(d):
            for c in d["claims"]:
                if c["target_id"] in ("T002", "T012"):
                    c["reason"] = "Differs at the precision the output prints: only the tie could round to the paper's value."
        folder = self.paper()
        self.edit(folder, "verdict.json", only_rounding)
        severity = lambda *args: next(f["severity"] for f in self.run_import(folder, *args)[1]["findings"]
                                      if f["id"] == "RC-C-001")
        self.assertEqual(severity(), "P3")
        self.assertEqual(severity("--main", "none"), "P2")

    def test_results_read_from_the_heading_row_stop_the_import(self):
        folder = self.paper()
        mapping = {"target_id": "T002", "kind": "csv_cell", "selector": {"row": 1, "col": "mean"}}
        write(folder / "original_code" / "original_code.json", {"mappings": [mapping]})
        self.run_import(folder)
        mapping["selector"]["row"] = 0
        write(folder / "original_code" / "original_code.json", {"mappings": [mapping]})
        with self.assertRaisesRegex(SystemExit, "heading row"):
            self.run_import(folder)

    def test_descriptive_line_gives_counts_when_reprocrowd_dropped_its_summary(self):
        folder = self.paper()
        self.edit(folder, "descriptive.json", lambda d: d.update(
            summary="Only verified findings are shown.", counts={"consistent": 1, "differs": 2, "unclear": 0}))
        out, reg = self.run_import(folder)
        line = next(f["title"] for f in reg["findings"] if f["id"] == "RC-D-001")
        self.assertIn("1 consistent with the code, 2 different.", line)
        self.assertNotIn("Only verified", line)

    def test_failed_scripts_are_named_with_their_error(self):
        folder = self.paper()
        self.edit(folder, "verdict.json", lambda d: d.update(required_scripts=2, failed_required_scripts=1))
        self.edit(folder, "evidence/execution.json", lambda d: d.update(entrypoints=[
            {"id": "E01", "path": "inputs/a/main.R", "status": "succeeded"},
            {"id": "E02", "path": "inputs/a/tables.R", "status": "failed", "error": "there is no package called 'x'"}]))
        out, reg = self.run_import(folder)
        found = self.by_title(reg, "1 required script failed")
        text = json.dumps(found)
        self.assertIn("tables.R: there is no package called 'x'", text)
        self.assertNotIn("main.R", text)

    def test_every_package_status(self):
        expected = {"failed_reproduction": "P1", "partial_reproduction": "P2", "blocked": "P2",
                    "inconclusive": "P2", "stale_or_invalid": "P2"}
        for status, label in rc.PACKAGE_LABEL.items():
            with self.subTest(status=status):
                folder = self.paper(name=status)
                path = folder / "original_code" / "verdict.json"
                verdict = json.loads(path.read_text())
                verdict["package_status"] = status
                write(path, verdict)
                out, reg = self.run_import(folder)
                head = self.by_title(reg, f"Computational: {label} (Judged by AI)")
                self.assertEqual(head["severity"], expected.get(status, "NOTE"))
                self.assertEqual(reg["checks"]["computational"]["assessed"], status not in rc.NOT_ASSESSED)

    def test_not_assessed_is_visible(self):
        folder = self.paper(verdict=False)
        write(folder / "recreation" / "attempts.json", {"attempts": [
            {"number": 1, "kind": "first", "frozen": False, "blinding_status": "partial", "changes": []}]})
        out, reg = self.run_import(folder)
        comp = self.by_title(reg, "Computational check: not assessed")
        self.assertEqual(comp["severity"], "P2")
        self.assertEqual(self.by_title(reg, "Recreation: first attempt (partly blinded): no run recorded")["severity"],
                         "NOTE")
        self.assertFalse(reg["checks"]["computational"]["assessed"])

    def test_failed_first_run_and_standalone_recreation(self):
        folder = self.paper(original=False)
        attempts = json.loads((folder / "recreation" / "attempts.json").read_text())
        attempts["attempts"][0]["outcome"] = outcome(0, 0, run="run_failed")
        write(folder / "recreation" / "attempts.json", attempts)
        out, reg = self.run_import(folder / "recreation")
        self.by_title(reg, "Recreation: first attempt (blinding unverified): run failed, no results; "
                           "after 1 informed revision: 5 of 6 matched")
        self.by_title(reg, "Computational check: not assessed")
        self.by_title(reg, "Descriptive check: not run")

    def test_single_report_flags_dead_cross_link(self):
        out, reg = self.run_import(self.paper(recreation=False))
        self.assertIn("original_code/report.html -> ../recreation/report.html", reg["dead_links"])

    def test_no_reports(self):
        out, reg = self.run_import("--no-reports", self.paper())
        self.assertEqual(reg["reports"], [])
        self.assertFalse((out / rc.CHECK_DIR / "original_code").exists())
        self.assertFalse((out / "summaries.json").exists())

    def edit_verdict(self, folder, change):
        path = folder / "original_code" / "verdict.json"
        verdict = json.loads(path.read_text())
        change(verdict, {c["target_id"]: c for c in verdict["claims"]})
        write(path, verdict)

    def severities(self, register):
        return {f["id"]: f["severity"] for f in register["findings"]}

    def test_main_results_follow_step_4c(self):
        folder = self.paper()
        self.edit_verdict(folder, lambda v, c: (
            c["T001"].update(status="unverifiable_blocked", blocker_code="missing_input"),
            c["T007"].update(blocker_code="entrypoint_failed")))
        out, reg = self.run_import(folder)
        before = self.severities(reg)
        self.assertIsNone(reg["main_results"])
        self.assertEqual((before["RC-C-T002"], before["RC-C-BLOCKED-T004"], before["RC-C-BLOCKED-T001"],
                          before["RC-C-BLOCKED-T007"]), ("P2", "P3", "P3", "P2"))
        out, reg = self.run_import("--main", "T001,T002, T004,T007", folder)
        after = self.severities(reg)
        self.assertEqual((after["RC-C-T002"], after["RC-C-BLOCKED-T004"], after["RC-C-BLOCKED-T001"],
                          after["RC-C-BLOCKED-T007"]), ("P1", "P1", "P0", "P0"))
        self.assertEqual(after["RC-C-T012"], "P2")  # a secondary result
        self.assertEqual(reg["checks"]["computational"]["main_results_not_checked"], ["T001", "T004", "T007"])
        out, reg = self.run_import(folder)  # the list is kept
        self.assertEqual(self.severities(reg), after)
        with self.assertRaisesRegex(SystemExit, "T999"):
            self.run_import("--main", "T999", folder)

    def test_reversed_main_result_is_no_note(self):
        folder = self.paper()
        out, reg = self.run_import("--main", "T003,T013", folder)
        found = self.by_title(reg, "Did not reproduce: Contrast A vs B")
        self.assertEqual((found["severity"], found["targets"]), ("P1", ["T003"]))
        self.assertIn("this is a main result", found["detail"])
        # ReproCrowd itself noted that the code reverses T013
        self.assertIn("T013", self.by_title(reg, "Sign convention differs")["targets"])

    def test_sign_that_differs_after_reversal_is_a_failure(self):
        # ReproCrowd turned the contrast round before it compared, and the sign still differs
        folder = self.paper()
        self.edit_verdict(folder, lambda v, c: c["T003"].update(
            reason="Did not reproduce in this environment. The code prints this contrast the other way round (B - A)."))
        out, reg = self.run_import(folder)
        found = self.by_title(reg, "Did not reproduce: Contrast A vs B")
        self.assertEqual((found["severity"], found["targets"]), ("P2", ["T003"]))
        self.assertIn("already compared the value in the paper's direction", found["detail"])
        self.assertNotIn("T003", self.by_title(reg, "Sign convention differs")["targets"])

    def test_script_and_headline_findings(self):
        folder = self.paper()
        self.edit_verdict(folder, lambda v, c: v.update(run_complete=False, package_status="failed_reproduction"))
        out, reg = self.run_import(folder)
        self.assertNotIn("RC-C-002", self.severities(reg))  # no required script failed
        head = self.by_title(reg, "Computational: Did not reproduce")
        self.assertEqual(head["severity"], "P1")
        self.assertIn("The run did not complete", head["detail"])
        self.edit_verdict(folder, lambda v, c: v.update(failed_required_scripts=1))
        self.assertEqual(self.severities(self.run_import(folder)[1])["RC-C-002"], "P1")
        out, reg = self.run_import("--main", "none", folder)  # named: none of the failures is a main result
        self.assertEqual([self.severities(reg)[i] for i in ("RC-C-001", "RC-C-002")], ["P2", "P2"])

    def test_recreation_scoring(self):
        first = {"number": 1, "kind": "first", "frozen": True, "blinding_status": "blinded", "outcome": outcome(5, 6)}
        change = {"basis": "departure", "targets": ["T001"], "note": "Another test."}

        def revision(result):
            return {"number": 2, "kind": "revision", "changes": [change], **({"outcome": result} if result else {})}

        not_compared = {**outcome(0, 6), "statuses": {}}
        cases = [([{**first, "outcome": not_compared}], "NOTE", "run succeeded, but no comparison was recorded"),
                 ([first, revision(outcome(2, 6))], "P2", "after 1 informed revision: 2 of 6 matched"),
                 ([first, revision(outcome(0, 6, run="run_failed"))], "P3", "run failed, no results"),
                 ([first, revision(None)], "P3", "5 of 6 matched")]
        for attempts, severity, text in cases:
            with self.subTest(text=text):
                folder = self.paper()
                write(folder / "recreation" / "attempts.json", {"attempts": attempts})
                reg, _ = rc.build_register(rc.find_packages([folder]))
                found = self.by_title(reg, "Recreation: first attempt")
                self.assertEqual(found["severity"], severity)
                self.assertIn(text, found["title"])
        self.assertIn("1 further revision had no result yet", found["detail"])
        self.assertNotIn("informed revision", found["title"])
        self.assertFalse([f for f in reg["findings"] if "needed a departure" in f["title"]])

    def test_close_results_are_listed(self):
        folder = self.paper()
        write(folder / "recreation" / "comparison.json", {"rows": [row("T006", "partial", "1.20", "1.23", "Near value")]})
        found = self.by_title(self.run_import(folder)[1], "Recreation: first attempt")
        self.assertIn("Close, but not matching:\n- T006 (Near value)", found["detail"])

    def test_standalone_recreation_replaces_the_empty_one(self):
        folder, other = self.paper(), self.paper(name="other", original=False)
        self.assertEqual(rc.find_packages([folder], other / "recreation")["recreation"], other / "recreation")
        with self.assertRaisesRegex(SystemExit, "not a Recreation package"):
            rc.find_packages([folder], folder / "original_code")

    def test_stale_parts_are_not_used(self):
        folder = self.paper()
        pkg = folder / "original_code"
        write(pkg / "report.html", '<section id="descriptive-reproducibility" class="ai stale"></section>'
                                   '<section id="interpretive-assessment" class="ai stale"></section>')
        write(pkg / "evidence" / "execution.json", {"stale": ["inputs/a.csv"], "results_match_run": True})
        printed = io.StringIO()
        with redirect_stdout(printed):
            out, reg = self.run_import(folder)
        self.by_title(reg, "Descriptive check: out of date")
        self.assertFalse(reg["checks"]["descriptive"]["assessed"])
        self.assertIn("marks this run as out of date", self.by_title(reg, "Computational: Partially")["detail"])
        self.assertIn("warning: original_code is out of date", printed.getvalue())

    def test_edited_notes_and_generated_lines(self):
        folder = self.paper()
        out, reg = self.run_import(folder)
        path = out / rc.CHECK_DIR / "risk_register.json"
        next(f for f in reg["findings"] if f["id"] == "RC-C-006")["detail"] = "The editor's explanation."
        write(path, reg)
        self.edit_verdict(folder, lambda v, c: (v["counts"].update(verified=9), v.update(confined=True), [
            c[t].update(status="verified") for t in ("T003", "T010", "T011")]))
        write(folder / "original_code" / "comparison.json", {"rows": []})
        out, reg = self.run_import(folder)
        found = {f["id"]: f for f in reg["findings"]}
        self.assertTrue(found["RC-C-006"]["not_in_latest_import"])
        self.assertNotIn("RC-C-003", found)  # a note nobody edited
        lines = json.loads((out / "summaries.json").read_text(encoding="utf-8"))
        self.assertIn("10 of 15 checked", lines["ReproCrowd check/original_code/report.html"])

    def test_every_blocker_code(self):
        codes = ["no_author_code", "unsupported_language", "missing_runtime", "missing_dependency", "missing_input",
                 "private_data", "license_restricted", "entrypoint_failed", "inaccessible_output",
                 "isolation_unavailable", "rds_requires_sandbox", "unverified_extraction", "not_computed_by_code",
                 "artifact_missing",
                 *rc.TOOL_LIMITS, "code_from_the_future"]
        special = {"no_author_code": "P1", "entrypoint_failed": "P2", "code_from_the_future": "P2",
                   "missing_input": "P3", "private_data": "P3", "license_restricted": "P3",
                   "inaccessible_output": "P3", "artifact_missing": "P3", "not_computed_by_code": "P3"}
        self.assertEqual(rc.TOOL_LIMITS | rc.AUTHOR_BLOCKERS | set(codes[:-1]) | {"contrast_direction_unclear"},
                         set(rc.BLOCKER_LABEL))
        for code in dict.fromkeys(codes):
            with self.subTest(code=code):
                folder = self.paper(name=code)
                self.edit_verdict(folder, lambda v, c: c["T007"].update(blocker_code=code))
                reg, _ = rc.build_register(rc.find_packages([folder]))
                found = next(f for f in reg["findings"] if "T007" in f.get("targets", []))
                self.assertEqual(found["severity"], special.get(code, "NOTE"))
                self.assertEqual("not a problem with the submission" in found["detail"], code not in special)

    def test_reproduced_needs_checked_main_results(self):
        # 1 of 200 results was checked, and it matched: ReproCrowd says "Reproduced"
        claims = [{"target_id": f"T{n:03}", "status": "unverifiable_blocked" if n > 1 else "verified",
                   "blocker_code": "unmapped" if n > 1 else None} for n in range(1, 201)]
        folder = self.paper()
        self.edit_verdict(folder, lambda v, c: v.update(
            package_status="reproduced_original", total_targets=200, claims=claims, failed_required_scripts=0,
            counts={"verified": 1, "unverifiable_blocked": 199}))
        for main, severity in ((None, "NOTE"), (["T001"], "NOTE"), (["T001", "T002"], "P2"), ([], "P2")):
            with self.subTest(main=main):
                reg, _ = rc.build_register(rc.find_packages([folder]), main=main)
                found = next(f for f in reg["findings"] if f["id"] == "RC-C-001")
                self.assertEqual(found["severity"], severity)
                self.assertIn("1 of 200 selected results were checked", found["detail"])

    def test_main_claims_suggest_main_results(self):
        folder = self.paper()
        self.assertIsNone(self.run_import(folder)[1]["main_results_suggested"])
        page = rc.find_packages([folder])["original_code"] / "report.html"
        before = page.read_text(encoding="utf-8")
        section = ('<section id="main-claims"><h2>Main claims</h2><p class="prose">A model chose them.%s</p>'
                   '<div class="ep claim"><p><q>A &amp; B differ.</q> <span><a href="#passage-x">x</a></span></p>'
                   '<p><b>Directly supported by</b></p><ul><li><a href="#target-T002">T002</a></li><li><a href="#target-T001">T001</a></li></ul>'
                   '<details><summary>Related results (1)</summary><ul><li><a href="#target-T009">T009</a></li></ul></details></div>'
                   '<div class="ep claim"><p><q>C holds.</q></p><p><b>No number in the paper was found that directly supports this claim.</b></p></div></section>')
        page.write_text(before + section % "", encoding="utf-8")
        printed = io.StringIO()
        with redirect_stdout(printed):
            out, reg = self.run_import(folder)
        self.assertIn("suggest --main T001,T002", printed.getvalue())
        self.assertIn("T001, T002: A & B differ.", printed.getvalue())
        self.assertIn("no result supports this directly: C holds.", printed.getvalue())
        self.assertEqual((reg["main_results"], reg["main_results_suggested"]), (None, ["T001", "T002"]))  # not applied
        page.write_text(before + section % " The targets or the text have changed since the claims were found.", encoding="utf-8")
        self.assertIsNone(self.run_import(folder)[1]["main_results_suggested"])

    def test_prompt_copy_has_the_placeholders(self):
        text = (Path(rc.__file__).parent / "prompts" / "reprocrowd_interpretation.md").read_text(encoding="utf-8")
        for part in ("$citation_sources", "$instructions", "$schema", "$context"):
            self.assertEqual(text.count(part), 1, part)

    def test_import_again_keeps_ids_and_closures(self):
        folder = self.paper()
        out, reg = self.run_import(folder)
        path = out / rc.CHECK_DIR / "risk_register.json"
        closed = {"status": "rejected", "resolved_on": "2030-01-03", "resolved_by": "Editor", "resolution": "Recomputed."}
        for f in reg["findings"]:
            if f["id"] in ("RC-C-T002", "RC-C-T012"):
                f.update(closed)
            if f["id"] == "RC-C-SPEC-T005":
                f["severity"] = "P3"
        reg["findings"].append({"id": "MAN-1", "severity": "P2", "title": "By hand", "status": "open"})
        write(path, reg)
        # T002 now gives another number, T012 reproduces, the rest is unchanged
        self.edit_verdict(folder, lambda v, c: (c["T002"].update(reason="Another reason."),
                                                c["T012"].update(status="verified")))
        printed = io.StringIO()
        with redirect_stdout(printed):
            out, reg = self.run_import(folder)
        found = {f["id"]: f for f in reg["findings"]}
        self.assertEqual(found["RC-C-T002"]["status"], "open")
        self.assertEqual(found["RC-C-T002"]["earlier"][0]["resolution"], "Recomputed.")
        self.assertEqual((found["RC-C-T012"]["status"], found["RC-C-T012"]["not_in_latest_import"]), ("rejected", True))
        self.assertEqual(found["RC-C-SPEC-T005"]["severity"], "P3")
        self.assertIn("MAN-1", found)
        self.assertIn("RC-C-T002 was rejected and is open again", printed.getvalue())
        self.assertEqual(len(found), len(reg["findings"]))

    def test_versions_have_their_own_ids(self):
        folder = self.paper()
        first, _ = rc.build_register(rc.find_packages([folder]))
        out = self.root / "results" / "001" / "v2"
        with redirect_stdout(io.StringIO()):
            rc.main([str(folder), str(out)])
        second = json.loads((out / rc.CHECK_DIR / "risk_register.json").read_text(encoding="utf-8"))
        self.assertFalse(set(self.severities(first)) & set(self.severities(second)))
        self.assertIn("RC2-C-T002", self.severities(second))

    def test_only_public_files_are_copied(self):
        folder = self.paper()
        oc = folder / "original_code"
        private = ["evidence/run.log", "evidence/paper.json", "llm-calls/1/prompt.txt", "paper/annotated.pdf",
                   "inputs/data.csv"]
        for name in private + ["ports/model.R", "outputs/figures/T 2.pdf"]:
            write(oc / name, "x")
        write(oc / "original_code.json", {"source_bundle": {"license_info": {"redistribution_allowed": "yes"}}})
        links = private + ["ports/model.R", "outputs/figures/T%202.pdf", "outputs/figures/../../inputs/data.csv"]
        write(oc / "report.html", " ".join(f'<a href="{name}">x</a>' for name in links))
        out, reg = self.run_import(folder)
        self.assertEqual(sorted(p.relative_to(out / rc.CHECK_DIR / "original_code").as_posix()
                                for p in (out / rc.CHECK_DIR / "original_code").rglob("*") if p.is_file()),
                         ["outputs/figures/T 2.pdf", "ports/model.R", "report.html"])
        self.assertEqual(len([d for d in reg["dead_links"] if d.startswith("original_code")]), 6)
        # translated scripts of a deposit without a known licence are not published
        write(oc / "original_code.json", {"source_bundle": {"license_info": {"redistribution_allowed": "unknown"}}})
        out, reg = self.run_import(folder)
        self.assertFalse((out / rc.CHECK_DIR / "original_code" / "ports" / "model.R").exists())
        self.assertIn("original_code/report.html -> ports/model.R", reg["dead_links"])
        # without reports, the copies and generated lines of the last import go away, an editor's line stays
        lines = json.loads((out / "summaries.json").read_text(encoding="utf-8"))
        write(out / "summaries.json", {**lines, "ReproCrowd check/recreation/report.html": "Editor's own line"})
        out, reg = self.run_import("--no-reports", folder)
        self.assertEqual([p.name for p in (out / rc.CHECK_DIR).rglob("*") if p.is_file()], ["risk_register.json"])
        self.assertEqual(json.loads((out / "summaries.json").read_text(encoding="utf-8")),
                         {"ReproCrowd check/recreation/report.html": "Editor's own line"})

    def test_descriptive_schema_1_7(self):
        folder = self.paper()
        path = folder / "original_code" / "descriptive.json"
        desc = json.loads(path.read_text())
        restated = {"dimension": "sample", "status": "differs", "paper_says": "All.", "code_does": "Fewer.",
                    "shared_difference_id": 1, "paper_evidence": [{"quote": QUOTE}]}
        desc["reported_analyses"][0].update(status="differs", differing_dimensions=["sample"], dimensions=[],
                                            shared_dimensions=[restated])
        desc["reported_analyses"][1].update(differing_dimensions=["parameter_model", "sample"],
                                            shared_dimensions=[restated])
        write(path, desc)
        reg, _ = rc.build_register(rc.find_packages([folder]))
        self.assertNotIn("RC-D-D01", self.severities(reg))
        self.by_title(reg, "Paper and code differ (parameters/model): Robustness model")
        self.by_title(reg, "Paper and code differ (sample), affecting 2 analyses")
        self.assertNotIn(QUOTE, json.dumps(reg))

    def test_release_check_asks_for_main_results(self):
        folder = self.paper()
        for args, expected in (((), 1), (("--main", "none"), 0)):
            out, _ = self.run_import(*args, folder)
            report = check_release.Report()
            check_release.check_registers(out, report)
            self.assertEqual(len([e for e in report.errors if "main results are not named" in e]), expected)
            self.assertEqual(len(report.errors), expected, report.errors)

    def test_reprocrowd_ids_are_no_participants(self):
        ids = {"target_ids": ["T001"], "shared_difference_ids": [1, 2], "sub_call_ids": ["a1"], "applied_patch_ids": [1]}
        self.assertEqual(list(check_release.person_ids(ids)), [])
        self.assertEqual(list(check_release.person_ids({"participant_ids": [1, 2]})), [("participant_ids", 2)])

    def test_release_check_reads_the_copied_reports(self):
        out = self.root / "001"
        oc = out / rc.CHECK_DIR / "original_code"
        write(oc / "report.html", "<p>Mail a.person@uni.example.org. Reviewers' suggestions: the invited reviewer</p>"
                                  "<p>We thank the suggested reviewers.</p>")
        write(oc / "outputs" / "figures" / "a.svg", "<svg><text>b.person@uni.example.org</text></svg>")
        report = check_release.Report()
        check_release.check_confidential(out, report)
        self.assertEqual(sum("email address" in e for e in report.errors), 2)
        self.assertFalse([e for e in report.errors if "confidential" in e])
        self.assertTrue([w for w in report.warnings if "Look at the passage" in w])
        report = check_release.Report()
        check_release.check_licence(out, {"preprint": {"license": "No licence stated"}}, report)
        self.assertTrue([w for w in report.warnings if "--no-reports" in w])

    def test_sign_only(self):
        cases = [("0.31", "-0.31  (-0.3104)", True), ("0.040", "1.884", False), ("0.45", "-0.46", False),
                 ("1.17e-3", "-0.00117", True), ("−0.20", "0.2", True), ("0.5", "0.5", False),
                 ("< .001", "-0.0001", False), ("0.06", "-0.05  (-0.05); known to lie in [-0.055, -0.045]", True)]
        for expected, reproduced, want in cases:
            self.assertIs(rc.sign_only({"expected_text": expected, "reproduced_text": reproduced}), want,
                          (expected, reproduced))

    def test_reports_reach_outcomes_site_and_annotations(self):
        out, reg = self.run_import(self.paper())
        old = out / "ReproAI check"
        write(old / "REPROAI_REPORT.html", "Earlier report")
        write(old / "risk_register.json", {"findings": [
            {"id": "ADV-001", "severity": "P3", "title": "Old finding", "detail": "See Table 2"}]})
        labels = dict(report_files(out))
        self.assertEqual(labels["ReproCrowd check/original_code/report.html"], "ReproCrowd: Computational + Descriptive")
        self.assertEqual(labels["ReproCrowd check/recreation/report.html"], "ReproCrowd: Recreation")
        self.assertEqual(labels["ReproAI check/REPROAI_REPORT.html"], "ReproAI reproducibility")
        self.assertEqual(check_icons.engine_for_filename("ReproCrowd check/recreation/report.html"), "reprocrowd")

        site = build_site.checks_summary_html(out)
        self.assertIn("ReproCrowd: Recreation", site)
        self.assertIn("ReproCrowd%20check/recreation/report.html", site)

        cards = annotate.load_findings([str(out / rc.CHECK_DIR / "risk_register.json")])
        self.assertEqual({c["source"] for c in cards}, {"ReproCrowd reproducibility"})
        xml, page = out / "manuscript.xml", out / "ANNOTATED_manuscript.html"
        xml.write_text("<TEI><text><body><p>Results in Table 2.</p></body></text></TEI>")
        with patch("sys.argv", ["annotate", "--xml", str(xml), "--out", str(page)]):
            annotate.main()
        text = html.parse(str(page)).getroot().text_content()
        self.assertIn("Old finding", text)
        self.assertIn("Sign convention differs for 4 results", text)
