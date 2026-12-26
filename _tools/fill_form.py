"""Reusable filler for the R2 "Initial Editorial Assessment Form" (.docx).

Instead of editing the form by hand, put the findings in a per-submission
`findings.json` and run this once. Only the JSON changes between submissions.

Usage:
    python fill_form.py <blank_template.docx> <out_filled.docx> <findings.json>

findings.json format:
{
  "summary": ["line1", "line2", ...],        // inserted before section 5
  "rows": {
    "<Task name as it appears in the form>": {
      "status": "MET" | "REVISE" | "LATER" | "NOT CHECKED" | "N/A",
      "comment": "Free text that goes in the Comments column"
    },
    ...
  }
}
Status maps to:
  MET         = ✅ (criterion satisfied)
  REVISE      = ⚠️ (revise before peer review / desk stage; legacy alias: BEFORE)
  LATER       = ⏳ (revise during peer review; legacy alias: AFTER)
  NOT CHECKED = ➖ (not checked at desk stage; legacy alias: NOTCHK)
  N/A         = ➖ (not applicable)
"""
import argparse
from pathlib import Path

from docx import Document

from findings import REQUIRED, STATUS_SYMBOL, load_checklist, task_key


def fill(template, out, js):
    template, out, js = map(Path, (template, out, js))
    for src in (template, js):
        if out.resolve() == src.resolve() or (out.exists() and out.samefile(src)):
            raise ValueError(f"Output would overwrite input {src}")
    cfg = load_checklist(js)
    rows = {task_key(k): (k, v) for k, v in cfg["rows"].items()}
    summary = cfg["summary"]
    doc = Document(template)
    matched = set()
    for tbl in doc.tables:
        header = tbl.rows[0].cells
        titles = [cell.text.strip().casefold().split("\n")[0].strip() for cell in header]
        if any(titles.count(name) != 1 for name in ("✔", "task", "comments")):
            raise ValueError("Expected one ✔, Task and Comments column in the form")
        verdict, task, comments = (titles.index(name) for name in ("✔", "task", "comments"))
        header[comments].text = "Comments and verdict"
        for row in tbl.rows[1:]:
            cells = row.cells
            key = task_key(cells[task].text)
            if key in matched or key not in rows:
                raise ValueError(f"Duplicate or unmatched task in form: {cells[task].text}")
            matched.add(key)
            _, finding = rows[key]
            status = finding["status"]
            sym = STATUS_SYMBOL[status]
            cells[verdict].text = sym
            cells[comments].text = finding["comment"] + f"\n\nVerdict: {sym} {status}"

    missing = [name for key, name in REQUIRED.items() if key not in matched]
    if missing:
        raise ValueError(f"Missing template tasks: {', '.join(missing)}")
    extras = [pair for key, pair in rows.items() if key not in matched]
    if extras:
        doc.add_heading("Additional findings", level=1)
        for name, finding in extras:
            status = finding["status"]
            doc.add_paragraph(f"{name} — {STATUS_SYMBOL[status]} {status}\n{finding['comment']}")

    if summary:
        target = None
        for p in doc.paragraphs:
            if p.text.strip().startswith("5. AI-led Reproducibility Check"):
                target = p
                break
        for line in ["", "=" * 70,
                     "SUMMARY OF THE MOST CRUCIAL POINTS (in case revisions before peer review are requested)",
                     "=" * 70, ""] + summary:
            if target is not None:
                target.insert_paragraph_before().text = line
            else:
                doc.add_paragraph(line)

    doc.save(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template")
    parser.add_argument("output")
    parser.add_argument("findings")
    args = parser.parse_args()
    try:
        fill(args.template, args.output, args.findings)
    except ValueError as exc:
        parser.error(str(exc))
    print("SAVED", args.output)


if __name__ == "__main__":
    main()
