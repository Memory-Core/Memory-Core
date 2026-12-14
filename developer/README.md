# Build a Memory Core client

[简体中文](README.zh-CN.md) · [CLI contract](ADAPTER_SPEC.md) · [Existing adapters](../adapters/README.md) · [Contribution guide](../CONTRIBUTING.md)

Start with a read-only integration. A user changes a release date to Saturday but keeps Friday’s checks. Can your client put that detail in the next answer without changing the message?

### 1. Run the starter

From the repository root, use Python 3.11+ (`py -3.13` also works on Windows). Node.js 20+ runs the optional DeepSeek Harness check. No installation or account is required for the offline path.

```sh
python -IB developer/template/adapter.py "Friday?"
python -IB developer/template/adapter.py --mode auto "When do we release?"
python -IB developer/template/adapter.py --role studio "When do we release?"
python -IB developer/tests/check.py
```

The first two examples use the same synthetic memory. The studio role has a different release day. The command prints a JSON object marked `mock`. All examples read from [local fixtures](mock-core/core.py). They never reach a server.

### 2. Map one real host event

Copy [the starter](template/adapter.py) into your project. While testing the default mock, keep `template/` and `mock-core/` side by side under the same parent. Adapt `before_answer` to recognize an original user message. Bind the role from your own settings. Pass the returned text as memory context, separate from instructions and the user’s message. Skip generated reminders, tool outputs and retries of an already handled event.

For a client that only supports on-demand tools, expose `lookup` in explicit mode. For a host with a pre-answer hook, add auto mode. A client without either integration point can use the product’s file-import workflow.

### 3. Try the installed CLI, if available

Use only your own trusted V1 installation and an isolated role. Replace the example path and role before running.

```powershell
py -3.13 -IB developer/template/adapter.py --root "E:\MemoryCore" --role demo --mode auto "Friday?"
```

The starter runs the installed interpreter and passes a query to the CLI. This may contact the provider configured for the test role. Command arguments may be visible in local process records. Use synthetic questions. No write command is exposed by the starter.

### 4. Share your work

Add a small example showing expected inputs and outputs. Include the host version, required permissions, what happens on timeout, how to remove the integration and what you actually tested. [Community submissions](../adapters/community/README.md) are welcome with mock-only evidence clearly labeled.

[License](LICENSE) · [Build brief for an AI coding assistant](AI_HANDOFF.md)
