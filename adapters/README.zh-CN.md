# Unreset 的七个客户端适配器

[各端整理方式与使用条件](../FEATURES.zh-CN.md) · [English](README.md) · [开发指南](../developer/README.zh-CN.md) · [接口说明](../developer/ADAPTER_SPEC.md) · [贡献指南](../CONTRIBUTING.md)

想修某个客户端，就从下面对应的入口开始。想接第八个客户端，先用[最小模板](../developer/template/adapter.py)把一条虚构记忆送进回答前的上下文，再把示例事件替换成客户端自己的回调。

| 客户端 | 这里能改什么 | 入口 |
|---|---|---|
| [Codex](codex/README.md) | MCP、原生钩子、桌面提示、上下文采样、原文分支与用量记录 | [entry.py](codex/entry.py) |
| [Claude Code](claude-code/README.md) | 工具调用、原文分支、压缩前后通知和状态栏 | [entry.py](claude-code/entry.py) · [idle.py](claude-code/idle.py) |
| [DeepSeek Harness](dsh/README.md) | Cordis 注册、消息来源、工具转发和原生压缩回调 | [plugin.mjs](dsh/plugin.mjs) · [idle.mjs](dsh/idle.mjs) |
| [Antigravity](antigravity/README.md) | 桌面日志、上下文、原生工具授权事件、ACP 消息和回执显示 | [antigravity_host.py](antigravity/antigravity_host.py) |
| [Hermes](hermes/README.md) | 插件注册、会话回调、宿主改动、配置、安装与启动 | [provider/host_events.py](hermes/provider/host_events.py) |
| [Gemini App](gemini-app/README.md) | Windows 原生服务、角色绑定、OAuth 发现和共用 Local Shell MCP | [transport.py](gemini-app/transport.py) |
| [Gemini Web CLI](gemini-web-cli/README.md) | 浏览器会话、共用 MCP 连接、原文读取、命令行与回调 | [bridge/features/native_review.py](gemini-web-cli/bridge/features/native_review.py) |

## 离线试用

在仓库根目录运行。需要 Python 3.11 或更新版本，DeepSeek Harness 的测试还需要 Node.js 20 或更新版本。

```sh
python -IB developer/template/adapter.py --mode auto "哪天发版？"
python -IB developer/tests/check.py
```

离线测试只用虚构数据，无需购买或登录。完整接入需要对应客户端、Unreset 商业运行时与配套资源。查看[公开范围](SCOPE.md)、[逐文件清单](FILES.csv)和[第三方署名](THIRD_PARTY.md)。自研适配代码按 [Apache-2.0](LICENSE) 发布，第三方文件沿用各自许可。

[社区适配器](community/README.md) · [交给 AI 接入](../developer/AI_HANDOFF.md)
