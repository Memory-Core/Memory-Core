"""Translate native Codex terminal events into shared review outcomes."""
import json
from pathlib import Path
import sqlite3
import sys
import time

from runtime import ROLE, SETTINGS, STATE
from memory_core import policy
from memory_core.native import index, transcript, uuid_text
from memory_core.review_turns import finish_turn, open_turns


def control_ledger(control):
    return Path(control.db.execute("PRAGMA database_list").fetchone()[2])


def observe(event):
    try:
        _observe(event)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        # A missing or unsupported native transcript leaves the review unresolved.
        print("Codex Memory Control terminal signal: " + type(error).__name__, file=sys.stderr)


def _observe(event):
    spec = policy.load_policy()["review_hosts"].get("codex")
    if not spec or ROLE not in spec.get("roles", [spec.get("role")]):
        return
    thread = uuid_text(event.get("session_id"))
    ledger = STATE / spec["ledger"]
    if not ledger.is_file():
        return
    unresolved = {turn for _, turn in open_turns(ledger, thread)}
    if not unresolved:
        return
    kind = event.get("hook_event_name")
    home = Path(SETTINGS["codex"])
    path, cwd = index(home, thread)
    if not event.get("transcript_path") or not Path(event["transcript_path"]).samefile(path):
        return
    if not Path(event["cwd"]).samefile(cwd):
        return
    current = event.get("turn_id")
    if kind in ("Stop", "Interrupt"):
        current = uuid_text(current)
        unresolved.intersection_update((current,))
        if not unresolved:
            return
    if kind == "Interrupt":
        finish_turn(ledger, thread, current, "interrupted")
        return

    # Stop runs before the rollout's task_complete record and can request
    # continuation. The async hook only accepts the subsequent native boundary.
    delays = (0, 0.25, 0.75, 1.5, 3) if kind == "Stop" else (0,)
    with path.open("rb") as stream:
        session = uuid_text(json.loads(stream.readline())["payload"].get("session_id", thread))
    for delay in delays:
        if delay:
            time.sleep(delay)
        for turn in transcript(path, cwd, thread, session):
            if turn.id not in unresolved or not turn.context:
                continue
            outcome = "interrupted" if turn.invalid else "normal" if turn.complete else None
            if outcome:
                finish_turn(ledger, thread, turn.id, outcome)
                unresolved.remove(turn.id)
        if not unresolved:
            return
    if kind == "SessionEnd":
        for turn in unresolved:
            finish_turn(ledger, thread, turn, "unknown")


if __name__ == "__main__":
    event = json.load(sys.stdin.buffer)
    observe(event)
    if (SETTINGS.get("desktop_receipt") is True
            and event.get("hook_event_name") in ("SessionStart", "Stop")):
        try:
            from entry import flush_desktop_receipt
            flush_desktop_receipt(STATE)
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
            print("Codex Memory Control receipt retry: " + type(error).__name__, file=sys.stderr)
