# Gemini App

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [transport.py](transport.py) · [health.py](health.py) · [deploy.py](deploy.py)

Container deployment, frames, role binding and service discovery. The relay transports requests between the container and Windows. The product validates the bound role and confirms submissions. Deployment can change local containers and profiles.

容器部署、协议帧、角色绑定与服务发现。容器和 Windows 进程通过本地中继传递请求。角色校验、回执确认和写入依赖产品。部署脚本可修改本机容器和配置，常规开发先使用离线测试。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_app_frames
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Memory Core runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
