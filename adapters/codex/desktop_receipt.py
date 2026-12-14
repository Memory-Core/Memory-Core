"""Deliver a verified host receipt to the local Windows user."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess


def show(host, batch, text):
    if os.name != "nt" or host not in ("codex","antigravity") or not isinstance(batch,str):
        return False
    try:
        powershell = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
        data = {"host":host,"tag":sha256(batch.encode()).hexdigest()[:16],"text":text}
        result = subprocess.run([str(powershell),"-NoProfile","-NonInteractive","-ExecutionPolicy","Bypass",
                                 "-File",str(Path(__file__).with_suffix(".ps1"))],
                                input=json.dumps(data,ensure_ascii=True).encode("ascii"),
                                capture_output=True, timeout=8,creationflags=subprocess.CREATE_NO_WINDOW)
        return result.returncode == 0 and b"confirmed" in result.stdout
    except (KeyError,OSError,subprocess.TimeoutExpired):
        return False
