"""Automatic preregistration detection and RegCheck.app comparison for R2 initial checks.

Detects preregistrations referenced in a manuscript (OSF registrations, thin
open-ended OSF registrations with attached protocol documents, AsPredicted PDFs,
and clinical trial registry IDs), submits the manuscript and preregistration to
the RegCheck.app HTTP API v1 (https://regcheck.app/api), polls until completion,
and writes:
  * regcheck_report.html  - clean R2 house-style HTML report
  * regcheck_result.json  - machine-readable summary and comparison items

Credits:
  RegCheck was developed by Jamie Cummins et al.
  (https://regcheck.app, https://github.com/JamieCummins/regcheck).

Configuration:
  Set ``regcheck_api_key`` in git-ignored ``config.json`` or set the
  ``REGCHECK_API_KEY`` environment variable (never commit keys).
  If no key is configured, ``run_regcheck`` writes a prominent setup-required
  notice to ``regcheck_report.html``, ``regcheck_result.json``, and console
  output explaining how the integration works and how to configure an API key,
  while allowing the remaining checks to continue.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

try:
    import requests
except ImportError:  # pragma: no cover - stdlib-only contexts such as build_site.py
    requests = None  # type: ignore[assignment]

try:
    import _config
except ImportError:  # pragma: no cover - when imported as _tools.run_regcheck
    from _tools import _config

try:
    import check_icons as _check_icons
except ImportError:  # pragma: no cover
    try:
        from _tools import check_icons as _check_icons  # type: ignore[no-redef]
    except ImportError:
        _check_icons = None  # type: ignore[assignment]

DEFAULT_BASE_URL = "https://regcheck.app"
DEFAULT_DIMENSION_SET = "psychology"
VALID_DIMENSION_SETS = ("psychology", "clinical", "economics", "preclinical")
VALID_VISIBILITIES = ("private", "public")
VALID_CLIENTS = ("openai", "claude", "deepseek", "qwen")
VALID_PARSERS = ("pymupdf", "grobid", "dpt2")

_OSF_DOC_EXAMPLE_GUID = "tvyxz"
_DOC_EXTS = {".pdf", ".docx", ".txt", ".html", ".htm", ".xml", ".md", ".qmd", ".rmd", ".rst"}
_NATIVE_EXT_MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
    ".html": "text/html",
    ".htm": "text/html",
    ".xml": "application/xml",
}
_SKIP_OSF_FOLDERS = {
    "data", "raw_data", "processed_data", "raw", "processed",
    "stimuli", "figures", "plots", "output", "outputs", "results",
}
_STOPWORDS = {
    "about", "after", "among", "analysis", "analyses", "between", "data", "code",
    "study", "studies", "effect", "effects", "experiments", "experiment", "from",
    "have", "into", "more", "most", "other", "over", "participants", "results",
    "same", "some", "such", "than", "that", "their", "them", "then", "there",
    "these", "they", "this", "through", "using", "were", "what", "when", "where",
    "which", "while", "with", "within", "would",
}

SETUP_NOTICE_CSS = """
.notice-big{border:2px solid #d97706;border-left:8px solid #b45309;background:#fff8eb;
padding:1.1rem 1.25rem;border-radius:6px;margin:1.1rem 0;color:#1c2733}
.notice-big h3{margin:0 0 .5rem;color:#92400e;font-size:1.18rem}
.notice-big ol{margin:.5rem 0 .5rem 1.3rem;padding:0}
.notice-big ul{margin:.4rem 0 .6rem 1.3rem;padding:0}
.notice-big li{margin:.3rem 0}
"""

_CSS = """
:root{--accent:#009dd0;--accent-dark:#00769c;--accent-soft:#e6f5fa;--ink:#1c2733;
--ink-soft:#4a5866;--muted:#75828f;--rule:#cfe8f2;--bg:#ffffff;--bg-alt:#f6f8fa;
--sans:"Carlito","Calibri","Segoe UI",Arial,sans-serif;}
*{box-sizing:border-box}
body{font-family:var(--sans);max-width:980px;margin:0 auto;padding:0 1rem 3rem;
color:var(--ink);line-height:1.55;background:var(--bg);font-size:16px}
h2{font-family:var(--sans);font-size:1.3rem;color:var(--ink);
border-bottom:2px solid var(--accent);padding-bottom:.35rem;margin:2rem 0 .8rem}
h3{color:var(--ink);font-size:1.08rem;margin:1.3rem 0 .5rem}
p{margin:.6rem 0}
a{color:var(--accent-dark);text-decoration:none;font-weight:600}
a:hover{color:var(--accent);text-decoration:underline}
table{border-collapse:collapse;width:100%;margin:1rem 0}
th,td{border:1px solid var(--rule);padding:.5rem .7rem;text-align:left;
vertical-align:top;font-size:.94rem}
th{background:var(--accent-soft);color:var(--accent-dark);font-weight:700;
border-bottom:2px solid var(--accent)}
tr:nth-child(even) td{background:var(--bg-alt)}
.badge{display:inline-block;padding:.15rem .55rem;border-radius:4px;
background:var(--accent-soft);color:var(--accent-dark);font-weight:700;
border:1px solid var(--rule);font-size:.86rem;white-space:nowrap}
.badge.red{background:#fdecea;color:#b02a1f;border-color:#f2c3bf}
.badge.amber{background:#fff4dd;color:#9a6b00;border-color:#f2dca4}
.badge.green{background:#e2f3e4;color:#1c7a34;border-color:#bfe3c4}
.badge.gray{background:#eceff1;color:#5c6b73;border-color:#d5dde0}
.box{border:1px solid var(--rule);border-left:4px solid var(--accent);
background:var(--bg-alt);padding:.75rem 1rem;border-radius:4px;margin:.9rem 0;font-size:.93rem}
.box.warn{border-left-color:#c98a00;background:#fffaf0}
.meta{display:grid;grid-template-columns:170px 1fr;gap:.3rem .8rem;font-size:.93rem;margin:.8rem 0}
.meta dt{font-weight:700;color:var(--accent-dark)}
.meta dd{margin:0}
details{border:1px solid var(--rule);border-radius:4px;padding:.55rem .9rem;
margin:.9rem 0;background:var(--bg-alt)}
details summary{cursor:pointer;font-weight:700;color:var(--accent-dark)}
code{background:var(--bg-alt);padding:.1rem .35rem;border-radius:3px;font-size:.85em;color:var(--accent-dark)}
.note{color:var(--muted);font-size:.9rem}
""" + SETUP_NOTICE_CSS


def _default_session() -> requests.Session:
    if requests is None:
        raise RuntimeError("The 'requests' package is required for RegCheck HTTP calls.")
    s = requests.Session()
    s.headers.update({"User-Agent": "R2InitialCheck/1.0 (+https://www.replicationresearch.org)"})
    return s


def _clean_url(url: str) -> str:
    return re.sub(r"[.,;:)\]}<>'\"”’]+$", "", str(url).strip())


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _rejoin_wrapped_urls(text: str) -> str:
    """Rejoin OSF/AsPredicted/DOI URLs split across a PDF line wrap."""
    text = re.sub(
        r"(https?://(?:www\.)?(?:osf|aspredicted)\.)\s*\n\s*((?:io|org)/[A-Za-z0-9_./-]+)",
        r"\1\2",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"(https?://(?:www\.)?(?:osf\.io|aspredicted\.org)/)\s*\n\s*([A-Za-z0-9_-]{3,}(?:/[A-Za-z0-9_./-]+)?)",
        r"\1\2",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"(doi\.org/10\.17605/osf\.io/)\s*\n\s*([A-Za-z0-9_-]{4,})",
        r"\1\2",
        text,
        flags=re.IGNORECASE,
    )
    return text


def _read_docx_text_and_links(docx_path: Path) -> tuple[str, list[str]]:
    text_parts: list[str] = []
    extra_urls: list[str] = []
    with zipfile.ZipFile(docx_path) as zf:
        for name in sorted(zf.namelist()):
            if re.match(r"word/(?:document|footnotes|endnotes|header\d+|footer\d+)\.xml$", name):
                root = ET.fromstring(zf.read(name))
                text_parts.append(" ".join(t.text for t in root.iter() if t.tag.endswith("}t") and t.text))
            elif name.startswith("word/_rels/") and name.endswith(".rels"):
                root = ET.fromstring(zf.read(name))
                for rel in root:
                    target = rel.attrib.get("Target", "")
                    if target.startswith(("http://", "https://")):
                        extra_urls.append(target)
    return "\n".join(text_parts), extra_urls


def extract_text_and_links(
    manuscript_path: str | Path,
    manuscript_xml: str | Path | None = None,
) -> dict[str, Any]:
    """Extract manuscript text and annotation/hyperlink URIs from PDF, DOCX, HTML, or XML."""
    p = Path(manuscript_path)
    ext = p.suffix.lower()
    primary_text = ""
    extra_urls: list[str] = []
    link_positions: dict[str, list[float]] = {}

    if ext == ".pdf":
        try:
            import pymupdf as _pdf_mod  # type: ignore
        except ImportError:  # pragma: no cover
            import fitz as _pdf_mod  # type: ignore
        doc = _pdf_mod.open(str(p))
        n_pages = max(len(doc), 1)
        page_texts: list[str] = []
        for idx, page in enumerate(doc):
            page_texts.append(page.get_text("text") or "")
            rel_pos = (idx + 0.5) / n_pages
            for lnk in page.get_links():
                uri = lnk.get("uri")
                if uri:
                    cleaned = _clean_url(uri)
                    extra_urls.append(cleaned)
                    link_positions.setdefault(cleaned, []).append(rel_pos)
        doc.close()
        primary_text = _rejoin_wrapped_urls("\n".join(page_texts))
    elif ext == ".docx":
        primary_text, extra_urls = _read_docx_text_and_links(p)
        primary_text = _rejoin_wrapped_urls(primary_text)
    else:
        raw = p.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'(?:href|target)=["\'](https?://[^"\']+)["\']', raw, re.IGNORECASE):
            extra_urls.append(_clean_url(m.group(1)))
        if ext in (".html", ".htm", ".xml"):
            stripped = re.sub(r"<[^>]+>", " ", raw)
            primary_text = _rejoin_wrapped_urls(html.unescape(stripped))
        else:
            primary_text = _rejoin_wrapped_urls(raw)

    xml_text = ""
    if manuscript_xml and Path(manuscript_xml).exists():
        raw_xml = Path(manuscript_xml).read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'(?:target|url)=["\'](https?://[^"\']+)["\']', raw_xml, re.IGNORECASE):
            extra_urls.append(_clean_url(m.group(1)))
        xml_text = _rejoin_wrapped_urls(html.unescape(re.sub(r"<[^>]+>", " ", raw_xml)))

    combined_text = primary_text + ("\n" + xml_text if xml_text else "")
    return {
        "primary_text": primary_text,
        "combined_text": combined_text,
        "extra_urls": list(dict.fromkeys(_clean_url(u) for u in extra_urls if u)),
        "link_positions": link_positions,
    }


def _flatten_reg_responses(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        return " ".join(_flatten_reg_responses(v) for v in val)
    if isinstance(val, dict):
        return " ".join(_flatten_reg_responses(v) for v in val.values())
    return str(val)


def _walk_osf_storage(
    session: requests.Session,
    listing_url: str,
    max_depth: int = 3,
    depth: int = 0,
) -> list[dict[str, Any]]:
    """Collect document file entries under an OSF storage root or subfolder."""
    headers = {"Accept": "application/vnd.api+json"}
    found: list[dict[str, Any]] = []
    next_url: str | None = listing_url
    pages = 0
    while next_url and pages < 5:
        pages += 1
        r = session.get(next_url, headers=headers, timeout=20)
        if r.status_code != 200:
            break
        payload = r.json()
        for item in payload.get("data", []):
            att = item.get("attributes", {})
            kind = att.get("kind")
            name = att.get("name") or ""
            if kind == "folder":
                if depth < max_depth and name.lower().strip() not in _SKIP_OSF_FOLDERS:
                    sub_url = (
                        item.get("relationships", {})
                        .get("files", {})
                        .get("links", {})
                        .get("related", {})
                        .get("href")
                    )
                    if sub_url:
                        found.extend(_walk_osf_storage(session, sub_url, max_depth, depth + 1))
            elif kind == "file":
                ext = Path(name).suffix.lower()
                dl = item.get("links", {}).get("download")
                if ext in _DOC_EXTS and dl:
                    found.append({
                        "name": name,
                        "ext": ext,
                        "download_url": dl,
                        "size": att.get("size") or 0,
                        "depth": depth,
                    })
        next_url = payload.get("links", {}).get("next")
    return found


def _score_osf_doc(entry: dict[str, Any]) -> tuple[int, int, int]:
    name_l = entry["name"].lower()
    score = 0
    if re.search(r"prereg|pre-?reg|registration", name_l):
        score += 20
    if re.search(r"report|protocol|plan|analysis", name_l):
        score += 12
    if entry["ext"] in (".pdf", ".docx", ".qmd", ".rmd", ".md", ".txt"):
        score += 6
    if "readme" in name_l:
        score -= 4
    return (score, -entry["depth"], int(entry["size"] or 0))


def _resolve_osf_guid(
    guid: str,
    source_url: str,
    session: requests.Session,
    allow_node_prereg: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, str] | None, bool]:
    """Resolve an OSF GUID via OSF API v2.

    Returns ``(candidate_or_None, skipped_or_None, is_public_node)``.
    """
    headers = {"Accept": "application/vnd.api+json"}
    try:
        r = session.get(f"https://api.osf.io/v2/guids/{guid}/", headers=headers, timeout=20)
    except Exception as exc:
        return None, {"source": source_url, "reason": f"OSF API request failed: {exc}"}, False

    if r.status_code in (401, 403):
        return None, {
            "source": source_url,
            "reason": f"OSF link is private or unauthorized (HTTP {r.status_code})",
        }, False
    if r.status_code == 404:
        return None, {"source": source_url, "reason": "OSF link returned HTTP 404 (not found)"}, False
    if r.status_code != 200:
        return None, {"source": source_url, "reason": f"OSF API returned HTTP {r.status_code}"}, False

    data = r.json().get("data", {})
    osf_type = data.get("type", "")
    att = data.get("attributes", {})

    if osf_type == "registrations":
        reg_att = att
        try:
            rr = session.get(f"https://api.osf.io/v2/registrations/{guid}/", headers=headers, timeout=20)
            if rr.status_code == 200:
                reg_att = rr.json().get("data", {}).get("attributes", reg_att)
        except Exception:
            pass
        title = reg_att.get("title") or ""
        date_reg = reg_att.get("date_registered") or ""
        supplement = reg_att.get("registration_supplement") or ""
        resp_text = _flatten_reg_responses(reg_att.get("registration_responses"))
        resp_chars = len(re.sub(r"\s+", "", resp_text))
        canonical_url = f"https://osf.io/{guid}/"

        candidate: dict[str, Any] = {
            "kind": "osf_registration",
            "mode": "osf_url",
            "osf_guid": guid,
            "osf_url": canonical_url,
            "source": source_url,
            "label": f"OSF registration {guid}",
            "title": title,
            "date_registered": date_reg,
            "registration_supplement": supplement,
            "resp_chars": resp_chars,
        }

        if resp_chars < 400:
            files = _walk_osf_storage(
                session,
                f"https://api.osf.io/v2/registrations/{guid}/files/osfstorage/",
                max_depth=3,
            )
            if files:
                best = max(files, key=_score_osf_doc)
                candidate["mode"] = "remote_file"
                candidate["download_url"] = best["download_url"]
                candidate["file_name"] = best["name"]
                candidate["label"] = f"OSF registration {guid} (file: {best['name']})"
        return candidate, None, False

    if osf_type == "files":
        dl = data.get("links", {}).get("download")
        name = att.get("name") or f"{guid}.txt"
        if dl and Path(name).suffix.lower() in _DOC_EXTS:
            return {
                "kind": "osf_file",
                "mode": "remote_file",
                "osf_guid": guid,
                "osf_url": source_url,
                "download_url": dl,
                "file_name": name,
                "source": source_url,
                "label": f"OSF file {guid} ({name})",
                "title": name,
                "date_registered": att.get("date_created") or "",
            }, None, False
        return None, None, False

    if osf_type == "nodes":
        if not allow_node_prereg:
            return None, None, True
        files = _walk_osf_storage(
            session,
            f"https://api.osf.io/v2/nodes/{guid}/files/osfstorage/",
            max_depth=1,
        )
        prereg_files = [
            f for f in files if re.search(r"prereg|pre-?reg", f["name"], re.IGNORECASE)
        ]
        if prereg_files:
            best = max(prereg_files, key=_score_osf_doc)
            return {
                "kind": "osf_node_file",
                "mode": "remote_file",
                "osf_guid": guid,
                "osf_url": f"https://osf.io/{guid}/",
                "download_url": best["download_url"],
                "file_name": best["name"],
                "source": source_url,
                "label": f"OSF project {guid} prereg file ({best['name']})",
                "title": att.get("title") or best["name"],
                "date_registered": att.get("date_created") or "",
            }, None, True
        return None, None, True

    return None, None, False


def _score_candidate(
    candidate: dict[str, Any],
    primary_text: str,
    link_positions: dict[str, list[float]],
    order_index: int,
) -> tuple[int, str, int]:
    """Score a preregistration candidate so the paper's own prereg ranks first."""
    text_norm = _normalize_ws(primary_text)
    n_len = max(len(text_norm), 1)
    tokens: list[str] = []
    if candidate.get("source"):
        tokens.append(re.escape(candidate["source"]))
    if candidate.get("osf_guid"):
        tokens.append(rf"(?:osf\.io/|10\.17605/osf\.io/){re.escape(candidate['osf_guid'])}\b")
    if candidate.get("registration_id"):
        tokens.append(rf"\b{re.escape(candidate['registration_id'])}\b")

    best_occ_score: int | None = None
    saw_any_occ = False
    for pat in tokens:
        for m in re.finditer(pat, text_norm, re.IGNORECASE):
            saw_any_occ = True
            ctx_start = max(0, m.start() - 250)
            ctx_end = min(len(text_norm), m.end() + 250)
            ctx = text_norm[ctx_start:ctx_end]
            rel_pos = m.start() / n_len
            occ_score = 0
            if re.search(
                r"\b(?:our\s+(?:pre-?registration|registration)|"
                r"we\s+pre-?register(?:ed)?|we\s+registered|"
                r"this\s+(?:study|replication)\s+was\s+pre-?registered|"
                r"this\s+replication|pre-?registered\s+(?:at|on)|"
                r"registered\s+(?:at|on))\b",
                ctx,
                re.IGNORECASE,
            ):
                occ_score += 10
            if rel_pos >= 0.85 or re.search(
                r"\b(?:original\s+study|original\s+authors?|replicated\s+study)\b",
                ctx,
                re.IGNORECASE,
            ):
                occ_score -= 6
            if best_occ_score is None or occ_score > best_occ_score:
                best_occ_score = occ_score

    if not saw_any_occ:
        src_pos = link_positions.get(candidate.get("source", ""), [])
        if src_pos and min(src_pos) >= 0.85:
            best_occ_score = -6
        else:
            best_occ_score = 0

    score = best_occ_score or 0
    intro = text_norm[:1000]
    title = candidate.get("title") or ""
    if title:
        if "replication" in title.lower() and "replication" in intro.lower():
            score += 8
        title_words = {
            w.lower() for w in re.findall(r"[A-Za-z]{4,}", title)
        } - _STOPWORDS
        intro_words = {
            w.lower() for w in re.findall(r"[A-Za-z]{4,}", intro)
        } - _STOPWORDS
        if len(title_words & intro_words) >= 3:
            score += 8

    date_str = str(candidate.get("date_registered") or "")
    return (score, date_str, -order_index)


def detect_preregistrations(
    manuscript_path: str | Path,
    manuscript_xml: str | Path | None = None,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Detect and rank preregistration candidates referenced in a manuscript."""
    sess = session or _default_session()
    extracted = extract_text_and_links(manuscript_path, manuscript_xml=manuscript_xml)
    text = extracted["combined_text"]
    primary_text = extracted["primary_text"]
    pool = text + "\n" + "\n".join(extracted["extra_urls"])

    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    public_nodes: list[tuple[str, str]] = []

    # 1. OSF links
    seen_guids: set[str] = set()
    osf_matches = re.finditer(
        r"(?:https?://(?:www\.)?|(?:https?://)?doi\.org/10\.17605/)osf\.io/([A-Za-z0-9]{5,})(?:/[^\s\"'<>)]*)?",
        pool,
        re.IGNORECASE,
    )
    for m in osf_matches:
        guid = m.group(1).lower()
        if guid == _OSF_DOC_EXAMPLE_GUID or guid in seen_guids:
            continue
        seen_guids.add(guid)
        raw_url = _clean_url(m.group(0))
        if not raw_url.startswith("http"):
            raw_url = "https://" + raw_url
        cand, skip, is_node = _resolve_osf_guid(guid, raw_url, sess, allow_node_prereg=False)
        if cand:
            candidates.append(cand)
        if skip:
            skipped.append(skip)
        if is_node:
            public_nodes.append((guid, raw_url))

    # 2. AsPredicted links
    seen_ap: set[str] = set()
    ap_matches = re.finditer(
        r"https?://(?:www\.)?aspredicted\.org/([A-Za-z0-9_-]{4,})(?:\.pdf)?(?=$|[^\w.])",
        pool,
        re.IGNORECASE,
    )
    for m in ap_matches:
        ap_id = m.group(1)
        if ap_id.lower() in ("blind", "index") or ap_id in seen_ap:
            continue
        seen_ap.add(ap_id)
        pdf_url = f"https://aspredicted.org/{ap_id}.pdf"
        candidates.append({
            "kind": "aspredicted",
            "mode": "aspredicted_pdf",
            "download_url": pdf_url,
            "file_name": f"aspredicted_{ap_id}.pdf",
            "source": _clean_url(m.group(0)),
            "label": f"AsPredicted {ap_id}",
            "title": f"AsPredicted #{ap_id}",
            "date_registered": "",
        })

    # 3. Clinical trial IDs
    seen_trials: set[str] = set()
    for pat in (r"\bNCT\d{8}\b", r"\bISRCTN\d{8}\b", r"\bACTRN\d{14}\b", r"\bChiCTR\d{10}\b"):
        for m in re.finditer(pat, pool):
            tid = m.group(0)
            if tid not in seen_trials:
                seen_trials.add(tid)
                candidates.append({
                    "kind": "clinical_trial",
                    "mode": "clinical",
                    "registration_id": tid,
                    "source": tid,
                    "label": f"Trial registration {tid}",
                    "title": tid,
                    "date_registered": "",
                })
    for m in re.finditer(r"\b(20\d{2}-\d{6}-\d{2}(?:/[A-Z]{2})?)\b", pool):
        tid = m.group(1)
        if tid in seen_trials:
            continue
        ctx = pool[max(0, m.start() - 250):min(len(pool), m.end() + 250)]
        if re.search(r"\b(?:EudraCT|trial|registration)\b", ctx, re.IGNORECASE):
            seen_trials.add(tid)
            candidates.append({
                "kind": "clinical_trial",
                "mode": "clinical",
                "registration_id": tid,
                "source": tid,
                "label": f"EudraCT registration {tid}",
                "title": tid,
                "date_registered": "",
            })

    # 4. Fallback: if no registration / AsPredicted / clinical ID was found,
    #    inspect top-level files of any public OSF project nodes for *prereg*.
    if not candidates and public_nodes:
        for guid, raw_url in public_nodes:
            cand, skip, _ = _resolve_osf_guid(guid, raw_url, sess, allow_node_prereg=True)
            if cand:
                candidates.append(cand)
            if skip:
                skipped.append(skip)

    # Rank candidates using manuscript context & title overlap.
    scored = []
    for idx, cand in enumerate(candidates):
        rank_tuple = _score_candidate(cand, primary_text, extracted["link_positions"], idx)
        cand["rank_score"] = rank_tuple[0]
        scored.append((rank_tuple, cand))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    ranked = [cand for _, cand in scored]

    return {
        "candidates": ranked,
        "skipped": skipped,
    }


def resolve_explicit_prereg(spec: str, session: requests.Session | None = None) -> dict[str, Any]:
    """Build a preregistration candidate from an explicit --prereg argument."""
    sess = session or _default_session()
    s = spec.strip()
    p = Path(s)
    if p.exists() and p.is_file():
        return {
            "kind": "local_file",
            "mode": "local_file",
            "file_path": str(p),
            "file_name": p.name,
            "source": str(p),
            "label": f"Local file {p.name}",
            "title": p.name,
            "date_registered": "",
        }

    m_osf = re.search(r"osf\.io/([A-Za-z0-9]{5,})", s, re.IGNORECASE)
    if m_osf:
        guid = m_osf.group(1).lower()
        cand, skip, _ = _resolve_osf_guid(guid, s, sess, allow_node_prereg=True)
        if cand:
            return cand
        if skip:
            raise ValueError(skip["reason"])
        return {
            "kind": "osf_registration",
            "mode": "osf_url",
            "osf_guid": guid,
            "osf_url": f"https://osf.io/{guid}/",
            "source": s,
            "label": f"OSF {guid}",
            "title": "",
            "date_registered": "",
        }

    m_ap = re.search(r"aspredicted\.org/([A-Za-z0-9_-]{4,})(?:\.pdf)?", s, re.IGNORECASE)
    if m_ap:
        ap_id = m_ap.group(1)
        pdf_url = f"https://aspredicted.org/{ap_id}.pdf"
        return {
            "kind": "aspredicted",
            "mode": "aspredicted_pdf",
            "download_url": pdf_url,
            "file_name": f"aspredicted_{ap_id}.pdf",
            "source": s,
            "label": f"AsPredicted {ap_id}",
            "title": f"AsPredicted #{ap_id}",
            "date_registered": "",
        }

    if re.match(
        r"^(?:NCT\d{8}|ISRCTN\d{8}|ACTRN\d{14}|ChiCTR\d{10}|20\d{2}-\d{6}-\d{2}(?:/[A-Z]{2})?)$",
        s,
        re.IGNORECASE,
    ):
        return {
            "kind": "clinical_trial",
            "mode": "clinical",
            "registration_id": s,
            "source": s,
            "label": f"Trial registration {s}",
            "title": s,
            "date_registered": "",
        }

    if s.startswith(("http://", "https://")):
        fname = Path(s.split("?", 1)[0]).name or "preregistration.txt"
        return {
            "kind": "remote_url",
            "mode": "remote_file",
            "download_url": s,
            "file_name": fname,
            "source": s,
            "label": s,
            "title": fname,
            "date_registered": "",
        }

    raise ValueError(f"Could not interpret --prereg value as an existing file, URL, or trial ID: {s}")


def _prepare_upload(filename: str, data_bytes: bytes) -> tuple[str, bytes, str]:
    """Ensure uploaded files use an extension/MIME accepted by RegCheck.app."""
    p = Path(filename)
    ext = p.suffix.lower()
    if ext in _NATIVE_EXT_MIME:
        upload_name = p.name if ext != ".htm" else f"{p.stem}.html"
        return (upload_name, data_bytes, _NATIVE_EXT_MIME[ext])
    return (f"{p.stem}.txt", data_bytes, "text/plain")


def _download_prereg_bytes(candidate: dict[str, Any], session: requests.Session) -> tuple[str, bytes, str]:
    url = candidate["download_url"]
    r = session.get(url, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Failed to download {url} (HTTP {r.status_code})")
    content = r.content
    if candidate.get("mode") == "aspredicted_pdf" and not content.lstrip().startswith(b"%PDF"):
        raise RuntimeError(
            f"AsPredicted URL {url} did not return a PDF (received HTML/anti-bot page)"
        )
    fname = candidate.get("file_name") or "preregistration.txt"
    return _prepare_upload(fname, content)


def _extract_result_items(report_payload: dict[str, Any]) -> list[dict[str, Any]]:
    res = report_payload.get("result")
    if isinstance(res, dict) and isinstance(res.get("items"), list):
        return res["items"]
    if isinstance(res, list):
        return res
    if isinstance(report_payload.get("items"), list):
        return report_payload["items"]
    return []


def _tally_items(items: list[dict[str, Any]]) -> dict[str, int]:
    dev = cons = unc = 0
    for it in items:
        j = str(it.get("deviation_judgement") or "").strip().lower()
        if j == "yes":
            dev += 1
        elif j == "no":
            cons += 1
        else:
            unc += 1
    return {
        "total_dimensions": len(items),
        "deviations": dev,
        "consistent": cons,
        "unclear": unc,
    }


def _extract_server_detail(resp: requests.Response) -> str:
    try:
        j = resp.json()
        if isinstance(j, dict):
            det = j.get("detail") or j.get("message") or j.get("error")
            if det:
                return str(det)[:300]
    except Exception:
        pass
    return resp.text.strip()[:300]


def submit_and_wait(
    paper_path: str | Path,
    candidate: dict[str, Any],
    api_key: str,
    base_url: str = DEFAULT_BASE_URL,
    dimension_set: str = DEFAULT_DIMENSION_SET,
    explicit_dimension_set: bool = False,
    dimensions_data: str | None = None,
    visibility: str = "private",
    client: str | None = None,
    parser_choice: str | None = None,
    poll_interval: float = 5.0,
    timeout: float = 900.0,
    session: requests.Session | None = None,
    on_log=None,
) -> dict[str, Any]:
    """Submit a manuscript + preregistration to RegCheck.app /api/v1/compare and wait for the report."""
    sess = session or _default_session()
    base = base_url.rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}"}

    p_path = Path(paper_path)
    paper_upload = _prepare_upload(p_path.name, p_path.read_bytes())
    files: dict[str, tuple[str, bytes, str]] = {"paper": paper_upload}
    data: dict[str, str] = {"visibility": visibility}

    if dimensions_data:
        data["dimensions_data"] = dimensions_data
        eff_dim_label = "custom"
    else:
        eff_dim = dimension_set
        if candidate.get("mode") == "clinical" and not explicit_dimension_set:
            eff_dim = "clinical"
        data["dimension_set"] = eff_dim
        eff_dim_label = eff_dim

    if client:
        data["client"] = client
    if parser_choice:
        data["parser_choice"] = parser_choice

    mode = candidate.get("mode", "osf_url")
    submitted_via = mode
    if mode == "osf_url":
        data["osf_url"] = candidate["osf_url"]
    elif mode == "clinical":
        data["clinical_registration"] = "yes"
        data["registration_id"] = candidate["registration_id"]
    elif mode == "local_file":
        pr_path = Path(candidate["file_path"])
        files["preregistration"] = _prepare_upload(pr_path.name, pr_path.read_bytes())
    elif mode in ("remote_file", "aspredicted_pdf"):
        try:
            files["preregistration"] = _download_prereg_bytes(candidate, sess)
        except Exception as exc:
            if mode == "remote_file" and candidate.get("osf_url") and candidate.get("kind") == "osf_registration":
                if on_log:
                    on_log(
                        f"RegCheck: local download of {candidate.get('file_name') or candidate['download_url']} "
                        f"failed ({exc}); falling back to osf_url={candidate['osf_url']}"
                    )
                data["osf_url"] = candidate["osf_url"]
                submitted_via = "osf_url_fallback"
            else:
                raise
    else:
        raise ValueError(f"Unsupported preregistration mode: {mode}")

    if on_log:
        on_log(
            f"RegCheck: submitting '{candidate.get('label', mode)}' "
            f"(dimension_set={eff_dim_label}, visibility={visibility}) to {base} ..."
        )

    resp = sess.post(
        f"{base}/api/v1/compare",
        headers=headers,
        data=data,
        files=files,
        timeout=120,
    )
    if resp.status_code == 401:
        raise RuntimeError(
            "Invalid or missing RegCheck.app API key (HTTP 401 Unauthorized)"
        )
    if resp.status_code == 422:
        raise RuntimeError(
            f"RegCheck.app validation error (HTTP 422): {_extract_server_detail(resp)}"
        )
    if resp.status_code not in (200, 202):
        raise RuntimeError(
            f"RegCheck.app /api/v1/compare failed (HTTP {resp.status_code}): "
            f"{_extract_server_detail(resp)}"
        )

    sub = resp.json()
    task_id = sub.get("task_id")
    if not task_id:
        raise RuntimeError("RegCheck.app response did not include task_id")

    view_url = sub.get("view_url") or f"{base}/result/{task_id}"
    if isinstance(view_url, str) and view_url.startswith("/"):
        view_url = f"{base}{view_url}"
    if on_log:
        on_log(f"RegCheck: queued task {task_id} ({view_url})")

    deadline = time.monotonic() + float(timeout)
    last_progress: tuple[Any, Any, Any] | None = None
    title = sub.get("title") or candidate.get("title") or ""

    while True:
        st_resp = sess.get(f"{base}/api/v1/status/{task_id}", headers=headers, timeout=30)
        if st_resp.status_code == 401:
            raise RuntimeError("RegCheck.app API key rejected while polling status (HTTP 401)")
        if st_resp.status_code != 200:
            raise RuntimeError(
                f"RegCheck.app /api/v1/status/{task_id} returned HTTP {st_resp.status_code}: "
                f"{_extract_server_detail(st_resp)}"
            )
        st = st_resp.json()
        state = str(st.get("state") or "").upper()
        proc = st.get("processed_dimensions")
        tot = st.get("total_dimensions")
        title = st.get("title") or title
        prog = (state, proc, tot)
        if on_log and prog != last_progress:
            last_progress = prog
            if proc is not None and tot is not None:
                on_log(f"RegCheck: task {task_id} -> {state} ({proc}/{tot} dimensions)")
            else:
                on_log(f"RegCheck: task {task_id} -> {state}")

        if state == "SUCCESS":
            break
        if state in ("FAILURE", "ERROR", "REVOKED"):
            raise RuntimeError(
                f"RegCheck.app task {task_id} ended with state={state}: "
                f"{st.get('status') or 'unknown error'}"
            )
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Timed out waiting for RegCheck.app task {task_id} after {timeout}s")
        time.sleep(float(poll_interval))

    rep_resp = sess.get(f"{base}/api/v1/reports/{task_id}", headers=headers, timeout=60)
    if rep_resp.status_code != 200:
        raise RuntimeError(
            f"RegCheck.app /api/v1/reports/{task_id} returned HTTP {rep_resp.status_code}: "
            f"{_extract_server_detail(rep_resp)}"
        )
    rep = rep_resp.json()
    items = _extract_result_items(rep)
    counts = _tally_items(items)

    rep_view_url = rep.get("view_url") or view_url
    if isinstance(rep_view_url, str) and rep_view_url.startswith("/"):
        rep_view_url = f"{base}{rep_view_url}"
    return {
        "status": "success",
        "task_id": task_id,
        "title": rep.get("title") or title,
        "visibility": rep.get("visibility") or visibility,
        "dimension_set": eff_dim_label,
        "submitted_via": submitted_via,
        "view_url": rep_view_url,
        "report_url": f"{base}/api/v1/reports/{task_id}",
        "preregistration": candidate,
        "counts": counts,
        "items": items,
        "settings": (rep.get("result") or {}).get("settings") if isinstance(rep.get("result"), dict) else None,
    }


def _format_quote(raw: Any) -> str:
    """Escape quote text and remove noisy leading vector-chunk IDs for clean HTML display."""
    if not raw:
        return ""
    lines = []
    for line in str(raw).splitlines():
        cleaned = re.sub(r"^\s*\[(?:PREREG|PAPER)_\d+[^\]]*\]\s*", "", line.strip())
        if cleaned:
            lines.append(html.escape(cleaned))
    return "<br>".join(lines)


def _judgement_badge(raw: Any) -> str:
    j = str(raw or "").strip().lower()
    if j == "yes":
        return '<span class="badge red">Deviation</span>'
    if j == "no":
        return '<span class="badge green">Consistent</span>'
    if j == "missing":
        return '<span class="badge amber">Not specified</span>'
    return f'<span class="badge gray">{html.escape(str(raw or "Unclear"))}</span>'


def _build_summary_text(payload: dict[str, Any]) -> str:
    status = payload.get("status")
    if status == "no_preregistration":
        skipped = payload.get("skipped_candidates") or []
        if skipped:
            return (
                "No accessible preregistration could be submitted to RegCheck.app "
                f"({len(skipped)} skipped link(s); see regcheck_result.json)."
            )
        return "No preregistration detected in manuscript; RegCheck.app not run."
    if status == "skipped_no_api_key":
        n_det = len(payload.get("detected_preregistrations") or [])
        if n_det > 0:
            return (
                f"SETUP REQUIRED: {n_det} preregistration(s) detected, but RegCheck.app "
                "was not run because no API key is configured. Set regcheck_api_key in "
                "config.json or REGCHECK_API_KEY (see report for setup steps)."
            )
        return (
            "SETUP REQUIRED: No RegCheck.app API key is configured (0 preregistrations "
            "detected in this manuscript). Set regcheck_api_key in config.json or "
            "REGCHECK_API_KEY (see report for setup steps)."
        )
    if status == "error":
        comps = payload.get("comparisons") or []
        err = payload.get("error") or (comps[0].get("error") if comps else "unknown error")
        return f"RegCheck.app comparison failed: {err}"

    comps = [c for c in (payload.get("comparisons") or []) if c.get("status") == "success"]
    if not comps:
        return "RegCheck.app produced no completed comparison."
    tot_dim = sum(c["counts"]["total_dimensions"] for c in comps)
    tot_dev = sum(c["counts"]["deviations"] for c in comps)
    tot_con = sum(c["counts"]["consistent"] for c in comps)
    tot_unc = sum(c["counts"]["unclear"] for c in comps)
    noun = "preregistration" if len(comps) == 1 else "preregistrations"
    return (
        f"RegCheck.app compared {len(comps)} {noun} ({tot_dim} dimensions): "
        f"{tot_dev} potential deviation(s), {tot_con} consistent, {tot_unc} unclear."
    )


def format_console_setup_notice(
    detected: list[dict[str, Any]] | None = None,
    base_url: str = DEFAULT_BASE_URL,
) -> str:
    """Format a prominent terminal setup notice when no RegCheck.app API key is configured."""
    det = detected or []
    lines = [
        "=" * 74,
        "=== REGCHECK.APP SETUP REQUIRED ===",
        "Automated preregistration comparison was NOT run because no RegCheck.app",
        "API key (rc_live_...) is configured in config.json, REGCHECK_API_KEY, or",
        "--regcheck-api-key.",
        "",
        f"Detected preregistrations in manuscript: {len(det)}",
    ]
    for c in det:
        src = c.get("osf_url") or c.get("source") or c.get("registration_id") or ""
        title = c.get("title") or c.get("label") or ""
        lines.append(f"  - {title} ({src})" if title and src else f"  - {src or title}")
    lines.extend([
        "",
        "How it works:",
        "  _tools/run_checks.py and _tools/run_regcheck.py scan the manuscript for",
        "  OSF registrations (including attached protocol files), AsPredicted PDFs,",
        f"  and clinical trial IDs, submit them privately to {base_url.rstrip('/')}/api/v1/compare,",
        "  poll until finished, and write regcheck_report.html + regcheck_result.json",
        "  as a starting point for Step 4 preregistration verification.",
        "",
        "How to set it up (one-time setup):",
        f"  1. Sign in at {base_url.rstrip('/')}/login -> Profile -> create an API key (rc_live_...).",
        '  2. Add "regcheck_api_key": "rc_live_..." to local git-ignored config.json',
        "     (copy config.example.json to config.json), or set REGCHECK_API_KEY.",
        '  3. Re-run: python _tools/run_regcheck.py "<manuscript.pdf>" "<metacheck_run_dir>"',
        "=" * 74,
    ])
    return "\n".join(lines)


def setup_notice_html(
    detected: list[dict[str, Any]] | None = None,
    base_url: str = DEFAULT_BASE_URL,
    report_href: str | None = None,
    heading_id: str | None = "regcheck-setup-required",
) -> str:
    """Render a prominent HTML setup banner for missing RegCheck.app API key runs."""
    esc = html.escape
    det = detected or []
    base = base_url.rstrip("/")
    id_attr = f' id="{esc(heading_id)}"' if heading_id else ""

    if det:
        det_items = []
        for c in det:
            src = c.get("osf_url") or c.get("source") or c.get("registration_id") or ""
            title = c.get("title") or c.get("label") or src
            if src.startswith(("http://", "https://")):
                src_html = f'<a href="{esc(src)}" target="_blank">{esc(src)}</a>'
            else:
                src_html = f"<code>{esc(src)}</code>"
            det_items.append(
                f"<li><strong>{esc(title)}</strong>"
                + (f" ({src_html})" if src and src != title else "")
                + "</li>"
            )
        det_block = (
            f"<p><strong>Detected in this manuscript:</strong> {len(det)} preregistration(s) "
            "ready for automated comparison once configured:</p>"
            f"<ul>{''.join(det_items)}</ul>"
        )
    else:
        det_block = (
            "<p><strong>Detected in this manuscript:</strong> 0 preregistrations were "
            "auto-detected (configure the key so future preregistered checks or explicit "
            "<code>--prereg</code> runs submit automatically).</p>"
        )

    link_block = (
        f'<p><a href="{esc(report_href)}" target="_blank">Open RegCheck report / setup details</a></p>'
        if report_href
        else ""
    )

    rc_icon = _check_icons.icon_img("regcheck", asset_prefix="inline") if _check_icons else ""
    icon_prefix = f'{rc_icon} ' if rc_icon else "&#9888;&#65039; "
    return (
        f'<div class="notice-big"{id_attr}>'
        f'<h3 style="display:flex;align-items:center;gap:.5rem">{icon_prefix}<span>RegCheck.app API Key Setup Required: Automated Preregistration Comparison Was Not Run</span></h3>'
        "<p>No <code>RegCheck.app</code> API key (<code>rc_live_...</code>) was found in "
        "<code>config.json</code> (<code>regcheck_api_key</code>), "
        "<code>REGCHECK_API_KEY</code>, or <code>--regcheck-api-key</code>, so this initial "
        "check could not run the automated preregistration comparison.</p>"
        f"{det_block}"
        "<p><strong>How it works:</strong> <code>_tools/run_checks.py</code> and "
        "<code>_tools/run_regcheck.py</code> automatically scan manuscripts for "
        "preregistrations (OSF registrations, attached protocol/report files on open-ended "
        "OSF registrations, AsPredicted PDFs, or clinical trial registry IDs), upload the "
        f'manuscript and preregistration to <a href="{esc(base)}/api" target="_blank">'
        f"<code>{esc(base)}/api/v1/compare</code></a> with <strong>private</strong> report "
        "visibility by default so unpublished submissions remain private to your account, poll "
        "until completion, and save <code>regcheck_report.html</code> + "
        "<code>regcheck_result.json</code> as a starting point for Step 4 manual verification.</p>"
        "<p><strong>How to set it up (one-time setup):</strong></p>"
        "<ol>"
        f'<li>Sign in or create an account at <a href="{esc(base)}/login" target="_blank">'
        f"{esc(base)}/login</a>, open your <strong>Profile</strong>, and create an API key "
        "(<code>rc_live_...</code>).</li>"
        '<li>Add <code>"regcheck_api_key": "rc_live_..."</code> to your local git-ignored '
        "<code>config.json</code> at the repo root (copy <code>config.example.json</code> to "
        "<code>config.json</code> if needed), or set the <code>REGCHECK_API_KEY</code> "
        "environment variable.</li>"
        '<li>Re-run <code>python _tools/run_regcheck.py "&lt;manuscript.pdf&gt;" "&lt;metacheck_run_dir&gt;"</code> '
        "(and rebuild <code>OUTCOMES.html</code> with <code>python _tools/build_outcomes.py ...</code>).</li>"
        "</ol>"
        f"{link_block}"
        "</div>"
    )


def regcheck_setup_banner_from_dir(
    root_dir: str | Path,
    heading_id: str | None = "regcheck-setup-required",
) -> str:
    """Return the setup-required HTML banner if root_dir contains a missing-key RegCheck run."""
    root = Path(root_dir)
    rc_json = root / "regcheck" / "regcheck_result.json"
    if not rc_json.exists():
        rc_json = root / "metacheck_run" / "regcheck_result.json"
    if not rc_json.exists():
        rc_json = next(
            (p for p in root.rglob("regcheck_result.json")
             if not re.match(r"^v\d+$", p.relative_to(root).parts[0], re.IGNORECASE)),
            None,
        )  # type: ignore[assignment]
    if not rc_json or not rc_json.exists():
        return ""
    try:
        data = json.loads(rc_json.read_text(encoding="utf-8"))
    except Exception:
        return ""
    if data.get("status") != "skipped_no_api_key":
        return ""
    rep_path = rc_json.parent / "regcheck_report.html"
    report_href = rep_path.relative_to(root).as_posix() if rep_path.exists() else None
    return setup_notice_html(
        detected=data.get("detected_preregistrations") or [],
        base_url=data.get("base_url") or DEFAULT_BASE_URL,
        report_href=report_href,
        heading_id=heading_id,
    )


def render_html(payload: dict[str, Any], manuscript_name: str = "") -> str:
    """Render a standalone R2 house-style HTML report for a RegCheck.app run."""
    esc = html.escape
    comparisons = payload.get("comparisons") or []
    detected = payload.get("detected_preregistrations") or []
    skipped = payload.get("skipped_candidates") or []
    summary_text = payload.get("summary_text") or _build_summary_text(payload)
    generated = payload.get("generated_at") or datetime.date.today().isoformat()
    base_url = payload.get("base_url", DEFAULT_BASE_URL)
    is_missing_key = payload.get("status") == "skipped_no_api_key"

    rc_lg = _check_icons.icon_img("regcheck", large=True, asset_prefix="inline") if _check_icons else ""
    icon_css = _check_icons.ICON_CSS if _check_icons else ""
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>RegCheck Preregistration Comparison{(' - ' + esc(manuscript_name)) if manuscript_name else ''}</title>",
        f"<style>{_CSS}{icon_css}</style></head><body>",
        f'<h2 style="display:flex;align-items:center;gap:.55rem">{rc_lg}<span>RegCheck Preregistration Comparison</span></h2>',
        f'<p class="note"><strong>Manuscript:</strong> <code>{esc(manuscript_name or "manuscript")}</code> | '
        f'<strong>Generated:</strong> {esc(generated)} | <strong>Server:</strong> <a href="{esc(base_url)}" '
        f'target="_blank">{esc(base_url)}</a></p>',
    ]

    if is_missing_key:
        parts.append(setup_notice_html(detected, base_url=base_url, report_href=None, heading_id="regcheck-setup-required"))
    else:
        parts.extend([
            '<div class="box warn"><strong>Editorial note:</strong> These judgements are generated '
            'by a large language model via <a href="https://regcheck.app" target="_blank">RegCheck.app</a> '
            '(<a href="https://github.com/JamieCummins/regcheck" target="_blank">Cummins et al.</a>). '
            "Treat flagged items as pointers for manual editorial inspection (Step 4 of the runbook), "
            "not as automated conclusions.</div>",
            f"<p><strong>Summary:</strong> {esc(summary_text)}</p>",
        ])
        if not comparisons:
            parts.append(f'<div class="box">{esc(summary_text)}</div>')

    compared_sources = set()
    for idx, comp in enumerate(comparisons, start=1):
        cand = comp.get("preregistration") or {}
        compared_sources.add(cand.get("source") or cand.get("osf_url") or "")
        label = cand.get("label") or f"Preregistration {idx}"
        parts.append(f"<h3>Comparison {idx}: {esc(label)}</h3>")

        if comp.get("status") != "success":
            parts.append(
                f'<div class="box warn">Comparison failed: {esc(comp.get("error") or "unknown error")}</div>'
            )
            continue

        counts = comp.get("counts") or {}
        vis = comp.get("visibility") or "private"
        vis_note = " (private to API key account)" if vis == "private" else " (public link)"
        src_url = cand.get("osf_url") or cand.get("download_url") or cand.get("source") or ""

        parts.append('<dl class="meta">')
        if cand.get("title"):
            parts.append(f"<dt>Registration title</dt><dd>{esc(cand['title'])}</dd>")
        if cand.get("date_registered"):
            parts.append(f"<dt>Date registered</dt><dd>{esc(cand['date_registered'])}</dd>")
        if src_url:
            if src_url.startswith(("http://", "https://")):
                parts.append(
                    f'<dt>Source</dt><dd><a href="{esc(src_url)}" target="_blank">{esc(src_url)}</a></dd>'
                )
            else:
                parts.append(f"<dt>Source</dt><dd><code>{esc(src_url)}</code></dd>")
        if cand.get("file_name"):
            parts.append(f"<dt>Uploaded file</dt><dd><code>{esc(cand['file_name'])}</code></dd>")
        parts.append(f"<dt>Dimension set</dt><dd><code>{esc(comp.get('dimension_set', ''))}</code></dd>")
        parts.append(
            f'<dt>Counts</dt><dd>{counts.get("deviations", 0)} deviation(s), '
            f'{counts.get("consistent", 0)} consistent, {counts.get("unclear", 0)} not specified '
            f'(of {counts.get("total_dimensions", 0)} dimensions)</dd>'
        )
        if comp.get("view_url"):
            parts.append(
                f'<dt>Interactive report</dt><dd><a href="{esc(comp["view_url"])}" '
                f'target="_blank">{esc(comp["view_url"])}</a>{esc(vis_note)}</dd>'
            )
        parts.append("</dl>")

        items = comp.get("items") or []
        if items:
            parts.append(
                "<table><thead><tr><th>Dimension</th><th>Judgement</th>"
                "<th>Explanation</th></tr></thead><tbody>"
            )
            for it in items:
                parts.append(
                    f"<tr><td><strong>{esc(it.get('dimension') or '')}</strong></td>"
                    f"<td>{_judgement_badge(it.get('deviation_judgement'))}</td>"
                    f"<td>{esc(it.get('deviation_information') or '')}</td></tr>"
                )
            parts.append("</tbody></table>")

            parts.append("<details><summary>Detailed summaries &amp; quotes from paper and preregistration</summary>")
            parts.append(
                "<table><thead><tr><th>Dimension</th><th>Preregistration summary &amp; quotes</th>"
                "<th>Paper summary &amp; quotes</th></tr></thead><tbody>"
            )
            for it in items:
                reg_sum = esc(it.get("registration_content_summary") or "")
                pap_sum = esc(it.get("paper_content_summary") or "")
                reg_q = _format_quote(it.get("registration_content_quotes"))
                pap_q = _format_quote(it.get("paper_content_quotes"))
                reg_cell = reg_sum + (f'<p class="note"><em>Quotes:</em><br>{reg_q}</p>' if reg_q else "")
                pap_cell = pap_sum + (f'<p class="note"><em>Quotes:</em><br>{pap_q}</p>' if pap_q else "")
                parts.append(
                    f"<tr><td><strong>{esc(it.get('dimension') or '')}</strong></td>"
                    f"<td>{reg_cell}</td><td>{pap_cell}</td></tr>"
                )
            parts.append("</tbody></table></details>")

    extra_cands = [] if is_missing_key else [
        c for c in detected
        if (c.get("source") or c.get("osf_url") or "") not in compared_sources
    ]
    if extra_cands or skipped:
        parts.append("<h3>Other detected links (not submitted)</h3><div class=\"box\"><ul>")
        for c in extra_cands:
            target = c.get("osf_url") or c.get("source") or c.get("registration_id") or ""
            parts.append(
                f"<li>Additional candidate: <strong>{esc(c.get('label') or target)}</strong> "
                f"(to compare it explicitly, run <code>python _tools/run_regcheck.py "
                f"&lt;manuscript&gt; &lt;outdir&gt; --prereg \"{esc(target)}\"</code>)</li>"
            )
        for s in skipped:
            parts.append(
                f"<li>Skipped <code>{esc(s.get('source', ''))}</code>: {esc(s.get('reason', ''))}</li>"
            )
        parts.append("</ul></div>")

    parts.append(
        '<p class="note">Powered by <a href="https://regcheck.app" target="_blank">RegCheck.app</a> '
        '(<a href="https://arxiv.org/abs/2601.13330" target="_blank">arXiv:2601.13330</a>).</p>'
    )
    parts.append("</body></html>")
    return "\n".join(parts)


def run(
    manuscript: str | Path,
    outdir: str | Path,
    api_key: str | None = None,
    base_url: str | None = None,
    prereg: list[str] | None = None,
    dimension_set: str | None = None,
    dimensions_file: str | Path | None = None,
    visibility: str | None = None,
    client: str | None = None,
    parser_choice: str | None = None,
    max_comparisons: int = 1,
    poll_interval: float = 5.0,
    timeout: float = 900.0,
    write_html_always: bool = True,
    manuscript_xml: str | Path | None = None,
    on_log=None,
) -> dict[str, Any]:
    """Detect preregistrations, submit to RegCheck.app, and write standalone HTML + JSON outputs."""
    def log(msg: str) -> None:
        if on_log:
            on_log(msg)
        else:
            print(msg, flush=True)

    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    paper_path = Path(manuscript)
    if manuscript_xml is None:
        for cand_xml in (out_path / "manuscript.xml", out_path.parent / "metacheck_run" / "manuscript.xml"):
            if cand_xml.exists():
                manuscript_xml = cand_xml
                break

    eff_key = (
        api_key
        or os.environ.get("REGCHECK_API_KEY")
        or os.environ.get("REGCHECK_API_TOKEN")
        or _config.get("regcheck_api_key")
        or ""
    ).strip()
    eff_url = (
        base_url
        or os.environ.get("REGCHECK_BASE_URL")
        or _config.get("regcheck_url")
        or DEFAULT_BASE_URL
    ).strip().rstrip("/")
    explicit_dim = dimension_set is not None
    eff_dim_set = (
        dimension_set
        or _config.get("regcheck_dimension_set")
        or DEFAULT_DIMENSION_SET
    ).strip()
    eff_vis = (
        visibility
        or _config.get("regcheck_visibility")
        or "private"
    ).strip()
    eff_client = (client if client is not None else _config.get("regcheck_client")) or None
    eff_parser = (parser_choice if parser_choice is not None else _config.get("regcheck_parser")) or None

    dimensions_data: str | None = None
    if dimensions_file:
        raw_dims = Path(dimensions_file).read_text(encoding="utf-8")
        json.loads(raw_dims)  # validate JSON early
        dimensions_data = raw_dims

    sess = _default_session()
    detected: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    if prereg:
        for spec in prereg:
            try:
                detected.append(resolve_explicit_prereg(spec, session=sess))
            except Exception as exc:
                skipped.append({"source": spec, "reason": str(exc)})
    else:
        log("RegCheck: scanning manuscript for preregistration links/IDs ...")
        det = detect_preregistrations(paper_path, manuscript_xml=manuscript_xml, session=sess)
        detected = det["candidates"]
        skipped = det["skipped"]

    payload: dict[str, Any] = {
        "generated_at": datetime.date.today().isoformat(),
        "manuscript": str(paper_path.name),
        "base_url": eff_url,
        "dimension_set": eff_dim_set if not dimensions_data else "custom",
        "visibility": eff_vis,
        "detected_preregistrations": detected,
        "skipped_candidates": skipped,
        "comparisons": [],
        "status": "",
        "summary_text": "",
    }

    if not eff_key:
        payload["status"] = "skipped_no_api_key"
        payload["summary_text"] = _build_summary_text(payload)
        notice = format_console_setup_notice(detected, base_url=eff_url)
        for line in notice.splitlines():
            log(line)
    elif not detected:
        payload["status"] = "no_preregistration"
        payload["summary_text"] = _build_summary_text(payload)
        log(f"RegCheck: {payload['summary_text']}")
    else:
        targets = detected if max_comparisons == 0 else detected[:max_comparisons]
        comparisons: list[dict[str, Any]] = []
        for cand in targets:
            try:
                comp = submit_and_wait(
                    paper_path=paper_path,
                    candidate=cand,
                    api_key=eff_key,
                    base_url=eff_url,
                    dimension_set=eff_dim_set,
                    explicit_dimension_set=explicit_dim,
                    dimensions_data=dimensions_data,
                    visibility=eff_vis,
                    client=eff_client,
                    parser_choice=eff_parser,
                    poll_interval=poll_interval,
                    timeout=timeout,
                    session=sess,
                    on_log=log,
                )
                comparisons.append(comp)
            except Exception as exc:
                log(f"RegCheck comparison failed for {cand.get('label', cand.get('source'))}: {exc}")
                comparisons.append({
                    "status": "error",
                    "preregistration": cand,
                    "error": str(exc),
                })

        payload["comparisons"] = comparisons
        any_ok = any(c.get("status") == "success" for c in comparisons)
        payload["status"] = "completed" if any_ok else "error"
        payload["summary_text"] = _build_summary_text(payload)
        log(f"RegCheck: {payload['summary_text']}")

    json_path = out_path / "regcheck_result.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    html_path: Path | None = None
    if payload["status"] in ("completed", "skipped_no_api_key", "no_preregistration", "error") or write_html_always:
        html_path = out_path / "regcheck_report.html"
        html_path.write_text(render_html(payload, manuscript_name=paper_path.name), encoding="utf-8")
        log(f"RegCheck: report written to {html_path}")
        if len(payload.get("comparisons") or []) > 1:
            for idx, comp in enumerate(payload["comparisons"], start=1):
                sub_payload = dict(payload, comparisons=[comp])
                (out_path / f"regcheck_comparison_{idx}.json").write_text(
                    json.dumps(sub_payload, indent=2, ensure_ascii=False), encoding="utf-8"
                )
                (out_path / f"regcheck_comparison_{idx}.html").write_text(
                    render_html(sub_payload, manuscript_name=paper_path.name), encoding="utf-8"
                )

    return {
        "status": payload["status"],
        "summary_text": payload["summary_text"],
        "base_url": eff_url,
        "detected_preregistrations": detected,
        "json": str(json_path),
        "html": str(html_path) if html_path else None,
        "detected_count": len(detected),
        "comparisons": [
            {
                "status": c.get("status"),
                "task_id": c.get("task_id"),
                "view_url": c.get("view_url"),
                "dimension_set": c.get("dimension_set"),
                "counts": c.get("counts"),
                "error": c.get("error"),
                "preregistration": (c.get("preregistration") or {}).get("label"),
            }
            for c in payload["comparisons"]
        ],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Detect preregistrations in a manuscript and submit to RegCheck.app."
    )
    ap.add_argument("manuscript", help="Path to manuscript (.pdf, .docx, .html, .xml, .txt)")
    ap.add_argument("outdir", help="Output directory (e.g. results/<id>/regcheck)")
    ap.add_argument("--prereg", action="append", default=None,
                    help="Explicit preregistration URL, file, or trial ID (repeatable)")
    ap.add_argument("--api-key", default=None,
                    help="RegCheck.app API key (defaults to REGCHECK_API_KEY or config.json)")
    ap.add_argument("--base-url", default=None,
                    help=f"RegCheck base URL (default {DEFAULT_BASE_URL})")
    ap.add_argument("--dimension-set", default=None, choices=VALID_DIMENSION_SETS,
                    help="Built-in RegCheck dimension set (default from config.json or psychology)")
    ap.add_argument("--dimensions-file", default=None,
                    help="JSON file containing custom dimensions array")
    ap.add_argument("--visibility", default=None, choices=VALID_VISIBILITIES,
                    help="RegCheck report visibility (default from config.json or private)")
    ap.add_argument("--client", default=None, choices=VALID_CLIENTS,
                    help="Optional LLM provider override on RegCheck.app")
    ap.add_argument("--parser", default=None, choices=VALID_PARSERS, dest="parser_choice",
                    help="Optional RegCheck.app parser choice (pymupdf, grobid, dpt2)")
    ap.add_argument("--max-comparisons", type=int, default=1,
                    help="Max auto-detected preregistrations to submit (default 1; 0 = all)")
    ap.add_argument("--poll-interval", type=float, default=5.0,
                    help="Seconds between status polls (default 5)")
    ap.add_argument("--timeout", type=float, default=900.0,
                    help="Max seconds to wait per comparison (default 900)")
    ap.add_argument("--write-html-always", action="store_true",
                    help="Write regcheck_report.html even when skipped or no prereg detected")
    args = ap.parse_args(argv)

    if not Path(args.manuscript).exists():
        print(f"ERROR: manuscript not found: {args.manuscript}", file=sys.stderr)
        return 2

    res = run(
        manuscript=args.manuscript,
        outdir=args.outdir,
        api_key=args.api_key,
        base_url=args.base_url,
        prereg=args.prereg,
        dimension_set=args.dimension_set,
        dimensions_file=args.dimensions_file,
        visibility=args.visibility,
        client=args.client,
        parser_choice=args.parser_choice,
        max_comparisons=args.max_comparisons,
        poll_interval=args.poll_interval,
        timeout=args.timeout,
        write_html_always=args.write_html_always,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 1 if res["status"] == "error" else 0


if __name__ == "__main__":
    sys.exit(main())
