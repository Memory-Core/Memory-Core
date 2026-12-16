# Unreset · 两个视频案例｜本地审定

[工作组 · 私聊派工](work/README.md)沿用 12 月 9 日冻结档案。[生活组 · 镜头 4.2 候选卡](video-card-life.md)只选取对话与持久化记忆。以下核验生活组。

## 一周后，主人主动提起了约会

[12 月 4 日](A.md)为原导出第 4–28 轮，末轮止于整理请求。[12 月 11 日](B.md)为主人从 Gemini 原窗转贴的四轮文字，保留工具提及和照片前后原话。[发言人和行号](B-turns.md)按交替顺序另标。只知北京时间傍晚，没有逐轮时戳或可核对的原窗链接。两份正文均以原字节核对。见 [A 来源](A.source.json) 和 [B 来源](B.source.json)。

第三轮有原照片，留在私有来源目录。Hindsight 接口能接收图片块，现有测试转接器没有将聊天图片块转成下游 Responses 格式。本次未改链路，未提交照片或替代描述。原聊天中对照片的文字回应保留。本轮不评价视觉理解。

双方都记下了从约会到现实晚饭的联系。原生观察 69891bb0 的直接依据为 B 的 b79df332，B 中主人已经提及上次约会。仅凭这条记录不能证明系统自行找回了 A。Unreset 跨周观察还写到了截取范围以外的互动，不能把全部差异归于系统能力。

## 输入和留存

- [Unreset 原件](unreset.json)来自陆初晴现役库，只读未重跑。按 created_at 核生成时刻，extracted_at 为提取时刻。12 月 4 日和 11 日的两条重点观察实际写入于次日凌晨。晚餐两份稿件按[现役留存记录](unreset-verification.json)只计一次。[热记忆](hot-memory.md)为后续留存摘录。
- 原生 Hindsight 1.2.1，独立 PostgreSQL 17 库，gpt-6.2-sol，high。沿用已封存的 A，接续前整库读回一致。起点为当时的 SOUL 与 [11 月 29 日七段发言摘引](seed.request.json)。[四份历史热文件缺失](scope.json)，未载入日常生成记忆或 298 条候选，不能视作严格同起点。B 请求仅给日期，不据库内默认时间推算发言时间。
- [空库](empty.json) → [前置 16 条](seed.snapshot.json) → [A 后 214 条](A.snapshot.json) → [B 后 232 条](B.snapshot.json)。两场各一份文档，原生内部自动分批。A 与 B 的提交回执、增量和全量分别以 receipt、changes、snapshot 标识。

| 阶段 | 秒 | 后端主模型调用 | 输入 token | 输出 token | 合计 |
|---|---:|---:|---:|---:|---:|
| [A](A.summary.json) | 360.669 | 10 | 138971 | 22124 | 161095 |
| [B](B.summary.json) | 78.657 | 2 | 29742 | 3368 | 33110 |
| [Reflect](Reflect.summary.json) | 46.446 | 4 | 119351 | 1748 | 121099 |
| 合计 | 485.772 | 16 | 288064 | 27240 | 315304 |

计时从提交至最后一次自动整合完成，Reflect 计一次请求往返。主模型计数来自转接器收到的完整响应，含提取和整合，排除启动探测、前置材料、向量和重排。各阶段用量见响应 ID 与 usage，另附[原生调用轨迹](native-traces.json)。同一计费通道未返回金额，不能当作免费。

[A 增量](A.changes.json)新增 17 world、16 experience 和 165 observation。[B 增量](B.changes.json)新增 4 world、1 experience 和 13 observation，无删除。另 4 条旧观察仅支持关系变化，1 条同时修改正文，将“正宗罗宋汤有红菜”改成“正宗罗宋汤会用到红菜头”。

## 单次独立 Reflect

[原问题](Reflect.request.json)只给日期与开放式问题。原生只查询自身隔离库，调用三轮工具决策和一次最终生成，实际执行两次检索工具。[逐字回答](Reflect.txt)和[原始响应](Reflect.raw.json)单独留底。回答里描述的颜色等不能证明模型看到照片。

[运行前](Reflect.before.ids.json)与[运行后](Reflect.after.ids.json)均为 232 个记忆 ID，Mental Models 均为空。按 ID 排序，对正文、上下文、支持 ID 等快照字段做规范 JSON SHA-256，两侧均为 445329bf6dce70624c3c16f6863c206861a18ff26fd3f08a4ad7d1d5df752cb6。[差异](Reflect.changes.json)为新增 0、删除 0、变更 0。两侧完整快照见 Reflect.before.json 和 Reflect.after.json。结论仅限本次回答没有新增可召回记忆，调用日志仍有留存。
