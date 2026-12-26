"""Files that must never be linked from, or copied into, the public site.

Cover letters list suggested reviewers with their private email addresses, and
response or decision letters belong to a confidential review, so they stay out of
the published build even if one is accidentally committed. `.gitignore` blocks the
same names so they are not committed in the first place, and `check_release.py`
reports them before a push.
"""

import re

PRIVATE_NAME_RE = re.compile(
    r"""
      cover [\s_.-]* letter
    | (?:reviewer|referee)s? [\s_.-]* (?:suggestion|comment)
    | (?:suggested|recommended|opposed) [\s_.-]* (?:reviewer|referee)
    | respon(?:se|d) [\s_.-]* (?:letter | to [\s_.-]* (?:the [\s_.-]*)? (?:reviewer|referee|editor))
    | (?:decision|revis\w*) [\s_.-]* (?:letter|ltr)
    | rebuttal
    | track(?:ed)? [\s_.-]* changes
    | \.(?:msg|eml) $
    """,
    re.IGNORECASE | re.VERBOSE,
)


def is_private(name: str) -> bool:
    """True if a file or folder name looks like private correspondence."""
    return bool(PRIVATE_NAME_RE.search(name))


def copytree_ignore(_dir, names):
    """`shutil.copytree(ignore=...)` callback that drops private files."""
    return {n for n in names if is_private(n)}
