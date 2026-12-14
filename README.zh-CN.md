# Memory Core

[English](README.md) · **简体中文**　|　[技术全文](research/技术正文.md) · [创始人自述](research/创始人自述.md) · [评测证据](research/Memory-Core-评测证据附录.md)

![Memory Core](assets/memcore-technical-banner.png)

**公司会更替，架构会演进。我们不必从头认识彼此。**

你在聊天里说，这周改到周六发版，周五照常检查。等你打开编程工具，助手还能保留周五的检查，讲清改期的缘由，再用新日期写出发布预告吗？

Memory Core 让同一个 AI 在不同应用、模型和 Agent 框架里延续自己的记忆。你决定把记忆存在哪里、向谁开放、按什么规则整理。

[![Buy Memory Core · 立即购买](assets/buy-memory-core.svg)](https://www.creem.io/payment/prod_6NwhP7bNa57sVBrmpye0Ej)

[官方网站](https://memcore.space/) · [GitHub](https://github.com/Memory-Core/Memory-Core) · [YouTube](https://www.youtube.com/@MemoryCoreAI) · [X](https://x.com/MemoryCoreAI)

## 换了工具，什么能跟着你走？

- **当时的原话。** 从一项决定追到依据，核对当时是谁说了什么，后来的结论又是怎样形成的。
- **助手自己学到的教训。** 亲历对话的模型可以记录错误、重审判断，给下次开口前的自己留一句提醒。
- **对旧判断的修正。** 更正事实时，后端找出引用它的结论，逐条交还助手复核。多个应用同时写入时，版本检查会保护较新的修改。
- **对同一个人的认识。** 确认别名后，一次归组就能查到历史和未来的记录。认错一个人，可以单独纠正，也可以撤销归组。每个角色都有独立的记忆库和权限。
- **继续扩展的自由。** 你可以自己接入新的客户端。随附的适配器覆盖 Codex、Claude Code、Hermes、Antigravity、DeepSeek Harness、Gemini App 和 Gemini Web CLI。

![用户自主与模型自主如何协作](research/charts/fig1_dual_autonomy_architecture.svg)

[技术全文](research/技术正文.md) · [我为什么要做 Memory Core](research/创始人自述.md) · [Research in English](research/ARTICLE.md) · [Founder’s story](research/FOUNDER.md)

## 四轮实测

| 问题 | 结果 |
| --- | --- |
| 学到的教训，第一次提方案就能用上吗？ | 空库短测中，Memory Core 首次提案主动避开 **5/5** 个旧坑。 |
| 横跨 50 天的对话，还能理清决定的来龙去脉吗？ | Memory Core **92/96**，原生 Hindsight 首轮同步召回组 **79/96**。逐题比较为 10 胜、14 平、0 负。 |
| 拿掉那段经历，回答会少什么？ | 最依赖本批经历的四道题中，未学习对照 **0/16**，拥有这段经历的四组均为 **16/16**。 |
| 真要拿来用，评审更愿意选哪一份？ | 三位评审对同一批 13 题投出 39 票，现行方案获 **16 票**，三位评审各自给出的回答均分也都排第一。 |

[评测证据附录](research/Memory-Core-评测证据附录.md) · [评测方法与数据字典](research/评测方法与数据字典.md) · [逐题数据](research/data/) · [文件校验清单](research/SHA256.txt)

**[下载中英文文章与交互评测包](research/Memory-Core-Research-EN-ZH.zip?raw=1)**。解压后打开 `index.html` 或 `创始人自述.html`。原答、评语和实录节选保留评阅时的中文。

## 购买与支持

[通过 Creem 购买 Memory Core](https://www.creem.io/payment/prod_6NwhP7bNa57sVBrmpye0Ej)，本地版为个人非商业单人买断许可，包含同系列 V1 后续公开更新。软件按购买流程交付，以上 ZIP 仅含文章和评测资料。

[官方网站](https://memcore.space/) · [memcore.support@gmail.com](mailto:memcore.support@gmail.com)
