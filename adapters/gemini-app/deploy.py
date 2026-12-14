"""Run one isolated Local Shell MCP container and its role-bound host relay."""

import argparse
from contextlib import contextmanager
import csv
import getpass
from io import StringIO
import json
import msvcrt
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import socket
import socketserver
import stat
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from setup import BINDING, SKILL_ID, instance, read, save
from transport import installed_binding, web_cli_config


VERSION = "6.0.9"
IMAGE = "ghcr.io/fwerkor/local-shell-mcp@sha256:0942a549cff92799291bde6fc0832ae668ff1f9791199c616b73ac2a07c4be8f"
OWNER = "org.memorycore.gemini.instance"
RELAY = "/opt/memory-core/transport.py"
SKILL = f"/workspace/.agents/skills/{SKILL_ID}"
SOCKET = "/tmp/memory-core-gemini/relay.sock"
SESSION_IDLE_ENV = "LOCAL_SHELL_MCP_MCP_SESSION_IDLE_TIMEOUT_S"
LANGUAGE = "zh"
HTTP_BRIDGE = r"""
import os, socket, threading
with socket.create_connection(('127.0.0.1', 8765), timeout=8) as service:
    service.settimeout(None)
    def upstream():
        try:
            while block := os.read(0, 65536):
                service.sendall(block)
            service.shutdown(socket.SHUT_WR)
        except OSError:
            pass
    threading.Thread(target=upstream, daemon=True).start()
    while block := service.recv(65536):
        data = memoryview(block)
        while data:
            data = data[os.write(1, data):]
"""


def text(zh, en):
    return en if LANGUAGE == "en" else zh


def child(path, *, directory=False):
    attributes = path.lstat()
    if (attributes.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT or path.resolve() != path
            or (not directory and (not stat.S_ISREG(attributes.st_mode) or attributes.st_nlink > 1))
            or (directory and not stat.S_ISDIR(attributes.st_mode))):
        raise ValueError(text("配置、代码或获准文件目录被重定向。", "A profile, code or approved-file path is redirected."))
    return path


def load(profile):
    global LANGUAGE
    data = read(child(profile / BINDING), {})
    LANGUAGE = data.get("language", "zh")
    root = Path(data["root"]).resolve(strict=True)
    role = data["role"]
    manifest = read(root / "installed.json", {})
    binding = installed_binding(manifest, "gemini-app", profile, role)
    if (data.get("schema") != 1 or root / "adapters/gemini-app" != HERE or
            instance(root, profile, role) != data.get("container") or binding is None or
            binding.get("purpose") not in (None, "app", "web-cli") or
            role not in read(root / "core/config/roles.json", {})):
        raise ValueError(text("该配置没有已安装的 Gemini 角色绑定。", "This profile has no installed Gemini role binding."))
    child(profile / "private", directory=True)
    previous = runtime(profile)
    data["purpose"] = binding.get("purpose") or (
        "web-cli" if not previous.get("shared_app") and (profile.name == role + "-web-cli" or previous.get("web_cli")) else "app")
    return data


def verify_private(profile):
    environment = dict(os.environ, MC_GEMINI_PRIVATE=str(profile / "private"))
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    command = r"""
    $ErrorActionPreference = 'Stop'
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $acl = [IO.Directory]::GetAccessControl($env:MC_GEMINI_PRIVATE, [Security.AccessControl.AccessControlSections]::Access)
    $rules = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]))
    if (!$acl.AreAccessRulesProtected -or !$rules.Count -or @($rules | Where-Object {
        $_.IdentityReference.Value -ne $sid -or $_.AccessControlType -ne 'Allow'
    }).Count) { exit 1 }
    """
    check = subprocess.run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", command],
                           env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=subprocess.CREATE_NO_WINDOW)
    if check.returncode:
        raise ValueError(text("请重新运行安装，修复 Gemini App 私有目录权限。",
                              "Rerun the installer to repair the Gemini App private directory permissions."))


@contextmanager
def lease(path):
    with path.open("a+b") as lock:
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


class Docker:
    def __init__(self):
        executable = shutil.which("docker.exe")
        if not executable:
            raise ValueError(text("请先启动 Docker Desktop。", "Start Docker Desktop first."))
        self.executable = executable
        self.env = os.environ.copy()
        self.env.pop("DOCKER_HOST", None)
        self.env.pop("DOCKER_CONTEXT", None)
        selected = self.call("context", "show").strip()
        endpoint = self.call("context", "inspect", selected, "--format", "{{.Endpoints.docker.Host}}").strip()
        if not endpoint.startswith("npipe:////./pipe/"):
            raise ValueError(text("请选择本机 Docker Desktop Linux 上下文。", "Use the local Docker Desktop Linux context."))
        self.env["DOCKER_CONTEXT"] = selected
        if self.call("info", "--format", "{{.OSType}}/{{.Architecture}}").strip() not in ("linux/x86_64", "linux/amd64"):
            raise ValueError(text("需要 Docker Desktop 的 Linux x64 容器模式。", "Docker Desktop Linux x64 container mode is required."))

    def call(self, *args, missing=False, timeout=30):
        run = subprocess.run([self.executable, *args], env=self.env, capture_output=True, timeout=timeout,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        if run.returncode and missing and any(phrase in run.stderr.lower() for phrase in (b"no such", b"not found")):
            return None
        if run.returncode:
            operation = " ".join(args[:2])
            raise ValueError(text(f"Docker 操作失败：{operation}。请检查本机 Docker Desktop。",
                                  f"Docker operation failed ({operation}). Check local Docker Desktop."))
        return run.stdout.decode("utf-8", "replace")


def inspect(docker, name, *, owner=None):
    result = docker.call("container", "inspect", name, "--format",
                        '{{json .Config.Labels}}|{{.Config.Image}}|{{.Config.User}}|{{.State.Running}}|{{.HostConfig.Privileged}}|{{.HostConfig.ReadonlyRootfs}}|{{.HostConfig.NetworkMode}}',
                        missing=True)
    if result is None:
        return None
    labels, image, user, running, privileged, readonly, network = result.strip().split("|")
    if ((json.loads(labels) or {}).get(OWNER) != (owner or name) or
            (image, user, privileged, readonly, network) != (IMAGE, "10001:10001", "false", "true", "none")):
        raise ValueError(text("同名容器不属于此 Gemini 配置。", "The existing container is not owned by this Gemini profile."))
    return running == "true"


def ensure_image(docker):
    if docker.call("image", "inspect", IMAGE, "--format", "{{.Os}}/{{.Architecture}}", missing=True) is None:
        print(text(f"正在下载官方 Local Shell MCP {VERSION} x64 镜像。", f"Downloading the official Local Shell MCP {VERSION} x64 image."), flush=True)
        docker.call("pull", "--platform", "linux/amd64", IMAGE, timeout=1800)
    if docker.call("image", "inspect", IMAGE, "--format", "{{.Os}}/{{.Architecture}}").strip() != "linux/amd64":
        raise ValueError("The pinned image is not Linux x64.")


def ensure_storage(docker, name):
    label = f"{OWNER}={name}"
    for kind in ("workspace", "state"):
        volume = name + "-" + kind
        lookup = ("volume", "inspect", volume, "--format", '{{index .Labels "' + OWNER + '"}}')
        if docker.call(*lookup, missing=True) is None:
            docker.call("volume", "create", "--label", label, volume)
        if docker.call(*lookup).strip() != name:
            raise ValueError("The Docker volume is not owned by this Gemini profile.")


def mount(kind, source, target, readonly=False):
    data = StringIO()
    values = [f"type={kind}", f"src={source}", f"dst={target}"]
    if readonly:
        values.append("readonly")
    csv.writer(data, lineterminator="").writerow(values)
    return ["--mount", data.getvalue()]


def approved(profile, names):
    files = child(profile / "files", directory=True)
    mounts = []
    for name in dict.fromkeys(names):
        target = PurePosixPath(name.replace("\\", "/"))
        if (not target.parts or target.is_absolute() or any(part in (".", "..") or part.startswith(".") or
                part.casefold() in ("secrets", "credentials") or os.path.isreserved(part) for part in target.parts)):
            raise ValueError("Grant a regular relative file under this profile's files directory.")
        directory = files
        for part in target.parts[:-1]:
            directory = child(directory / part, directory=True)
        path = child(directory / target.name)
        mounts.extend(mount("bind", path, f"/workspace/files/{target.as_posix()}", readonly=True))
    return mounts


def origin(value):
    if value is None:
        return None
    if value.lower() == "local":
        return ""
    url = urlsplit(value)
    try:
        valid = url.scheme == "https" and url.hostname and not url.username and not url.password and not url.query and not url.fragment
        url.port  # Also validate an explicitly supplied port.
    except ValueError:
        valid = False
    if not valid or url.path not in ("", "/") or any(ord(char) <= 32 for char in value):
        raise ValueError(text("请使用不带路径、账号或查询的 HTTPS 源地址。",
                              "Use an HTTPS origin without a path, credentials, or a query."))
    return value.rstrip("/")


def choose_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def port_number(value):
    number = int(value)
    if not 1024 <= number <= 65535:
        raise argparse.ArgumentTypeError("Use a port between 1024 and 65535.")
    return number


def session_idle_value(value):
    if value == "native":
        return value
    try:
        seconds = int(value)
    except ValueError:
        seconds = 0
    if seconds < 1:
        raise argparse.ArgumentTypeError("Use a positive number of seconds or 'native'.")
    return seconds


def runtime(profile):
    file = profile / "private/runtime.json"
    return read(child(file), {}) if file.exists() else {}


def make_container(docker, profile, name, config, pin, *, jwt=None, product=None):
    env = {"LOCAL_SHELL_MCP_AUTH_MODE":"oauth", "LOCAL_SHELL_MCP_AUTH_BYPASS_LOCALHOST":"false",
           "LOCAL_SHELL_MCP_PUBLIC_BASE_URL": config["origin"] or f"http://127.0.0.1:{config['port']}",
           "LOCAL_SHELL_MCP_OAUTH_ADMIN_PIN":pin, "LOCAL_SHELL_MCP_OAUTH_JWT_SECRET":jwt or secrets.token_hex(48),
           "LOCAL_SHELL_MCP_ALLOW_FULL_CONTAINER":"false", "LOCAL_SHELL_MCP_REMOTE_ENABLED":config.get("remote_enabled", "false"),
           "LOCAL_SHELL_MCP_LOG_LEVEL":"INFO",
           "LOCAL_SHELL_MCP_PERSISTENT_CREDENTIALS":"false", "LOCAL_SHELL_MCP_STATE_DIR":"/home/agent/.local-shell-mcp",
           "LOCAL_SHELL_MCP_UI_ENABLED":"false", "LOCAL_SHELL_MCP_FILE_DOWNLOAD_ENABLED":"false",
           "PYTHONDONTWRITEBYTECODE":"1", "PYTHONIOENCODING":"utf-8"}
    if "session_idle_seconds" in config:
        env[SESSION_IDLE_ENV] = str(config["session_idle_seconds"])
    mounts = mount("volume", name + "-workspace", "/workspace") + mount("volume", name + "-state", "/home/agent")
    if config.get("web_cli"):
        skill = child(Path(product) / "adapters/gemini-web-cli/skill/SKILL.md")
        mounts.extend(mount("bind", skill, "/workspace/.agents/skills/memory-core-web-cli/SKILL.md", readonly=True))
    if not config.get("web_cli") or config.get("shared_app"):
        skill = child(profile / "skill", directory=True)
        for asset in ("SKILL.md", "recall.md"):
            mounts.extend(mount("bind", child(skill / asset), f"{SKILL}/{asset}", readonly=True))
    mounts.extend(mount("bind", child(HERE / "transport.py"), RELAY, readonly=True))
    mounts.extend(approved(profile, config["files"]))
    with tempfile.TemporaryDirectory(prefix="oauth-", dir=profile / "private") as pending:
        file = Path(pending) / "docker.env"
        file.write_text("".join(f"{key}={value}\n" for key,value in env.items()), encoding="utf-8", newline="\n")
        docker.call("container", "create", "--name", name, "--label", f"{OWNER}={name}", "--platform", "linux/amd64",
                    "--network", "none", "--user", "10001:10001", "--log-driver", "none",
                    "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "256",
                    "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777,size=67108864",
                    "--tmpfs", "/persist/credentials:rw,nosuid,nodev,noexec,mode=0700,uid=10001,gid=10001",
                    *mounts, "--env-file", str(file), IMAGE, timeout=45)


def pin():
    if not sys.stdin.isatty():
        raise ValueError(text("首次启动请在本机控制台隐藏输入 OAuth PIN。", "The first start requires an OAuth PIN entered in the local console."))
    result = getpass.getpass(text("设置 OAuth PIN（输入隐藏）：", "Set an OAuth PIN (hidden input): "))
    if not re.fullmatch(r"[!-~]{12,128}", result) or len(set(result)) < 5 or result in ("change-me-long-random-pin",):
        raise ValueError(text("OAuth PIN 需为 12–128 个无空格可打印字符。", "Use an OAuth PIN of 12–128 printable ASCII characters without spaces."))
    return result


def health(port, seconds=25):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urlopen(f"http://127.0.0.1:{port}/healthz", timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.4)
    raise ValueError(text("本机 Gemini App 服务没有返回健康状态。", "The local Gemini App service did not become healthy."))


def start_relay(docker, profile, name):
    command = [sys.executable, "-IB", str(HERE / "deploy.py"), "relay", str(profile)]
    subprocess.Popen(command, cwd=profile, env=docker.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
    end = time.monotonic() + 15
    while time.monotonic() < end:
        try:
            reply = docker.call("exec", "--user", "agent", name, "python3", RELAY,
                                "hot-read", "--meta-only", "USER.md", timeout=5)
            metadata = json.loads(reply).get("USER.md", {})
            if isinstance(metadata, dict) and re.fullmatch(r"[0-9a-f]{64}", metadata.get("before", "")):
                return
        except (ValueError, subprocess.TimeoutExpired):
            time.sleep(0.4)
    raise ValueError(text("Gemini App 角色传输未启动。", "The role-bound Gemini relay did not start."))


class HttpForwarder(socketserver.ThreadingTCPServer):
    daemon_threads = True

    def __init__(self, port, docker, name):
        self.proxy = [docker.executable, "exec", "-i", "--user", "agent", name, "python", "-u", "-c", HTTP_BRIDGE]
        self.env = docker.env
        self.slots = threading.BoundedSemaphore(24)
        super().__init__(("127.0.0.1", port), ForwardRequest)

    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class ForwardRequest(socketserver.BaseRequestHandler):
    def handle(self):
        if not self.server.slots.acquire(blocking=False):
            return
        try:
            self.forward()
        finally:
            self.server.slots.release()

    def forward(self):
        self.request.settimeout(180)
        with subprocess.Popen(self.server.proxy, env=self.server.env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            def upstream():
                try:
                    with process.stdin as writer:
                        while data := self.request.recv(65536):
                            writer.write(data)
                            writer.flush()
                except OSError:
                    pass

            worker = threading.Thread(target=upstream, daemon=True)
            worker.start()
            try:
                while data := process.stdout.read1(65536):
                    self.request.sendall(data)
            except OSError:
                pass
            finally:
                if process.poll() is None:
                    process.terminate()
                try:
                    self.request.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                worker.join(timeout=1)


def relay(docker, profile, data):
    name = data["container"]
    with lease(profile / "private/relay.lock") as acquired:
        if not acquired or not inspect(docker, name):
            return
        command = [sys.executable, "-IB", str(HERE / "transport.py"), "--socket", SOCKET,
                   "host", "--product-root", data["root"],
                   "--role", data["role"], "--container", name, "--container-script", RELAY,
                   "--docker", docker.executable]
        config = runtime(profile)
        if bool(config.get("web_cli")) != (data["purpose"] == "web-cli" or config.get("shared_app") is True):
            raise ValueError(text("连接器用途与配对配置不符。", "Connector purpose does not match its pairing."))
        if config.get("web_cli"):
            command.extend(["--web-cli-profile", config["web_cli"]])
            if data["purpose"] == "app":
                command.append("--shared-app")
        with HttpForwarder(config["port"], docker, name) as server:
            web = threading.Thread(target=server.serve_forever, daemon=True)
            web.start()
            process = subprocess.Popen(command, cwd=profile, env=docker.env, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                while process.poll() is None and inspect(docker, name):
                    time.sleep(0.75)
            finally:
                server.shutdown()
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=8)


def restore_previous_container(docker, profile, name):
    parked = name + "-previous"
    if inspect(docker, parked, owner=name) is None:
        return
    running = inspect(docker, name)
    if running:
        docker.call("container", "stop", "--time", "10", name, timeout=20)
    if running is not None:
        docker.call("container", "rm", name)
    previous = read(child(profile / "private/runtime.previous.json"))
    save(profile / "private/runtime.json", previous)
    docker.call("container", "rename", parked, name)


def start(docker, profile, data, args, *, session_idle_seconds=None):
    name = data["container"]
    restore_previous_container(docker, profile, name)
    previous = runtime(profile)
    config = dict(log_schema=1, port=args.port or previous.get("port") or choose_port(),
                  origin=previous.get("origin", "") if args.public_origin is None else origin(args.public_origin),
                  files=([] if args.clear_approved_files else previous.get("files", [])) if args.approve_file is None else args.approve_file)
    if session_idle_seconds is None:
        session_idle_seconds = previous.get("session_idle_seconds")
    if session_idle_seconds is not None and session_idle_seconds != "native":
        config["session_idle_seconds"] = session_idle_seconds
    remote = os.environ.get("LOCAL_SHELL_MCP_REMOTE_ENABLED", previous.get("remote_enabled", "false")).strip().casefold()
    if remote not in ("true", "false"):
        raise ValueError(text("LOCAL_SHELL_MCP_REMOTE_ENABLED 应为 true 或 false。",
                              "Set LOCAL_SHELL_MCP_REMOTE_ENABLED to true or false."))
    if remote == "true" or "remote_enabled" in previous:
        config["remote_enabled"] = remote
    web_cli = None if getattr(args, "app_only", False) else args.web_cli_profile or previous.get("web_cli")
    if web_cli and data["purpose"] == "app":
        config["shared_app"] = True
    if not web_cli and data["purpose"] == "web-cli":
        raise ValueError(text("请按连接器用途配置 Web CLI 配对。", "Configure Web CLI pairing for the matching connector purpose."))
    if web_cli:
        config["web_cli"] = str(web_cli_config(Path(data["root"]), data["role"], web_cli)[0])
    approved(profile, config["files"])
    running = inspect(docker, name)
    rebuild = running is None or previous != config
    if rebuild and running:
        raise ValueError(text("请先停止此 Gemini App，再更改连接或文件设置。",
                              "Stop this Gemini App before changing its connection or approved files."))
    parked = None
    if rebuild:
        ensure_image(docker)
        ensure_storage(docker, name)
        admin_pin, jwt = None, None
        if running is not None:
            native_env = docker.call("container", "inspect", name, "--format", "{{json .Config.Env}}")
            credentials = dict(line.split("=", 1) for line in json.loads(native_env) if "=" in line)
            admin_pin = credentials.get("LOCAL_SHELL_MCP_OAUTH_ADMIN_PIN")
            jwt = credentials.get("LOCAL_SHELL_MCP_OAUTH_JWT_SECRET")
            if not admin_pin or not jwt:
                raise ValueError(text("无法保留现有容器的 OAuth 配置。", "The existing container's OAuth settings could not be preserved."))
        else:
            admin_pin = pin()
        if running is not None:
            save(profile / "private/runtime.previous.json", previous)
            parked = name + "-previous"
            docker.call("container", "rename", name, parked)
    try:
        if rebuild:
            make_container(docker, profile, name, config, admin_pin, jwt=jwt, product=data["root"])
            save(profile / "private/runtime.json", config)
        if not running:
            docker.call("container", "start", name, timeout=45)
        start_relay(docker, profile, name)
        health(config["port"])
    except (OSError, ValueError, subprocess.SubprocessError):
        if parked:
            restore_previous_container(docker, profile, name)
        elif not running and inspect(docker, name):
            docker.call("container", "stop", "--time", "10", name, timeout=20)
        raise
    if parked:
        docker.call("container", "rm", parked)
    print(text("本机 MCP 地址：", "Local MCP URL: ") + f"http://127.0.0.1:{config['port']}/mcp")
    if config["origin"]:
        print(text("已配置 OAuth 公开源：", "Configured OAuth origin: ") + config["origin"] + "/mcp")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "stop", "status", "relay", "health"))
    parser.add_argument("profile", type=Path)
    parser.add_argument("--port", type=port_number, metavar="1024–65535")
    parser.add_argument("--public-origin", metavar="HTTPS_ORIGIN")
    parser.add_argument("--session-idle-seconds", type=session_idle_value, metavar="SECONDS|native",
                        help="Override Local Shell MCP's idle session timeout, or use its native setting")
    parser.add_argument("--token-file", type=Path, help="Existing read-only OAuth authorization for the public MCP origin")
    parser.add_argument("--worker", help="Name of an already enabled Remote Worker to check")
    parser.add_argument("--no-write", action="store_true", help="Print a health snapshot without replacing the last authorized report")
    pairing = parser.add_mutually_exclusive_group()
    pairing.add_argument("--web-cli-profile", type=Path, metavar="PROFILE_DIRECTORY")
    pairing.add_argument("--app-only", action="store_true")
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--approve-file", action="append", metavar="PROFILE_RELATIVE_FILE")
    files.add_argument("--clear-approved-files", action="store_true")
    args = parser.parse_args()
    if args.worker is not None and (args.action != "health" or not args.token_file or not args.worker.strip()):
        parser.error("--worker requires health, --token-file and a nonempty worker name")
    if args.session_idle_seconds is not None and args.action != "start":
        parser.error("--session-idle-seconds applies to start")
    if args.no_write and args.action != "health":
        parser.error("--no-write applies to health")
    profile = args.profile.resolve(strict=True)
    data = load(profile)
    verify_private(profile)
    docker = Docker()
    name = data["container"]
    if args.action == "relay":
        relay(docker, profile, data)
        return
    if args.action == "health":
        from datetime import datetime, timezone
        from health import authorized_check, public_check
        config = runtime(profile)
        public = config.get("origin")
        report = dict(time=datetime.now(timezone.utc).isoformat(), component="local-shell-mcp",
                      public="unconfigured", oauth="unconfigured", authorized="unconfigured",
                      relay="stopped", worker="disabled")
        running = inspect(docker, name)
        if running:
            try:
                raw = docker.call("exec", "--user", "agent", name, "python3", RELAY,
                                  "hot-read", "--meta-only", "USER.md", timeout=5)
                report["relay"] = "healthy" if re.fullmatch(
                    r"[0-9a-f]{64}", json.loads(raw).get("USER.md", {}).get("before", "")) else "fault"
            except (OSError, ValueError, subprocess.SubprocessError):
                report["relay"] = "fault"
        target = f"http://127.0.0.1:{port_number(config['port'])}" if running else None
        if public:
            public = origin(public)
            report["public"], report["oauth"] = public_check(public)
            target = public if report["oauth"] == "healthy" else None
        if target and args.token_file:
            report["worker"] = "unchecked"
            try:
                report["authorized"], report["worker"] = authorized_check(target + "/mcp", args.token_file, worker=args.worker)
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                report["authorized"] = "fault"
        elif public or running and config.get("remote_enabled") == "true":
            report["worker"] = "unchecked"
        if not args.no_write:
            save(profile / "private/health.json", report)
        print(json.dumps(report))
        return
    with lease(profile / "private/lifecycle.lock") as locked:
        if not locked:
            raise ValueError(text("此配置正在执行启动或停止。", "A start or stop is in progress for this profile."))
        if args.action == "start":
            start(docker, profile, data, args, session_idle_seconds=args.session_idle_seconds)
        else:
            running = inspect(docker, name)
            if args.action == "stop" and running:
                docker.call("container", "stop", "--time", "10", name, timeout=20)
                running = False
                end = time.monotonic() + 10
                while time.monotonic() < end:
                    with lease(profile / "private/relay.lock") as finished:
                        if finished:
                            break
                    time.sleep(0.25)
            if running:
                config = runtime(profile)
                print(text("运行中。", "Running.") + f" http://127.0.0.1:{config['port']}/mcp")
            else:
                print(text("未运行。", "Stopped."))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(text("Gemini App 操作未完成：", "Gemini App action failed: ") + str(error), file=sys.stderr)
        sys.exit(1)
