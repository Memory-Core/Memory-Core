"""Forward a configured external ACP transport and observe its native replies."""
import json
import sqlite3
import sys

from antigravity_lifecycle import begin_acp, finish_acp, acp_result_outcome
from memory_core.host_ag import relay_observed_process


def relay(argv, ledger, cli, incoming, outgoing):
    def observe(line, from_client, lock, pending):
        try:
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("jsonrpc") != "2.0":
                return
            request_id = row.get("id")
            if type(request_id) not in (int, str):
                return
            with lock:
                if from_client and row.get("method") == "session/prompt":
                    params = row.get("params")
                    if isinstance(params, dict):
                        binding = begin_acp(ledger, cli, params.get("sessionId"))
                        overlapping = [key for key, value in pending.items()
                                       if value is not None and value[2] == params.get("sessionId")]
                        if request_id in pending or overlapping:
                            for key in overlapping:
                                pending[key] = None
                            pending[request_id] = None
                        elif binding is not None:
                            pending[request_id] = binding
                elif not from_client and "method" not in row and ("result" in row or "error" in row):
                    binding = pending.pop(request_id, None)
                    if binding is not None:
                        finish_acp(binding, acp_result_outcome(row))
        except (OSError, ValueError, TypeError, KeyError, IndexError, sqlite3.Error) as error:
            # An observer failure must never interrupt the underlying ACP transport.
            print(f"ACP review observation unavailable ({type(error).__name__}).", file=sys.stderr)

    def interrupted(binding):
        try:
            finish_acp(binding, "interrupted")
        except (OSError, ValueError, TypeError, KeyError, IndexError, sqlite3.Error) as error:
            print(f"ACP EOF observation unavailable ({type(error).__name__}).", file=sys.stderr)

    return relay_observed_process(argv, incoming, outgoing, observe, interrupted)


