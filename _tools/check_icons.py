"""Inline retina-ready (88px height) PNG data URIs and helpers for R2 check engine logos."""
import base64
import html
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=None)
def _png(rel):
    data = (Path(__file__).resolve().parents[1] / rel).read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def favicon():
    return _png("favicon.png")


CHECK_ALTS = {
    "metacheck": "MetaCheck",
    "chetameck": "ChetaMeck",
    "plagcheck": "PlagCheck",
    "regcheck": "RegCheck",
    "reprocrowd": "ReproCrowd",
}

ICON_CSS = (
    ".chk-cell{display:inline-flex;align-items:center;gap:.48rem}"
    ".chk-icon{height:22px;width:auto;max-width:26px;object-fit:contain;vertical-align:middle;flex-shrink:0}"
    ".chk-icon-lg{height:38px;width:auto;max-width:44px;object-fit:contain;vertical-align:middle;flex-shrink:0}"
)

def engine_for_filename(fname: str) -> str:
    path = (fname or '').replace('\\', '/').lower()
    base = path.rsplit('/', 1)[-1]
    if base.endswith('.html') and any(part.startswith('reprocrowd') for part in path.split('/')[:-1]):
        return 'reprocrowd'
    if base.startswith(('plagiarism_', 'plagcheck_')):
        return 'plagcheck'
    for engine in CHECK_ALTS:
        if base.startswith(engine):
            return engine
    return ''


def icon_img(engine: str, large: bool = False, asset_prefix: str = '') -> str:
    key = (engine or '').lower()
    if key not in CHECK_ALTS:
        return ''
    cls = 'chk-icon-lg' if large else 'chk-icon'
    alt = html.escape(CHECK_ALTS.get(key, key))
    src = f'{asset_prefix}assets/checks/{key}.png' if asset_prefix is not None and asset_prefix != 'inline' else _png(f"assets/checks/{key}.png")
    return f'<img src="{src}" alt="{alt} logo" class="{cls}">'
