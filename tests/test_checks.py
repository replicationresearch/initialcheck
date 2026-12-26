import json
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from support import ToolTest
import check_links
from filter_ref_consistency import filter_report
import run_checks
import run_ref_consistency
import run_regcheck as rc


def response(code=200, data=None, url="https://example.org/"):
    r = Mock(status_code=code, url=url)
    r.json.return_value = data
    return r


class LinkTests(ToolTest):
    def test_http_states_and_sign_in(self):
        for code, state in ((200, "reachable"), (302, "unresolved"), (403, "inaccessible"),
                            (404, "invalid"), (429, "unresolved"), (500, "unresolved")):
            with patch("requests.head", return_value=response(code)):
                self.assertEqual(check_links.check("https://example.org", 5)["state"], state)
        with patch("requests.head", return_value=response(url="https://example.org/sign-in?token=hidden")):
            self.assertEqual(check_links.main(["https://example.org/?secret=hidden"]), 1)
            self.assertIn("inaccessible", self.output.getvalue())
            self.assertNotIn("hidden", self.output.getvalue())

    def test_head_fallback_and_timeouts(self):
        with patch("requests.head", return_value=response(405)), patch("requests.get") as get:
            get.return_value.__enter__.return_value = response()
            self.assertEqual(check_links.main(["--timeout", "4", "https://example.org"]), 0)
            get.assert_called_once_with("https://example.org", timeout=4, stream=True)
        with patch("requests.head", side_effect=requests.Timeout):
            self.assertEqual(check_links.main(["https://example.org"]), 1)

    def test_osf_only_checks_status_and_schema(self):
        record = {"type": "registrations", "id": "abcde",
                  "attributes": {"title": "Plan", "date_registered": "2023-01-01", "public": True}}
        for r, code in ((response(404), 1), (response(200, {}), 1),
                        (response(200, {"data": dict(record, id="other")}), 1),
                        (response(200, {"data": record}), 0)):
            with patch("requests.get", return_value=r) as get:
                self.assertEqual(check_links.main(["--osf", "abcde", "--timeout", "8"]), code)
                self.assertEqual(get.call_args.kwargs["timeout"], 8)
                if r.status_code != 200:
                    r.json.assert_not_called()


ITEM = {"dimension": "Method", "deviation_judgement": "no"}


class RegCheckTests(ToolTest):
    def setUp(self):
        super().setUp()
        self.paper = self.root / "paper.txt"
        self.paper.write_text("Test")
        session = patch.object(rc, "_default_session")
        self.factory = session.start()
        self.addCleanup(session.stop)
        self.session = self.factory.return_value
        self.session.post.return_value = response(202, {"task_id": "test"})

    def compare(self, *args):
        return rc.main([str(self.paper), str(self.root), "--api-key", "test", *args])

    def saved(self, name="regcheck_result"):
        return json.loads((self.root / (name + ".json")).read_text())

    def test_no_key_skips_discovery(self):
        result = rc.run(self.paper, self.root, prereg=["https://osf.io/abcde"])
        self.assertEqual(result["status"], "skipped_no_api_key")
        self.factory.assert_not_called()
        self.assertIn("skipped", result["summary_text"])

    def test_empty_duplicate_malformed_and_partial_reports(self):
        for items, total in (([], 9), ([ITEM], 9), ([ITEM, ITEM], 2), ([{}], 1),
                             ([None], 1), ([dict(ITEM, deviation_judgement=None)], 1),
                             ([dict(ITEM, dimension_id=1), dict(ITEM, dimension="A", dimension_id=1)], 2)):
            self.session.get.side_effect = [
                response(data={"state": "SUCCESS", "total_dimensions": total}),
                response(data={"result": {"items": items}}),
            ]
            self.assertEqual(self.compare("--prereg", "NCT00000001"), 1)
            self.assertEqual(self.saved()["status"], "error")

    def test_report_indicating_partial_work_overrides_successful_poll(self):
        self.session.get.side_effect = [
            response(data={"state": "SUCCESS"}),
            response(data={"result": {"items": [ITEM], "status": "partial"}}),
        ]
        self.assertEqual(self.compare("--prereg", "NCT00000001"), 1)
        self.assertEqual(self.saved()["status"], "error")

    def test_explicit_comparisons_and_independent_child_summaries(self):
        self.session.get.side_effect = [
            response(data={"state": "SUCCESS", "total_dimensions": 1}),
            response(data={"items": [ITEM]}),
            response(data={"state": "FAILURE"}),
        ]
        self.assertEqual(self.compare("--prereg", "NCT00000001", "--prereg", "NCT00000002"), 1)
        result = self.saved()
        self.assertEqual((result["status"], result["completed_count"], result["attempted_count"]),
                         ("partial", 1, 2))
        good, bad = self.saved("regcheck_comparison_1"), self.saved("regcheck_comparison_2")
        self.assertEqual(good["status"], "completed")
        self.assertEqual(bad["status"], "error")
        self.assertNotIn("compared", bad["summary_text"])
        self.assertNotIn(good["summary_text"], (self.root / "regcheck_comparison_2.html").read_text())

    def test_unresolved_explicit_input_is_partial(self):
        self.session.get.side_effect = [response(data={"state": "SUCCESS"}), response(data={"items": [ITEM]})]
        self.assertEqual(self.compare("--prereg", "invalid", "--prereg", "NCT00000002"), 1)
        self.assertEqual(self.saved()["status"], "partial")
        self.assertEqual(self.saved()["unresolved_count"], 1)

    def test_no_match_access_denied_and_server_error(self):
        self.assertEqual(self.compare(), 0)
        self.assertEqual(self.saved()["status"], "no_preregistration")
        self.paper.write_text("See osf.io/abcde.")
        for code, state in ((403, "inaccessible"), (503, "error")):
            self.session.get.return_value = response(code)
            self.assertEqual(self.compare(), 1)
            self.assertEqual(self.saved()["status"], state)
        self.session.post.assert_not_called()

    def test_bare_osf_supplement_and_aspredicted_punctuation(self):
        self.session.get.return_value = response(data={"data": {
            "type": "files", "links": {"download": "https://example.org/file.pdf"},
            "attributes": {"date_created": "2020", "name": "supplement.pdf"}}})
        self.paper.write_text("osf.io/abcde and https://aspredicted.org/test.pdf.")
        found = rc.detect_preregistrations(self.paper)["candidates"]
        self.assertEqual([c["kind"] for c in found], ["aspredicted"])
        self.session.get.assert_called_once()
        candidate = rc.resolve_explicit_prereg("https://osf.io/abcde")
        self.assertEqual(candidate["date_created"], "2020")
        self.assertNotIn("date_registered", candidate)

    def test_failed_download_redaction_in_all_outputs(self):
        url = "https://u:pass@example.org/plan.pdf?key=hidden#token"
        for failure in (response(403), requests.Timeout(url)):
            self.session.get.side_effect = [failure]
            self.assertEqual(self.compare("--prereg", url), 1)
            output = self.output.getvalue() + "".join(p.read_text() for p in self.root.glob("regcheck*"))
            self.assertIn("https://example.org/plan.pdf", output)
            for raw in ("hidden", "u:pass", "#token"):
                self.assertNotIn(raw, output)

    def test_incomplete_registration_lookup_is_an_error(self):
        self.paper.write_text("https://osf.io/abcde/")
        self.session.get.side_effect = [
            response(data={"data": {"type": "registrations", "attributes": {}}}),
            response(403),
        ]
        self.assertEqual(self.compare(), 1)
        self.assertEqual(self.saved()["status"], "inaccessible")
        self.session.post.assert_not_called()

    def test_signed_download_exception_during_osf_fallback(self):
        self.session.get.side_effect = [requests.Timeout("https://example.org/?signed=hidden"),
                                        response(data={"state": "SUCCESS"}), response(data={"items": [ITEM]})]
        candidate = {"mode": "remote_file", "kind": "osf_registration",
                     "download_url": "https://example.org/file?key=hidden",
                     "osf_url": "https://osf.io/abcde/"}
        log = []
        result = rc.submit_and_wait(self.paper, candidate, "test", on_log=log.append)
        self.assertEqual(result["submitted_via"], "osf_url_fallback")
        self.assertNotIn("hidden", str(result) + str(log))


REFERENCE_HTML = """2 orphan citations
<tr><td class="cell-r">No matching reference</td><td>File (2020)</td></tr>
<tr> <td class="cell-r">No matching reference</td> <td>Smith (2020)</td></tr>"""


class PipelineTests(ToolTest):
    def setUp(self):
        super().setUp()
        self.paper = self.root / "paper.pdf"
        self.paper.write_bytes(b"%PDF")
        self.out = self.root / "metacheck_run"
        self.args = [str(self.paper), str(self.out)]

    def run_driver(self, *args):
        return run_checks.main(self.args + list(args))

    def saved(self):
        return json.loads((self.out / "_pipeline_result.json").read_text())

    def test_offline_and_invalid_usage_never_contact_engines(self):
        with patch.object(run_checks, "load_pipeline") as pipeline, \
                patch.object(run_checks, "submit_metacheck_server") as server, patch.object(rc, "run") as reg:
            for flags in (["--offline"], ["--offline", "--engines", "plagiarism", "--metacheck-server", "x"],
                          ["--offline", "--grobid", "x"], ["--engines", ","], ["--engines", "typo"],
                          ["--engines", "regcheck", "--no-regcheck"]):
                with self.assertRaises(SystemExit) as exc:
                    self.run_driver(*flags)
                self.assertEqual(exc.exception.code, 2)
            self.args[0] = str(self.root / "paper.docx")
            Path(self.args[0]).touch()
            with self.assertRaises(SystemExit):
                self.run_driver("--metacheck-server", "x")
            pipeline.assert_not_called()
            server.assert_not_called()
            reg.assert_not_called()

    def test_error_return_exception_and_stale_file(self):
        self.out.mkdir()
        (self.out / "old.html").write_text("stale")
        pipeline = Mock()
        pipeline.run_pipeline.side_effect = [
            {"error": "failed", "status": "error"}, RuntimeError("https://example.org/?key=hidden"),
            {"status": "done", "reports": [{"engine": "chetameck", "status": "done", "report_file": "old.html"}]}]
        with patch.object(run_checks, "load_pipeline", return_value=(pipeline, None)), \
                patch.object(run_checks, "submit_metacheck_server") as remote:
            for _ in range(3):
                self.assertEqual(self.run_driver("--engines", "chetameck", "--grobid", "test",
                                                 "--metacheck-server", "unused"), 1)
                self.assertEqual(self.saved()["manifest"]["status"], "error")
            remote.assert_not_called()
        self.assertEqual(self.saved()["manifest"]["outcomes"]["chetameck"], "missing_report")
        self.assertEqual(len(list((self.out / "_runs").glob("*.json"))), 3)
        self.assertNotIn("hidden", self.output.getvalue())

    def test_mixed_failure_does_not_hide_remote_success(self):
        with patch("requests.post", return_value=Mock(status_code=200, text="Report")), \
                patch.object(rc, "run", side_effect=ValueError("test")):
            self.assertEqual(self.run_driver("--engines", "metacheck,regcheck", "--metacheck-server", "x"), 1)
        manifest = self.saved()["manifest"]
        self.assertEqual(manifest["outcomes"], {"metacheck": "completed", "regcheck": "error"})
        self.assertEqual(manifest["status"], "partial")
        self.assertEqual(manifest["exit_code"], 1)

    def test_regcheck_error_and_optional_skip(self):
        with patch.object(rc, "run", side_effect=RuntimeError("test")):
            self.assertEqual(self.run_driver("--engines", "regcheck"), 1)
        self.assertEqual(self.saved()["regcheck"]["status"], "error")
        self.assertEqual(self.run_driver("--engines", "regcheck"), 0)
        self.assertEqual(self.saved()["manifest"]["status"], "partial")
        self.assertTrue((self.root / "regcheck/regcheck_result.json").is_file())

    def test_remote_only_and_mixed_audits_and_reference_parity(self):
        def fake_pipeline(*args, **kwargs):
            path = self.out / "chetameck_report_test.html"
            path.write_text(REFERENCE_HTML)
            data = {"engine": "chetameck", "summary": [
                {"module": "ref_consistency", "summary_text": "2 orphan citations"}]}
            return {"status": "done", "report_json": data, "reports": [
                {"engine": "chetameck", "status": "done", "report_file": path.name, "report_json": data}]}

        pipeline = Mock()
        pipeline.run_pipeline.side_effect = fake_pipeline
        with patch.object(run_checks, "load_pipeline", return_value=(pipeline, None)), \
                patch("requests.post", return_value=Mock(status_code=200, text="Report")):
            for names in ("metacheck", "metacheck,chetameck"):
                self.assertEqual(self.run_driver("--engines", names, "--metacheck-server", "server",
                                                 "--grobid", "test"), 0)
                data = self.saved()
                self.assertIn("metacheck_server", data["manifest"]["effective"])
                self.assertTrue(Path(data["metacheck_server"]).is_file())
                self.assertTrue((self.out / "_console.log").is_file())
        for part in (data, data["reports"][0]):
            row = part["report_json"]["summary"][0]
            self.assertEqual(row["summary_text"], "1 orphan citation")
            self.assertEqual(row["filter"]["suppressed"], ["File (2020)"])
        self.assertIn("1 orphan citation", (self.out / "chetameck_report_test.html").read_text())

    def test_unexpected_reference_markup_and_official_summary(self):
        with self.assertRaises(ValueError):
            filter_report(REFERENCE_HTML.replace("<tr> ", "<tr extra> "))
        for rows in ([], [(0, {"contents": "May (2020)"})]):
            table = Mock()
            table.iterrows.return_value = rows
            page, data = run_ref_consistency._report({"table": table}, "Test")
            self.assertIn(data["summary_text"], page)
            self.assertEqual(data["traffic_light"], "yellow")
            self.assertNotIn("Every reference is cited", page)
