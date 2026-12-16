"""Open the product-managed bridge, browser profile or terminal client."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


HERE = Path(__file__).resolve().parent
LOCAL = build_opener(ProxyHandler({}))
sys.path.insert(0, str(HERE))


from service import bridge_enabled, bridge_lock, logs_dir, set_bridge_enabled


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def open_browser(host, config, connected):
    profile = (host / "profiles/default")
    configured = Path((config.get("profiles") or {}).get("root_dir") or "profiles")
    if (host / configured).resolve() != profile.parent or profile.resolve() != profile:
        raise ValueError("Use this connector's dedicated browser profile.")
    folders = [Path("/Applications"), Path.home() / "Applications"]
    if host.parent.name == "profiles" and (host.parent.parent / ".hosts-root").is_file():
        folders.append(host.parent.parent / "Apps")
    for folder in folders:
        for app in ("Google Chrome", "Microsoft Edge"):
            bundle = folder / (app + ".app")
            browser = bundle / "Contents/MacOS" / app
            if not browser.is_file() or not os.access(browser, os.X_OK):
                continue
            if folder not in folders[:2]:
                identity, team = (("com.google.Chrome","EQHXZ8M8AV") if app=="Google Chrome"
                                  else ("com.microsoft.edgemac","UBF8T346G9"))
                requirement = f'anchor apple generic and identifier "{identity}" and certificate leaf[subject.OU] = "{team}"'
                subprocess.run(["/usr/bin/codesign","--verify","-R="+requirement,str(bundle)],check=True)
            subprocess.Popen([str(browser),f"--user-data-dir={profile}","--no-first-run","--disable-sync",
                              "https://gemini.google.com/app?hl=en"],start_new_session=True)
            print(f"Load the unpacked extension in this browser: {host / 'extension'}")
            return
    raise ValueError("Install Chrome or Edge in /Applications or ~/Applications.")


def status(url, token, action="status"):
    request = Request(url + "/internal/control",
                      json.dumps({"action": action, "profile": "default"}).encode(),
                      {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with LOCAL.open(request, timeout=3) as response:
        return json.load(response)


def profile_binding(root, host):
    binding = read(host / "gemini-web-cli-binding.json")
    if binding.get("schema") == 1 and binding.get("root") == str(root) and any(
            (row["adapter"], row["host"], row["role"]) == ("gemini-web-cli", str(host), binding["role"])
            and row.get("purpose") in (None, "web-cli") for row in read(root / "installed.json")["bindings"]):
        return binding
    raise ValueError("This Gemini Web CLI profile is missing its product binding.")


def bridge_status(url, token, action="status"):
    try:
        return status(url, token, action)
    except HTTPError as error:
        if action == "stop_bridge" and error.code == 409:
            raise ValueError("The bridge has an active operation. Try Stop.command after it completes.") from error
        raise ValueError(f"Local bridge rejected the {action} request (HTTP {error.code}).") from error
    except URLError as error:
        if isinstance(error.reason, ConnectionRefusedError):
            return None
        raise


def wait_until_stopped(host):
    deadline = time.monotonic() + 15
    while True:
        with bridge_lock(host, "supervisor.lock") as supervisor_idle, bridge_lock(host, "service.lock") as worker_idle:
            if supervisor_idle and worker_idle:
                return
        if time.monotonic() >= deadline:
            raise ValueError("The bridge is still shutting down. Try again after it exits.")
        time.sleep(.2)


def start_bridge(host, url, token):
    if not bridge_enabled(host):
        wait_until_stopped(host)
    elif (current := bridge_status(url, token)) is not None:
        return current
    set_bridge_enabled(host, True)
    logs = logs_dir(host)
    with (logs / "bridge.log").open("ab") as out, (logs / "bridge.err.log").open("ab") as err:
        child = subprocess.Popen([sys.executable, "-IB", str(HERE / "service.py"), str(host)],
                                 cwd=host, stdout=out, stderr=err, start_new_session=True)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if (current := bridge_status(url, token)) is not None:
            return current
        if child.poll() is not None:
            with bridge_lock(host, "supervisor.lock") as supervisor_idle:
                if supervisor_idle:
                    break
        time.sleep(.2)
    raise ValueError(f"Local bridge did not start. Check {logs / 'bridge.err.log'}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("browser", "chat", "status", "stop"))
    parser.add_argument("profile", type=Path)
    args, cli_args = parser.parse_known_args()
    host = args.profile.resolve(strict=True)
    root = HERE.parents[1]
    profile_binding(root, host)
    config = read(host / "config.json")
    token = read(host / "secrets.json")["bridge_token"]
    url = f"http://127.0.0.1:{config['port']}"
    with bridge_lock(host, "launch.lock", wait=20) as acquired:
        if not acquired:
            raise ValueError("Another command is opening or stopping this Gemini Web CLI profile.")
        if args.action == "stop":
            bridge_status(url, token, "stop_bridge")
            set_bridge_enabled(host, False)
            wait_until_stopped(host)
            return 0
        connected = start_bridge(host, url, token)
        if args.action == "browser":
            open_browser(host, config, connected["connected"])
            return 0
    if args.action == "status":
        print(json.dumps(connected, ensure_ascii=False, indent=2))
        return 0
    os.environ["GEMINI_BRIDGE_ROOT"] = str(host)
    from webdeps import activate
    activate(host)
    from bridge.cli import main as cli_main

    sys.argv = [sys.argv[0], *cli_args]
    return cli_main()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
