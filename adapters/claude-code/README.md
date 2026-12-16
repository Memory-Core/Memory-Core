# Claude Code

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [entry.py](entry.py) · [native_session.py](native_session.py) · [server.py](server.py) · [Mac](macos/) · [Mac file map / 完整清单](../FILES.macos.csv)

Tool events, transcript branches, compaction callbacks and status line. The adapter identifies subagents, prompts and compaction events. The Core reconciles unfinished batches and consumes each bound call once.

工具调用、原文分支、压缩前后通知和状态栏。适配器识别子会话、原始发言与压缩事件。核心负责未完成批次、断点恢复与工具调用的一次性绑定。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_claude_transcript_branch
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Unreset runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
