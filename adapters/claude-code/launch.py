"""Launch the official binary in one isolated profile and one provider binding."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid


def main(host, args):
    binding = json.loads((host / "provider.json").read_bytes())
    exe = binding.get("cli") or shutil.which("claude.exe")
    if not exe or not Path(exe).is_file():
        raise ValueError("请安装官方 Claude Code，并在专属目录的 provider.json 设置 cli 为 claude.exe 的完整路径")
    env = dict(os.environ)
    provider = binding["provider"]
    if provider == "deepseek":
        for key in tuple(env):
            if key.startswith(("ANTHROPIC_", "CLAUDE_CODE_USE_")) or key in ("CLAUDE_CODE_OAUTH_TOKEN","CLAUDE_CODE_API_KEY_HELPER_TTL_MS"):
                env.pop(key)
        key = env.pop("DEEPSEEK_API_KEY", "").strip()
        if not key and binding.get("key_file"):
            name = binding.get("key_name", "DEEPSEEK_API_KEY")
            for line in Path(binding["key_file"]).read_text("utf-8-sig").splitlines():
                field, sep, value = line.partition("=")
                if sep and field.strip() == name:
                    key = value.strip().strip("\"'")
        if not key and not any(x in ("--version", "-v", "--help", "-h") for x in args):
            raise ValueError("请在本机设置 DEEPSEEK_API_KEY，或在 provider.json 指向已有 key_file 和 key_name")
        model = binding["model"]
        env.update(ANTHROPIC_BASE_URL="https://api.deepseek.com/anthropic", ANTHROPIC_AUTH_TOKEN=key,
                   ANTHROPIC_MODEL=model, ANTHROPIC_DEFAULT_OPUS_MODEL=model, ANTHROPIC_DEFAULT_SONNET_MODEL=model,
                   ANTHROPIC_DEFAULT_HAIKU_MODEL=model, CLAUDE_CODE_SUBAGENT_MODEL=model)
    elif provider != "anthropic":
        raise ValueError("未知的供应商绑定")
    elif env.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/") != "https://api.anthropic.com":
        raise ValueError("anthropic 绑定需要官方 API 地址")
    env.update(CLAUDE_CONFIG_DIR=str(host / "profile"), MC_CLAUDE_RUN=uuid.uuid4().hex,
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1")
    work = host / "workspace"
    selected = ""
    for i,arg in enumerate(args):
        if arg == "--autocompact" and i + 1 < len(args):
            selected = args[i+1]
        elif arg.startswith("--autocompact="):
            selected = arg.partition("=")[2]
    # An externally configured native environment override outranks even the
    # CLI flag. Supply the vendor default only when neither was requested.
    if provider == "deepseek" and not selected and not env.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW"):
        env["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = "786432"
    window = env.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW") or selected
    match = re.fullmatch(r"(\d+)([km]?)",(window or "").lower())
    tokens = None
    if match:
        value = int(match[1])
        scale = {"k":1000,"m":1000000,"":1}[match[2]]
        if not match[2] and 100 <= value <= 1000:
            scale = 1000
        tokens = max(100000,min(1000000,value*scale))
    env["MC_CLAUDE_WINDOW"] = str(tokens) if tokens else ""
    if args[:1] == ["--workdir"]:
        if len(args) < 2:
            raise ValueError("--workdir 需要工作目录")
        work, args = Path(args[1]).resolve(strict=True), args[2:]
    argv = [exe, "--strict-mcp-config", "--mcp-config", str(host / "memory-mcp.json"),
            "--settings", str(host / "memory-settings.json"), "--setting-sources", "user", *args]
    result = 1
    try:
        result = subprocess.call(argv, cwd=work, env=env)
        return result
    finally:
        try:
            subprocess.run([sys.executable, "-IB", str(Path(__file__).with_name("entry.py")),
                            str(host), "process-exit", str(result)], env=env, timeout=8,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)
        except (OSError, subprocess.SubprocessError):
            print("Memory Core: Claude process exit signal unavailable.", file=sys.stderr)


if __name__ == "__main__":
    try:
        sys.exit(main(Path(sys.argv[1]), sys.argv[2:]))
    except (OSError, ValueError, KeyError) as err:
        sys.exit(str(err))
