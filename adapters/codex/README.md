# Codex

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [entry.py](entry.py) · [hook.py](hook.py) · [rotation.py](rotation.py) · [Codex I/O](support/codex_io.py) · [Mac](macos/) · [Mac file map / 完整清单](../FILES.macos.csv)

MCP, native events, notifications, rollout branches and usage samples. Keep injected context out of the transcript. The Core validates call identity and freezes source ranges. The reader ships in the memory_core package to preserve existing imports.

MCP、原生钩子、桌面提示、上下文采样、原文分支与用量记录。把用户原话和注入背景分开，恢复分支时按原生索引追溯。核心校验调用归属并决定冻结的批次。独立读取模块在正式包内位于 `core/src/memory_core/codex_io.py`。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_codex_context_is_separate
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Unreset runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
