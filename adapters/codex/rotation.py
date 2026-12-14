"""Bind each review to a typed Desktop turn and the native compact boundary."""
from hashlib import sha256
from datetime import datetime
import math
from pathlib import Path
import sqlite3
import time

from memory_core.common import json_object
from memory_core.context80 import _native_ratio, read_native_trace
from memory_core.native import hook_history, index, uuid_text
from memory_core.host_codex import rotation_store, current_rotation, idle_boundary, decide_rotation


import json

PROMPTS = json.loads(Path(__file__).with_name("prompts.json").read_bytes())

def compact_scope(control, thread):
    path, _ = index(control.home, thread)
    checkpoint, since, turns = "initial", 0, set()
    with path.open("rb") as stream:
        for ordinal, line in enumerate(stream):
            if not line.endswith(b"\n"):
                break
            row = json_object(line)
            event = row["payload"]
            if row["type"] == "compacted":
                if not isinstance(event, dict):
                    raise ValueError("Invalid native compaction checkpoint")
                at = datetime.fromisoformat(row["timestamp"])
                if at.utcoffset() is None:
                    raise ValueError("Native compaction checkpoint lacks a timezone")
                checkpoint = sha256(str(ordinal).encode() + b":" + line).hexdigest()
                since = math.floor(at.timestamp()) + 1  # Exclude pre- and post-checkpoint samples in its second.
                turns.clear()
            elif row["type"] == "event_msg" and event.get("type") == "task_started":
                turns.add(event.get("turn_id"))
    return checkpoint, since, turns


def latest_pressure(control, current, eligible, since, *, wait):
    deadline = time.monotonic() + (10.5 if wait else 0)
    after = 0
    while True:
        page = read_native_trace(control.home / "logs_2.sqlite", after=after,
                                 thread=current.thread, since=max(control.installed, since))
        for sample in page.samples:
            if sample.turn in eligible and sample.crossed():
                return sample
        if page.through == after:
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.15)
        elif any(sample.turn == current.turn and sample.terminal for sample in page.samples):
            return None
        after = page.through


def observe(control, event, *, watermark=True, idle_enabled=False):
    kind = event.get("hook_event_name")
    if kind == "PreCompact" and not watermark or kind == "Stop" and event.get("stop_hook_active") is not False:
        return {}
    rotation_store(control)
    try:
        current, turns = hook_history(control.home, event)
    except ValueError:
        if kind != "PreCompact":
            raise
        thread = uuid_text(event.get("session_id"))
        path, _ = index(control.home, thread)
        if not Path(event["transcript_path"]).samefile(path):
            raise
        return {}
    generation, since, native_turns = compact_scope(control, current.thread)
    row = current_rotation(control, current)
    eligible = {turn.id for turn in turns if turn.id in native_turns and turn.user_initiated
                and turn.context and not turn.invalid}
    idle = idle_boundary(turns) if idle_enabled and kind == "Stop" else None
    can_sample = row is None or row["generation"] != generation or row["kind"] == "idle"
    sample = None
    if watermark and kind == "Stop" and can_sample:
        try:
            sample = latest_pressure(control, current, eligible, since, wait=idle is None)
        except (OSError, ValueError, sqlite3.OperationalError):
            if idle is None:
                raise

    decision = decide_rotation(control, current, turns, kind, generation, sample, idle)
    if not decision:
        return {}
    batch, reason, displayed = decision
    if kind == "PreCompact":
        return {"systemMessage": PROMPTS["boundary"] + " " + batch}
    if displayed:
        reason_text = PROMPTS["idle"] if reason == "idle" else (
            PROMPTS["pressure"].format(f'{float(_native_ratio()) * 100:g}') if reason == "pressure" else PROMPTS["boundary"])
        return {"decision": "block", "reason": PROMPTS["continue"].format(reason_text, batch)}
    return {}
