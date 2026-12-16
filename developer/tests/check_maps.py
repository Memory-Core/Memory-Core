# SPDX-License-Identifier: Apache-2.0
"""Check both adapter source maps against a clean checkout, offline."""
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIENTS = {"codex", "claude-code", "dsh", "antigravity", "hermes",
           "gemini-app", "gemini-web-cli"}


def check(name):
    products = set()
    clients = set()
    with (ROOT / "adapters" / name).open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            src = (ROOT / row["public_path"]).resolve()
            client = src.relative_to(ROOT / "adapters").parts[0]
            target = row["product_path"]
            if target in products or not row["license_or_notice"].strip():
                raise ValueError(f"Duplicate path or missing license in {name}: {target}")
            if hashlib.sha256(src.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(f"Check file bytes and Git line endings: {src}")
            products.add(target)
            clients.add(client)
    if clients != CLIENTS:
        raise ValueError(f"Unexpected client set in {name}: {clients}")
    print(f"{name}: {len(products)} verified files, {len(clients)} clients")


if __name__ == "__main__":
    for filename in ("FILES.csv", "FILES.macos.csv"):
        check(filename)
