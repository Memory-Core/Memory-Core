"""Structured turns and their single authoritative submission/delivery receipt."""

from __future__ import annotations

import asyncio
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any

TURN_TTL = 600
TERMINAL_LIMIT = 20
DISCORD_ID = re.compile(r"discord:(\d{17,22}):(\d{17,22})")
DELIVERABLE = "json_extract(receipt, '$.status') IN ('completed', 'completed_late')"
UNDELIVERED = DELIVERABLE + " AND coalesce(json_extract(receipt, '$.delivery'), '') NOT IN ('delivered', 'skipped')"


@dataclass
class InternalTurn:
    profile: str
    client_request_id: str
    turn_id: str = field(default_factory=lambda: "turn_" + uuid.uuid4().hex)
    status: str = "queued"
    stages: list[str] = field(default_factory=lambda: ["queued"])
    terminal: tuple[str, dict[str, Any]] | None = None
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    finished: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task | None = None
    not_submitted: bool = False
    delivery: str | None = None
    delivery_parts: dict[str, dict[str, str]] = field(default_factory=dict)
    delivery_sticker: str | None = None
    delivery_voice: dict[str, str] = field(default_factory=dict)
    delivery_plan: list[dict[str, str]] | None = None
    browser_origin: tuple[str, int | None, str] | None = None
    submission: dict[str, Any] = field(default_factory=dict)
    phases: dict[str, float] = field(default_factory=dict)

    def stamp(self, phase: str, timestamp: float | None = None) -> None:
        self.phases.setdefault(phase, time.time() if timestamp is None else timestamp)

    def stage(self, stage: str) -> None:
        if self.terminal is not None or self.stages[-1] == stage:
            return
        if stage in {"submitted", "running"}:
            self.status = stage
        self.stages.append(stage)
        self.changed.set()


class InternalTurns:
    def __init__(self, receipt_db: Path | None = None) -> None:
        self.receipt_db = receipt_db
        self.active: dict[str, InternalTurn] = {}
        self.finished: OrderedDict[str, tuple[float, InternalTurn]] = OrderedDict()
        self.receipts: dict[str, tuple[float, str, dict[str, str]]] = {}
        # Retain only the latest unresolved browser identity per profile, without response content.
        self.idle_recovery: dict[str, tuple[str, tuple[str, int | None, str]]] = {}

    def database(self):
        self.receipt_db.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.receipt_db, timeout=1)
        db.execute("""CREATE TABLE IF NOT EXISTS discord_turn_receipts (
            turn_id TEXT PRIMARY KEY, request_id TEXT UNIQUE NOT NULL, channel_id TEXT NOT NULL,
            updated REAL NOT NULL, receipt TEXT NOT NULL)""")
        return db

    def save(self, turn: InternalTurn) -> None:
        ids = DISCORD_ID.fullmatch(turn.client_request_id)
        if self.receipt_db is None or ids is None:
            return
        now = time.time()
        with closing(self.database()) as db, db:
            db.execute("""INSERT INTO discord_turn_receipts VALUES (?, ?, ?, ?, ?)
                          ON CONFLICT(turn_id) DO UPDATE SET updated=excluded.updated,receipt=excluded.receipt""",
                       (turn.turn_id, turn.client_request_id, ids[1], now, json.dumps({
                           "turn_id": turn.turn_id, "client_request_id": turn.client_request_id, "profile": turn.profile,
                           "status": turn.status, "terminal": turn.terminal, "browser_origin": turn.browser_origin,
                           "delivery": turn.delivery, "delivery_parts": turn.delivery_parts,
                           "delivery_sticker": turn.delivery_sticker, "delivery_voice": turn.delivery_voice,
                           "delivery_plan": turn.delivery_plan, "submission": turn.submission, "phases": turn.phases,
                       }, ensure_ascii=False)))

    def checkpoint_delivery(self, turn: InternalTurn, field: str, value: Any) -> None:
        previous = getattr(turn, field)
        setattr(turn, field, value)
        try:
            self.save(turn)
        except (OSError, sqlite3.Error):
            setattr(turn, field, previous)
            raise

    def restore(self, value: str) -> InternalTurn:
        row = json.loads(value)
        if row["terminal"]:
            row["terminal"] = tuple(row["terminal"])
        else:
            row["status"] = "unknown"
            row["terminal"] = ("error", {"turnId": row["turn_id"], "code": "engine_restart",
                "message": "原回合受理过，重启前未记录完稿；不会重新提交。", "unknownState": True})
        if row["browser_origin"]:
            row["browser_origin"] = tuple(row["browser_origin"])
        return InternalTurn(**row)

    def find(self, field: str, value: str) -> InternalTurn | None:
        if self.receipt_db is None or not self.receipt_db.is_file():
            return None
        assert field in ("request_id", "turn_id")
        with closing(self.database()) as db:
            row = db.execute(f"SELECT receipt FROM discord_turn_receipts WHERE {field}=?", (value,)).fetchone()
        return self.restore(row[0]) if row is not None else None

    def undelivered(self, channel_id: str) -> list[InternalTurn]:
        if self.receipt_db is None or not self.receipt_db.is_file():
            return []
        with closing(self.database()) as db:
            cursor = db.execute(f"""SELECT receipt FROM discord_turn_receipts WHERE channel_id=? AND {UNDELIVERED}
                                  ORDER BY updated, turn_id""", (channel_id,))
            turns = []
            while page := cursor.fetchmany(200):
                turns.extend(self.restore(row[0]) for row in page)
        return turns

    def _prune(self, now: float) -> None:
        while self.finished:
            expires, _ = next(iter(self.finished.values()))
            if expires > now and len(self.finished) <= TERMINAL_LIMIT:
                break
            self.finished.popitem(last=False)
        for key, (expires, _, receipt) in tuple(self.receipts.items()):
            if expires <= now and receipt["turnId"] not in self.active:
                del self.receipts[key]

    def submit(self, profile: str, client_request_id: str) -> tuple[dict[str, str], InternalTurn | None]:
        now = time.monotonic()
        self._prune(now)
        previous = self.receipts.get(client_request_id)
        if previous is not None:
            _, original_profile, receipt = previous
            if original_profile != profile:
                raise ValueError("Request profile changed.")
            active = self.active.get(receipt["turnId"])
            return {**receipt, "status": active.status if active else receipt["status"]}, None
        saved = self.find("request_id", client_request_id)
        if saved is not None:
            if saved.profile != profile:
                raise ValueError("Request profile changed.")
            return {"turnId": saved.turn_id, "status": saved.status}, None
        turn = InternalTurn(profile, client_request_id)
        self.save(turn)
        receipt = {"turnId": turn.turn_id, "status": turn.status}
        self.active[turn.turn_id] = turn
        self.receipts[client_request_id] = (now + TURN_TTL, profile, receipt)
        return receipt.copy(), turn

    def finish(self, turn: InternalTurn, status: str, event: str, payload: dict[str, Any]) -> None:
        if turn.terminal is not None:
            return
        previous = turn.status
        turn.status = status
        turn.stamp("python_persisted")
        turn.terminal = (event, {"turnId": turn.turn_id, **payload})
        try:
            self.save(turn)
        except (OSError, sqlite3.Error):
            turn.status, turn.terminal = previous, None
            turn.phases.pop("python_persisted", None)
            raise
        if status == "unknown" and turn.browser_origin and payload.get("reason") != "owner_web_stop":
            self.idle_recovery[turn.profile] = (turn.turn_id, turn.browser_origin)
        self.active.pop(turn.turn_id)
        now = time.monotonic()
        self.finished[turn.turn_id] = (now + TURN_TTL, turn)
        _, profile, receipt = self.receipts[turn.client_request_id]
        receipt["status"] = status
        self.receipts[turn.client_request_id] = (now + TURN_TTL, profile, receipt)
        self._prune(now)
        turn.changed.set()
        turn.finished.set()

    def finish_late(self, turn: InternalTurn, status: str, event: str, payload: dict[str, Any]) -> None:
        previous = turn.status, turn.terminal, turn.phases.copy()
        turn.status = status
        turn.terminal = (event, {"turnId": turn.turn_id, **payload})
        turn.phases["python_persisted"] = time.time()
        try:
            self.save(turn)
        except (OSError, sqlite3.Error):
            turn.status, turn.terminal, turn.phases = previous
            raise
        self.finished[turn.turn_id] = (time.monotonic() + TURN_TTL, turn)
        self.receipts[turn.client_request_id] = (
            time.monotonic() + TURN_TTL, turn.profile, {"turnId": turn.turn_id, "status": status})
        if self.idle_recovery.get(turn.profile, (None,))[0] == turn.turn_id:
            self.idle_recovery.pop(turn.profile, None)
        self._prune(time.monotonic())

    def get(self, turn_id: str) -> InternalTurn | None:
        self._prune(time.monotonic())
        turn = self.active.get(turn_id)
        if turn is not None:
            return turn
        stored = self.finished.get(turn_id)
        return stored[1] if stored else self.find("turn_id", turn_id)

    def recovery_origin(self, turn_id: str) -> tuple[str, int | None, str] | None:
        return next((origin for known_id, origin in self.idle_recovery.values() if known_id == turn_id), None)

    def lookup_receipt(self, profile: str, client_request_id: str) -> dict[str, str] | None:
        self._prune(time.monotonic())
        stored = self.receipts.get(client_request_id)
        if stored is None:
            saved = self.find("request_id", client_request_id)
            return {"turnId": saved.turn_id, "status": saved.status, "profile": profile} if saved and saved.profile == profile else None
        if stored[1] != profile:
            return None
        _, _, receipt = stored
        active = self.active.get(receipt["turnId"])
        return {**receipt, "profile": profile, "status": active.status if active else receipt["status"]}
