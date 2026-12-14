"""Resolve only the Core installation selected for this copy of the provider."""
import json
from pathlib import Path
import sys

_binding = json.loads(Path(__file__).with_name("binding.json").read_text("utf-8"))
CORE = (Path(_binding["root"]) / "core").resolve(strict=True)
ROLE = _binding["role"]
PROMPTS = json.loads((CORE.parent / "adapters/hermes/prompts.json").read_bytes())
_src = str(CORE / "src")
if _src not in sys.path:
    sys.path.insert(0, _src)
from memory_core import policy


def product_config():
    with policy.using_root(CORE):
        config = policy.load_policy()
        role = policy.resolve_role(ROLE, "recall")
    return {**config, **role["settings"], "bank_id":role["bank_id"], "api_url":config["api_url"],
            "mode":"local_external", "auto_retain":False, "additional_banks":[],
            "recall_additional_banks":role["read_only_archives"], "bank_id_template":"",
            "trusted_project_dirs":[], "mirror_to_own_bank":False}


def product_key():
    with policy.using_root(CORE):
        try:
            return policy.credential(ROLE)
        except FileNotFoundError:
            return ""
