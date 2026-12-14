"""Offer the existing MC to the current desktop agent once per checkpoint interval."""

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import UUID

from memory_core._batch_receipts import BatchReceipts
from memory_core.host_ag import resumable_batch, resumed_batch_complete, bind_desktop_prepare as bind_review_cycle
from desktop_context import DESKTOP, has_delivery_marker, native_data_root, read_sample
from memory_core.policy import load_policy
from runtime import STATE


PROMPTS = json.loads(Path(__file__).with_name("prompts.json").read_bytes())

@dataclass(frozen=True)
class Offer:
    checkpoint: int | str
    user_step: int
    cutoff: int
    input_digest: str
    delivery: int = 0

    @property
    def idle(self):
        return isinstance(self.checkpoint, str) and self.checkpoint.startswith("idle:")


def delivery_marker(conversation, checkpoint, delivery=0):
    identity = f"{conversation}:{checkpoint}" + (f":retry:{delivery}" if delivery else "")
    label = sha256(identity.encode()).hexdigest()
    return f"desktop-mc-early-{label[:24]}".encode("ascii")


def desktop_conversation(event):
    conversation = event.get("conversationId")
    if not isinstance(conversation, str) or str(UUID(conversation)) != conversation:
        return None
    artifact = event.get("artifactDirectoryPath")
    if not isinstance(artifact, str):
        return None
    expected = native_data_root(DESKTOP) / "brain" / conversation
    if Path(artifact).resolve() != expected or not expected.is_dir():
        return None
    return conversation


def init_offer_tables(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS antigravity_desktop_mc_offers (
            conversation TEXT NOT NULL, checkpoint INTEGER NOT NULL,
            user_step INTEGER NOT NULL, cutoff INTEGER NOT NULL, input_digest TEXT NOT NULL,
            tokens INTEGER NOT NULL, generator_index INTEGER NOT NULL,
            prepared INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (conversation, checkpoint)
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS antigravity_desktop_mc_calls (
            token TEXT PRIMARY KEY, checkpoint INTEGER NOT NULL,
            user_step INTEGER NOT NULL, cutoff INTEGER NOT NULL, input_digest TEXT NOT NULL
        )
    """)

    db.execute("""CREATE TABLE IF NOT EXISTS antigravity_mc_resume (
        conversation TEXT NOT NULL, checkpoint INTEGER NOT NULL, cutoff INTEGER NOT NULL,
        batch TEXT NOT NULL, PRIMARY KEY(conversation,checkpoint))""")

    db.execute("""CREATE TABLE IF NOT EXISTS antigravity_mc_deliveries (
        conversation TEXT, checkpoint INTEGER, generation INTEGER NOT NULL, PRIMARY KEY(conversation,checkpoint))""")
    db.execute("""CREATE TABLE IF NOT EXISTS antigravity_mc_call_delivery (
        token TEXT PRIMARY KEY, generation INTEGER NOT NULL)""")


def delivery_generation(db, conversation, checkpoint):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='antigravity_mc_deliveries'").fetchone():
        return 0
    found = db.execute("SELECT generation FROM antigravity_mc_deliveries WHERE conversation=? AND checkpoint=?",
                       (conversation, checkpoint)).fetchone()
    return found[0] if found else 0


def record_call_delivery(db, token, generation):
    if generation:
        db.execute("""DELETE FROM antigravity_mc_call_delivery WHERE token NOT IN
                      (SELECT token FROM antigravity_desktop_mc_calls)""")
        db.execute("INSERT INTO antigravity_mc_call_delivery VALUES(?,?)", (token, generation))


def next_delivery(db, conversation, candidate, generation):
    previous = db.execute("""SELECT user_step,cutoff,input_digest,prepared FROM antigravity_desktop_mc_offers
                             WHERE conversation=? AND checkpoint=?""", (conversation, candidate.checkpoint)).fetchone()
    delivery = delivery_generation(db, conversation, candidate.checkpoint)
    cutoff = candidate.cutoff
    if previous and previous[3]:
        # The prior batch has settled. Preserve the pending prefix when the
        # owner input is unchanged, and require a new native marker for it.
        delivery = generation
    if delivery and previous and previous[0] == candidate.user_step and previous[2] == candidate.input_digest:
        cutoff = previous[1]
    return cutoff, delivery


def record_delivery(db, conversation, checkpoint, generation):
    if generation:
        db.execute("INSERT OR REPLACE INTO antigravity_mc_deliveries VALUES(?,?,?)",
                   (conversation, checkpoint, generation))



def attach_desktop_call(db, event, token_digest, conversation, step, input_digest):
    if desktop_conversation(event) != conversation:
        return
    if db.execute("""SELECT 1 FROM sqlite_master
                     WHERE type='table' AND name='antigravity_desktop_mc_offers'""").fetchone() is None:
        return
    offers = db.execute("""
        SELECT checkpoint,user_step,cutoff,input_digest FROM antigravity_desktop_mc_offers
        WHERE conversation=? AND input_digest=? AND cutoff<=?
        ORDER BY cutoff DESC
    """, (conversation, input_digest, step))
    for offer in offers:
        generation = delivery_generation(db, conversation, offer[0])
        if has_delivery_marker(conversation, offer[2], delivery_marker(conversation, offer[0], generation)):
            record_call_delivery(db, token_digest, generation)
            db.execute("INSERT INTO antigravity_desktop_mc_calls VALUES(?,?,?,?,?)", (token_digest, *offer))
            break


def take_desktop_call(db, token_digest):
    if db.execute("""SELECT 1 FROM sqlite_master
                     WHERE type='table' AND name='antigravity_desktop_mc_calls'""").fetchone() is None:
        return None
    row = db.execute("""
        DELETE FROM antigravity_desktop_mc_calls WHERE token=?
        RETURNING checkpoint,user_step,cutoff,input_digest
    """, (token_digest,)).fetchone()
    if row is None:
        return None
    generation = None
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='antigravity_mc_call_delivery'").fetchone():
        generation = db.execute("DELETE FROM antigravity_mc_call_delivery WHERE token=? RETURNING generation",
                                (token_digest,)).fetchone()
    return Offer(*row, generation[0] if generation else 0)


def needs_pressure_review(grants, artifact, offer, *, cli=None):
    """Compare this frozen native prefix to existing source reservations."""
    ledger = grants.with_name("receipts.sqlite")
    if not ledger.is_file():
        return True
    thread = f"antigravity:{artifact.name}"
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='batches'").fetchone():
            return True
        rows = db.execute("SELECT * FROM batches WHERE thread=? AND trigger<>'source_recovery' ORDER BY rowid",
                          (thread,)).fetchall()
        if not rows:
            return True
        from antigravity_host import pressure_snapshot, honor_frozen_envelopes
        snapshot = pressure_snapshot(artifact, offer, cli=cli)
        receipts = BatchReceipts(db)
        honor_frozen_envelopes(receipts, snapshot)
        reserved = {source["message_uid"] for row in rows for source in json.loads(row["sources"])}
        return (any(message["message_uid"] not in reserved for message in snapshot.messages)
                or resumable_batch(receipts, snapshot, rows) is not None)


def bind_desktop_prepare(control, snapshot, offer, args, grants, conversation, *, boundary_prefix="desktop-early"):
    return bind_review_cycle(control, snapshot, offer, args, grants, conversation,
                             init_offer_tables, delivery_generation, boundary_prefix=boundary_prefix)


def can_offer(db, conversation, sample, grants):
    preceding = db.execute("""
        SELECT cutoff,generator_index,prepared FROM antigravity_desktop_mc_offers
        WHERE conversation=? AND checkpoint=?
    """, (conversation, sample.checkpoint_index)).fetchone()
    if preceding is None:
        return True
    previous_cutoff, previous_generation, prepared = preceding
    if sample.generator_index <= previous_generation or max(sample.associated_steps) + 1 < previous_cutoff:
        return False
    if prepared:
        return resumed_batch_complete(grants, db, conversation, sample.checkpoint_index, previous_cutoff)
    delivery = delivery_generation(db, conversation, sample.checkpoint_index)
    marker = delivery_marker(conversation, sample.checkpoint_index, delivery)
    return not has_delivery_marker(conversation, previous_cutoff, marker)


def prepared_for_input(grants, conversation, user_step):
    receipts = grants.with_name("receipts.sqlite")
    if not receipts.is_file():
        return False
    thread = f"antigravity:{conversation}"
    with closing(sqlite3.connect(receipts.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='prepares'").fetchone():
            return False
        return db.execute("SELECT 1 FROM prepares WHERE thread=? AND turn=?",
                          (thread, f"{thread}:{user_step}")).fetchone() is not None


def idle_offer(grants, conversation, current, steps, initial, user_text, digest):
    seconds = load_policy()["automatic_review"]["idle_seconds"]
    if seconds <= 0:
        return None
    prior = max((row for i, row in steps.items() if i < current["step_index"] and row.get("type") == "USER_INPUT"),
                key=lambda row: row["step_index"], default=None)
    if (prior is None or prior.get("source") != "USER_EXPLICIT" or prior.get("status") != "DONE"
            or prior.get("truncated_fields") or not user_text(prior.get("content"))):
        return None
    response = max((row for i, row in steps.items() if prior["step_index"] < i < current["step_index"]
                    and row.get("type") == "PLANNER_RESPONSE" and row.get("status") == "DONE"
                    and row.get("source") == "MODEL" and row.get("content") and not row.get("truncated_fields")),
                   key=lambda row: row["step_index"], default=None)
    if response is None:
        return None
    now, last = (datetime.fromisoformat(row["created_at"]) for row in (current, response))
    if now.utcoffset() is None or last.utcoffset() is None or (now - last).total_seconds() < seconds:
        return None
    if prepared_for_input(grants, conversation, prior["step_index"]):
        return None
    checkpoint = f"idle:{prior['step_index']}"
    with closing(sqlite3.connect(grants, timeout=2)) as db, db:
        init_offer_tables(db)
        written = db.execute("""INSERT OR IGNORE INTO antigravity_desktop_mc_offers
            (conversation,checkpoint,user_step,cutoff,input_digest,tokens,generator_index)
            VALUES(?,?,?,?,?,0,?)""", (conversation, checkpoint, current["step_index"], current["step_index"],
                                         digest(user_text(current["content"]).encode()), initial)).rowcount
    if not written:
        return None
    marker = delivery_marker(conversation, checkpoint).decode("ascii")
    return {"systemMessage": {"systemMessage": PROMPTS["idle"].format(marker)}}


def post_invocation(event, grants, user_text, digest):
    conversation = desktop_conversation(event)
    initial = event.get("initialNumSteps")
    text = user_text(event.get("lastUserInput"))
    if conversation is None or type(initial) is not int or not isinstance(text, str):
        return {}
    from antigravity_lifecycle import reconcile_desktop_pending

    reconcile_desktop_pending(grants.with_name("receipts.sqlite"), DESKTOP,
                              thread=f"antigravity:{conversation}")
    sample = read_sample(conversation)
    if (sample is None or not sample.reached_early_limit or not sample.has_usage
            or sample.checkpoint_index is None or sample.last_user_step is None
            or not sample.associated_steps):
        return {}
    if not sample.last_user_step < initial <= min(sample.associated_steps):
        return {}
    cutoff = max(sample.associated_steps) + 1
    with closing(sqlite3.connect(grants, timeout=2)) as db, db:
        init_offer_tables(db)
        if not can_offer(db, conversation, sample, grants):
            return {}
        candidate = Offer(sample.checkpoint_index, sample.last_user_step, cutoff, digest(text.encode()))
        cutoff, delivery = next_delivery(db, conversation, candidate, sample.generator_index)
        offer = Offer(candidate.checkpoint, candidate.user_step, cutoff, candidate.input_digest, delivery)
        if not needs_pressure_review(grants, native_data_root(DESKTOP) / "brain" / conversation, offer):
            return {}
        db.execute("BEGIN IMMEDIATE")
        if not can_offer(db, conversation, sample, grants):
            return {}
        if next_delivery(db, conversation, candidate, sample.generator_index) != (cutoff, delivery):
            return {}
        record_delivery(db, conversation, sample.checkpoint_index, delivery)
        marker = delivery_marker(conversation, sample.checkpoint_index, delivery)
        db.execute("""
            INSERT INTO antigravity_desktop_mc_offers
                (conversation,checkpoint,user_step,cutoff,input_digest,tokens,generator_index)
            VALUES(?,?,?,?,?,?,?) ON CONFLICT(conversation,checkpoint) DO UPDATE SET
                user_step=excluded.user_step,cutoff=excluded.cutoff,input_digest=excluded.input_digest,
                tokens=excluded.tokens,generator_index=excluded.generator_index,prepared=0
        """, (conversation, sample.checkpoint_index, sample.last_user_step, cutoff,
              digest(text.encode()), sample.tokens, sample.generator_index))
    return {"injectSteps": [{"systemMessage": {"systemMessage": (
        PROMPTS["pressure"].format(marker.decode('ascii'))
    )}}], "terminationBehavior": "force_continue"}


def main():
    from memory_core.common import digest
    from antigravity_host import user_text

    grants = STATE / "native-calls.sqlite"
    try:
        result = post_invocation(json.load(sys.stdin.buffer), grants, user_text, digest)
    except (IndexError, KeyError, OSError, TypeError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(f"Desktop Memory Control event failed ({type(error).__name__}).", file=sys.stderr)
        raise SystemExit(1) from None
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
