"""Read the desktop language server's persisted context sample without decoding messages."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from fractions import Fraction
from math import ceil
import json
from pathlib import Path
import sqlite3
from uuid import UUID

from memory_core.policy import load_policy
from runtime import SETTINGS


DESKTOP = Path(SETTINGS["desktop"])


def native_data_root(root):
    """Accept only directory junctions recorded by the local registration."""
    root = Path(root)
    resolved = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("native data root is not a directory")
    if resolved == root:
        return resolved
    for logical_key, target_key in (("desktop", "desktop_target"), ("cli_data", "cli_data_target")):
        if SETTINGS.get(logical_key) and root == Path(SETTINGS[logical_key]):
            approved = Path(SETTINGS[target_key])
            if root.is_junction() and resolved == approved and not approved.is_junction():
                return resolved
    raise ValueError("unexpected native data root redirect")


def varint(data, offset):
    value = 0
    for shift in range(0, 70, 7):
        byte = data[offset]
        offset += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, offset
    raise ValueError("invalid native protobuf varint")


def select_fields(data, wanted):
    """Skip all fields except the explicitly selected numeric metadata path."""
    data = memoryview(data)
    result = {}
    offset = 0
    while offset < len(data):
        tag, offset = varint(data, offset)
        number, wire = divmod(tag, 8)
        if wire == 0:
            value, offset = varint(data, offset)
        elif wire == 2:
            length, offset = varint(data, offset)
            value = data[offset:offset + length] if number in wanted else None
            offset += length
        elif wire in (1, 5):
            offset += 8 if wire == 1 else 4
            value = None
        else:
            raise ValueError("unexpected native protobuf wire type")
        if offset > len(data):
            raise ValueError("incomplete native protobuf field")
        if number in wanted:
            result.setdefault(number, []).append(value)
    return result


def nested(parent, number, wanted):
    raw = parent.get(number, [])
    if raw and not isinstance(raw[-1], memoryview):
        raise ValueError("invalid native protobuf message field")
    return select_fields(raw[-1], wanted) if raw else {}


def number(parent, key):
    value = parent.get(key, [None])[-1]
    return value if type(value) is int else None


def step_indices(generator):
    for item in generator.get(2, []):
        if type(item) is int:
            yield item
            continue
        offset = 0
        while offset < len(item):
            value, offset = varint(item, offset)
            yield value


@dataclass(frozen=True)
class ContextSample:
    generator_index: int
    associated_steps: tuple[int, ...]
    last_user_step: int | None
    last_step: int | None
    model: int | None
    tokens: int | None
    runtime_limit: int | None
    checkpoint_index: int | None
    has_usage: bool

    @property
    def early_limit(self):
        if type(self.runtime_limit) is not int or self.runtime_limit <= 0:
            return None
        ratio = load_policy()["automatic_review"]["antigravity_native_compression_ratio"]
        return ceil(self.runtime_limit * Fraction(str(ratio)))

    @property
    def reached_early_limit(self):
        if type(self.model) is not int or self.model <= 0 or type(self.tokens) is not int or self.tokens <= 0:
            return False
        limit = self.early_limit
        return limit is not None and self.tokens >= limit


def conversation_database(conversation, desktop=DESKTOP):
    if str(UUID(conversation)) != conversation:
        raise ValueError("invalid desktop conversation ID")
    path = native_data_root(desktop) / "conversations" / (conversation + ".db")
    if not path.is_file() or path.resolve() != path:
        return None
    return path


def checkpoint_ordinal(db, start, steps):
    if 2 in start:
        value = number(start, 2)
        if value == 2**64 - 1:
            return -1
        return value if value is not None and 0 <= value < 2**63 else None

    # Proto3 omits ordinal zero. Prove that this generation actually starts
    # at the first completed checkpoint in the same trajectory snapshot.
    anchor = number(start, 1)
    if len(start.get(1, ())) != 1 or anchor is None or not steps:
        return None
    if not 0 <= anchor < min(steps) <= max(steps) < 2**63:
        return None
    checkpoints = db.execute(
        "SELECT idx FROM steps WHERE step_type=23 AND status=3 AND idx<? ORDER BY idx LIMIT 2",
        (max(steps),),
    ).fetchall()
    if checkpoints != [(anchor,)]:
        return None
    required = set(steps)
    present = {idx: (kind, status) for idx, kind, status in db.execute(
        "SELECT idx,step_type,status FROM steps WHERE idx BETWEEN ? AND ?", (min(steps), max(steps))
    ) if idx in required}
    if present.keys() != required or any(kind in (14, 23) for kind, _ in present.values()):
        return None
    return 0 if any(status == 3 and kind != 101 for kind, status in present.values()) else None


def read_sample(conversation, desktop=DESKTOP):
    path = conversation_database(conversation, desktop)
    if path is None:
        return None
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.4)) as db:
        db.execute("BEGIN")
        registered = db.execute("SELECT cascade_id FROM trajectory_meta LIMIT 2").fetchall()
        if registered != [(conversation,)]:
            return None
        row = db.execute("SELECT idx, data FROM gen_metadata ORDER BY idx DESC LIMIT 1").fetchone()
        if row is None:
            return None
        last_step, last_user = db.execute("""
            SELECT MAX(idx), MAX(CASE WHEN step_type=14 AND status=3 THEN idx END) FROM steps
        """).fetchone()
        return decode_generation(db, row, last_user, last_step)


def decode_generation(db, row, last_user, last_step):
    """Decode a generation in the caller's identity-checked native read transaction."""
    generator = select_fields(row[1], {1, 2})
    chat = nested(generator, 1, {3, 4, 9})
    usage = nested(chat, 4, {2, 5})
    start = nested(chat, 9, {1, 2, 10})
    context = nested(start, 10, {1, 4})
    steps = tuple(step_indices(generator))
    # A merged/repeated message could contain an ordinal in an earlier part.
    # Only infer the default for an unambiguous singular parent chain.
    single_start = len(generator.get(1, ())) == len(chat.get(9, ())) == len(start.get(10, ())) == 1
    checkpoint = checkpoint_ordinal(db, start, steps) if context and (2 in start or single_start) else None
    return ContextSample(row[0], steps, last_user, last_step,
                         number(chat, 3), number(context, 1), number(context, 4), checkpoint,
                         bool((number(usage, 2) or 0) + (number(usage, 5) or 0)))


def has_delivery_marker(conversation, cutoff, marker):
    path = conversation_database(conversation)
    if path is None:
        return False
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.4)) as db:
        for payload, metadata in db.execute("""
            SELECT step_payload,metadata FROM steps WHERE idx>=? AND step_type=101 AND status=3
        """, (cutoff,)):
            if not payload or not metadata or number(select_fields(metadata, {3}), 3) != 6:
                continue
            message = nested(select_fields(payload, {114}), 114, {1}).get(1, [])
            if message and marker in bytes(message[-1]):
                return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("conversation")
    args = parser.parse_args()
    sample = read_sample(args.conversation)
    print(json.dumps(vars(sample) if sample else {}))


if __name__ == "__main__":
    main()
