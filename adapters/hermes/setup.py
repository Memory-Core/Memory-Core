from hashlib import sha256
from importlib import import_module
from io import StringIO
import json
import os
from pathlib import Path
import sqlite3
import sys
from types import ModuleType
from uuid import uuid4

from ruamel.yaml import YAML


def put(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name("." + path.name + "." + uuid4().hex + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


# Legacy releases installed these unmodified Chinese resources without ownership digests.
LEGACY_SKILL = {'SKILL.md': '0bca59037266dfa120411b9cb20af0445d2dee3d919a5f8d562397cb02f3192f', 'references/review.md': '8cb0a6044ff9be91d11760b583ffd42328ea95db24f4eb06e883d34277d089e7'}


def skill_digest(data):
    return sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def install_skill(source, target):
    record = target / ".memory-core-guidance.json"
    previous = json.loads(record.read_bytes()) if record.exists() else {}
    for item in source.rglob("*.md"):
        name = item.relative_to(source).as_posix()
        path = target / name
        data = item.read_bytes()
        current = skill_digest(path.read_bytes()) if path.is_file() else None
        if current in {None, previous.get(name), LEGACY_SKILL.get(name), skill_digest(data)}:
            put(path, data)
            previous[name] = skill_digest(data)
    put(record, (json.dumps(previous, sort_keys=True) + "\n").encode())


def source_cutoff(host):
    database = host / "state.db"
    if not database.exists():
        return 0
    if database.resolve() != database:
        raise ValueError("请使用当前 profile 自己的 SessionDB。")
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=3) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages'").fetchone():
            return 0
        return db.execute("SELECT coalesce(max(id),0) FROM messages").fetchone()[0]


def authored_rebinder(root, role):
    # Load the provider's ledger code without initializing a Hermes host.
    name = "_memory_core_hermes_rebind"
    package = ModuleType(name)
    source = Path(__file__).resolve().parent
    package.__path__ = [str(source / "provider")]
    product = ModuleType(name + ".product")
    product.CORE = root / "core"
    product.ROLE = role
    prompts = root / "adapters/hermes/prompts.json"
    product.PROMPTS = json.loads((prompts if prompts.is_file() else source / "prompts.json").read_bytes())
    sys.modules[name] = package
    sys.modules[product.__name__] = product
    try:
        return import_module(name + ".authored_bridge").rebind_target
    finally:
        for key in list(sys.modules):
            if key == name or key.startswith(name + "."):
                sys.modules.pop(key)


def backend_rebind_steps(root, role, bank, old_url, new_url, *, host=None, target=None):
    rebind = authored_rebinder(root, role)
    cfg = host / "config.yaml" if host else None
    if cfg:
        identity = host / "plugins/hindsight/binding.json"
        if identity.resolve() != identity or cfg.resolve() != cfg or json.loads(identity.read_bytes()) != {
                "root": str(root), "role": role}:
            raise ValueError(f"Hermes profile has a different owner: {host}")
        yaml = YAML()
        yaml.preserve_quotes = True
        original = cfg.read_bytes()
        config = yaml.load(original.decode("utf-8-sig"))
        authored = config["plugins"]["entries"]["hindsight"]["settings"]["daily_authored"]
        if authored["bank"] != bank or authored["api_url"] not in (old_url, new_url):
            raise ValueError(f"Hermes profile has a different bank or URL: {host}")
        target = Path(authored["root"]) / "target.json"
    rebind(target, bank, old_url, new_url, check=True)

    def apply():
        if cfg and cfg.read_bytes() != original:
            raise ValueError(f"Hermes profile changed during rebind: {host}")
        rebind(target, bank, old_url, new_url)
        if cfg and authored["api_url"] != new_url:
            authored["api_url"] = new_url
            output = StringIO()
            yaml.dump(config, output)
            put(cfg, output.getvalue().encode("utf-8"))

    return apply


def install(root: Path, host: Path, role: str, python: Path, *, options=None):
    root, host = root.resolve(), host.resolve()
    source = Path(__file__).parent
    policy = json.loads((root / "core/config/policy.json").read_text("utf-8"))
    profile = json.loads((root / "core/config/roles.json").read_text("utf-8"))[role]
    identity = {"root":str(root),"role":role}
    components = {"provider":host / "plugins/hindsight", "native_host/profile/memory-control":host / "plugins/memory-control",
                  "skill":host / "skills/memory-control"}
    for directory,target in components.items():
        if not (source / directory).is_dir():
            raise ValueError("Hermes 发行组件不完整：" + directory)
        if target != target.resolve():
            raise ValueError("已重定向的 Hermes 插件或技能目录：" + str(target))
        if target.exists():
            marker = target / "binding.json"
            if not marker.is_file() or json.loads(marker.read_text("utf-8")) != identity:
                raise ValueError("已有独立管理的同名 Hermes 插件或技能，请选择另一个 profile：" + str(target))
    yaml = YAML()
    yaml.preserve_quotes = True
    cfg = host / "config.yaml"
    original = cfg.read_bytes() if cfg.is_file() else None
    config = (yaml.load(original.decode("utf-8-sig")) if original else {}) or {}
    plugins = config.setdefault("plugins", {})
    enabled = plugins.setdefault("enabled", [])
    if not isinstance(enabled, list):
        raise ValueError("Hermes plugins.enabled 需要为列表")
    disabled = plugins.get("disabled", [])
    if not isinstance(disabled,list) or set(disabled).intersection(("hindsight","memory-control")):
        raise ValueError("此 profile 已禁用所需插件或禁用项格式有误。")
    memory = config.setdefault("memory", {})
    mc = config.setdefault("memory_control", {})
    if memory.get("provider") not in (None,"","builtin","hindsight") or mc.get("enabled") is False:
        raise ValueError("请使用独立 profile；当前配置已选择其他记忆 provider 或关闭了整理。")
    legacy = host / "plugins/shared-role-memory/binding.json"
    if "shared-role-memory" in enabled:
        old = json.loads(legacy.read_text("utf-8")) if legacy.is_file() else {}
        if any(old.get(k) != v for k,v in identity.items()):
            raise ValueError("请核对现有 shared-role-memory 的归属后再安装。")
        enabled.remove("shared-role-memory")
        if "shared-role-memory" not in disabled:
            plugins.setdefault("disabled", disabled).append("shared-role-memory")
    entry = plugins.setdefault("entries",{}).setdefault("hindsight",{}).setdefault("settings",{})
    previous = entry.get("daily_authored")
    owned = (components["provider"] / "binding.json").is_file()
    if previous is not None and not owned:
        raise ValueError("现有 Hermes 本人整理配置由其他安装管理，请选择独立 profile。")
    cutoff = previous["scope"]["existing_sources_through_row_id"] if previous else source_cutoff(host)
    for plugin_id in ("hindsight","memory-control"):
        if plugin_id not in enabled:
            enabled.append(plugin_id)
    memory.update(provider="hindsight",hot_dir=profile["hot_dir"])
    mc.update(enabled=True,policy_file=str(root / "core/config/policy.json"), **(options or {}))
    entry["daily_authored"] = {"enabled":True,"bank":profile["bank_id"],"api_url":policy["api_url"],
        "root":str(host / "plugin-data/hindsight/daily-authored"),
        "scope":{"mode":"profile","profile":host.name if host.parent.name == "profiles" else "default",
                 "hermes_home":str(host),"existing_sources_through_row_id":cutoff}}
    output = StringIO()
    yaml.dump(config, output)
    if original is not None and not owned:
        backup = host / "config.yaml.before-memory-core"
        if not backup.exists():
            put(backup, original)
    for directory, target in components.items():
        put(target / "binding.json", json.dumps(identity).encode())
        if directory == "skill":
            install_skill(source / directory, target)
            continue
        for item in sorted((source / directory).rglob("*")):
            if item.is_file() and "__pycache__" not in item.parts:
                put(target / item.relative_to(source / directory), item.read_bytes())
    if (cfg.read_bytes() if cfg.exists() else None) != original:
        raise ValueError("Hermes 配置刚刚发生变化，请重新运行安装。")
    put(cfg, output.getvalue().encode("utf-8"))
