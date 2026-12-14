"""Match optional voice envelopes declared by a local transport."""
import json
from pathlib import Path
import re

def _read():
    file = Path(__file__).with_name("transport-envelope.json")
    if not file.is_file():
        return None
    tag = json.loads(file.read_text("utf-8"))["voice"]
    if not isinstance(tag, str) or not re.fullmatch("[A-Z_]{1,64}", tag):
        raise ValueError("Invalid voice envelope name")
    return tag

_tag = _read()
OPEN = "[[" + _tag + "]]" if _tag else None
CLOSE = "[[/" + _tag + "]]" if _tag else None
def strip_markers(text):
    if not _tag:
        return text
    return re.sub(r"(?m)^\s*\[\[/?" + re.escape(_tag) + r"\]\][ \t]*$", "", text)
