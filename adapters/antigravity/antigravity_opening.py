"""Keep the five Core originals resident across Antigravity user turns."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3

from memory_core import hot


def opening_once(state, conversation, role, language, rows, initial, *, check_originals):
    # A completed native CHECKPOINT starts a new context window, including
    # when it lands between two invocations of the same user turn.
    checkpoint = max(
        (i for i, row in rows.items() if i < initial
         and (row.get("type"), row.get("source"), row.get("status")) == ("CHECKPOINT", "SYSTEM", "DONE")),
        default=-1,
    )
    epoch = f"{checkpoint}:{rows.get(checkpoint, {}).get('created_at', '')}"
    state = Path(state)
    state.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(state / "opening-state.sqlite", timeout=1)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS openings (
            conversation TEXT PRIMARY KEY, epoch TEXT NOT NULL, fingerprint TEXT NOT NULL,
            boundary INTEGER NOT NULL)""")
        lookup = "SELECT epoch,fingerprint,boundary FROM openings WHERE conversation=?"
        previous = db.execute(lookup, (conversation,)).fetchone()
        if previous and (initial < previous[2] or (not check_originals and previous[0] == epoch)):
            return ""
        packet = hot.bootstrap(role)
        if "error" in packet:
            raise ValueError(packet["error"])
        files = {hot.SOUL_FILE: packet["soul"], **packet["hot_files"]}
        if not all(isinstance(row.get("content"), str) for row in files.values()):
            return ""
        opening = hot.format_context(files, language=language)
        identity = sha256(opening.encode("utf-8")).hexdigest()
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(lookup, (conversation,)).fetchone()
        if previous and (previous[:2] == (epoch, identity) or initial < previous[2]):
            return ""
        # Upgrade an existing conversation from the native copy of its
        # last full injection. A checkpoint invalidates earlier copies.
        # When the originals change, refresh even if they later revert.
        delivered = not previous and any(
            checkpoint < i < initial
            and (row.get("type"), row.get("source"), row.get("status")) == ("SYSTEM_MESSAGE", "SYSTEM_SDK", "DONE")
            and isinstance(row.get("content"), str) and opening in row["content"]
            for i, row in rows.items()
        )
        db.execute("""INSERT INTO openings VALUES(?,?,?,?)
            ON CONFLICT(conversation) DO UPDATE SET epoch=excluded.epoch,
                fingerprint=excluded.fingerprint,boundary=excluded.boundary""",
                   (conversation, epoch, identity, initial))
    return "" if delivered else opening
