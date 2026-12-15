"""Role-filtered MCP catalogue. The native hook binds each call out of band."""
import json
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from memory_core import mcp_common
from memory_core.review21 import PAGE_FIELDS
from memory_core.review_contract import submission_payload_schema
from memory_core.review_turns import INTENT_SCHEMA

TEXT = {"type":"string"}
STRINGS = {"type":"array","items":TEXT,"minItems":1}
REVIEW = {
    "prepare": ("Start or resume a memory review. Use query for a focused look back.",
                {"query":TEXT,"batch":TEXT,"submission_intent":INTENT_SCHEMA,"finish_turn":{"type":"boolean"}}, []),
    "source": ("Read frozen originals by index, uid, uids, authorized history IDs, or a sequential page. Choose one mode.",
               {"index":{"const":True},"uid":TEXT,"uids":STRINGS,"history":STRINGS, **PAGE_FIELDS}, []),
    "submit": ("Save facts, observations, revision-guarded corrections and exact hot edits, or patch the original draft. Set finish_turn=true on final handoff.",
               {"batch":TEXT,"payload":submission_payload_schema(),"finish_turn":{"type":"boolean"}}, ["batch","payload"]),
    "status": ("Read receipts for this role. Other sessions' receipts are read-only.",{"batch":TEXT}, []),
    "rotation_status": ("Read native context and the latest compaction receipt for this session.",{}, []),
}


async def serve(role, caps, invoke):
    server = Server("memory_core")
    specs = mcp_common.tool_definitions(role, include_fact_tools=True, include_observation_tools=True)
    if "review" in caps:
        for name,(desc,props,required) in REVIEW.items():
            specs.append({"name":name,"description":desc,"inputSchema":{
                "type":"object","properties":props,"required":required,"additionalProperties":False}})
    names = {spec["name"] for spec in specs}

    @server.list_tools()
    async def list_tools():
        return [types.Tool(**spec, annotations=types.ToolAnnotations(
            readOnlyHint=spec["name"] not in mcp_common.WRITE_TOOLS | {"prepare", "submit"},
            destructiveHint=spec["name"] in mcp_common.WRITE_TOOLS | {"submit"},
            openWorldHint=False)) for spec in specs]

    @server.call_tool(validate_input=False)
    async def call_tool(name, arguments):
        if name not in names:
            raise ValueError("Tool unavailable for the bound role")
        from memory_core.review_contract import validate_mcp_input
        validate_mcp_input({spec["name"]: spec["inputSchema"] for spec in specs}, name, arguments)
        result = invoke(name,arguments)
        return [types.TextContent(type="text",text=json.dumps(result,ensure_ascii=False))]

    async with stdio_server() as (reader,writer):
        await server.run(reader,writer,server.create_initialization_options())
