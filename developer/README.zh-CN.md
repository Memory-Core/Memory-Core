# 给第八个客户端接入记忆

[English](README.md) · [命令行接口](ADAPTER_SPEC.md) · [七端源码](../adapters/README.zh-CN.md) · [让 AI 帮你接入](AI_HANDOFF.md)

想象你跟助手说“周五先检查，发版推迟到周六”。下一次问起发版时，先让新客户端把这段记忆带回来。

### 1. 不买软件，也可以先试

在仓库根目录运行。需要 Python 3.11+，Windows 可以把下方的 `python` 换成 `py -3.13`。DSH 那一项测试另需 Node.js 20+。

```sh
python -IB developer/template/adapter.py "哪天发版？"
python -IB developer/template/adapter.py --mode auto "哪天发版？"
python -IB developer/template/adapter.py --role studio "哪天发版？"
python -IB developer/tests/check.py
```

第一条模拟主动查询，第二条模拟回答前自动召回。两次都会看到周五检查、周六发版。第三条换成另一个测试角色，发版日变成了周三。返回的 `mock` 标记表示内容来自[本地虚构样本](mock-core/core.py)。无需购买、Docker、密钥或真实聊天记录。

### 2. 将你的客户端接上模板

复制 [adapter.py](template/adapter.py)。使用模拟模式时，请保留 `template/` 和 `mock-core/` 的同级结构。

- 客户端能执行工具时，先接 `lookup`，让助手按需查询。
- 客户端能在回答前执行代码时，把真实用户消息映射给 `before_answer`，把结果放到独立的背景资料字段。重复事件由宿主按事件编号去重。
- 角色来自本机可信配置。保持用户原文不变，工具结果和系统提示不要重新当作用户发言。
- 客户端只支持普通网页聊天时，可使用产品提供的[文件导入方式](https://memcore.space/zh-CN/#docs)。

### 3. 有正式安装环境时，换成真实调用

下例需自行替换为可信的绝对安装目录和独立测试角色。模板只开放检索，选择本机运行时必须显式指定角色。

```powershell
py -3.13 -IB developer/template/adapter.py --root "E:\MemoryCore" --role demo --mode auto "哪天发版？"
```

实际查询会沿用测试角色配置，可能调用你选择的服务商。本机进程记录可能显示命令行参数，测试请用虚构问题。不要把个人对话或真实凭据放进日志、截图、Issue 或 PR。

### 4. 交给社区

附上客户端版本、安装和移除方式、需要的权限、出错时如何处理，以及模拟或实机测试结果。只有模拟结果也可以提交，请标明范围。[贡献步骤](../CONTRIBUTING.md) · [社区目录](../adapters/community/README.md) · [许可](LICENSE)
