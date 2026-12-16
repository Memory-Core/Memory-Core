# Gemini App

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [transport.py](transport.py) · [health.py](health.py) · [deploy.py](deploy.py) · [Mac](macos/) · [Mac file map / 完整清单](../FILES.macos.csv)

Gemini App and [Gemini Web CLI](../gemini-web-cli/README.md) can share one Local Shell MCP service on Windows or macOS when bound to the same role. Setup prepares a profile and leaves the connector off. On first start, set the OAuth PIN locally. Complete OAuth in Gemini with an account you trust.

**What you authorize**

After you start the connector and authorize the account, Gemini can run local commands and read or write files with the local permissions of the account running the connector. This includes files outside the memory directory. The product verifies the role and confirms memory submissions.

The Windows service inherits most environment variables from the process that starts it. Start it from a session free of unrelated credentials. If you used the Docker connector, authorize the Windows service separately.

Gemini App 和 [Gemini Web CLI](../gemini-web-cli/README.md) 绑定同一角色时，可在 Windows 或 macOS 上共用一个原生 Local Shell MCP 服务。安装时只准备配置，不启动连接器。首次启动时在本机设置 OAuth PIN，再到 Gemini 中完成授权。请只授权可信账号。

**授权范围**

启动连接器并授权后，Gemini 能以运行连接器的本机用户身份执行本机命令、读写该用户有权访问的文件，范围不限于记忆目录。角色校验和记忆提交回执由产品处理。

Windows 服务会继承启动进程的大部分环境变量。建议从未加载其他密钥的会话启动。原先使用 Docker 连接器的用户需要为 Windows 服务重新授权。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_app_frames
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Unreset runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
