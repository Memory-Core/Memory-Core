# SPDX-License-Identifier: Apache-2.0
"""Run with python -IB developer/tests/check.py. No live host, key or database."""
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace as Stub
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "developer"
HOST = ROOT / "adapters"


@contextmanager
def module(path, **dependencies):
    spec = importlib.util.spec_from_file_location("adapter_under_test", path)
    item = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {spec.name: item, **dependencies}), patch.object(sys, "path", list(sys.path)):
        spec.loader.exec_module(item)
        yield item


with module(DEV / "template/adapter.py") as client:
    pass


class Contract(unittest.TestCase):
    def test_explicit_utf8(self):
        self.assertIn("Saturday", client.lookup(None, "demo", "explicit", "哪天发版？"))
        self.assertIn("Wednesday", client.lookup(None, "studio", "explicit", "release?"))

    def test_before_answer(self):
        e = {"kind": "user", "text": "Friday?"}
        self.assertIn("Saturday", client.before_answer(e)["memory_context"])
        self.assertEqual(e, {"kind": "user", "text": "Friday?"})
        self.assertIsNone(client.before_answer({"kind":"user", "text":"nothing relevant"}))

    def test_synthetic_messages_do_not_trigger_lookup(self):
        with patch.object(client, "lookup") as fn:
            for kind in ["system", "tool", "assistant", "memory", None]:
                self.assertIsNone(client.before_answer({"kind":kind, "text":"release"}))
            self.assertIsNone(client.before_answer({"kind":"user", "text":" "}))
            fn.assert_not_called()

    def test_arguments_are_data(self):
        text = '--release "Friday" & echo test'
        argv = client.command(None,"demo","auto",text)
        self.assertEqual(argv[-7:], ["--role","demo","recall","--mode","auto","--",text])
        self.assertIn("Saturday",client.lookup(None,"demo","auto",text))

    def test_no_implicit_real_backend(self):
        with patch.object(client, "lookup") as fn:
            with self.assertRaisesRegex(client.AdapterError, "role"):
                client.before_answer({"kind":"user", "text":"Friday"}, root=ROOT)
            fn.assert_not_called()
        with self.assertRaises(client.AdapterError):
            client.command(Path("relative"), "demo", "auto", "Friday")
        with self.assertRaises(client.AdapterError):
            client.lookup(None,"unknown","auto","Friday")
        with self.assertRaises(client.AdapterError):
            client.command(None,"demo","save-fact","Friday")
        with self.assertRaises(client.AdapterError):
            client.command(None,"","explicit","Friday")

    def test_error_is_not_a_miss(self):
        for code, reply in [(0,b"oops"), (0,b'{"error":"error"}'), (0,b'null'), (2,b'""')]:
            with patch.object(client.subprocess,"run",return_value=Stub(returncode=code,stdout=reply)):
                with self.assertRaises(client.AdapterError):
                    client.lookup(None,"demo","auto","Friday")
        with patch.object(client.subprocess,"run",side_effect=subprocess.TimeoutExpired(["hidden"],1)):
            with self.assertRaisesRegex(client.AdapterError,"timed out"):
                client.lookup(None,"demo","auto","Friday")

    def test_reject_write(self):
        p = subprocess.run([sys.executable,"-IB",str(client.MOCK),"--role","demo","save-fact"],
                           capture_output=True, timeout=10)
        self.assertNotEqual(p.returncode,0)

    def test_descriptor_ids_and_syntax(self):
        adapters = {p.parent.name:json.loads(p.read_bytes())["id"] for p in HOST.glob("*/adapter.json")}
        self.assertEqual(set(adapters), {"codex","claude-code","antigravity","hermes","dsh","gemini-app","gemini-web-cli"})
        for folder, name in adapters.items():
            self.assertEqual(folder,name)
        for directory in (HOST, DEV):
            for path in directory.rglob("*.py"):
                compile(path.read_bytes(),str(path),"exec")


class HostBoundaries(unittest.TestCase):
    def test_codex_context_is_separate(self):
        modules={"runtime":Stub(ROLE="demo",STATE=Path("sample")),
                 "memory_core":Stub(hot=None,policy=None),
                 "memory_core.hindsight_client":Stub(auto_recall=None),
                 "memory_core.native":Stub(index=None,transcript=None,uuid_text=None)}
        with patch.object(Path, "read_bytes", return_value=b"{}"), module(HOST/"codex/hook.py",**modules) as mc:
            self.assertEqual(mc.additional("SessionStart",""),{})
            self.assertEqual(mc.additional("UserPromptSubmit","note")["hookSpecificOutput"],
                             {"hookEventName":"UserPromptSubmit","additionalContext":"note"})

    def test_claude_transcript_branch(self):
        with module(HOST/"claude-code/native_session.py") as mc:
            self.assertEqual(mc.compact_parent({"logicalParentUuid":"a"},{"a":(None,)},None),"a")
            self.assertIsNone(mc.compact_parent({"logicalParentUuid":"other"},{"a":(None,)},"a"))

    def test_antigravity_context(self):
        deps={"memory_core.policy":Stub(load_policy=lambda: {}),"runtime":Stub(SETTINGS={"desktop":"sample"})}
        with module(HOST/"antigravity/desktop_context.py",**deps) as mc:
            self.assertEqual(mc.varint(bytes([172,2]),0),(300,2))
            with self.assertRaises(ValueError):
                mc.varint(b"\x80"*10,0)
            self.assertFalse(mc.ContextSample(1,(),None,None,None,None,None,None,False).reached_early_limit)

    def test_hermes_launch_is_bound_to_the_selected_profile(self):
        fields={"python":"demo-runtime","root":"base","sdk":"sdk","checkout":"upstream"}
        with module(HOST/"hermes/run_hermes.py") as mc, patch.object(Path,"read_bytes",return_value=json.dumps(fields).encode()), \
                patch.object(mc.subprocess,"call",return_value=0) as call, patch.dict(mc.os.environ,{},clear=True):
            mc.launch(Path("sample"),["chat"])
            self.assertEqual(call.call_args.kwargs["env"]["HERMES_HOME"],"sample")
            self.assertEqual(call.call_args.args[0][0],"demo-runtime")

    def test_hermes_registration_and_interruption(self):
        with module(HOST/"hermes/provider/host_events.py") as mc:
            registered, dispatch, ended = [], [], []
            ctx = Stub(get_config=lambda key, default: key == "daily_authored.enabled",
                       register_memory_provider=registered.append)
            active = {"turn_id": "t1", "session_id": "s1"}
            agent = Stub(_current_turn_id="t1", _daily_authored_binding=active)
            provider = Stub(_authored_pipeline=Stub(binding=lambda agent, turn: active))
            mc.register_provider(ctx, provider, dispatch.append)
            self.assertEqual(registered, [provider])
            self.assertEqual(dispatch, [ctx])
            self.assertIs(provider._daily_authored_context, ctx)
            mc.record_interruption(provider, agent, lambda **kw: ended.append(kw))
            agent._current_turn_id = "t2"
            mc.record_interruption(provider, agent, lambda **kw: ended.append(kw))
            self.assertEqual(ended, [dict(active, interrupted=True)])

    def test_app_frames(self):
        with module(HOST/"gemini-app/transport.py") as mc:
            self.assertEqual(mc.validate({"op":"tools-list"}), "tools-list")
            with self.assertRaises(mc.Rejected):
                mc.validate({"op":"made-up"})

    def test_app_oauth_discovery(self):
        origin="https://chat.invalid"
        def replies(issuer):
            return [HTTPError(origin,401,"",{},None),({"resource":origin,"authorization_servers":[origin]},{}),
                    ({"issuer":issuer},{})]
        with module(HOST/"gemini-app/health.py") as mc:
            for issuer, expected in [(origin,"healthy"),("https://other.invalid","fault")]:
                with patch.object(mc,"response",side_effect=replies(issuer)):
                    self.assertEqual(mc.public_check(origin),("healthy",expected))

    def test_web_cli_rejects_other_roles(self):
        deps={"bridge.windows_browser":Stub(WindowsChrome=None),
              "service":Stub(bridge_enabled=None,bridge_lock=None,logs_dir=None,set_bridge_enabled=None)}
        with module(HOST/"gemini-web-cli/launch.py",**deps) as mc:
            for role in ("demo","other"):
                data=[{"schema":1,"root":"base","role":"demo"},
                      {"bindings":[{"adapter":"gemini-web-cli","role":role,"host":"test"}]}]
                with patch.object(mc,"read",side_effect=data):
                    if role=="demo":
                        self.assertEqual(mc.profile_binding(Path("base"), Path("test"))["role"],role)
                    else:
                        with self.assertRaises(ValueError):
                            mc.profile_binding(Path("base"), Path("test"))

    @unittest.skipUnless(shutil.which("node"),"Install Node.js to exercise DSH")
    def test_dsh_events(self):
        subprocess.run(["node",str(DEV/"tests/dsh.test.mjs")], check=True,timeout=15)


if __name__=="__main__":
    unittest.main(verbosity=2)
