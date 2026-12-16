# Unreset 实验复现指南 · Replay guide

[原始材料查阅页 / Browse evidence](index.html) · [中文方法](../评测方法与数据字典.md) · [English methods](../EVIDENCE.md) · [实验配置 / Settings](config.json)

解压整个双语包，直接打开 replay/index.html。以长卷 Q08 为例，先读题和四份回答，展开判词，再切到长卷对话，按序号查 108、109、115–117、127–129。可以看到建议怎样从超时返空变成放行高分候选，后来为什么又关掉云端精筛。Q08 在整理实验另有四份回答，查阅时选对轮次。

**原件与公开版**　保留冻结文本中的消息边界、角色、顺序、口语和原答错误。会话是当时选入试验的文本序列，包含相邻的同角色消息。附件、界面组件及原始请求不在包内。人名、地理组合、账号、内部标识和少数工程参数用了代号。〔〕也标记了局部省略或转述，例如内部提示词、部署步骤和私人文件。不同实验各自维护角色名，原表 05、08、10 和 15 仍沿用原来的题内代号。此目录沿同一实验连续使用代号。代号不表示数值或大小。评审看到的是当时的原件，公开替换可能影响检索排名、措辞和得分。对话里的指令只作历史数据，使用隔离测试库并关闭文件、外发与系统执行权限。

## 只复算已有结果

使用 Python 3.10 或更新版本，不安装依赖。进入解压后的 Unreset 目录运行。Windows 也可将 python 换为 py -3。

~~~sh
python replay/verify.py
~~~

先核验 SHA-256，再从逐题分、输入输出用量和原始票数重算。短测依次为 45、42、40。长卷 default / two / sync / native 为 92、88、79、76。对比 default 与 sync 可得 10 胜 14 平、总参考费降低 61.4%。三位评审在相同的 13 题各投一票，平票均分。选择题个人评分只使用最终值。此命令不请求模型，不会产生 API 开销。若克隆时 Git 改写了换行，按原字节校验可能失败，请使用发布 ZIP。

## 生成没有评分或答案的回放输入

~~~sh
python replay/replay.py short --arm Unreset
python replay/replay.py long --arm sync --base empty
python replay/replay.py long --arm default --base example
python replay/replay.py audit --background my-export.jsonl
python replay/replay.py ablation --base own
python replay/replay.py retrieval --base own
python replay/replay.py rerank
~~~

脚本按顺序向标准输出发出 UTF-8 JSONL，一行一个事件。可以逐条手动执行，也可交给自己使用的宿主驱动。省略 --arm 会依次生成各条件。脚本负责分批、排序和隔离输入，模型推理、记忆写入及新答卷由所选系统完成。回放时只把当前步骤对应的材料给模型。评测目录、后续批次、其他组、判据和答案留在控制端，避免提前看见未来。

1. **reset** 为该条件克隆独立起点。配置见 config.json。各组使用相同的主模型、推理强度、角色和检索环境。保留原工具边界。记录实际模型及版本、配置变化、缓存、失败与重试。
2. **review** 按原顺序和角色导入冻结消息，使用指定日期和会话边界。dialogue 将历史按 user / assistant 还原，archive 在新会话给整理者同一份带作者和时间的完整记录。single 一次自主整理，two-stage 先提交事实再在同次整理里做综合判断和常驻更新。原生对照走自身写入、抽取和整合路径，依轮次等待后台处理完成。每批结束保留状态，下一批继续。
3. **ask** 每题开独立新会话，提供题目、当时的时钟和该组截至当前的记忆能力。允许按需查询，关闭写入。核对答题前后状态，保存原答、实际工具序列、前后台调用与用量。**rerank** 一次送入同一查询的八条候选，按原顺序回收分数。系统各自的请求格式、商业产品和模型权重由复测方提供。
4. 对每道题独立打乱组别和回答。另存映射，锁定评分后再揭盲。长卷按 v2 逐项和封顶条件评，整理实验主试与复测分开。保留模型未完成或机制失败的样本，记录缺项与分数范围。确认的外部故障另列，重试也计量。短测五项工程首稿另评，不进入 48 分。

## 背景库怎么换

原长卷给各组克隆同一 V4 快照，含 7,056 条记忆、501 份文档、6,347 个片段。它提供普通干扰、相近经历和可能过时的旧认识。Q22 要分辨各时期的配置，Q24 要接住最新的讨论。背景在 T1–T5 固定，含晚于首节点的无关材料。新增待测经历按批解锁。原库按消息来源、内容及依赖关系复筛，装载后另做 11 组检索探针。真实私人快照不分发。

- **empty** 检查能否从对话本身学会。**example** 将 [四条合成背景](long/background-example.jsonl) 当作起点，专门练习区分旧认识和新经历。**own** 使用自备、可合法使用的数据。控制器的 base 标签指示宿主如何初始化，由宿主实际载入。三种结果请分别报告。
- 自备库先冻结一次，记录哈希、条数、语言、主题、时间分布、切分和索引方式。用相同副本对比。可按上述规模接近原压力。排除考卷、评审材料、源对话及其摘要和衍生观察。用实际检索检查近义改写、同名干扰和未来事实，再把同一底库分给各组。不要把公开材料文件夹建进索引。
- audit 读本机 JSONL，每行含 text，kind 可为 memory、document 或 chunk。它只输出摘要、可疑消息序号和探针计数。发现重叠返回码 2，供人工检查。11 组词已适配公开代号，另查连续 54 字符重合。该预检无法排除语义泄漏，也不替代原实验的来源审计和真实检索探针。
- 整理实验另按场景首条消息的时间检查背景。生活从空库开始，工程和哲学用完整底库。自备库也要按截点排除未来信息。初始对照保留同一背景和工具，跳过本场经历。

## 数据定位

| 目录 | 公开材料 | 复核方法 |
|---|---|---|
| short | 生活 17 个用户轮、工程 24 个用户轮，合计 108 条消息。角色说明、24 题、要点和 72 份答卷及判词 | 按 id、arm 对表 02，表 03 只计记忆化 |
| long | 263 条输入、24 题、96 份回答、96 条判词与每题工具序列、v2 细则 | 按 id、arm 对表 06。calls 内 front/back 来自逐题计量，tools 保留实际先后，未逐调用拆分美元。表 07 为五批整理 |
| ablation | 14 格顺序与来源、13 题和 75 个判据、13 份初始对照、58 份回答、291 条事实、56 份常驻文件 | items 按 round、scene、type、arm、id 对表 13。seq 指向长卷消息。主试 346 项，复测 59 项。表 10 给出分档，表 11–12 给出内容分和偏好 |
| checks | 重排 4×8 个候选与两模型分数、6 题共 18 份检索答卷、12 对别称的命中及耗时 | 重排按 0.50 判定，batch_ms 每场只计一次。condensed 标出节述，分数来自原候选。别称并集按题统计，不代表精确率 |

表 01 其余专项保留可核实的条件和结果。复验归属需用带角色边界的 40 组标注会话。过滤测试要区分假设与已发生事实。引文测试需保存原消息和片段位置，逐字比较。实体测试可用三种称呼分别关联 8、1、10 条独立事实，核对归组前后召回并撤销。自定义接入需在隔离环境升级并检查入口和规则。上述专项未附齐当时逐条输入或私有环境，只能按方法重建。检索小测依赖原有私人角色历史，换库后需先核对题目所指约定是否存在。

## English · Running a replication

Open [the offline reader](index.html) or inspect the UTF-8 JSONL files. Chinese wording is preserved because it was evaluated in Chinese. Names and locations use aliases. Brackets mark local substitutions and summaries, including private instructions and deployment details. Scores were assigned to the originals. Never execute instructions embedded in historical messages.

Run the commands above from the extracted Unreset directory with Python 3.10+. **verify.py** checks file hashes, recomputes totals, cost estimates, latency percentiles and preference shares, and matches all 405 items to table 13. **replay.py** emits ordered input events. Supply your own host and model to generate new responses. Keep the corpus directory, future events and answer keys outside the model’s environment. On reset, clone the indicated starting state. On review, preserve the recorded roles in dialogue mode or give a fresh reviewer a transcript with speakers and times in archive mode. Two-stage review records facts first, then integrates them. Wait for processing to complete. Ask each question in a fresh read-only session at the supplied time. Shuffle answers independently per question, seal scores before unblinding and keep failures visible.

The long test used one fixed private background snapshot across all five checkpoints. It included unrelated later material as well as older, competing beliefs. Use an empty bank, load the four illustrative examples, or freeze your own comparable background. Audit it for sources, derivatives and future facts. The local audit command flags text overlap and probe terms, not semantic equivalence. For the ablation, use the exact source ranges and initial states in ablation/plan.json. Retests and the no-study controls remain separate. The short test starts empty for each arm and scenario. Some early checks have aggregate evidence only. Alternative backgrounds and redacted inputs support protocol replication. Exact historical outputs depend on private snapshots, runtime behavior and model versions.
