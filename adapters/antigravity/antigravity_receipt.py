"""Consume a bound, persisted finish only at its native tool-result boundary."""
import json
import sqlite3
import sys
import time
from contextlib import closing
from memory_core.common import digest
from memory_core.review_turns import deliver_receipt, finish_program_turn
from pathlib import Path
from uuid import UUID
from runtime import SETTINGS, STATE


DESKTOP_CHANNEL = "antigravity-desktop"


def pending_message(batch, language):
    if language == "en":
        return f"Memory saved (batch {batch}). Desktop popup pending."
    return f"记忆已保存（批号 {batch}），弹窗待送。"


def desktop_receipt_pending(db, batch, *, receipts=None):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='mc21_desktop_receipt_queue'").fetchone():
        return False
    if not db.execute("SELECT 1 FROM mc21_desktop_receipt_queue WHERE batch=?", (batch,)).fetchone():
        return False
    # An acknowledged popup may still have a queue row if cleanup was interrupted.
    if receipts is not None and receipts.execute(
            "SELECT 1 FROM sqlite_master WHERE name='review_receipt_delivery'").fetchone():
        return not receipts.execute("SELECT 1 FROM review_receipt_delivery "
                                    "WHERE batch=? AND channel=? AND delivered=1",
                                    (batch, DESKTOP_CHANNEL)).fetchone()
    return True


def arm(db, conversation, step, input_digest, brain, cli_brain, operation, result):
    from antigravity_host import original_journal
    journal = original_journal(brain, conversation, cli_brain)
    if journal.parents[3] != brain:
        return
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS mc21_finished(
          conversation TEXT PRIMARY KEY, step INTEGER, input_digest TEXT, journal TEXT,
          operation TEXT, batch TEXT, display TEXT, expires REAL)""")
        db.execute("INSERT OR REPLACE INTO mc21_finished VALUES(?,?,?,?,?,?,?,?)",
                   (conversation, step, input_digest, str(journal), operation, result["batch"],
                    result["display"], time.time() + 180))


def flush_desktop_receipt(path, *, batch=None):
    """Submit at most one locally verified, pending desktop notification."""
    if not path.is_file():
        return
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=1)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='mc21_desktop_receipt_queue'").fetchone():
            return
        pending = db.execute("SELECT batch,display FROM mc21_desktop_receipt_queue "
                             "WHERE (? IS NULL OR batch=?) ORDER BY rowid LIMIT 1", (batch, batch)).fetchone()
        if not pending:
            return
        batch, display = pending
        from desktop_receipt import show

        outcome = deliver_receipt(path.with_name("receipts.sqlite"), batch, DESKTOP_CHANNEL,
                                  lambda: show("antigravity", batch, display))
        if outcome in ("delivered", "already_delivered"):
            with db:
                db.execute("DELETE FROM mc21_desktop_receipt_queue WHERE batch=?", (batch,))
        return outcome


def queue_desktop_receipt(db, conversation, step, batch, display):
    with db:
        if not db.execute("DELETE FROM mc21_finished WHERE conversation=? AND step=? AND batch=?",
                          (conversation, step, batch)).rowcount:
            return False
        if (db.execute("SELECT 1 FROM sqlite_master WHERE name='native_terminal_sent'").fetchone()
                and db.execute("SELECT 1 FROM native_terminal_sent WHERE batch=?", (batch,)).fetchone()):
            return True
        db.execute("""CREATE TABLE IF NOT EXISTS mc21_desktop_receipt_queue(
            batch TEXT PRIMARY KEY, display TEXT NOT NULL)""")
        db.execute("INSERT OR IGNORE INTO mc21_desktop_receipt_queue VALUES(?,?)", (batch, display))
    return True


def matches_result(tool, batch, display):
    if tool.get("type") != "GENERIC" or tool.get("status") != "DONE":
        return False
    content = tool.get("content")
    if not isinstance(content, str):
        return False
    # Native journal renders the result as a JSON line after the tool header.
    for line in reversed(content.splitlines()):
        if not line.lstrip().startswith("{"):
            continue
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if (isinstance(value, dict) and value.get("batch") == batch
                and value.get("display") == display and value.get("complete") is True):
            return True
    return False


def before_model(path, event):
    conversation = event.get("conversationId")
    from desktop_early import desktop_conversation

    local_desktop = False
    if path == (STATE / "native-calls.sqlite").resolve():
        try:
            local_desktop = bool(desktop_conversation(event))
        except (OSError, TypeError, ValueError):
            pass
    if local_desktop and event.get("invocationNum") == 0:
        flush_desktop_receipt(path)
    if (type(event.get("invocationNum")) is not int or event["invocationNum"] < 1 or
            not isinstance(conversation, str) or str(UUID(conversation)) != conversation or not path.is_file()):
        return {}
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=1)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='mc21_finished'").fetchone():
            return {}
        marker = db.execute("SELECT step,input_digest,journal,operation,batch,display FROM mc21_finished "
                            "WHERE conversation=? AND expires>?", (conversation, time.time())).fetchone()
        if not marker:
            return {}
        step, input_digest, journal, op, batch, display = marker
        # Compare the live host event to its exact persisted native journal. A new
        # user message (even identical text) or any later model step invalidates this finish.
        from antigravity_host import read_native_journal, user_text
        from antigravity_lifecycle import last_user_step
        text = user_text(event.get("lastUserInput"))
        journal_path = Path(journal)
        if (not isinstance(text,str) or digest(text.encode()) != input_digest or
                journal_path.parents[2] != Path(event["artifactDirectoryPath"]).resolve()):
            return {}
        rows = read_native_journal(journal_path)
        last = max(rows, default=-1)
        if last not in (step, step + 1) or event.get("initialNumSteps") != last + 1:
            return {}
        planner, tool = rows.get(last - 1, {}), rows[last]
        calls = planner.get("tool_calls") or []
        if (planner.get("type") != "PLANNER_RESPONSE" or len(calls) != 1 or
                calls[0].get("name") != "mcp_memory_control_" + op or
                not matches_result(tool, batch, display)):
            return {}
        user_step = last_user_step(rows)
        if (not 0 <= user_step < last - 1 or rows[user_step].get("truncated_fields")
                or user_text(rows[user_step].get("content")) != text):
            return {}
        thread = f"antigravity:{conversation}"
        if not finish_program_turn(path.with_name("receipts.sqlite"), thread, f"{thread}:{user_step}", batch):
            return {}
        if not queue_desktop_receipt(db, conversation, step, batch, display):
            return {}
        reply = {"terminationBehavior": "terminate"}
        if desktop_receipt_pending(db, batch):
            outcome = "pending"
            if local_desktop:
                try:
                    outcome = flush_desktop_receipt(path, batch=batch)
                except (OSError, sqlite3.Error):
                    pass
            if outcome in ("pending", "busy"):
                from memory_core.policy import load_policy

                language = SETTINGS.get("language") or load_policy().get("language", "zh")
                reply["injectSteps"] = [{"systemMessage": {"systemMessage": pending_message(batch, language)}}]
        return reply


if __name__ == "__main__":
    try:
        reply = before_model(Path(sys.argv[1]).resolve(), json.load(sys.stdin.buffer))
    except (IndexError, KeyError, TypeError, ValueError, OSError, sqlite3.Error):
        reply = {}
    sys.stdout.buffer.write(json.dumps(reply,ensure_ascii=True).encode("ascii"))
