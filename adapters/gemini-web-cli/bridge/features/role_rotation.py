"""Native session rotation gates backed by the existing Chat importer's receipt."""
from __future__ import annotations

from contextlib import closing
import json
import re
import sqlite3
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from . import role_hot_ledger
from .role_memory import HotMemorySyncing, read_hot

CHAT_ID = re.compile(r"^https://gemini\.google\.com/app/([A-Za-z0-9_-]+)(?:[?#].*)?$")


@dataclass
class NativeReview:
    conversation: str
    existing_files: frozenset[str] = field(default_factory=frozenset)
    filename: str = ""
    status: str = "started"
    hot_before: dict[str, str] = field(default_factory=dict)
    submitted_digest: str = ""
    notice_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    hot_tracking: bool = False
    authorized: bool = False
    rounds_started: int = 0
    rotation_tab_id: int | None = None
    rotation_doc_id: str = ""
    handoff_pending: bool = False


def review_checkpoint(review):
    return {"status": review.status, "notice_id": review.notice_id,
            "existing_files": sorted(review.existing_files), "filename": review.filename,
            "hot_before": review.hot_before, "submitted_digest": review.submitted_digest,
            "hot_tracking": review.hot_tracking, "authorized": review.authorized,
            "rounds_started": review.rounds_started, "rotation_tab_id": review.rotation_tab_id,
            "rotation_doc_id": review.rotation_doc_id, "handoff_pending": review.handoff_pending}


def restore_review(conversation, row):
    if not isinstance(row, dict):
        raise ValueError("Invalid native review checkpoint.")
    status = row["status"]
    if status not in {"started", "awaiting_artifact", "unverified", "submitted", "rotated"}:
        raise ValueError("Invalid native review checkpoint status.")
    names, hot, notice = row["existing_files"], row["hot_before"], row["notice_id"]
    filename, digest = row["filename"], row["submitted_digest"]
    is_digest = lambda value: isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)
    if (not isinstance(names, list) or not all(isinstance(n, str) and Path(n).name == n for n in names)
            or not isinstance(hot, dict) or not isinstance(notice, str) or not notice):
        raise ValueError("Invalid native review checkpoint data.")
    if set(hot) != {"USER.md", "MEMORY.md", "SELF_NOTE.md", "CURRENT_STATE.md"} or not all(is_digest(v) for v in hot.values()):
        raise ValueError("Missing native review hot baseline.")
    if status in {"submitted", "rotated"} and (not isinstance(filename, str) or not role_hot_ledger.MD_NAME.fullmatch(filename) or not is_digest(digest)):
        raise ValueError("Missing native review artifact identity.")
    # A checkpoint written before native submission can safely be resumed.
    if status == "started" and not (row.get("authorized") is True and row.get("rounds_started") == 0):
        status = "unverified"
    tracking = row.get("hot_tracking", False)
    if type(tracking) is not bool:
        raise ValueError("Invalid native hot tracking flag.")
    authorization = row.get("authorized", False)
    rounds = row.get("rounds_started", 0)
    tab = row.get("rotation_tab_id")
    doc = row.get("rotation_doc_id", "")
    handoff_pending = row.get("handoff_pending", False)
    if (type(authorization) is not bool or type(rounds) is not int or not 0 <= rounds <= 2
            or (tab is not None and (type(tab) is not int or tab < 0)) or not isinstance(doc, str)
            or type(handoff_pending) is not bool):
        raise ValueError("Invalid native review progress.")
    return NativeReview(conversation, frozenset(names), filename, status, hot, digest, notice, tracking,
                        authorization, rounds, tab, doc, handoff_pending)


def current_conversation(ext):
    match = CHAT_ID.fullmatch(ext.url or "")
    return match[1] if match else ""


def at_waterline(cfg, *, estimated_tokens, turns):
    path = Path(cfg["core_root"]) / "config" / "policy.json"
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        policy = settings["automatic_review"]
        ratio = policy["early_ratio"]
        fallback = policy["gemini_estimate_window"]
        hard_tokens, hard_turns = fallback["tokens"], fallback["turns"]
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("Cannot read central automatic-review waterline.") from exc
    if type(ratio) not in {int, Decimal} or not Decimal(".05") < ratio < Decimal(".98"):
        raise ValueError("Invalid central automatic-review waterline.")
    if any(type(value) is not int or value <= 0 for value in (hard_tokens, hard_turns)):
        raise ValueError("Invalid Gemini estimated context window.")
    return estimated_tokens >= hard_tokens * ratio or turns >= hard_turns * ratio


def idle_policy(cfg):
    path = Path(cfg["core_root"]) / "config" / "policy.json"
    values = json.loads(path.read_text(encoding="utf-8-sig"))["automatic_review"]
    seconds = values["idle_seconds"]
    minimum = values.get("idle_min_user_messages", 2)
    if type(minimum) is not int or minimum < 1:
        raise ValueError("Invalid central idle message count.")
    if type(seconds) is not int or seconds <= 0:
        raise ValueError("Invalid central idle review interval.")
    return seconds, minimum


def idle_seconds(cfg):
    return idle_policy(cfg)[0]


def source_paths(cfg):
    conf_path = Path(cfg["chat_import_config"])
    conf = json.loads(conf_path.read_text(encoding="utf-8-sig"))
    if conf.get("bank_id") != cfg["bank"]:
        raise RuntimeError("Chat importer bank does not match the Gemini profile.")
    folder = Path(conf["input_dir"]).resolve(strict=True)
    raw_db = Path(conf["state_db"])
    db = (raw_db if raw_db.is_absolute() else conf_path.parent / raw_db).resolve(strict=True)
    return folder, db


def start_review(cfg, conversation):
    if not conversation:
        raise RuntimeError("No stable Gemini conversation identity for a rotation.")
    folder, _ = source_paths(cfg)
    review = NativeReview(conversation, frozenset(p.name.lower() for p in folder.glob("*.md")),
                          hot_before={name: row["before"] for name, row in read_hot(cfg, meta_only=True).items()},
                          hot_tracking=("core_root" in cfg or "hermes_home" in cfg))
    if review.hot_tracking:
        role_hot_ledger.open_review(cfg, review.notice_id, conversation)
    return review



def record_review(cfg, review, final_text):
    return role_hot_ledger.record_review(cfg, review, final_text, read_hot, HotMemorySyncing, source_paths)


def confirmed(cfg, review):
    return role_hot_ledger.confirmed(cfg, review, source_paths)


class RecentDiscordTurns:
    """Three completed text pairs, scoped to the exact browser profile and chat."""

    def __init__(self):
        self.scope = None
        self.rows = []

    def remember(self, profile, conversation, owner_text, answer, *, owner_files=0, reply_files=0,
                 source_messages=None):
        if not (profile and conversation and (owner_text.strip() or owner_files)):
            return
        scope = (profile, conversation)
        if scope != self.scope:
            self.scope, self.rows = scope, []
        # Drop transport instructions, not the text that was spoken.
        from .transport_envelope import strip_markers
        answer = strip_markers(answer)
        answer = re.sub(r"\[\[sticker:[^\]\r\n]+\]\]", "", answer).strip()
        if answer or reply_files:
            row = {"user": owner_text, "assistant": answer}
            if source_messages:
                row["消息分段"] = [{"messageId": m["messageId"], "characters": len(m["text"]),
                                    "attachmentCount": m["attachmentCount"]} for m in source_messages]
            if owner_files:
                row["user_attachments"] = owner_files
            if reply_files:
                row["assistant_attachments"] = reply_files
            self.rows = (self.rows + [row])[-3:]

    def context(self, profile, conversation):
        if self.scope != (profile, conversation) or not self.rows:
            return ""
        return (
            "[水位轮换前的最近对话｜历史参考]\n"
            + json.dumps(self.rows, ensure_ascii=False)
            + "\n\n"
        )


class RotationDialogue:
    """Local handoff state, separate from the usage ledger and the memory archive."""

    def __init__(self, path: Path):
        self.path = path

    def read(self, profile, conversation):
        recent = RecentDiscordTurns()
        if not self.path.is_file():
            return recent, "", ""
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute(
                "SELECT recent, notice_id, outline FROM dialogue WHERE profile=? AND conversation=?",
                (profile, conversation),
            ).fetchone()
        if row is None:
            return recent, "", ""
        recent.scope = (profile, conversation)
        recent.rows = json.loads(row[0]) if row[0] else []
        return recent, row[1], row[2]

    def write(self, profile, conversation, *, recent=None, notice_id=None, outline=None):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS dialogue (
                profile TEXT, conversation TEXT, recent TEXT, notice_id TEXT DEFAULT '',
                outline TEXT DEFAULT '', PRIMARY KEY (profile, conversation)
            )""")
            db.execute("""INSERT INTO dialogue VALUES (?, ?, ?, COALESCE(?, ''), COALESCE(?, ''))
                ON CONFLICT (profile, conversation) DO UPDATE SET
                    recent=COALESCE(excluded.recent, dialogue.recent),
                    notice_id=CASE WHEN excluded.notice_id='' THEN dialogue.notice_id ELSE excluded.notice_id END,
                    outline=CASE WHEN excluded.notice_id='' THEN dialogue.outline ELSE excluded.outline END
            """, (profile, conversation, None if recent is None else json.dumps(recent, ensure_ascii=False),
                  notice_id, outline))
