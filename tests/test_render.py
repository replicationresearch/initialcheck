import json
import os
import shutil
import subprocess
from unittest.mock import patch

from docx import Document
from lxml import html

from support import ROOT, ToolTest
import _config
import annotate_manuscript as annotate
import build_outcomes
import build_site
import fill_form
from findings import load_checklist, REQUIRED
from report_inputs import parse_email


def checklist():
    return {"summary": ["Testing", "Desk-stage signal: TEST"],
            "rows": {name: {"status": "MET", "comment": "Reviewed"} for name in REQUIRED.values()}}


class ChecklistTests(ToolTest):
    def setUp(self):
        super().setUp()
        self.path = self.root / "findings.json"
        self.template = self.root / "blank.docx"
        shutil.copyfile(next(ROOT.glob("*blank*.docx")), self.template)

    def outcomes(self, *args):
        with patch("sys.argv", ["build_outcomes", "--out", str(self.root), *args]):
            build_outcomes.main()
        return (self.root / "OUTCOMES.html").read_text()

    def test_bad_checklist_never_passes(self):
        for text in (None, "{", "[]", '{"rows":{}}', '{"rows":null,"rows":{}}',
                     json.dumps(dict(checklist(), summary="text")),
                     json.dumps(dict(checklist(), outcomes=[{"title": "a", "items": [{}]}])),
                     (ROOT / "_tools/findings_template.json").read_text()):
            if text is not None:
                self.path.write_text(text)
            with self.assertRaises(SystemExit):
                self.outcomes()
            self.assertFalse((self.root / "OUTCOMES.html").exists())
        self.assertIn("Editorial checklist not assessed", self.outcomes("--tools-only"))

    def test_incomplete_or_duplicate_rows_and_invalid_values(self):
        for edit in (lambda r: r.pop("References"), lambda r: r.update({" references ": r["References"]}),
                     lambda r: r["References"].update(status="typo"),
                     lambda r: r["References"].update(comment=12)):
            data = checklist()
            edit(data["rows"])
            self.path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                load_checklist(self.path)

    def test_bom_report_links_and_relative_summaries(self):
        data = checklist()
        data["rows"]["References"]["status"] = " before "
        self.path.write_text(json.dumps(data), encoding="utf-8-sig")
        rel = "ReproAI check/REPROAI_REPORT #2.html"
        (self.root / rel).parent.mkdir()
        (self.root / rel).write_text("Report")
        (self.root / "summaries.json").write_text(json.dumps({rel: "Summary for #2"}), encoding="utf-8-sig")
        for page in (self.outcomes(), build_site.checks_summary_html(self.root)):
            self.assertIn("Summary for #2", page)
            self.assertIn("ReproAI%20check/REPROAI_REPORT%20%232.html", page)
        page = self.outcomes()
        self.assertIn(">REVISE<", page)
        self.assertNotIn("All items met", page)
        self.path.write_text(json.dumps(checklist()))
        self.assertIn("All items met", self.outcomes())

    def test_regcheck_summary_and_legacy_path(self):
        self.path.write_text(json.dumps(checklist()))
        for folder in ("regcheck", "metacheck_run"):
            (self.root / folder).mkdir()
            (self.root / folder / "regcheck_report.html").touch()
        (self.root / "regcheck/regcheck_result.json").write_text(json.dumps(
            {"status": "partial", "summary_text": "Partial result"}))
        (self.root / "summaries.json").write_text(json.dumps({"regcheck_report.html": "Old summary"}))
        for page in (self.outcomes(), build_site.checks_summary_html(self.root)):
            self.assertIn("Partial result", page)
            self.assertNotIn("Old summary", page)
            self.assertNotIn("metacheck_run/regcheck_report.html", page)
            self.assertIn("regcheck/regcheck_report.html", page)

    def test_word_round_trip(self):
        data = checklist()
        rows = data["rows"]
        rows["Analytic Code Transparency"] = rows.pop("Analytic CodeTransparency")
        rows["Analytic Code Transparency"].update(status=" revise ", comment="Action")
        rows["Extra task"] = {"status": "N/A", "comment": "Reason"}
        self.path.write_text(json.dumps(data), encoding="utf-8-sig")
        out = self.root / "filled.docx"
        fill_form.fill(self.template, out, self.path)
        doc = Document(out)
        cells = [r.cells[7].text for t in doc.tables for r in t.rows[1:]]
        self.assertEqual(len(cells), 25)
        self.assertIn("Action\n\nVerdict: ⚠️ REVISE", cells)
        self.assertEqual(cells.count("Reviewed\n\nVerdict: ✅ MET"), 24)
        text = "\n".join(p.text for p in doc.paragraphs)
        for token in ("Additional findings", "Extra task", "N/A", "Reason", data["summary"][-1]):
            self.assertIn(token, text)

    def test_form_protects_inputs_and_detects_duplicate_tasks(self):
        self.path.write_text(json.dumps(checklist()))
        alias = self.root / "alias.docx"
        os.link(self.template, alias)
        for out in (alias, self.template, self.path):
            with self.assertRaises(ValueError):
                fill_form.fill(self.template, out, self.path)
        doc = Document(self.template)
        doc.tables[0].rows[2].cells[1].text = doc.tables[0].rows[1].cells[1].text
        doc.save(self.template)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            fill_form.fill(self.template, self.root / "output.docx", self.path)

    def test_config_error(self):
        for text in ("{", "[]", '{"metacheck_dir":42}'):
            self.path.write_text(text)
            with self.assertRaisesRegex(ValueError, "configuration"):
                _config.load(self.path)


class SiteTests(ToolTest):
    def test_overlap_before_any_writes_or_fetch(self):
        src = self.root / "results"
        src.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(src, target_is_directory=True)
        for out in (src, self.root, src / "001" / "site", alias):
            with self.assertRaisesRegex(ValueError, "overlap"):
                build_site.build(src, out, "", None)
        self.assertFalse(list(src.iterdir()))

    def test_invalid_cached_status(self):
        cache = self.root / "cache.json"
        cache.write_text('{"1":{"bucket":"typo"}}')
        with self.assertRaisesRegex(ValueError, "Invalid status cache"):
            build_site.load_sheet_statuses(fetch=False, cache_path=cache)

    def test_sheet_bom_schema_and_duplicates(self):
        header = "ID,Stage,Stage website,Published DOI\n"
        for text, count in ((header + "1,published,,\n", 1), ("ID\n1", 0),
                            (header + "1,published,,\n001,declined,,\n", 0)):
            with patch("urllib.request.urlopen") as fetch:
                fetch.return_value.__enter__.return_value.read.return_value = text.encode("utf-8-sig")
                self.assertEqual(len(build_site.load_sheet_statuses(cache_path=None)), count)

    def test_directories_dates_versions_and_links(self):
        src, out = self.root / "results", self.root / "site"
        for rel in ("precheck", "001", "001/v2", "002"):
            path = src / rel
            path.mkdir(parents=True)
            (path / "findings.json").write_text(json.dumps(checklist()), encoding="utf-8-sig")
        (path / "Editorial_Assessment.md").write_text("**Assessment date:** 2026-03-01 · **Assessor:** Example")
        (path / "Email_to_authors.txt").write_text("===\nOPTION A — Example\n===\nHello </script>\n1. Item")
        self.assertEqual(build_site.extract_date(path), "2026-03-01")
        self.assertEqual(build_site.extract_date(src / "001"), "Unknown")
        with patch.object(build_site, "load_sheet_statuses", return_value={}):
            build_site.build(src, out, "/prefix", None, fetch_sheet=False)
        self.assertFalse((out / "precheck").exists())
        overview = (out / "overview.html").read_text()
        for tail in ("001/", "001/v2/", "002/"):
            self.assertIn(f'href="/prefix/{tail}"', overview)
        self.assertNotIn("Hello </script>", (out / "002/index.html").read_text())
        self.assertIn("submission_tmp/precheck", (out / "how-to.html").read_text())
        self.assertEqual(build_site.locate_report(path, "../other.html"), "")

    def test_email_parser_and_draft_edits(self):
        text = "===\nOPTION A — First\n===\n**Subject:** Test\n===\nOPTION B — Second\nBody"
        self.assertEqual([o["body"] for o in parse_email(text)], ["Subject: Test", "Body"])
        if not shutil.which("node"):
            self.skipTest("Node required to execute the generated script")
        script = """
        const assert=require('node:assert/strict');
        const ta={value:'Hello', dataset:{},addEventListener(){}};
        const boxes=[0,1].map(idx=>({checked:true, dataset:{idx}, addEventListener(){}}));
        const window={confirm:()=>false, R2_SUB:{id:1, emails:{A:{revision:'r1',intro:'Hello',
          issues:[{text:'1. First'},{text:'2. Second'}]}}}};
        const document={addEventListener(){}, getElementById:()=>ta,querySelectorAll:()=>boxes};
        const store=new Map();
        const localStorage={getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)};
        """ + build_site.JS_COMMON + """
        ta.value=selectedEmail('A'); initEmails();
        boxes[0].checked=false; rebuild('A',boxes[0]);
        assert.equal(ta.value,'Hello\\n\\n1. Second');
        ta.value='Edited'; saveEmail('A');
        boxes[1].checked=false; rebuild('A',boxes[1]);
        assert.equal(ta.value,'Edited'); assert(boxes[1].checked);
        ta.value=''; boxes[0].checked=true; restoreEmail('A');
        assert.equal(ta.value,'Edited'); assert(!boxes[0].checked);
        window.R2_SUB.emails.A.revision='r2'; ta.value='New'; restoreEmail('A');
        assert.equal(ta.value,'New');
        """
        subprocess.run(["node", "-e", script], check=True)


class AnnotationTests(ToolTest):
    def test_highlights_and_fragments(self):
        self.assertEqual(annotate.make_searchable("İabc")[1], [0, 0, 1, 2, 3])
        xml, out = self.root / "text.xml", self.root / "page.html"
        xml.write_text("<TEI><text><body><p>Table 10</p><p>İabc Table 1</p></body></text></TEI>")
        risk = {"id": "ADV-005", "detail": "See Table 1", "severity": "P1", "title": "Check"}
        args = ["annotate", "--xml", str(xml), "--out", str(out), "--findings"]
        for i, record in enumerate(([risk], {"findings": [dict(risk, id="adv 005")]})):
            path = self.root / f"{i}.json"
            path.write_text(json.dumps(record), encoding="utf-8-sig")
            args.append(str(path))
        with patch("sys.argv", args):
            annotate.main()
        page = html.parse(str(out))
        marks = page.xpath("//mark")
        self.assertEqual([m.text for m in marks], ["Table 1"])
        self.assertEqual(marks[0].get("class"), "h-orange")
        self.assertEqual(marks[0].get("data-find"), "adv-005 adv-005-2")
        for key in ("adv-005", "adv-005-2"):
            self.assertEqual(len(page.xpath(f'//*[@id="mark-{key}"]')), 1)
            self.assertIn("See Table 1", page.xpath(f'//*[@id="card-{key}"]')[0].text_content())
