"""Load stable role originals and delegate recall to the installed Core."""

import asyncio
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
from threading import Lock, Thread

ORIGINS = {"cli", "discord"}
DEFAULT_BOOTSTRAP_GUIDE = {
    "zh": (
        "使用记忆工具时，通过 Local Shell Mcp 加载 memory-core-web-cli 技能\n"
        "新对话开局：收到第一条消息后，先按技能说明调用 memory(\"bootstrap\") 读取角色人格和四份最新热记忆，再回复用户。"
    ),
    "en": (
        "When using memory tools, load the memory-core-web-cli skill via Local Shell Mcp.\n"
        "New conversation opening: after receiving the first message, call memory(\"bootstrap\") as instructed by the skill to load the role persona and all four latest hot memory files before replying to the user."
    ),
}


class HotMemorySyncing(RuntimeError):
    pass


class MemoryWorker:
    def __init__(self, config):
        self.core_root = config["core_root"]
        self.role = config["role"]
        self.python = config["core_python"]
        self.lock = Lock()
        self.process = None
        self.responses = None

    def start(self):
        env = dict(os.environ, PYTHONUTF8="1")
        self.process = subprocess.Popen(
            [self.python, "-B", str(Path(__file__).with_name("role_recall.py")), "serve"],
            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            encoding="utf-8", bufsize=1, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.responses = Queue()
        Thread(target=self.read_responses, args=(self.process.stdout, self.responses),
               name="native-memory-results", daemon=True).start()

    @staticmethod
    def read_responses(stdout, responses):
        try:
            with stdout:
                for line in stdout:
                    responses.put(line)
        finally:
            responses.put(None)

    def call(self, operation, payload, timeout):
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                self.stop()
                self.start()
            body = {"operation": operation, **payload}
            body.update(core_root=self.core_root, role=self.role)
            request = json.dumps(body)
            try:
                self.process.stdin.write(request + "\n")
                self.process.stdin.flush()
                reply = self.responses.get(timeout=timeout)
            except Empty as exc:
                self.stop()
                raise TimeoutError("Memory worker timed out.") from exc
            except OSError:
                self.stop()
                raise
            if not reply:
                self.stop()
                raise RuntimeError("The installed memory worker stopped.")
            result = json.loads(reply)
            if result.get("error") == "sync_in_progress":
                raise HotMemorySyncing("Shared hot memories are being synced.")
            if "error" in result:
                raise RuntimeError("The installed memory worker could not complete the request.")
            return result

    def stop(self):
        process, self.process = self.process, None
        if process is not None:
            if process.poll() is None:
                process.kill()
            try:
                process.stdin.close()
            except OSError:
                pass
            process.wait()

    def close(self):
        with self.lock:
            self.stop()


_workers = {}
_workers_lock = Lock()


def memory_worker(config):
    key = (config["core_python"], config["core_root"], config["role"])
    with _workers_lock:
        if key not in _workers:
            _workers[key] = MemoryWorker(config)
        return _workers[key]


def close_workers():
    with _workers_lock:
        workers = tuple(_workers.values())
        _workers.clear()
    for worker in workers:
        worker.close()


def read_hot(cfg, *, files=None, meta_only=False):
    try:
        result = memory_worker(cfg).call("hot", {"files": list(files or ()), "meta_only": meta_only}, 14)
    except TimeoutError as exc:
        raise HotMemorySyncing("Shared hot memory did not stabilize before the bridge timeout.") from exc
    hot = result["hot"]
    if isinstance(hot, dict) and (hot.get("status") == "sync_in_progress" or any(
            isinstance(entry, dict) and entry.get("status") == "sync_in_progress" for entry in hot.values())):
        raise HotMemorySyncing("Shared hot memories are being synced.")
    if not isinstance(hot, dict) or not hot or (files is not None and set(hot) != set(files)) or not all(
            isinstance(entry, dict) and entry.get("before") and (meta_only or
            isinstance(entry.get("content"), str) and (name == "CURRENT_STATE.md" or entry["content"].strip()))
            for name, entry in hot.items()):
        raise RuntimeError("Shared hot memories are missing.")
    return hot


async def prefetch(cfg, session, platform, query, *, previous_message=""):
    result = await asyncio.to_thread(
        memory_worker(cfg).call,
        "recall", {"session": session, "platform": platform, "query": query, "bank": cfg["bank"],
                   "previous_message": previous_message,
                   "runtime_binding": cfg.get("runtime_binding", "local")},
        float(cfg.get("timeout_s", 25)),
    )
    return str(result["recall"] or "")


def bootstrap_guide(cfg):
    custom = (cfg or {}).get("bootstrap_guide")
    if custom is not None:
        return str(custom).strip()
    language = "en" if (cfg or {}).get("language") == "en" else "zh"
    return DEFAULT_BOOTSTRAP_GUIDE[language]


async def build_role_prompt(prompt, cfg, *, fresh, recall):
    if recall:
        prompt = f"{recall}\n\n{prompt}"
    if fresh:
        guide = bootstrap_guide(cfg)
        if guide:
            prompt = f"{guide}\n\n---\n{prompt}"
    return prompt, 0
