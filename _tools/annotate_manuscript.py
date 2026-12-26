"""Annotate the manuscript (GROBID TEI XML) with the findings, producing a
single read-only HTML page.

Layout (a bit like the plagiarism report): the manuscript text on the left with
the findings highlighted inline, and a sticky comment panel on the right listing
every finding. Nothing needs to be typed in - highlights and comments are
derived automatically from the findings files.

Usage (run with the metacheck .venv Python):
    python annotate_manuscript.py --xml manuscript.xml \
        --findings risk_register.json findings.json \
        --out ANNOTATED_manuscript.html \
        [--title "Full paper title"] [--logo path/to/logo.png] \
        [--submission 10441] [--date 2026-10-30]

If --findings is omitted, the tool auto-discovers ``risk_register.json`` and
``findings.json`` in the submission's output folder.
"""
import argparse, datetime, html, re, sys
from pathlib import Path

import lxml.etree as ET

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
import ai_disclaimer  # noqa: E402
import check_icons
from findings import read_record, validate_checklist


# ---------------------------------------------------------------------------
# Severity / status -> colour classes
# ---------------------------------------------------------------------------
SEV_COLOR = {
    "P0": "red", "P1": "orange", "P2": "yellow", "P3": "grey",
    "MET": "green", "REVISE": "yellow", "BEFORE": "yellow",
    "LATER": "blue", "AFTER": "blue", "NOT CHECKED": "grey", "NOTCHK": "grey", "N/A": "grey",
}


def local(tag):
    return tag.split("}")[-1] if "}" in tag else tag


def escape(s):
    return html.escape(s or "")


# ---------------------------------------------------------------------------
# TEI -> chunks
# ---------------------------------------------------------------------------
def inline_runs(el):
    """Return a list of run dicts {plain, html, inline?} for an element's
    inline content (text + <ref> citations)."""
    runs = []

    def walk(node):
        if isinstance(node, str):
            if node:
                runs.append({"plain": node, "html": escape(node)})
            return
        if local(node.tag) == "ref":
            t = "".join(node.itertext())
            runs.append({"plain": t,
                         "html": f'<span class="cite">{escape(t)}</span>',
                         "inline": True})
            return
        if node.text:
            runs.append({"plain": node.text, "html": escape(node.text)})
        for child in node:
            walk(child)
            if child.tail:
                runs.append({"plain": child.tail, "html": escape(child.tail)})

    if el.text:
        runs.append({"plain": el.text, "html": escape(el.text)})
    for child in el:
        walk(child)
        if child.tail:
            runs.append({"plain": child.tail, "html": escape(child.tail)})
    return runs


def make_chunk(runs):
    plain = "".join(r["plain"] for r in runs)
    return {"plain": plain, "runs": runs, "html": "".join(r["html"] for r in runs)}


def build_table_pieces(table):
    """Return (pieces, cell_chunks) for a TEI <table>. Each cell is a chunk;
    the structural <table>/<tr>/<td> tags are emitted as raw pieces so they
    survive the highlight rebuild."""
    pieces = [("raw", "<table>")]
    chunks = []
    for row in table.findall("{*}row"):
        pieces.append(("raw", "<tr>"))
        for cell in row.findall("{*}cell"):
            runs = inline_runs(cell)
            ch = make_chunk(runs)
            chunks.append(ch)
            cols = int(cell.get("cols") or 1)
            pieces.append(("raw", f'<td colspan="{cols}">' if cols > 1 else "<td>"))
            pieces.append(("chunk", ch))
            pieces.append(("raw", "</td>"))
        pieces.append(("raw", "</tr>"))
    pieces.append(("raw", "</table>"))
    return pieces, chunks


def build_item(el):
    """Turn a body/back element into an item dict:
    chunks (highlightable text) + pieces (raw structural HTML and chunk refs)."""
    tag = local(el.tag)
    if tag in ("p", "head", "note"):
        runs = inline_runs(el)
        ch = make_chunk(runs)
        kind = {"p": "para", "head": "heading", "note": "note"}[tag]
        return {"kind": kind, "chunks": [ch], "pieces": [("chunk", ch)],
                "label": ch["plain"][:80], "n": el.get("n")}
    if tag == "figure":
        head = el.find("{*}head")
        figdesc = el.find("{*}figDesc")
        table = el.find(".//{*}table")
        label = (head.text or "").strip() if head is not None else ""
        if not label and figdesc is not None:
            label = "".join(figdesc.itertext()).strip()[:40]
        pieces = []
        chunks = []
        if table is not None:
            tbl_pieces, cell_chunks = build_table_pieces(table)
            pieces.extend(tbl_pieces)
            chunks.extend(cell_chunks)
        if figdesc is not None:
            runs = inline_runs(figdesc)
            ch = make_chunk(runs)
            chunks.append(ch)
            pieces.append(("raw", '<div class="figdesc">'))
            pieces.append(("chunk", ch))
            pieces.append(("raw", "</div>"))
        elif table is None:
            # image figure without a caption body
            pieces.append(("raw", '<div class="figimg">(figure image)</div>'))
        return {"kind": "table" if table is not None else "figure",
                "chunks": chunks, "pieces": pieces, "label": label, "n": None}
    # fallback: plain text dump
    runs = inline_runs(el)
    ch = make_chunk(runs)
    return {"kind": "para", "chunks": [ch], "pieces": [("chunk", ch)],
            "label": ch["plain"][:80], "n": None}


def render_body(body):
    """Flatten body children (recursing into divs) into a list of items."""
    items = []
    for el in body:
        tag = local(el.tag)
        if tag == "div":
            for sub in el:
                items.append(build_item(sub))
        else:
            items.append(build_item(el))
    return items


# ---------------------------------------------------------------------------
# Highlighting
# ---------------------------------------------------------------------------
def make_searchable(plain):
    """Return (searchable_lower, mapping) where mapping[sb_idx] = plain_idx."""
    sb = []
    mp = []
    for i, ch in enumerate(plain):
        if ch.isspace():
            if sb and sb[-1] == " ":
                continue
            sb.append(" ")
            mp.append(i)
        else:
            lower = ch.lower()
            sb.extend(lower)
            mp.extend([i] * len(lower))
    return "".join(sb), mp


def apply_marks(runs, marks, mark_counts):
    """Apply marks (list of {start,end,find_id} in plain coords) to a run list.
    Returns the highlighted inner HTML."""
    def highlight(text, matches):
        # Shared spans have a single click target and a fragment for every card.
        ids = [m["find_id"] for m in matches]
        if not ids:
            return text
        anchors = []
        for fid in ids:
            if fid not in mark_counts:
                anchors.append(f'<span id="mark-{fid}"></span>')
            mark_counts[fid] = mark_counts.get(fid, 0) + 1
        color = matches[0]["color"]
        return ("".join(anchors) +
                f'<mark class="h-{color}" data-find="{" ".join(ids)}">{text}</mark>')

    marks = sorted(marks, key=lambda m: (m["start"], m["end"]))
    out = []
    pos = 0
    for run in runs:
        rlen = len(run["plain"])
        rs, re = pos, pos + rlen
        pos = re
        rel = [m for m in marks if m["start"] < re and m["end"] > rs]
        if not rel:
            out.append(run["html"])
            continue
        if run.get("inline"):
            out.append(highlight(run["html"], rel))
            continue
        cuts = sorted({rs, re} |
                      {max(rs, m["start"]) for m in rel} |
                      {min(re, m["end"]) for m in rel})
        for i in range(len(cuts) - 1):
            a, b = cuts[i], cuts[i + 1]
            if b <= a:
                continue
            seg = run["plain"][a - rs: b - rs]
            out.append(highlight(escape(seg), [m for m in rel if m["start"] <= a and m["end"] >= b]))
    return "".join(out)


# ---------------------------------------------------------------------------
# Findings loading / anchor extraction
# ---------------------------------------------------------------------------
def norm_text(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def extract_quotes(*texts):
    out = []
    for t in texts:
        if not t:
            continue
        for m in re.finditer(r'“([^”]{6,})”|"([^"]{6,})"|\'([^\']{6,})\'|‘([^’]{6,})’', t):
            q = next((g for g in m.groups() if g), None)
            if q:
                out.append({"kind": "quote", "text": norm_text(q)})
    return out


def extract_refs(*texts):
    """Section / table / figure references -> anchor candidates."""
    out = []
    for t in texts:
        if not t:
            continue
        for m in re.finditer(r'§\s*([0-9]+(?:\.[0-9]+)?)', t):
            out.append({"kind": "section", "text": m.group(1)})
        for m in re.finditer(r'(?:section|Section)\s+([0-9]+(?:\.[0-9]+)?)', t):
            out.append({"kind": "section", "text": m.group(1)})
        for m in re.finditer(r'(?:Table|table)\s+([0-9]+)', t):
            out.append({"kind": "table", "text": m.group(1)})
        for m in re.finditer(r'(?:Figure|figure)\s+([0-9]+)', t):
            out.append({"kind": "figure", "text": m.group(1)})
    return out


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "item"


def load_findings(paths):
    cards = []
    for p in paths:
        data = read_record(p)
        if isinstance(data, dict) and "rows" in data:
            validate_checklist(data, p)
        else:
            risks = data.get("findings") if isinstance(data, dict) else data
            source = (data.get("source") if isinstance(data, dict) else None) or "ReproAI reproducibility"
            if not isinstance(risks, list):
                raise ValueError(f"{p}: expected checklist rows or a list of findings")
            for f in risks:
                if not isinstance(f, dict) or not f.get("id"):
                    raise ValueError(f"{p}: expected a finding with an id")
                title = f.get("title") or f.get("claim") or ""
                evidence = f.get("evidence") or f.get("detail") or ""
                body = escape(evidence).replace("\n", "<br>")
                for k in ("detail", "impact", "fix", "recommendation"):
                    if f.get(k) and f[k] != evidence:
                        body += f"<br><br><strong>{k.capitalize()}:</strong> " \
                                f"{escape(f[k]).replace(chr(10), '<br>')}"
                texts = (title, evidence, f.get("detail") if f.get("detail") != evidence else "")
                cards.append({
                    "id": str(f["id"]),
                    "severity": (f.get("severity") or f.get("sev") or "").upper(),
                    "title": title,
                    "body": body,
                    "source": source,
                    "anchors": extract_quotes(*texts) + extract_refs(*texts),
                })
            continue
        for task, r in data["rows"].items():
            st = r["status"]
            comment = r.get("comment", "")
            body = escape(comment).replace("\n", "<br>")
            cards.append({
                "id": slug(task),
                "severity": st,
                "title": task,
                "body": body,
                "source": "Editorial form / desk check",
                "anchors": extract_quotes(task, comment) + extract_refs(task, comment),
            })
        for o in data.get("outcomes", []):
            title = (o.get("title") or "").strip()
            items = o.get("items", [])
            body = "<br>".join(html.escape(str(i)) for i in items)
            cards.append({
                "id": slug(title) or "outcome",
                "severity": "INFO",
                "title": title or "Editorial summary",
                "body": body,
                "source": "Editorial summary",
                "anchors": [],
            })
    used = set()
    for card in cards:
        base = slug(card["id"])
        key, index = base, 1
        while key in used:
            index += 1
            key = f"{base}-{index}"
        used.add(key)
        card["key"] = key
    return cards


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml", required=True, help="GROBID TEI manuscript.xml")
    ap.add_argument("--findings", nargs="+", default=None,
                    help="findings JSON files (risk_register.json / findings.json)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--submission", default="")
    ap.add_argument("--date", default=None)
    ap.add_argument("--logo", default=None)
    args = ap.parse_args()

    xml_path = Path(args.xml)
    out_path = Path(args.out)
    out_dir = out_path.parent

    # auto-discover findings if none given
    findings_paths = args.findings or []
    if not findings_paths:
        for name in ("findings.json", "risk_register.json"):
            cand = out_dir / name
            if cand.exists():
                findings_paths.append(str(cand))
        # risk registers live in subfolders ("ReproCrowd check", or "ReproAI check" in older results)
        if not any(p.endswith("risk_register.json") for p in findings_paths):
            findings_paths += [str(p) for p in sorted(out_dir.rglob("risk_register.json"))
                               if not re.fullmatch(r"v\d+", p.relative_to(out_dir).parts[0], re.I)]

    tree = ET.parse(str(xml_path))
    root = tree.getroot()
    body = root.find(".//{*}body")
    back = root.find(".//{*}back")

    body_items = render_body(body)
    refs_items = render_body(back) if back is not None else []

    cards = load_findings(findings_paths)
    print(f"Loaded {len(cards)} finding cards.")

    # Build a search index over chunks
    chunk_index = []  # list of (item_idx, chunk, searchable, mapping)
    heading_n = {}    # section number -> item_idx
    for i, item in enumerate(body_items + refs_items):
        for ch in item["chunks"]:
            sb, mp = make_searchable(ch["plain"])
            chunk_index.append((i, ch, sb, mp))
        if item["kind"] == "heading" and item.get("n"):
            heading_n.setdefault(str(item["n"]), i)

    def search_all(text, numbered=False):
        """Return list of (chunk_pos, start, end) for text in any chunk."""
        res = []
        needle, _ = make_searchable(norm_text(text))
        if not needle:
            return res
        pattern = re.compile(r"\b" + re.escape(needle) + r"\b" if numbered else re.escape(needle))
        for pos, (i, ch, sb, mp) in enumerate(chunk_index):
            match = pattern.search(sb)
            if not match:
                continue
            idx = match.start()
            start = mp[idx]
            end = mp[idx + len(needle) - 1] + 1
            res.append((pos, start, end))
        return res

    # Assign marks per chunk; keep per-find first-location for navigation
    chunk_marks = [[] for _ in chunk_index]
    for card in cards:
        fid = card["key"]
        color = SEV_COLOR.get(card["severity"], "grey")
        seen = set()
        for anch in card["anchors"]:
            if anch["kind"] == "section":
                item_idx = heading_n.get(anch["text"])
                if item_idx is None:
                    continue
                for pos, (i, ch, sb, mp) in enumerate(chunk_index):
                    if i == item_idx and ch["plain"].strip():
                        if pos not in seen:
                            chunk_marks[pos].append(
                                {"start": 0, "end": len(ch["plain"]),
                                 "find_id": fid, "color": color})
                            seen.add(pos)
                        break
                continue
            # quote / table / figure -> search text
            needle = anch["text"]
            if anch["kind"] == "table":
                needle = f"Table {anch['text']}"
            elif anch["kind"] == "figure":
                needle = f"Figure {anch['text']}"
            for pos, start, end in search_all(needle, anch["kind"] in ("table", "figure")):
                if pos in seen:
                    continue
                chunk_marks[pos].append({"start": start, "end": end, "find_id": fid, "color": color})
                seen.add(pos)
                if len(seen) >= 3:
                    break

    # Map each chunk object -> its marks, then rebuild item HTML.
    marks_by_chunkid = {}
    for pos, (i, ch, sb, mp) in enumerate(chunk_index):
        marks_by_chunkid[id(ch)] = chunk_marks[pos]

    mark_counts = {}

    def render_item(item):
        parts = []
        for kind, val in item["pieces"]:
            if kind == "raw":
                parts.append(val)
            else:
                mks = marks_by_chunkid.get(id(val), [])
                parts.append(apply_marks(val["runs"], mks, mark_counts))
        return "".join(parts)

    def item_html(item):
        inner = render_item(item)
        if item["kind"] == "heading":
            level = "h3"
            n = item.get("n")
            tag = f'{n} ' if n else ""
            return f'<{level} class="sec" id="sec-{slug(item["label"])}">{tag}{inner}</{level}>'
        if item["kind"] == "para":
            return f"<p>{inner}</p>"
        if item["kind"] == "note":
            return f'<div class="note">{inner}</div>'
        if item["kind"] in ("figure", "table"):
            cap = f'<div class="cap">{escape(item["label"])}</div>' if item["label"] else ""
            return f'<div class="figure">{cap}{inner}</div>'
        return f"<div>{inner}</div>"

    manuscript_html = "".join(item_html(it) for it in body_items)
    if refs_items:
        refs_html = "".join(item_html(it) for it in refs_items)
        manuscript_html += (f'<details class="refs"><summary>References</summary>'
                            f'{refs_html}</details>')

    total_marks = manuscript_html.count("<mark ")
    anchored = len(mark_counts)

    # Right panel cards
    by_source = {}
    for card in cards:
        by_source.setdefault(card["source"], []).append(card)

    def card_html(card):
        sev = (card["severity"] or "P3").upper()
        color = SEV_COLOR.get(sev, "grey")
        cnt = mark_counts.get(card["key"], 0)
        if cnt:
            anchor = (f'<a href="#mark-{card["key"]}" class="jump" '
                      f'title="{cnt} highlight(s)">{cnt}&times;</a>')
        else:
            anchor = '<span class="jump off">no anchor</span>'
        return (f'<article class="card {color}" id="card-{card["key"]}">'
                f'<div class="card-head"><span class="badge {color}">{escape(sev)}</span>'
                f'<span class="card-id">{escape(card["id"])}</span>{anchor}</div>'
                f'<h4>{escape(card["title"])}</h4>'
                f'<div class="card-body">{card["body"]}</div>'
                f'</article>')

    panel = []
    for source, group in by_source.items():
        group = sorted(group, key=lambda c: c["id"])
        panel.append(f'<h3 class="panel-src">{escape(source)} '
                     f'<span class="cnt">{len(group)}</span></h3>')
        panel.extend(card_html(c) for c in group)
    panel_html = "".join(panel)


    date = args.date or datetime.date.today().isoformat()
    title = escape(args.title or "Submission initial checks")
    sub = escape(args.submission) if args.submission else "—"

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Annotated manuscript - {title}</title>
<link rel="icon" type="image/png" href="{check_icons.favicon()}">
<style>
:root {{
  --bg:#ffffff; --panel:#f6f6f8; --panel2:#eaeaf0; --line:#dcdce4;
  --text:#1a1a22; --muted:#6b6b7b; --accent:#009dd0; --link:#1a56db;
  --green:#2e7d32; --yellow:#c9a227; --red:#c0392b; --orange:#e67e22;
  --blue:#2980b9; --grey:#7f8c8d;
}}
[data-theme="dark"] {{
  --bg:#1e1e2e; --panel:#27273a; --panel2:#31314a; --line:#3b3b58;
  --text:#e6e6ee; --muted:#9a9ab5; --accent:#009dd0; --link:#7aa2f7;
  --green:#2e7d32; --yellow:#c9a227; --red:#c0392b; --orange:#e67e22;
  --blue:#2980b9; --grey:#7f8c8d;
}}
* {{ box-sizing:border-box; }}
html {{ scroll-behavior:smooth; }}
body {{ font-family:'Segoe UI',system-ui,sans-serif; margin:0; padding:0;
       background:var(--bg); color:var(--text); line-height:1.5; }}
header {{ background:var(--panel); padding:18px 32px; border-bottom:1px solid var(--line);
         display:flex; align-items:center; justify-content:space-between; gap:16px; }}
.header-left {{ display:flex; align-items:center; gap:16px; }}
.header-left .logo {{ height:48px; width:auto; }}
header h1 {{ margin:0 0 4px; font-size:1.2rem; }}
header .sub {{ color:var(--muted); margin:0; font-size:.85rem; }}
.theme-toggle {{ background:var(--panel2); color:var(--text); border:1px solid var(--line);
                width:38px; height:38px; padding:0; border-radius:8px; cursor:pointer; }}
.banner {{ background:var(--panel); border-left:4px solid var(--accent); margin:16px 32px;
          padding:12px 16px; border-radius:6px; font-size:.9rem; }}
.layout {{ display:flex; gap:24px; align-items:flex-start; max-width:1500px;
          margin:0 auto; padding:0 32px; }}
.content {{ flex:1 1 auto; min-width:0; max-width:820px; }}
.sidebar {{ flex:0 0 360px; position:sticky; top:16px; max-height:calc(100vh - 32px);
           overflow-y:auto; padding-right:4px; }}
@media (max-width: 1100px) {{
  .layout {{ flex-direction:column; }}
  .sidebar {{ position:static; max-height:none; width:100%; overflow:visible; }}
}}

/* --- manuscript --- */
.manuscript {{ font-family:Georgia,'Times New Roman',serif; font-size:1.05rem; }}
.manuscript p {{ margin:.85rem 0; text-align:justify; }}
.manuscript h3.sec {{ font-family:'Segoe UI',system-ui,sans-serif; font-size:1.05rem;
       margin:1.6rem 0 .6rem; padding:.4rem .6rem; background:var(--panel);
       border-left:4px solid var(--accent); border-radius:4px; }}
.manuscript .cite {{ color:var(--muted); font-size:.9em; }}
.manuscript .figure {{ margin:1.2rem 0; padding:.8rem; background:var(--panel);
       border:1px solid var(--line); border-radius:6px; }}
.manuscript .figure .cap {{ font-family:'Segoe UI',system-ui,sans-serif;
       font-size:.8rem; color:var(--muted); margin-bottom:.5rem; }}
.manuscript .figure table {{ width:100%; border-collapse:collapse; font-size:.85rem;
       font-family:'Segoe UI',system-ui,sans-serif; }}
.manuscript .figure table td, .manuscript .figure table th {{ border:1px solid var(--line);
       padding:3px 6px; vertical-align:top; }}
.manuscript .figdesc {{ font-size:.85rem; color:var(--muted); font-family:'Segoe UI',system-ui,sans-serif; }}
.manuscript .figimg {{ color:var(--muted); font-style:italic; padding:1rem 0; }}
.manuscript .note {{ font-size:.85rem; color:var(--muted); border-top:1px solid var(--line);
       padding:.5rem 0; font-family:'Segoe UI',system-ui,sans-serif; }}
details.refs {{ margin-top:2rem; }}
details.refs summary {{ cursor:pointer; font-weight:600; color:var(--accent); }}
details.refs p {{ font-size:.9rem; }}

/* --- highlights --- */
mark {{ padding:0 .1em; border-radius:2px; }}
mark.h-red {{ background:#ffcdd2; }}
mark.h-orange {{ background:#ffe0b2; }}
mark.h-yellow {{ background:#fff3cd; }}
mark.h-green {{ background:#c8e6c9; }}
mark.h-blue {{ background:#bbdefb; }}
mark.h-grey {{ background:#e0e0e0; }}

/* --- sidebar cards --- */
.panel-src {{ font-size:.85rem; text-transform:uppercase; letter-spacing:.5px;
       color:var(--muted); border-bottom:1px solid var(--line); padding-bottom:.3rem;
       margin:1.2rem 0 .5rem; }}
.panel-src .cnt {{ background:var(--panel2); color:var(--muted); border-radius:10px;
       padding:1px 8px; font-size:.75em; }}
.card {{ background:var(--panel); border:1px solid var(--line); border-radius:8px;
       padding:10px 12px; margin:.6rem 0; border-left:4px solid var(--grey); }}
.card.red {{ border-left-color:var(--red); }}
.card.orange {{ border-left-color:var(--orange); }}
.card.yellow {{ border-left-color:var(--yellow); }}
.card.green {{ border-left-color:var(--green); }}
.card.blue {{ border-left-color:var(--blue); }}
.card.grey {{ border-left-color:var(--grey); }}
.card-head {{ display:flex; align-items:center; gap:8px; margin-bottom:4px; }}
.badge {{ font-size:.72rem; padding:2px 8px; border-radius:10px; color:#fff; font-weight:700; }}
.badge.red {{ background:var(--red); }} .badge.orange {{ background:var(--orange); }}
.badge.yellow {{ background:var(--yellow); }} .badge.green {{ background:var(--green); }}
.badge.blue {{ background:var(--blue); }} .badge.grey {{ background:var(--grey); }}
.card-id {{ font-size:.75rem; color:var(--muted); }}
.card .jump {{ margin-left:auto; font-size:.8rem; color:var(--link); text-decoration:none; }}
.card .jump:hover {{ text-decoration:underline; }}
.card .jump.off {{ color:var(--muted); font-size:.72rem; font-style:italic; }}
.card h4 {{ margin:.1rem 0 .3rem; font-size:.95rem; }}
.card-body {{ font-size:.85rem; color:var(--text); }}
.card-body strong {{ color:var(--text); }}
.summary-bar {{ display:flex; gap:14px; flex-wrap:wrap; margin-bottom:1rem; }}
.summary-bar .s {{ background:var(--panel); border:1px solid var(--line); border-radius:8px;
       padding:6px 12px; font-size:.8rem; }}
.summary-bar .s b {{ display:block; font-size:1.1rem; color:var(--accent); }}
</style></head><body>
<header>
  <div class="header-left">
    <img src="logo.png" alt="R2" class="logo" onerror="this.style.display='none'">
    <div>
      <h1>Annotated manuscript</h1>
      <p class="sub">{title} (Submission {sub}, {date})</p>
    </div>
  </div>
  <button class="theme-toggle" onclick="toggleTheme()" title="Toggle dark mode">◐</button>
</header>
{ai_disclaimer.disclaimer_html()}
{ai_disclaimer.retrospective_html(ai_disclaimer.retrospective_info_from_dir(Path(args.out).resolve().parent))}
<div class="banner">Everything is read-only. Highlights are placed automatically
from the findings. Click a highlight to reach its card. Click again to cycle through shared findings.
<b>{anchored}/{len(cards)}</b> findings have at least one highlight in the text.</div>
<div class="layout">
  <div class="content manuscript" id="manuscript">
{manuscript_html}
  </div>
  <div class="sidebar" id="sidebar">
    <div class="summary-bar">
      <div class="s"><b>{total_marks}</b>highlight(s)</div>
      <div class="s"><b>{len(cards)}</b>finding(s)</div>
      <div class="s"><b>{anchored}</b>anchored</div>
    </div>
{panel_html}
  </div>
</div>
<script>
function toggleTheme() {{
  var d = document.documentElement;
  d.setAttribute('data-theme', d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}}
// clicking a card scrolls to its first highlight (if any)
document.querySelectorAll('.card .jump').forEach(function(a) {{
  a.addEventListener('click', function(e) {{
    e.preventDefault();
    var fid = this.closest('.card').id.replace('card-','');
    var m = document.querySelector('mark[data-find~="'+fid+'"]');
    if (m) {{ var refs=m.closest('details'); if(refs) refs.open=true;
               m.scrollIntoView({{behavior:'smooth', block:'center'}});
               m.style.outline='2px solid '+getComputedStyle(document.documentElement).getPropertyValue('--accent');
               setTimeout(function(){{m.style.outline='';}},1500); }}
  }});
}});
// clicking a highlight scrolls to its card
document.querySelectorAll('mark[data-find]').forEach(function(m) {{
  m.style.cursor='pointer';
  var ids = m.dataset.find.split(' '), index=0;
  if (ids.length>1) m.title='Click repeatedly to cycle through '+ids.length+' findings';
  m.addEventListener('click', function() {{
    var c = document.getElementById('card-'+ids[index++ % ids.length]);
    if (c) {{ c.scrollIntoView({{behavior:'smooth', block:'center'}}); c.style.outline='2px solid #009dd0'; setTimeout(function(){{c.style.outline='';}},1500); }}
  }});
}});
</script>
</body></html>"""
    # copy the R2 logo next to the output (so logo.png resolves)
    logo_src = Path(args.logo) if args.logo else Path(__file__).resolve().parent.parent / "logo.png"
    if logo_src.exists():
        try:
            dst = out_dir / "logo.png"
            src_bytes = logo_src.read_bytes()
            if not dst.exists() or dst.read_bytes() != src_bytes:
                dst.write_bytes(src_bytes)
        except Exception:
            pass

    out_path.write_text(page, encoding="utf-8")
    print("Wrote", out_path)
    print(f"  {len(cards)} findings, {total_marks} highlights, {anchored} anchored")


if __name__ == "__main__":
    main()
