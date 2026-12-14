# SPDX-License-Identifier: Apache-2.0
"""Small, read-only client for the Memory Core V1 command-line interface."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

MOCK = Path(__file__).resolve().parents[1] / "mock-core" / "core.py"


class AdapterError(Exception):
    """A host may show this message. Never echo a raw command or transcript."""


def command(root, role, mode, text):
    if mode not in ("explicit", "auto") or not isinstance(text, str) or not text.strip():
        raise AdapterError("Expected a nonempty query and an explicit or auto lookup.")
    if not isinstance(role, str) or not role.strip() or role.startswith("-"):
        raise AdapterError("Choose a role explicitly.")
    if root is None:
        python, cli = Path(sys.executable), MOCK
    else:
        root = Path(root)
        if not root.is_absolute():
            raise AdapterError("Supply an absolute installation path.")
        python = root / "runtime" / "Scripts" / "python.exe"
        cli = root / "core" / "bin" / "memory_core_cli.py"
    if not (python.is_file() and cli.is_file()):
        raise AdapterError("The selected runtime or CLI is missing.")
    # Do not concatenate a shell command. '--' keeps leading dashes in the query.
    return [str(python), "-IB", str(cli), "--role", role, "recall", "--mode", mode, "--", text]


def lookup(root, role, mode, text, timeout=30):
    argv = command(root, role, mode, text)
    try:
        proc = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=timeout, check=False, shell=False)
    except subprocess.TimeoutExpired:
        raise AdapterError("Lookup timed out. No result was accepted.") from None
    except (OSError, ValueError):
        raise AdapterError("The CLI could not be started.") from None
    if proc.returncode:
        raise AdapterError("The CLI returned a failure status.")
    try:
        result = json.loads(proc.stdout.decode("utf-8-sig"))
    except (ValueError, UnicodeError):
        raise AdapterError("Invalid JSON from the CLI.") from None
    if not isinstance(result, str):
        raise AdapterError("Expected a JSON string from recall.")
    return result


def before_answer(event, *, root=None, role=None):
    """Example event mapping. Replace the two host field names for your client."""
    if event.get("kind") != "user":
        return None
    text = event.get("text")
    if not isinstance(text, str) or not text.strip():
        return None
    if role is None:
        if root is not None:
            raise AdapterError("Choose a role explicitly.")
        role = "demo"
    value = lookup(root, role, "auto", text)
    # Return a distinct data field. Keep the user's text and transcript intact.
    return {"memory_context": value} if value.strip() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, help="Opt into a trusted local V1 installation")
    ap.add_argument("--role", help="Required with --root. Mock roles: demo, studio")
    ap.add_argument("--mode", choices=["explicit", "auto"], default="explicit")
    ap.add_argument("query", nargs="?", default="When do we release?")
    args = ap.parse_args()
    if args.root is not None and not args.role:
        ap.error("--root requires --role")
    role = args.role if args.role is not None else "demo"
    try:
        if args.mode == "auto":
            result = before_answer({"kind": "user", "text": args.query}, root=args.root, role=role)
        else:
            result = lookup(args.root, role, "explicit", args.query)
    except AdapterError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps({"backend": "local" if args.root else "mock", "result": result}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
