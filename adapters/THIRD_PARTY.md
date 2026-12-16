# Source and licenses · 来源与许可

[Windows](FILES.csv) · [Mac](FILES.macos.csv) · [Scope](SCOPE.md) · [Apache License 2.0](LICENSE)

The Apache-2.0 grant covers original Unreset adapter source identified in the file map. Files derived from upstream projects retain their notices. Where both licenses are listed, Apache-2.0 covers the original Unreset contributions. The MIT notice accompanies any upstream portions and their adaptations. The two labels do not offer a choice of license for the entire file. Product binaries, other product directories and trademarks are outside this grant.

自研适配源码按清单所列适用 Apache-2.0。上游源码保留原许可和署名。并列标注时，自研部分按 Apache-2.0 授权，沿用或改写的上游部分保留 MIT 声明。两种标记分别说明来源，不能对整份文件任选一种许可。商业二进制、其他产品目录和商标不在此授权范围内。

| Key | Upstream and changes / 来源与修改 | Notice |
|---|---|---|
| MIT-Hermes | [Hermes Agent v0.23.1](https://github.com/NousResearch/hermes-agent/tree/3b421578588243f920886e6fe79a6faa87ea026e) · Modified host callbacks, message handling, scheduling and configuration in `hermes/native_host/host/`. 宿主回调、消息、调度与配置改动。 | [Nous Research](notices/Hermes-Agent-MIT.txt) |
| MIT-Hindsight | [Hindsight Hermes integration](https://github.com/vectorize-io/hindsight/tree/f14cc1eb5624b0374cb4d82768eb2e0b9c21ae24/hindsight-integrations/hermes) · Adapted provider setup, settings, templates and schema support. 配置、模板、插件接入及传输格式。 | [Vectorize AI](notices/Hindsight-MIT.txt) |
| MIT-Web | [Gemini Web Bridge CLI](https://github.com/Krittof/gemini-web-bridge-cli/tree/714c1c233ba551517c152adf332dc849dc903c32) · Modified bridge, session handling and UI. 网页桥接、会话与界面修改。 | [Gemini Web Bridge CLI Contributors](gemini-web-cli/LICENSE) |
| Apache-2.0 + MIT-Hermes | Host changes to provider registration, tool callbacks, context management and scheduling. 宿主注册、工具回调、上下文与调度改动。 | [Apache](LICENSE) + [MIT](notices/Hermes-Agent-MIT.txt) |
| Apache-2.0 + MIT-Hindsight | The local [schema mirror](hermes/provider/support/schema_mirror.py) implements the fields used from the Hindsight 1.2.1 document transfer format. 本地实现参考了 Hindsight 1.2.1 文档传输格式。 | [Apache](LICENSE) + [MIT](notices/Hindsight-MIT.txt) |
| Apache-2.0 + MIT-Web | Adapter work on browser control, service, CLI, role binding, recall and review callbacks. 浏览器控制、服务、命令行、角色绑定、召回与整理接线。 | [Apache](LICENSE) + [MIT](gemini-web-cli/LICENSE) |

Hermes' `agent/turn_context.py` credits [OpenAI Codex](https://github.com/openai/codex/pull/21069) for handling large hook outputs. See the [Codex notice](notices/Codex-NOTICE.txt) and [Apache license](LICENSE). Additional attribution for memory-control is included in its [MIT notice](notices/Memory-Control-Skill-MIT.txt). Gemini App and Gemini Web CLI can share [Local Shell MCP 6.0.9](https://github.com/fwerkor/local-shell-mcp/tree/v6.0.9) on Windows x64 and Apple silicon Macs. The launcher downloads the corresponding Windows or macOS arm64 executable separately and verifies its SHA-256 digest. This source archive contains no upstream executable.

Hermes 的大体积钩子输出处理保留了 Codex 的来源说明。此处一并保留 memory-control 的 MIT 声明。Gemini App 和 Gemini Web CLI 可在 Windows x64 和 Apple 芯片 Mac 上共用 Local Shell MCP 6.0.9。启动器按平台单独下载对应的上游程序并核对 SHA-256，社区源码包不含该程序。
