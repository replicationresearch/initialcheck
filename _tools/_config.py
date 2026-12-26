"""Shared, machine-specific configuration for the R2 initial-editorial checks.

The scripts in this repo must never hardcode a machine's absolute paths. Instead
each operator copies ``config.example.json`` to ``config.json`` (repo root) and
fills in their own paths; the scripts read that file here.

Resolution order for a setting (first hit wins):
  1. an explicit path passed to ``load(path=...)`` / ``get(key, default)``;
  2. the ``R2_CONFIG`` environment variable pointing at a config file;
  3. ``<repo-root>/config.json``;
  4. the value of ``<KEY>`` in that file;
  5. ``default``.

The repo root is the parent of this ``_tools`` directory, so the file works the
same whether this repo is cloned anywhere.
"""
import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def config_path(path=None):
    """Return the config file path that should be used."""
    if path:
        return Path(path)
    env = os.environ.get("R2_CONFIG")
    if env:
        return Path(env)
    return REPO_ROOT / "config.json"


def load(path=None):
    """Load and parse the config file (empty dict if absent)."""
    p = config_path(path)
    if p.exists():
        try:
            # utf-8-sig: tolerate a BOM, which Windows editors add by default.
            settings = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"Cannot read configuration {p}: {exc}") from exc
        if not isinstance(settings, dict):
            raise ValueError(f"Invalid configuration {p}: expected a JSON object")
        for key in ("metacheck_dir", "regcheck_url", "regcheck_api_key", "regcheck_dimension_set",
                    "regcheck_visibility", "regcheck_client", "regcheck_parser"):
            if key in settings and not isinstance(settings[key], str):
                raise ValueError(f"Invalid configuration {p}: {key} must be a string")
        return settings
    return {}


def get(key, default=None, path=None):
    """Return a config value, falling back to ``default``."""
    cfg = load(path)
    return cfg.get(key, default)
