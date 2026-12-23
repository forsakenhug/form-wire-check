import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl

FORM = "application/x-www-form-urlencoded"


def inspect(har, url, method, fields):
    entries = har["log"]["entries"]
    if not isinstance(entries, list):
        raise ValueError
    matched, problems = 0, []
    for number, entry in enumerate(entries, 1):
        request = entry["request"]
        if request.get("url") != url or request.get("method") != method:
            continue
        matched += 1
        types = [h["value"].split(";", 1)[0].strip().lower()
                 for h in request.get("headers", [])
                 if h["name"].lower() == "content-type"]
        if types != [FORM]:
            problems.append((number, "expected_one_form_content_type", 0))
            continue
        body = request.get("postData", {}).get("text")
        if not isinstance(body, str):
            problems.append((number, "raw_body_missing", 0))
            continue
        if re.search(r"%(?![0-9a-fA-F]{2})", body):
            problems.append((number, "invalid_form_encoding", 0))
            continue
        try:
            pairs = parse_qsl(body, keep_blank_values=True, strict_parsing=True,
                              encoding="utf-8", errors="strict")
        except ValueError:
            problems.append((number, "invalid_form_encoding", 0))
            continue
        missing = fields - {name for name, _ in pairs}
        if missing:
            problems.append((number, "missing_expected_fields", len(missing)))
    if not matched:
        problems.append((None, "matching_request_not_found", 0))
    return {"matched": matched, "problems": [
        {"entry": n, "code": code, "missing": count}
        for n, code, count in problems]}


def main():
    parser = argparse.ArgumentParser(description="Check a captured URL-encoded form contract without replaying it.")
    parser.add_argument("har", type=Path)
    parser.add_argument("--url", required=True, help="Exact synthetic target URL, including query if present")
    parser.add_argument("--method", default="POST", choices=["POST", "PUT", "PATCH"])
    parser.add_argument("--field", required=True, action="append", metavar="NAME",
                        help="Expected form field (repeatable; checks presence, not value)")
    args = parser.parse_args()
    try:
        report = inspect(json.loads(args.har.read_text(encoding="utf-8-sig")),
                         args.url, args.method, set(args.field))
    except (OSError, KeyError, TypeError, UnicodeError, ValueError, AttributeError):
        print("Unable to read a valid HAR capture.", file=sys.stderr)
        return 2
    print(json.dumps(report))
    return int(bool(report["problems"]))


if __name__ == "__main__":
    sys.exit(main())
