"""Reusable filler for the R2 "Initial Editorial Assessment Form" (.docx).

Instead of editing the form by hand, put the findings in a per-submission
`findings.json` and run this once. Only the JSON changes between submissions.

Usage:
    python fill_form.py <blank_template.docx> <out_filled.docx> <findings.json>

findings.json format:
{
  "summary": ["line1", "line2", ...],        // optional, inserted before section 5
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
import sys, json
from docx import Document

STATUS_SYMBOL = {
    "MET": "✅",
    "REVISE": "⚠️",
    "BEFORE": "⚠️",
    "LATER": "⏳",
    "AFTER": "⏳",
    "NOT CHECKED": "➖",
    "NOTCHK": "➖",
    "N/A": "➖",
}


def main():
    template, out, js = sys.argv[1], sys.argv[2], sys.argv[3]
    cfg = json.load(open(js, encoding="utf-8"))
    rows = cfg.get("rows", {})
    summary = cfg.get("summary", [])

    doc = Document(template)
    for tbl in doc.tables:
        for row in tbl.rows[1:]:          # skip header row
            cells = row.cells
            task = cells[1].text.strip()
            if task in rows:
                r = rows[task]
                sym = STATUS_SYMBOL.get(r.get("status", ""), "➖")
                cells[0].text = sym
                cells[7].text = r.get("comment", "") + "\n\nVerdict: " + sym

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
    print("SAVED", out)


if __name__ == "__main__":
    main()
