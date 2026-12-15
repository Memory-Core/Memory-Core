"""Wake only completed, closed CLI sessions. Use a private copy of the native branch."""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import time


def table(db):
    db.execute("""CREATE TABLE IF NOT EXISTS idle_cli(
        host TEXT, sid TEXT, run TEXT, stop REAL, ended INTEGER, path TEXT,
        cwd TEXT, binding TEXT, stamp INTEGER, size INTEGER, ready INTEGER,
        PRIMARY KEY(host,sid))""")


def binding(host):
    return sha256((host / "provider.json").read_bytes() +
                  (host / "memory-core-binding.json").read_bytes()).hexdigest()


def closed(db, host, run, sid, path, cwd):
    table(db)
    if not cwd or not path.is_file() or not db.execute(
            "SELECT 1 FROM run_prompts WHERE run=? AND sid=?", (run, sid)).fetchone():
        return
    last = db.execute("SELECT rowid,event,stamp FROM events WHERE sid=? ORDER BY rowid DESC LIMIT 2",
                      (sid,)).fetchall()
    if len(last) < 2 or last[0][1] != "SessionEnd" or last[1][1] != "Stop":
        return
    db.execute("INSERT OR REPLACE INTO idle_cli VALUES(?,?,?,?,?,?,?,?,0,0,0)",
               (str(host), sid, run, last[1][2], last[0][0], str(path), cwd, binding(host)))


def exited(db, host, run, ok):
    table(db)
    if ok:
        for row in db.execute("SELECT sid,path FROM idle_cli WHERE host=? AND run=?", (str(host), run)).fetchall():
            path = Path(row["path"])
            if path.is_file():
                stat = path.stat()
                db.execute("UPDATE idle_cli SET stamp=?,size=?,ready=1 WHERE host=? AND run=? AND sid=?",
                           (stat.st_mtime_ns, stat.st_size, str(host), run, row["sid"]))
    else:
        db.execute("DELETE FROM idle_cli WHERE host=? AND run=?", (str(host), run))
    db.commit()
    if db.execute("SELECT 1 FROM idle_cli WHERE host=? AND ready=1", (str(host),)).fetchone():
        subprocess.Popen([sys.executable, "-IB", str(Path(__file__).resolve()), str(host), "wait"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=host, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def current(c, db, row):
    path = Path(row["path"])
    if not path.is_file() or not Path(row["cwd"]).is_dir():
        return False
    stat = path.stat()
    last = db.execute("SELECT max(rowid) FROM events WHERE sid=?", (row["sid"],)).fetchone()[0]
    return (row["ended"] == last and row["binding"] == binding(c.HOST)
            and row["stamp"] == stat.st_mtime_ns and row["size"] == stat.st_size)


def resume(c, db, row):
    import launch
    sid, path = row["sid"], Path(row["path"])
    if not current(c, db, row) or c.cycles.active(db, sid):
        return
    model = None
    with path.open("rb") as stream:
        for line in stream:
            item = json.loads(line)
            if item.get("type") == "assistant" and not item.get("isSidechain") and item.get("sessionId") == sid:
                model = item["message"].get("model")
    if not model or model.startswith("<"):
        return
    with tempfile.TemporaryDirectory(dir=c.HOST, prefix="idle-") as temp:
        shadow = Path(temp)
        target = shadow / "profile/projects" / path.parent.name / path.name
        target.parent.mkdir(parents=True)
        target.write_bytes(path.read_bytes())
        for name in ("memory-settings.json", "memory-mcp.json"):
            settings = json.loads((c.HOST / name).read_bytes())
            # Replace the exact profile argument after decoding escaped Unicode and Windows paths.
            groups = [settings["mcpServers"]["memory_core"]] if name == "memory-mcp.json" else [
                hook for entries in settings["hooks"].values() for group in entries for hook in group["hooks"]]
            for hook in groups:
                args = hook.get("args", [])
                for i, arg in enumerate(args):
                    if arg in (str(c.HOST), c.HOST.as_posix()):
                        args[i] = shadow.as_posix()
            settings.pop("statusLine", None)
            (shadow / name).write_text(json.dumps(settings), "utf-8")
        # This isolated review must not arm another timer or trigger compaction.
        (shadow / "memory-core-binding.json").write_text(json.dumps(dict(c.BIND, idle=False, watermark=False)), "utf-8")

        class Profile:
            def __truediv__(self, name):
                return (c.HOST if name == "provider.json" else shadow) / name

            def __str__(self):
                return str(shadow)

        if not current(c, db, row):
            return
        cycle = c.cycles.rotation(db, sid, path, c.history, c.control, False, c.CAPS, idle_before=row["stop"])
        if not cycle or cycle["phase"] != "review" or not cycle["boundary"].startswith("claude-idle:"):
            return
        if not current(c, db, row):
            return
        tools = ",".join(c.PREFIX + name for name in ("prepare", "submit", "status", "source"))
        os.environ["MC_CLAUDE_IDLE"] = sid
        try:
            launch.main(Profile(), ["--workdir", row["cwd"], "-p", "--resume", sid, "--model", model,
                                    "--tools", "Read", "--allowedTools", tools, "--", c.NOTICE + cycle["batch"]])
        finally:
            os.environ.pop("MC_CLAUDE_IDLE", None)
        c.cycles.rotation(db, sid, path, c.history, c.control, False, c.CAPS)


def wait(c):
    # At most one sleeper per profile, stopped as soon as its queue is empty.
    import msvcrt
    with (c.HOST / "idle.lock").open("a+b") as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return
        while binding(c.HOST) == initial and c.BIND.get("idle") is True:
            with c.ledger() as db:
                row = db.execute("SELECT * FROM idle_cli WHERE host=? AND ready=1 ORDER BY stop LIMIT 1",
                                 (str(c.HOST),)).fetchone()
                if not row:
                    return
                seconds = c.policy.load_policy()["automatic_review"]["idle_seconds"]
                if type(seconds) is not int or seconds < 1:
                    return
                delay = row["stop"] + seconds - time.time()
                if delay <= 0:
                    if db.execute("DELETE FROM idle_cli WHERE host=? AND sid=? AND ended=?",
                                  (str(c.HOST),row["sid"],row["ended"])).rowcount:
                        db.commit()
                        try:
                            resume(c, db, row)
                        except Exception as exc:
                            c.record(db, row["sid"], "IdleFailure", type(exc).__name__)
                    continue
            time.sleep(min(60, delay))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import entry
    initial = binding(entry.HOST)
    wait(entry)

