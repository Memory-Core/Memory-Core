# Hermes

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [provider/host_events.py](provider/host_events.py) · [setup.py](setup.py) · [run_hermes.py](run_hermes.py) · [native installer](native_host/install.py) · [Mac](macos/) · [Mac file map / 完整清单](../FILES.macos.csv)

Provider registration, session callbacks, host changes, configuration and launch. Based on the pinned Hermes v0.23.1 revision. Some modules are loaders for commercial extensions. The host manifest covers those binaries too. Do not apply it directly to an existing checkout.

插件注册、会话回调、宿主改动、配置、安装与启动。以 Hermes v0.23.1 对应提交为基础。`provider/host_events.py` 负责注册、直接回复和中断转发。部分 `__init__.py`、宿主文件是二进制加载入口。对应实现、归档校验与提供器运行时随产品交付。宿主安装清单含二进制哈希，不能单独复制到正在使用的 Hermes。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_hermes_registration_and_interruption
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Unreset runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
