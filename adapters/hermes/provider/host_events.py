"""Public Hermes host lifecycle and callback adapters.

This module contains only the framework-facing wiring. Provider policy and
authored event processing remain behind the provider implementation boundary.
"""
from __future__ import annotations


def register_provider(ctx, provider, register_dispatch) -> None:
    """Register a provider and optionally attach its authored dispatch hook."""
    runtime_context = ctx._plugin_context() if hasattr(ctx, "_plugin_context") else ctx
    if runtime_context.get_config("daily_authored.enabled", False) is True:
        provider._daily_authored_context = runtime_context
        register_dispatch(ctx)
    ctx.register_memory_provider(provider)


def direct_tool_reply(provider, tool_name, args, *, agent):
    """Forward Hermes' direct tool reply callback to the active session pipeline."""
    bridge = getattr(provider, "_authored_pipeline", None)
    if bridge is not None and tool_name == "daily_authored_submit":
        return bridge.direct_reply_handler(args, agent)
    return None


def record_interruption(provider, agent, dispatch_turn_end) -> None:
    """Forward a matching active-turn interruption to the event dispatcher."""
    active = getattr(agent, "_daily_authored_binding", None)
    bridge = getattr(provider, "_authored_pipeline", None)
    turn = getattr(agent, "_current_turn_id", None)
    if (bridge is not None and active and active.get("turn_id") == turn
            and bridge.binding(agent, turn) == active):
        dispatch_turn_end(session_id=active["session_id"], turn_id=turn, interrupted=True)
