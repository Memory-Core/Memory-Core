"""Incremental local usage windows. The ledger is read once at startup."""

from __future__ import annotations

import heapq
import itertools
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable


def read_usage_rows(path) -> Iterable[dict[str, Any]]:
    try:
        with path.open(encoding="utf-8") as ledger:
            for line in ledger:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    yield row
    except (OSError, UnicodeError):
        pass


def _counts() -> dict:
    return {"turns": 0, "tool_cards": 0, "est_tokens": 0}


def _totals() -> dict:
    return {**_counts(), "by_model": {}}


def _adjust(total: dict, model: str, values: tuple[int, int, int], direction: int) -> None:
    per_model = total["by_model"].setdefault(model, _counts())
    for field, value in zip(_counts(), values):
        total[field] += direction * value
        per_model[field] += direction * value
    if not any(per_model.values()):
        total["by_model"].pop(model)


class UsageWindows:
    def __init__(self) -> None:
        self.rolling: dict[str, dict] = {}
        self.today: dict[str, dict] = {}
        self.today_date = datetime.now().date()
        self.recent = []
        self.order = itertools.count()

    def _expire(self, now: datetime) -> datetime:
        cutoff = now - timedelta(hours=5)
        while self.recent and self.recent[0][0] < cutoff:
            _, _, profile, model, values = heapq.heappop(self.recent)
            _adjust(self.rolling[profile], model, values, -1)
        local_date = now.astimezone().date()
        if local_date != self.today_date:
            self.today.clear()
            self.today_date = local_date
            # Entries ingested with a future local time still become today's totals.
            for timestamp, _, profile, model, values in self.recent:
                if timestamp.astimezone().date() == local_date:
                    _adjust(self.today.setdefault(profile, _totals()), model, values, 1)
        return cutoff

    def add(self, entry: dict, now: datetime | None = None) -> None:
        profile = entry.get("profile_id")
        model = entry.get("model_label") or "Unknown"
        if not isinstance(profile, str) or not isinstance(model, str):
            return
        try:
            timestamp = datetime.fromisoformat(entry["ts"].replace("Z", "+00:00"))
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            values = (
                int(entry.get("turns") or 1), int(entry.get("tool_cards") or 0),
                int(entry.get("est_in_tokens") or 0) + int(entry.get("est_out_tokens") or 0),
            )
        except (AttributeError, KeyError, TypeError, ValueError):
            return
        cutoff = self._expire(now or datetime.now(timezone.utc))
        if timestamp >= cutoff:
            heapq.heappush(self.recent, (timestamp, next(self.order), profile, model, values))
            _adjust(self.rolling.setdefault(profile, _totals()), model, values, 1)
        if timestamp.astimezone().date() == self.today_date:
            _adjust(self.today.setdefault(profile, _totals()), model, values, 1)

    def summarize(self, profile: str) -> dict:
        self._expire(datetime.now(timezone.utc))
        return {
            "rolling_5h": self._copy(self.rolling.get(profile)),
            "today": self._copy(self.today.get(profile)),
        }

    @staticmethod
    def _copy(total: dict | None) -> dict:
        if total is None:
            return _totals()
        return {**total, "by_model": {model: counts.copy() for model, counts in total["by_model"].items()}}
