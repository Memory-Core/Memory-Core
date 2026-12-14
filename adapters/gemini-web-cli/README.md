# Gemini Web CLI

[Adapters](../README.md) · [中文目录](../README.zh-CN.md) · [bridge/features/native_review.py](bridge/features/native_review.py) · [service.py](service.py) · [source](bridge/features/native_review_source.py) · [session](bridge/features/role_rotation.py)

Local service, browser session, source capture, CLI and callbacks. The browser session and role-bound process run separately. The adapter tracks message delivery, local review jobs and the conversation range already processed. The commercial runtime verifies memory writes and decides when a review is complete. The browser extension and optional transport resources ship with the product. Keep generated credentials and browser profiles private.

本机服务、浏览器会话、原文读取、命令行与回调。原生网页会话与角色进程分开运行。适配器记录消息有没有送达、整理任务停在哪一步、当前会话已经处理到哪里。商业运行时校验记忆写入结果，并判断这一批整理是否完成。浏览器扩展和专用通道资源随产品提供。请勿把生成的浏览器配置或令牌提交到仓库。

[Setup code](setup.py) · [Host descriptor](adapter.json) · [Source and license map](../FILES.csv)

### Offline check / 离线验证

```sh
python -IB developer/tests/check.py HostBoundaries.test_web_cli_rejects_other_roles
```

Run from the repository root. The test uses synthetic input. Full host operation requires the matching Memory Core runtime and resources. Record the client version and any untested changes with a patch.

从仓库根目录运行，使用虚构输入。完整运行依赖对应版本的商业核心、安装资源和宿主。提交补丁时请附上宿主版本和验证范围。

[Contribute](../../CONTRIBUTING.md) · [Scope](../SCOPE.md) · [Third-party notices](../THIRD_PARTY.md)
