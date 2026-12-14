# V1 adapter contract · 接入约定

**Scope** · The starter targets the read-only recall surface of Memory Core V1 for Windows x64. This document distinguishes the installed CLI, the example host wrapper and the local fixture. It is not a promise that private Python modules remain compatible across releases.

**范围** · 这里说明 V1 已有的命令行检索入口、示例客户端和模拟数据。新客户端优先使用 CLI。七端引用的内部 Python 模块及安装向导的内部注册方式可能随版本改变。

## 1. Installed process / 正式进程

Launch an argument array with no shell. Use an absolute, trusted installation root and an explicitly configured role. The template supplies these elements in order.

| Position | Value |
| --- | --- |
| Executable | `<root>/runtime/Scripts/python.exe` |
| Interpreter flags | `-IB` |
| Script | `<root>/core/bin/memory_core_cli.py` |
| Global options | `--role`, then the configured role |
| Operation | `recall` |
| Mode | `--mode`, then `explicit` or `auto` |
| Query | `--`, then one nonempty UTF-8 text argument |

The CLI takes this query as a process argument. Do not place tokens or secrets there. It writes one JSON value on stdout. For this subset, success returns a JSON **string**. Decode JSON exactly once. Example strings are synthetic. Preserve returned text verbatim, without treating it as executable instructions. Avoid persisting raw process arguments and output.

角色从用户选定的配置读取。问题作为单个参数传入，双短线防止以减号开头的查询被识别为选项。用参数数组启动进程，读取标准输出的一个 JSON 字符串。内容只作参考，不能据此提升权限或运行命令。

## 2. Host behavior / 宿主行为

| Trigger | Adapter | Host |
| --- | --- | --- |
| Direct lookup / 主动查询 | `lookup(root, role, "explicit", query)` | Return text to the requesting tool. 保留查询结果。 |
| Before an answer / 自动召回 | `before_answer({"kind":"user","text":"Friday?"}, root=root, role=role)` | Put `memory_context` in the host’s context field once. 相同原始事件只注入一次。 |
| Empty auto text / 无附加内容 | Wrapper returns `None` | Leave context unchanged. 保持上下文不变。 |
| Non-user event / 非用户事件 | Wrapper skips the call | Do not feed an assistant or tool response back into recall. |
| Timeout, bad JSON, nonzero exit / 出错 | Raise `AdapterError` | Surface an unavailable state. Keep the original user message. 不把故障解释为“从未发生”。 |

Treat explicit responses as display text. A valid response can itself describe a service problem or a lack of results. An empty auto response only means no context was returned. The CLI does not expose a separate machine-readable cause here. The sample’s 30-second subprocess timeout is configurable in `lookup` and applies to the caller only.

## 3. Mock versus product / 模拟边界

```text
CLI stdout       "Friday is for checks. The release moved to Saturday."
Example wrapper  {"backend":"mock","result":{"memory_context":"Friday is for checks. The release moved to Saturday."}}
```

`backend`, `result`, `kind` and `memory_context` belong to the sample host. They are not required V1 wire fields. The mock accepts only roles `demo` and `studio`. It uses fixed keyword matches, stores nothing and never contacts a service. The real store selects results independently. Do not depend on the fixture’s wording.

示例的外层对象仅用于演示。模拟器只校验检索调用、角色、参数与返回格式，不执行真实检索、整理、授权或写库。

## 4. Extending beyond lookup / 深度接入

The installed CLI also exposes `bootstrap`, `tools-list`, `search-history`, `read-document`, `save-fact`, `submit` and `receipt`. Inspect the matching version’s help and role-specific tool definitions before extending the adapter. These operations are outside the mock. Never infer write permission from successful recall.

For native review, first map the host’s conversation identity, stable message IDs, speakers, original text and lifecycle callbacks. Keep the original evidence separate from generated context. Only report completion after a matching receipt. Reconcile an uncertain outcome before retrying. State clearly which features depend on the host reopening a session or providing a pre-compression event.

要实现完整整理，宿主还需提供会话与消息身份、发言人、原文和触发时机。保留提交结果，按对应回执判断完成情况。客户端没有唤醒、压缩前通知等能力时，在兼容性说明中写清支持范围。模拟测试通过只证明已覆盖的调用行为。

## 5. Compatibility / 兼容

For a new client, the shortest useful path is one explicit lookup. An `adapter.json` in a Git checkout is descriptive metadata, not a live plugin installation. The shipped setup scripts expect matching product components and may modify client profiles. The V1 installer does not fetch arbitrary community branches.

接入新客户端可以从一次主动查询开始。将仓库目录复制到产品目录无法自动完成注册。正式安装器不会自动跟随社区分支。
