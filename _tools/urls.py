"""Format URLs for diagnostics without credentials, queries or fragments."""
import re
from urllib.parse import urlsplit


def display_url(url):
    try:
        parts = urlsplit(url)
        host = parts.netloc.rsplit("@", 1)[-1]
        return parts._replace(netloc=host, query="", fragment="").geturl()
    except ValueError:
        return "[invalid URL]"


def redact_urls(text):
    return re.sub(r"""https?://[^\s<>"']+""", lambda m: display_url(m[0]), text, flags=re.I)
