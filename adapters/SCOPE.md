# What ships here · 公开边界

[English index](README.md) · [中文目录](README.zh-CN.md) · [Windows](FILES.csv) · [Mac](FILES.macos.csv) · [Third-party notices](THIRD_PARTY.md)

**Client integration.** The seven directories contain host registration, event readers, protocol conversion, installation helpers, and client-specific code. The [Windows](FILES.csv) and [Mac](FILES.macos.csv) maps list each matching product file, its source path, license key and SHA-256. It covers the shipped integration files, excluding this guide, development tools and community material. Codex's transcript reader is exposed under `codex/support/` and installed under the original Python package name.

**Product runtime.** Full sessions require the matching commercial runtime. It checks role and call ownership, controls memory operations, tracks unfinished work and confirms writes. Some integration entry points load compiled extensions. The source distribution also omits proprietary policies, private channel resources, account data, browser extensions, model files and the installer. Host manifests can reference files that ship only with the product.

**Development.** Start with [the offline template](../developer/README.md). It exercises retrieval and context placement on fictional data. An integration that writes memory, resumes sessions or runs while idle needs additional host capabilities and a compatible runtime. Installing files over an active client can invalidate its manifest. Use a separate test profile and document how to undo your changes.

## 中文

**接入层**负责辨认客户端事件、读取原始消息、转换协议、注册工具及接入宿主。七个目录包含实际配套文件。[Windows 清单](FILES.csv)和 [Mac 清单](FILES.macos.csv)按行提供源码位置、产品位置、许可标记和 SHA-256，方便核对同一版本。说明文档、测试和社区材料另计。Codex 原文读取模块为兼容原导入路径，安装在核心包目录里。

**商业运行时**负责核对角色与调用归属、执行记忆操作、接续未完成的批次、确认写入结果。部分入口会加载二进制模块。专用通道资源、产品策略、浏览器扩展、账户数据、模型与安装器不在源码包里。宿主清单也会引用商业包才有的文件。

**开发时**先跑[离线示例](../developer/README.zh-CN.md)，用虚构数据检查召回和上下文位置。完整的写入、恢复和空闲整理还需要相应的宿主能力与运行时。请使用独立测试配置，记录回退步骤。直接覆盖现役客户端可能使原有清单失效。
