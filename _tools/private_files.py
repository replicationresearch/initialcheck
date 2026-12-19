"""Files that must never be linked from, or copied into, the public site.

Cover letters list suggested reviewers with their private email addresses, so
they stay out of the published build even if one is accidentally committed.
`.gitignore` blocks the same names so they are not committed in the first place.
"""

import re

PRIVATE_NAME_RE = re.compile(r"cover[\s_-]*letter|reviewer[\s_-]*suggestion", re.IGNORECASE)


def is_private(name: str) -> bool:
    """True if a file or folder name looks like private correspondence."""
    return bool(PRIVATE_NAME_RE.search(name))


def copytree_ignore(_dir, names):
    """`shutil.copytree(ignore=...)` callback that drops private files."""
    return {n for n in names if is_private(n)}
