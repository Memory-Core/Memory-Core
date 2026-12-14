"""Identity and lifecycle of commands already sent to the browser."""

from __future__ import annotations

import asyncio
import ctypes
import logging
import sys
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any
from contextlib import contextmanager

RECONNECT_GRACE_S = 60
STOP_TIMEOUT_S = 5
TURN_EVENTS = {"TURN_STAGE", "THOUGHT_DELTA", "STREAM_DELTA", "OUTPUT_IMAGES", "TURN_DONE", "TURN_ERROR"}
TERMINAL_EVENTS = {"TURN_DONE", "TURN_ERROR"}


@contextmanager
def keep_system_awake():
    # This call is thread-affine. The turn and the reset both run on the bridge event loop.
    execution_state = ctypes.windll.kernel32.SetThreadExecutionState if sys.platform == "win32" else None
    previous = execution_state(0x80000001) if execution_state else 0
    if execution_state and not previous:
        logging.getLogger(__name__).warning("Could not hold Windows system wake for the in-flight turn")
    try:
        yield
    finally:
        if previous:
            execution_state(0x80000000)


def turn_identity(connection) -> tuple[str, int | None, str]:
    return connection.profile_id, connection.tab_id, connection.doc_id


@dataclass
class BrowserTurn:
    turn_id: str
    connection: Any
    origin: tuple[str, int | None, str] = field(init=False)
    events: asyncio.Queue = field(default_factory=asyncio.Queue)
    recover_by: float | None = None
    replay_from: Any = None
    terminal_received: bool = False
    terminal_marker: int | None = None
    stop_task: asyncio.Task | None = None

    def __post_init__(self) -> None:
        self.origin = turn_identity(self.connection)

    @property
    def modern(self) -> bool:
        return bool(self.origin[2])

    def idle_key(self) -> tuple[str, int | str | None, str]:
        profile, tab, doc = self.origin
        return profile, tab if doc else self.connection.client_id, doc

    def frame(self, kind: str, connection=None) -> dict:
        payload = {"type": kind, "turnId": self.turn_id}
        if self.modern:
            profile, tab, doc = self.origin
            payload.update(profileId=profile, tabId=tab, docId=doc,
                           connEpoch=(connection or self.connection).conn_epoch)
        return payload

    def matches(self, connection, message: dict) -> bool:
        profile, tab, doc = self.origin
        return (
            connection.profile_id == profile and connection.tab_id == tab
            and message.get("connEpoch") == connection.conn_epoch
            and message.get("tabId") == tab and message.get("docId") == doc
        )

    def wake(self) -> None:
        self.events.put_nowait({"type": "_WAKE"})

    def lose_connection(self, connection) -> None:
        if self.terminal_received or self.stop_task is not None:
            return
        if self.replay_from is connection:
            self.replay_from = None
        elif self.connection is connection and self.recover_by is None:
            self.recover_by = time.monotonic() + RECONNECT_GRACE_S if self.modern else time.monotonic()
            self.wake()

    def begin_replay(self, connection) -> dict | None:
        if (
            self.modern and self.recover_by is not None and time.monotonic() < self.recover_by
            and self.replay_from is not connection and self.stop_task is None
            and turn_identity(connection)[:2] == self.origin[:2]
        ):
            self.replay_from = connection
            return self.frame("FETCH_TURN_RESULT", connection)
        return None

    def receive(self, connection, message: dict) -> bool:
        if self.terminal_received or self.stop_task is not None:
            return False
        kind = message.get("type")
        if self.modern:
            if not self.matches(connection, message):
                return False
            if self.recover_by is not None:
                if connection is not self.replay_from or time.monotonic() >= self.recover_by:
                    return False
                if kind == "TURN_REPLAY_RESULT":
                    if message.get("status") == "running" and connection.doc_id == self.origin[2]:
                        self.connection = connection
                        self.replay_from = None
                        self.recover_by = None
                        self.wake()
                    else:
                        self.terminal_received = True
                        self.events.put_nowait({"type": "_RESULT_UNKNOWN"})
                    return True
                if kind not in TERMINAL_EVENTS:
                    return False
                self.connection = connection
                self.replay_from = None
                self.recover_by = None
            elif connection is not self.connection or connection.doc_id != self.origin[2]:
                return False
        elif connection is not self.connection or self.recover_by is not None:
            return False
        if kind not in TURN_EVENTS:
            return False
        if kind in TERMINAL_EVENTS:
            self.terminal_received = True
            self.terminal_marker = message.get("swReceivedAt")
        self.events.put_nowait(message)
        return True


class BrowserTransport:
    def __init__(self) -> None:
        self.turns: dict[str, BrowserTurn] = {}
        self.acknowledged: OrderedDict[str, tuple[float, tuple[str, int | None, str], int | None]] = OrderedDict()
        self.uncertain: set[tuple[str, int | str | None, str]] = set()

    def remember_ack(self, turn: BrowserTurn) -> None:
        self.acknowledged[turn.turn_id] = (time.monotonic() + 600, turn.origin, turn.terminal_marker)
        if len(self.acknowledged) > 20:
            self.acknowledged.popitem(last=False)

    def repeat_ack(self, connection, message: dict) -> dict | None:
        turn_id = message.get("turnId")
        stored = self.acknowledged.get(turn_id)
        if not stored or stored[0] <= time.monotonic() or stored[2] != message.get("swReceivedAt"):
            return None
        profile, tab, doc = stored[1]
        if (
            connection.doc_id and connection.profile_id == profile and connection.tab_id == tab
            and message.get("docId") == doc and message.get("tabId") == tab
            and message.get("connEpoch") == connection.conn_epoch
        ):
            return {"type": "TURN_ACK", "turnId": turn_id, "profileId": profile, "swReceivedAt": stored[2],
                    "tabId": tab, "docId": doc, "connEpoch": connection.conn_epoch}
        return None

    def idle_key(self, connection) -> tuple[str, int | str | None, str]:
        profile, tab, doc = turn_identity(connection)
        return profile, tab if doc else connection.client_id, doc

    def needs_idle(self, connection) -> bool:
        return self.idle_key(connection) in self.uncertain
