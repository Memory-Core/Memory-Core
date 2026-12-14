# SPDX-License-Identifier: Apache-2.0
"""Offline subset of the V1 CLI. No network, account, state, or production writes."""
import argparse
import json
import sys

DATA = {
    "demo": "Friday is for checks. The release moved to Saturday.",
    "studio": "The studio release is on Wednesday.",
}


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--role", required=True, choices=tuple(DATA))
    cmd = ap.add_subparsers(dest="action", required=True)
    recall = cmd.add_parser("recall", allow_abbrev=False)
    recall.add_argument("--mode", choices=["explicit", "auto"], default="explicit")
    recall.add_argument("query")
    args = ap.parse_args()
    if not args.query.strip():
        ap.error("empty query")
    match = any(k in args.query.casefold() for k in ("release", "friday", "发版", "发布"))
    payload = DATA[args.role] if match else ("" if args.mode == "auto" else "No matching fixture.")
    print(json.dumps(payload))
    return 0


if __name__ == "__main__":
    sys.exit(main())
