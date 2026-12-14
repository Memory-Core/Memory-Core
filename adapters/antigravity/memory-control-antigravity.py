"""Antigravity desktop MCP, bound to the locally installed role."""
import asyncio
from contextlib import closing
from pathlib import Path
import sqlite3

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from memory_core import mcp_common
from memory_core.common import canonical
from memory_core.review_turns import INTENT_SCHEMA
from memory_core.review import open_control
from memory_core.review21 import PAGE_FIELDS
from memory_core.review_contract import submission_payload_schema
from antigravity_host import SCOPED_READS, AntigravityHost, HOST, PROOF, ROLE
from runtime import SETTINGS, STATE

import json

PROMPTS = json.loads(Path(__file__).with_name("prompts.json").read_bytes())

BRAIN = Path(SETTINGS["desktop"]) / "brain"
OPERATIONS={
    "status": ("Read receipts; use batch to read the same installed role's receipt from another conversation.",{"batch":{"type":"string"}},[]),
    "prepare": (PROMPTS["prepare"],{"batch":{"type":"string"},"query":{"type":"string"},"finish_turn":{"type":"boolean"},"submission_intent":INTENT_SCHEMA},[]),
    "source": (PROMPTS["source"],{"uid":{"type":"string"},"uids":{"type":"array","items":{"type":"string"}},"history":{"type":"array","items":{"type":"string"}},"index":{"type":"boolean"}, **PAGE_FIELDS},[]),
    "submit": (PROMPTS["submit"],{"batch":{"type":"string"},"payload":submission_payload_schema(),"finish_turn":{"type":"boolean"}},["batch","payload"]),
}
NAMES={f"mcp_memory_control_{n}":n for n in set(OPERATIONS) | mcp_common.WRITE_TOOLS | SCOPED_READS}
DEFINITIONS = {}
for spec in mcp_common.tool_definitions(ROLE, include_fact_tools=True, include_observation_tools=True):
    name = spec["name"]
    writable = name in mcp_common.WRITE_TOOLS
    if name == "recall":
        # Antigravity adds host metadata before validating source-only calls.
        # Only source_ids may carry business data in this branch.
        schema = spec["inputSchema"]
        business = set(schema["properties"]) - {"source_ids"}
        schema["oneOf"][1] = {"required": ["source_ids"],
                             "not": {"anyOf": [{"required": [field]} for field in sorted(business)]}}
    if writable or name in SCOPED_READS:
        spec["inputSchema"]["properties"].update(toolSummary={"type": "string"}, **{PROOF: {"type": "string"}})
    DEFINITIONS[name] = types.Tool(**spec, annotations=types.ToolAnnotations(
        readOnlyHint=not writable, destructiveHint=writable, openWorldHint=False))
for name,(description,properties,required) in OPERATIONS.items():
    DEFINITIONS[name]=types.Tool(name=name,description=description,
      inputSchema={"type":"object","properties": {**properties,"toolSummary":{"type":"string","description":"Optional Antigravity display metadata."},PROOF:{"type":"string","description":"Host-supplied; omit in model calls."}},
                   "required":required,"additionalProperties":False},
      annotations=types.ToolAnnotations(readOnlyHint=name in ("status","source"),destructiveHint=name in ("submit",mcp_common.EDIT),openWorldHint=False))

def review(op,args):
    STATE.mkdir(exist_ok=True)
    with closing(sqlite3.connect(STATE/"native-calls.sqlite",timeout=5)) as grants:
        host=AntigravityHost(grants,BRAIN,NAMES,review_verified=True)
        remote = op in ("prepare", "submit") or (op == "source" and "history" in args)
        from memory_core.hindsight_client import client_for, review_lookup
        with open_control(HOST, ROLE, STATE, remote=False) as control:
            control.review_lookup = lambda query: review_lookup(ROLE, query)
            if remote:
                try:
                    control.remote = client_for(ROLE, "review")
                except (ValueError, OSError):
                    pass
            result=host.dispatch(op,args,control)
            if op in SCOPED_READS and isinstance(result, str):
                return result
            return ((result["display"] + "\n") if isinstance(result,dict) and "display" in result else "") + canonical(result)

server = Server("memory_control")


@server.list_tools()
async def list_tools():
    return list(DEFINITIONS.values())

@server.call_tool(validate_input=False)
async def call_tool(name, args):
    try:
        from memory_core.review_contract import validate_mcp_input
        checked = args
        if name in SCOPED_READS and isinstance(args, dict) and PROOF in args:
            checked = {k: v for k, v in args.items() if k not in (PROOF, "toolSummary")}
        validate_mcp_input({key: tool.inputSchema for key, tool in DEFINITIONS.items()}, name, checked)
    except ValueError as error:
        return types.CallToolResult(isError=True, content=[types.TextContent(type="text", text=str(error))])
    try:
        if name in SCOPED_READS and PROOF in args:
            data = await asyncio.to_thread(review, name, args)
        elif name in (*mcp_common.RECALL_TOOLS, mcp_common.READ, "get_fact", "get_observation"):
            result = await asyncio.to_thread(mcp_common.dispatch, ROLE, name, args)
            data = result if isinstance(result, str) else canonical(result)
        elif name in OPERATIONS or name in mcp_common.WRITE_TOOLS:
            data = await asyncio.to_thread(review, name, args)
        else: raise ValueError("Unknown tool.")
        return types.CallToolResult(content=[types.TextContent(type="text",text=data)])
    except (KeyError,ValueError) as e:
        message=str(e) if isinstance(e,ValueError) and len(str(e))<180 and all(c not in str(e) for c in ("/","\\","\n")) else "Memory Control request could not be verified."
        return types.CallToolResult(isError=True,content=[types.TextContent(type="text",text=message)])
    except Exception:
        return types.CallToolResult(isError=True,content=[types.TextContent(type="text",text="Memory Control is unavailable for the current conversation.")])

async def main():
    async with stdio_server() as (receive,send):
        await server.run(receive,send,server.create_initialization_options())
if __name__=="__main__":
    asyncio.run(main())
