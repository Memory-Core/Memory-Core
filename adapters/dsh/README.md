# DeepSeek Harness

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [plugin.mjs](plugin.mjs) · [bridge.py](bridge.py) · [control.py](control.py) · [rotation.mjs](rotation.mjs) · [Mac](macos/) · [Mac file map / 完整清单](../FILES.macos.csv)

Cordis registration, original messages, tool routing and compression callbacks. The host owns native event IDs and the OS lease. The Core handles evidence checks, rotation state and durable submissions. Tests inject a synthetic prompt and subprocess responses.

Cordis 注册、消息来源、工具转发和原生压缩回调。宿主保留原生锁与事件编号。核心管理整理状态、证据核对和投递。测试在进程内提供虚构提示和进程回复，正式版读取随包资源。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_dsh_events
```

Run from the repository root with Node.js 20+. The test uses synthetic input. Full host operation requires the matching Unreset runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
