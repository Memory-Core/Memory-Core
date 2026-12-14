# Build brief · 交给开发助手

Copy the block below into a coding assistant together with the host’s documented extension API. Replace the bracketed name. Start in an empty project. Keep account data and private chats out of the prompt.

> Help me connect [client] to Memory Core. Read developer/ADAPTER_SPEC.md and the starter. Check which supported extension points can call a local process, receive a user message before an answer and attach context separately. Start with one explicit lookup against the offline mock. If the host supports it, add automatic lookup for original user events, with role selection in trusted configuration. Keep generated context separate from the conversation. Show synthetic tests for a hit, no context, two roles, repeated events, a tool event and an unavailable backend. Document installation, removal, supported host versions and what is untested. Leave my real profiles and credentials untouched. Ask before enabling an installed runtime or making writes.

将方括号中的名称替换成希望接入的应用，附上客户端自己的扩展接口文档。用空项目起步。

> 请为［客户端］接入 Memory Core。先读 developer/ADAPTER_SPEC.md 和示例，查清客户端支持哪些官方扩展入口。先用离线模拟器跑通一次主动查询。如果能在回答前取得原始用户消息，再接自动召回。角色由本机配置选择，把召回结果放进独立的背景字段。用虚构样本验证命中、无附加内容、两个角色、重复事件、工具消息和服务不可用。说明如何安装、如何移除、支持哪些版本、哪些内容还没测。保留现有真实配置和凭据，接入正式环境或写入前先征得我的同意。
