"""Supervise one loopback bridge for the installed CLI profile."""
from contextlib import contextmanager
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Thread
import time
from uuid import uuid4


LEDGERS = ("gemini-web-receipts.sqlite", "rotation-dialogue.sqlite")
LEDGER_HISTORY = "memory-core-ledgers.json"


def logs_dir(host):
    logs = host / "logs"
    if logs.resolve() != logs:
        raise ValueError(f"Redirected Gemini Web CLI logs: {logs}")
    logs.mkdir(exist_ok=True)
    return logs


@contextmanager
def bridge_lock(host, name, *, wait=0):
    path = logs_dir(host) / name
    if path.resolve() != path:
        raise ValueError(f"Redirected Gemini Web CLI lock: {path}")
    deadline = time.monotonic() + wait
    with path.open("a+b") as lock:
        while True:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError as error:
                if error.errno != 13:
                    raise
                if time.monotonic() >= deadline:
                    yield False
                    return
                time.sleep(.1)
        yield True


def profile_lock(host):
    return bridge_lock(host, "service.lock")


def bridge_enabled(host):
    path = logs_dir(host) / "bridge-intent"
    if path.resolve() != path:
        raise ValueError(f"Redirected Gemini Web CLI bridge intent: {path}")
    try:
        intent = path.read_bytes()
    except FileNotFoundError:
        return True
    if intent not in (b"run", b"stop"):
        raise ValueError(f"Invalid Gemini Web CLI bridge intent: {path}")
    return intent == b"run"


def set_bridge_enabled(host, enabled):
    if enabled == bridge_enabled(host):
        return
    path = logs_dir(host) / "bridge-intent"
    pending = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    pending.write_bytes(b"run" if enabled else b"stop")
    for attempt in range(10):
        try:
            os.replace(pending, path)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.025)


def recorded_ledgers(logs):
    path = logs / LEDGER_HISTORY
    if path.resolve() != path:
        raise ValueError(f"Redirected Gemini Web CLI ledger history: {path}")
    if not path.exists():
        return set()
    saved = json.loads(path.read_bytes())
    if not isinstance(saved, list) or any(name not in LEDGERS for name in saved):
        raise ValueError(f"Invalid Gemini Web CLI ledger history: {path}")
    return set(saved)


def remember_ledgers(logs, *, best_effort=False):
    try:
        observed = recorded_ledgers(logs)
        _remember_ledgers(logs, observed)
    except (ValueError, OSError) as error:
        if not best_effort:
            raise
        print(f"Could not update Gemini Web CLI ledger history: {error}", file=sys.stderr)


def _remember_ledgers(logs, observed):
    current = observed | {name for name in LEDGERS if (logs / name).is_file()}
    if current != observed:
        path = logs / LEDGER_HISTORY
        pending = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        pending.write_text(json.dumps(sorted(current)), encoding="utf-8")
        os.replace(pending, path)


def run_bridge(host):
    os.environ["GEMINI_BRIDGE_ROOT"] = str(host)
    os.environ["PYTHONUTF8"] = "1"
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    with profile_lock(host) as acquired:
        if not acquired or not bridge_enabled(host):
            return
        logs = logs_dir(host)
        remember_ledgers(logs, best_effort=True)
        import uvicorn
        from bridge.server import app, state

        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=state.config["port"],
                                              ws="websockets-sansio", log_level="warning", access_log=False))
        finished = Event()

        def shutdown():
            set_bridge_enabled(host, False)
            server.should_exit = True

        def observe_stop():
            while not finished.wait(.25):
                if not bridge_enabled(host):
                    server.should_exit = True
                    return

        state.request_shutdown = shutdown
        observer = Thread(target=observe_stop, daemon=True)
        observer.start()
        try:
            server.run()
        finally:
            finished.set()
            observer.join()
            remember_ledgers(logs, best_effort=True)


def supervise(host):
    with bridge_lock(host, "supervisor.lock") as acquired:
        if not acquired:
            return
        worker = [sys.executable, "-IB", str(Path(__file__).resolve()), str(host), "--worker"]
        attempts = 0
        while bridge_enabled(host):
            started = time.monotonic()
            result = subprocess.run(worker, cwd=host, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
            if not bridge_enabled(host):
                return
            if time.monotonic() - started >= 60:
                attempts = 0
            attempts += 1
            if attempts >= 5:
                print("Local bridge stopped repeatedly. Run an entry command to retry.", file=sys.stderr)
                return
            print(f"Local bridge exited ({result.returncode}). Retrying after {attempts} s.", file=sys.stderr)
            for _ in range(attempts * 4):
                if not bridge_enabled(host):
                    return
                time.sleep(.25)


def main():
    host = Path(sys.argv[1]).resolve(strict=True)
    if sys.argv[2:] == ["--worker"]:
        run_bridge(host)
    else:
        supervise(host)


if __name__ == "__main__":
    main()
