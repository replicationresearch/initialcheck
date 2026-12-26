"""Tests for _tools/check_release.py: a correct result passes, known mistakes are found.

    python -m unittest discover -s tests

Runs without network and without real submissions. The example result is built from
the templates in _tools/, so the tests also show that the templates follow the rules.
"""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "_tools"))
import check_release as cr  # noqa: E402

SID = "999"
QUOTE = "The data will be shared after publication of this article"
LATER_QUOTE = "This shows that the effect is stronger in adults"
MANUSCRIPT = f"<TEI><p>We tested 40 people. {QUOTE}. {LATER_QUOTE}.</p></TEI>"
REGISTER = "ReproAI check/risk_register.json"

ASSESSMENT = f"""# Initial check of "An example" (submission {SID})

**Preprint:** 10.1234/example (CC BY 4.0)
**Assessment date:** 2026-01-31
**Checked by:** Example agent, example model (AI)

This assessment was written by an AI agent following the standardized R2 initial
check. AI makes mistakes. This is not the editorial decision, and no person has
confirmed the findings unless the sign-off below says so.

**Desk-stage signal:** {cr.SEND_BACK} (the data for the main result are missing)

- ADV-001 (P0): the data for the main result are missing.

## What I did NOT check
- Problematic Paper Screener

## Editor sign-off
- Full manuscript read independently of this check: pending
- Decision made and email sent: pending
- Name and date: pending
"""


def findings() -> dict:
    rows = {name: {"status": "MET", "comment": "Stated in the manuscript, p. 2."} for name in cr.template_rows()}
    rows["Data Transparency"] = {
        "status": "REVISE",
        "comment": f'"{QUOTE}" (p. 4). No data are available (ADV-001). Blocks review: a P0 finding is open.'}
    rows["Statistical Reporting Issues"] = {"status": "LATER", "comment": f'"{LATER_QUOTE}" (p. 6) has no direct test.'}
    return {
        "preprint": {"doi": "10.1234/example", "license": "CC BY 4.0", "source": "preprint server"},
        "rows": rows,
        "summary": ["A close replication with 40 people.", "Open: ADV-001 (P0), data are missing.",
                    f"Desk-stage signal: {cr.SEND_BACK}"],
        "outcomes": [{"title": "Replication core", "items": ["Original claim: ..."]},
                     {"title": "Analysis checks", "items": ["Unit of analysis: 40 people, 39 error df."]}],
    }


def email() -> str:
    """The email template with every placeholder filled in."""
    text = cr.read_text(cr.TOOLS / "Email_to_authors_template.txt")
    text = re.sub(r"(?m)^\[Delete this line\..*\n", "", text)
    text = text.replace("Option [A or B]", "Option A").replace("3. Deposit data", "3. (ADV-001) Deposit data")
    return re.sub(r"\[[^\[\]\n]+\]", lambda m: m.group(0) if m.group(0) in cr.EDITOR_PLACEHOLDERS else "example", text)


def register() -> dict:
    return {"findings": [
        {"id": "ADV-001", "severity": "P0", "title": "Data are missing", "evidence": QUOTE, "status": "open"},
        {"id": "ADV-002", "severity": "P1", "title": "Table 2 differs", "evidence": "p. 5", "status": "resolved",
         "resolved_on": "2026-01-31", "resolved_by": "Example agent, example model",
         "resolution": "Recomputed from the raw data, all values agree."},
    ]}


def write_docx(path: Path, body: str = "<w:p>Example</w:p>", extra: tuple = ()):
    with zipfile.ZipFile(path, "w") as doc:
        doc.writestr("word/document.xml", f"<w:document>{body}</w:document>")
        for name in extra:
            doc.writestr(name, "<x/>")


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.results = Path(tmp.name)
        self.folder = self.results / SID
        self.cache = self.results / "cache.json"
        self.cache.write_text("{}", encoding="utf-8")
        self.write("findings.json", findings())
        self.write(REGISTER, register())
        self.write(cr.ASSESSMENT, ASSESSMENT)
        self.write(cr.EMAIL, email())
        self.write("metacheck_run/manuscript.xml", MANUSCRIPT)
        self.write("OUTCOMES.html", '<link href="../favicon.png"><a href="Editorial_Assessment.md">Assessment</a>')
        # Every result folder has a copy of the blank form, and the filled form repeats its text.
        for name in (cr.BLANK_FORM.name, cr.FORM):
            shutil.copy(cr.BLANK_FORM, self.folder / name)

    def write(self, name: str, content):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")

    def replace(self, name: str, old: str, new: str):
        text = cr.read_text(self.folder / name)
        self.assertIn(old, text)
        self.write(name, text.replace(old, new))

    def add(self, name: str, text: str):
        self.write(name, cr.read_text(self.folder / name) + "\n" + text)

    def check(self) -> cr.Report:
        return cr.check_release(SID, self.results, cache=self.cache)

    def assert_error(self, text: str):
        errors = self.check().errors
        self.assertTrue(any(text in e for e in errors), f"{text!r} not in {errors}")

    def assert_warning_only(self, text: str):
        report = self.check()
        self.assertEqual(report.errors, [])
        self.assertTrue(any(text in w for w in report.warnings), f"{text!r} not in {report.warnings}")


class GoodResult(ReleaseTest):
    def test_passes_without_errors_and_warnings(self):
        report = self.check()
        self.assertEqual((report.errors, report.warnings), ([], []))

    def test_newest_version_counts(self):
        self.write("v2/findings.json", findings())
        self.assertEqual(cr.newest_version(self.folder).name, "v2")
        self.assert_error("Editorial_Assessment.md: is missing")

    def test_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cr.main([SID, "--results", str(self.results)]), 0)
            (self.folder / cr.EMAIL).unlink()
            self.assertEqual(cr.main([SID, "--results", str(self.results)]), 1)
        self.assertIn("NOT READY", out.getvalue())


class Confidentiality(ReleaseTest):
    def test_confidential_sources(self):
        for sentence in ("The cover letter says that the data were lost.",
                         "Thank you for the explanation in your letter.",
                         "One of the suggested reviewers is a co-author.",
                         "The authors ask to invite a colleague as a reviewer.",
                         "The prior reviews could not be opened."):
            with self.subTest(sentence):
                self.write(cr.ASSESSMENT, ASSESSMENT + sentence)
                self.assert_error("mentions confidential files")

    def test_allowed_sentences(self):
        self.add(cr.ASSESSMENT, "Please explain this in your response letter. Prior reviews of the topic exist.")
        self.assertEqual(self.check().errors, [])

    def test_study_on_cover_letters_is_only_a_warning(self):
        self.replace("metacheck_run/manuscript.xml", "40 people", "40 people who rated a cover letter")
        self.add(cr.ASSESSMENT, "People rated a cover letter.")
        self.assert_warning_only("The manuscript does too")

    def test_private_files(self):
        for name in ("Cover letter.pdf", "Response to Reviewers.docx", "decision.msg"):
            with self.subTest(name):
                path = self.folder / name
                path.write_bytes(b"x")
                self.assert_error("private correspondence")
                path.unlink()

    def test_word_files(self):
        path = self.folder / "manuscript.docx"
        write_docx(path, '<w:p><w:ins w:id="1">new</w:ins></w:p>')
        self.assert_error("contains tracked changes")
        write_docx(path, extra=("word/comments.xml",))
        self.assert_error("contains comments")
        path.unlink()
        write_docx(self.folder / cr.FORM, "<w:p>The cover letter names a colleague.</w:p>")
        self.assert_error(f"{cr.FORM}: mentions confidential files")

    def test_secrets_paths_and_addresses(self):
        self.write("run.log", "key " + "rc_live_" + "a1" * 10)
        self.assert_error("API key")
        self.write("run.log", "C:\\Users\\[user]\\check and /home/user/check")
        self.assertEqual(self.check().errors, [])
        self.write("run.log", "C:\\" + "Users\\somebody\\check")
        self.assert_error("local user path")
        self.write("run.log", "")
        self.add(cr.ASSESSMENT, "Contact: somebody@example.com")
        self.assert_error("email address")

    def test_participants(self):
        self.write("out.json", {"n": 40, "excluded_ids": [70001, 70002]})
        self.assert_error('2 participant ID(s) under "excluded_ids"')
        self.write("out.json", {"finding_ids": ["ADV-001"], "excluded": 2})
        self.assertEqual(self.check().errors, [])
        for text in ("Only ID = 70001 is affected.", "Only participant 'ID 70001' is affected."):
            with self.subTest(text):
                self.write(cr.ASSESSMENT, ASSESSMENT + text)
                self.assert_error("participant ID(s) in the text")
        self.write(cr.ASSESSMENT, ASSESSMENT + "Dataverse file ID 1234567, ethics approval (ID 2025-10/96).")
        self.assertEqual(self.check().errors, [])

    def test_small_groups_and_cloud_links(self):
        self.add(cr.ASSESSMENT, "One group is small (n = 2).")
        self.assert_warning_only("below 5 people")
        self.write(cr.ASSESSMENT, ASSESSMENT + "https://osf.io/abcde/?view_only=0123456789")
        self.assert_warning_only("view-only link")

    def test_declined_submission(self):
        self.cache.write_text(json.dumps({SID: {"bucket": "declined"}}), encoding="utf-8")
        self.assert_error("must not have a result folder")


class Licence(ReleaseTest):
    def set_licence(self, licence: str):
        data = findings()
        data["preprint"]["license"] = licence
        self.write("findings.json", data)

    def test_classes(self):
        for licence, kind in (("CC BY 4.0", "open"), ("CC-BY-NC-SA 4.0", "open"), ("CC0 1.0", "open"),
                              ("CC BY-NC-ND 4.0", "nd"), ("No license", "closed"), ("All rights reserved", "closed"),
                              ("arXiv non-exclusive license", "closed"), ("", "missing"), ("MIT", "unclear")):
            with self.subTest(licence):
                self.assertEqual(cr.licence_class(licence), kind)

    def test_licence_decides_on_copies(self):
        self.set_licence("CC BY-ND 4.0")
        self.assert_error("does not allow edited versions")
        self.set_licence("No license")
        self.assert_error("does not allow copies")
        self.set_licence("")
        self.assert_error("licence is not recorded")


class Rating(ReleaseTest):
    def change(self, **rows):
        data = findings()
        for name, (status, comment) in rows.items():
            data["rows"][name.replace("_", " ")] = {"status": status, "comment": comment}
        self.write("findings.json", data)

    def test_rows(self):
        self.change(References=("BEFORE", "Two DOIs are wrong."))
        self.assert_error('has the status "BEFORE"')
        self.change(References=("REVISE", "Two DOIs are wrong."))
        self.assert_error('REVISE without a reason ("Blocks review: ..."): References')
        self.change(References=("LATER", ""))
        self.assert_error("has no comment")
        data = findings()
        del data["rows"]["References"]
        self.write("findings.json", data)
        self.assert_error("missing rows: References")

    def test_quotes(self):
        self.change(References=("LATER", '"This sentence is nowhere in the paper" (p. 3)'))
        self.assert_warning_only("not found in the manuscript text")
        self.change(References=("LATER", "Two DOIs are wrong."))
        self.assert_warning_only("without a quote from the manuscript: References")

    def test_finding_of_another_model_is_not_ignored(self):
        self.write("Second check/risk_register.json", {"findings": [
            {"id": "SEC-001", "severity": "P1", "title": "Wrong unit of analysis", "status": "open"}]})
        errors = " ".join(self.check().errors)
        for name in ("findings.json", cr.ASSESSMENT, cr.EMAIL):
            self.assertIn(f"{name}: open P1 SEC-001 is not mentioned", errors)

    def test_register_entries(self):
        data = register()
        del data["findings"][1]["resolution"]
        self.write(REGISTER, data)
        self.assert_error("ADV-002 is resolved but has no resolution")
        data = register()
        data["findings"][1]["status"] = "done"
        self.write(REGISTER, data)
        self.assert_error('status "done"')

    def test_signal(self):
        for signal, message in ((cr.CLEAR, "is not possible while ADV-001 (P0) is open"),
                                (cr.MINOR, "is not possible while ADV-001 (P0) is open"),
                                ("CLEAR_DESK_REJECT_CANDIDATE", "unknown desk-stage signal")):
            with self.subTest(signal):
                data = findings()
                data["summary"][-1] = f"Desk-stage signal: {signal}"
                self.write("findings.json", data)
                self.assert_error(message)

    def test_replication_core_is_required(self):
        data = findings()
        data["outcomes"] = data["outcomes"][1:]
        self.write("findings.json", data)
        self.assert_error('no section "Replication core"')


class Texts(ReleaseTest):
    def test_ai_disclosure(self):
        full = email()
        start_a, start_b = full.index("An AI agent ("), full.index("This briefing was written by an AI")
        without_a = full[:start_a] + full[full.index("\n", start_a):]
        without_b = full[:start_b] + full[full.index("\n", start_b):]
        for text, message in ((without_a, "Option A does not say that an AI wrote it"),
                              (without_b, "Option B does not say that an AI wrote it"),
                              (full.replace("AI makes mistakes.", ""), "does not say that AI makes mistakes")):
            with self.subTest(message):
                self.write(cr.EMAIL, text)
                self.assert_error(message)
        self.write(cr.EMAIL, full)
        self.write(cr.ASSESSMENT, re.sub(r"\bAI\b", "R2", ASSESSMENT))
        self.assert_error("does not say at the top that an AI wrote it")

    def test_email_format(self):
        full = email()
        for text, message in ((full.replace("Recommended: Option A", "Recommended: Option B"), "leads to Option A"),
                              (full.replace("Recommended: Option A", ""), "the preamble does not say"),
                              (full.replace("OPTION B", "SECOND OPTION"), "Option B is missing"),
                              (full.replace("Dear example", "Dear `example`"), "contains Markdown"),
                              (full.replace("Dear example", "Dear [Corresponding Author Name]"), "placeholders"),
                              (full.replace("(ADV-001) ", ""), "open P0 ADV-001 is not mentioned")):
            with self.subTest(message):
                self.write(cr.EMAIL, text)
                self.assert_error(message)

    def test_email_length(self):
        points = "\n".join(f"{i}. Point {i}" for i in range(7, 12))
        self.replace(cr.EMAIL, "\n\nThe following points can wait", f"\n{points}\n\nThe following points can wait")
        self.assert_error("Option A has 11 numbered points, at most 10")

    def test_sign_off_belongs_to_a_person(self):
        self.replace(cr.ASSESSMENT, "Decision made and email sent: pending", "Decision made and email sent: yes")
        self.assert_warning_only("only a person may do that")
        self.write(cr.ASSESSMENT, ASSESSMENT.split("## Editor sign-off")[0])
        self.assert_error('no section "Editor sign-off"')

    def test_claims_about_people(self):
        self.add(cr.ASSESSMENT, "All findings were verified by a human editor.")
        self.assert_warning_only("says that a person checked something")

    def test_dead_links(self):
        self.add("OUTCOMES.html", '<a href="ReproAI check/REPORT.html">Report</a>')
        self.assert_error("links to missing files")


class Instructions(unittest.TestCase):
    """The rules in the documents and in the script must not drift apart."""

    def test_same_labels_everywhere(self):
        for name in ("CHECK_RUNBOOK.md", "TEMPLATE_Initial_Check_Report.html"):
            text = (REPO / name).read_text(encoding="utf-8")
            for label in cr.SIGNALS + cr.STATUSES:
                self.assertIn(label, text, f"{label} is missing in {name}")

    def test_runbook_sign_off_is_what_the_script_expects(self):
        runbook = (REPO / "CHECK_RUNBOOK.md").read_text(encoding="utf-8")
        block = re.search(r"## Editor sign-off\n(?: *- .*\n)+", runbook)
        self.assertIsNotNone(block)
        self.assertEqual(block.group(0).count("pending"), 3)


class Preflight(unittest.TestCase):
    def test_no_values_are_printed(self):
        rows = cr.preflight({"python": "C:/does/not/exist/python.exe", "regcheck_api_key": "secret-value",
                             "metacheck_dir": str(REPO)}, env={})
        self.assertEqual({k: ok for k, _, ok in rows},
                         {"config.json": True, "python": False, "regcheck_api_key": True, "metacheck_dir": True})
        self.assertNotIn("secret-value", str(rows))
        self.assertNotIn("does/not/exist", str(rows))


if __name__ == "__main__":
    unittest.main()
