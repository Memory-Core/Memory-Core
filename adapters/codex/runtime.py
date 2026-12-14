"""Load the role and state location supplied by this host's installed registration."""
import json
from pathlib import Path
import sys

ADAPTER = Path(__file__).resolve().parent
CORE = ADAPTER.parents[1] / "core"


def configure(settings):
    global SETTINGS, ROLE, STATE
    settings = Path(settings).resolve(strict=True)
    STATE = settings.parent
    if settings.name != "settings.json" or STATE.parent != CORE / "state/adapters" / ADAPTER.name:
        raise ValueError("unexpected desktop configuration location")
    SETTINGS = json.loads(settings.read_text(encoding="utf-8-sig"))
    ROLE = SETTINGS["role"]
    sys.path.insert(0, str(CORE / "src"))

