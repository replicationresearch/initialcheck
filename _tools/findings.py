"""Read the editorial checklist consistently across the report generators."""
import json
from pathlib import Path

STATUS_SYMBOL = {
    "MET": "✅", "REVISE": "⚠️", "LATER": "⏳", "NOT CHECKED": "➖", "N/A": "➖",
}
ALIASES = {"BEFORE": "REVISE", "AFTER": "LATER", "NOTCHK": "NOT CHECKED"}


def normalize_status(raw):
    status = raw.strip().upper() if isinstance(raw, str) else ""
    return ALIASES.get(status, status)


def task_key(name):
    """Match the Word template even where it joins adjacent words."""
    return "".join(name.casefold().split())


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def read_record(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc


REQUIRED = {task_key(k): k for k in read_record(Path(__file__).with_name("findings_template.json"))["rows"]}


def load_checklist(path):
    return validate_checklist(read_record(path), path)


def validate_checklist(record, path):
    if not isinstance(record, dict) or not isinstance(record.get("rows"), dict):
        raise ValueError(f"{path}: expected a checklist with a rows object")
    seen = set()
    for name, row in record["rows"].items():
        key = task_key(name)
        if not key or key in seen or not isinstance(row, dict):
            raise ValueError(f"{path}: invalid or duplicate row {name!r}")
        seen.add(key)
        status = normalize_status(row.get("status"))
        if status not in STATUS_SYMBOL:
            raise ValueError(f"{path}: missing or unknown status for {name!r}")
        row["status"] = status
        if not isinstance(row.get("comment"), str) or not row["comment"].strip():
            raise ValueError(f"{path}: expected a comment for {name!r}")
    missing = [name for key, name in REQUIRED.items() if key not in seen]
    if missing:
        raise ValueError(f"{path}: missing checklist rows: {', '.join(missing)}")
    summary = record.get("summary")
    if not isinstance(summary, list) or not summary or not all(isinstance(s, str) for s in summary):
        raise ValueError(f"{path}: summary must be a nonempty list of paragraphs")
    if not any(line.partition("Desk-stage signal:")[2].strip() for line in summary):
        raise ValueError(f"{path}: missing desk-stage signal in summary")
    sections = record.get("outcomes", [])
    if not isinstance(sections, list):
        raise ValueError(f"{path}: outcomes must be a list")
    for section in sections:
        if (not isinstance(section, dict) or not isinstance(section.get("title"), str)
                or not section["title"].strip()):
            raise ValueError(f"{path}: each outcome needs a title")
        items = section.get("items")
        if isinstance(items, str):
            section["items"] = items = [items]
        if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
            raise ValueError(f"{path}: outcome items must be text")
    return record
