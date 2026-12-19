"""Check URL reachability or look up a registration with --osf GUID.

A reachable endpoint still needs a manual check against the intended resource.
Exit 1 if any result needs investigation, 2 for invalid usage.
"""
import argparse
import datetime
import json
import re
import sys
from urllib.parse import urlsplit

import requests

from urls import display_url


def classify(response):
    code = response.status_code
    if code in (401, 403, 407, 451):
        return "inaccessible"
    if code in (400, 404, 410):
        return "invalid"
    if not 200 <= code < 300:
        return "unresolved"
    if re.search(r"\b(log[-_]?in|sign[-_]?in|auth|sso)\b", display_url(str(response.url)), re.I):
        return "inaccessible"
    return "reachable"


def check(url, timeout):
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return {"state": "invalid"}
        response = requests.head(url, timeout=timeout, allow_redirects=True)
        if response.status_code in (405, 501):
            # Servers may reject HEAD. Close a streamed GET without reading its body.
            with requests.get(url, timeout=timeout, stream=True) as response:
                return {"state": classify(response), "code": response.status_code,
                        "final": display_url(response.url), "method": "GET"}
        return {"state": classify(response), "code": response.status_code,
                "final": display_url(response.url), "method": "HEAD"}
    except (ValueError, requests.exceptions.InvalidURL):
        return {"state": "invalid"}
    except requests.RequestException as exc:
        return {"state": "unresolved", "error": type(exc).__name__}


def osf_date(guid, timeout=30):
    if not re.fullmatch(r"[a-zA-Z0-9]{5,}", guid):
        return {"state": "invalid"}
    try:
        r = requests.get(f"https://api.osf.io/v2/registrations/{guid}/", timeout=timeout)
        state = classify(r)
        if state != "reachable":
            return {"state": state, "code": r.status_code}
        data = r.json()["data"]
        a = data["attributes"]
        if (data["type"] != "registrations" or data["id"].lower() != guid.lower()
                or not isinstance(a["public"], bool) or not isinstance(a["title"], str)
                or not a["title"].strip()):
            raise ValueError
        datetime.datetime.fromisoformat(a["date_registered"].replace("Z", "+00:00"))
        return {"state": "reachable", "code": r.status_code, "title": a["title"],
                "date_registered": a["date_registered"], "public": a["public"]}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {"state": "unresolved", "error": "Invalid registration data"}
    except requests.RequestException as exc:
        return {"state": "unresolved", "error": type(exc).__name__}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--osf")
    ap.add_argument("--timeout", type=int, default=30)
    args = ap.parse_args(argv)
    if not (args.urls or args.osf) or args.timeout <= 0:
        ap.error("Provide a URL or --osf GUID and a positive timeout")
    print("Checked at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    ok = True
    for url in args.urls:
        result = check(url, args.timeout)
        print(display_url(url), json.dumps(result, ensure_ascii=False))
        ok &= result["state"] == "reachable"
    if args.osf:
        info = osf_date(args.osf, args.timeout)
        print("OSF registration", json.dumps(info, ensure_ascii=False))
        ok &= info["state"] == "reachable"
        if info.get("date_registered"):
            print("Compare the registration date with the data-collection window.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
