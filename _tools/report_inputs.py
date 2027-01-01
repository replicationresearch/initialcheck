"""Inputs shared by the standalone and site report renderers."""
import re

import private_files


# Filename pattern and section label
CHECK_PATTERNS = [
    (r"^metacheck_server_report\.html$", "Metacheck (remote server)"),
    (r"^metacheck_(?:report_.*|local_report)\.html$", "Metacheck (local)"),
    (r"^metacheck_ref_consistency\.html$", "Reference consistency (metacheck)"),
    (r"^chetameck_report_.*\.html$", "ChetaMeck"),
    (r"^plagiarism_report_.*\.html$", "Plagiarism / text overlap"),
    (r"^regcheck_report\.html$", "RegCheck (preregistration comparison)"),
    (r"^regcheck_comparison_\d+\.html$", "RegCheck comparison"),
    (r"^REPROCROWD.*\.html$", "ReproCrowd reproducibility"),
    (r"^AUSGABE\.htm$", "SPSS output (author)"),
    (r"^REPROAI_REPORT.*\.html$", "ReproAI reproducibility"),
]


#: ReproCrowd reports keep their package folder names so they can link to each other.
REPROCROWD_LABELS = {
    "original_code": "ReproCrowd: Computational + Descriptive",
    "recreation": "ReproCrowd: Recreation",
}


def reprocrowd_label(rel):
    """Label for a report inside a "ReproCrowd check" folder, or None."""
    parts = rel.split("/") if isinstance(rel, str) else list(rel.parts)
    if len(parts) < 2 or not parts[-1].lower().endswith(".html"):
        return None
    if not any(p.lower().startswith("reprocrowd") for p in parts[:-1]):
        return None
    return REPROCROWD_LABELS.get(parts[-2], "ReproCrowd reproducibility")


def report_files(root):
    """Discover reports only for this version, preferring the dedicated RegCheck folder."""
    found = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or re.fullmatch(r"v\d+", rel.parts[0], re.I):
            continue
        if any(private_files.is_private(part) for part in rel.parts):
            continue
        if rel.as_posix() == "metacheck_run/regcheck_report.html" and (root / "regcheck" / path.name).is_file():
            continue
        for pattern, label in CHECK_PATTERNS:
            if re.match(pattern, path.name, re.I):
                if path.name.startswith("regcheck_comparison_"):
                    label += " " + path.stem.split("_")[-1]
                found.append((rel.as_posix(), label))
                break
        else:
            label = reprocrowd_label(rel.as_posix())
            if label:
                found.append((rel.as_posix(), label))
    return found


def clean_plain_email(text: str) -> str:
    """Strip Markdown inline-code backticks and **bold** / *italic* wrappers so
    author emails paste cleanly into OJS without stray grave accents."""
    if not text:
        return ""
    s = text.replace("`", "")
    s = re.sub(
        r"(^|[\s(])\*\*(?=\S)([^*\n]*?\S)\*\*(?=[\s).,;:!?]|$)",
        r"\1\2",
        s,
        flags=re.MULTILINE,
    )
    s = re.sub(
        r"(^|[\s(])\*(?=[A-Za-z])([^*\n]*?[A-Za-z0-9])\*(?=[\s).,;:!?]|$)",
        r"\1\2",
        s,
        flags=re.MULTILINE,
    )
    return s


def parse_email(text):
    """Split the two draft options, allowing a missing preamble or divider."""
    chunks = re.split(r"^={3,}[ \t]*$", clean_plain_email(text), flags=re.MULTILINE)
    options = []
    for i, chunk in enumerate(chunks):
        header, _, body = chunk.strip().partition("\n")
        match = re.match(r"^OPTION\s+([AB])\s*[—\-–:]\s*(.+)$", header, re.IGNORECASE)
        if match:
            if not body.strip() and i + 1 < len(chunks):
                body = chunks[i + 1]
            options.append({"letter": match[1].upper(), "title": match[2], "body": body.strip(),
                            "header": header})
    return options
