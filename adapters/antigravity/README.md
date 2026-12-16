# Antigravity

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [antigravity_host.py](antigravity_host.py) · [launcher.py](launcher.py) · [desktop_early.py](desktop_early.py) · [acp_transport.py](acp_transport.py) · [Mac](macos/) · [Mac file map / 完整清单](../FILES.macos.csv)

Journal reads, desktop context, native tool events, ACP messages and delivery UI. Desktop and CLI transcripts retain their native structure. Batch resumption, legacy identities and optional channel bindings depend on the product.

桌面日志、上下文、原生工具授权事件、ACP 消息和回执显示。桌面和 CLI 接入保持各自的原文格式。核心承接批次续办、旧消息编号兼容和授权范围内的可选通道。第三方私有通道配置随产品单独提供。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_antigravity_context
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Unreset runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
