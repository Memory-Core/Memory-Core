# Unreset | A reader’s guide to the evidence

[Read the article](ARTICLE.md) · [中文正文](技术正文.md) · [Worked examples](Unreset-评测证据附录.md) · [Full methods and field definitions in Chinese](评测方法与数据字典.md)

The article and figures are available in English and Chinese. We retain the Chinese in the answers, rubrics, reviewer notes, screenshots and excerpts so readers can check the wording that was scored. English quotations in the article are translations. The recorded release handoff is a demonstration, separate from the scored tests.

## Reading the archive

On GitHub, use the Markdown and CSV links below. For the interactive version, extract the offline ZIP with its directory structure intact and open **en.html** or **index.html** in a browser. Follow **Evaluation archive** to the original Chinese data. Under 长卷, pick a question and hide scores and comments to read both answers first. Under 三方评阅, compare the four answers’ scores and first choices. Q01 in the review comparison has [its own four answers](Unreset-评测证据附录.md#q01). Its two long-horizon counterparts were generated separately.

## How to check the results

1. **Short test.** Sum the everyday and work points in table 02. The five checks on the first proposal are separate. Table 03 reports processing time and usage. Mem0's estimate excludes embeddings.
2. **Long-horizon test.** In table 06, pair rows by question ID for 默认单阶段 (Unreset default) and 原生同步 (synchronous Hindsight). Sum their scores independently out of 96, then compare each pair to reproduce 10 wins and 14 ties. Tables 05 and 08 contain the criteria, both redacted answers, comments and omissions. The 96 measurement rows cover four configurations. The 48 full-length answers cover the two groups used in the headline comparison. Table 15 provides 15 short source excerpts across 12 questions.
3. **Cost.** Sum each configuration’s unrounded review estimates in table 07 and answering estimates in table 06. Divide the difference by the synchronous Hindsight total. Round at the end. The published totals are reference-rate estimates. They are separate from subscription charges.
4. **Review design.** The symbols A–D apply to the 13-question comparison. A and B keep the original conversation. C and D read the archive in a fresh session. A and C use one self-directed stage. B and D use two fixed stages. In table 11, sum the content columns out of 52. The background-only control retained its search tools.
5. **Preferences.** Each question has four ratings per reviewer and one first-choice vote per reviewer. Split ties evenly. The 39 votes come from the same 13 questions reviewed by the developer and two AI reviewers. Their rating scales differ. Table 11 lists the user's final scores and all first choices. For AI answer means, filter table 13 to 主试 (main trial) and 回答 (answer), then average by group and reviewer. For facts and hot memory, average within each scenario first, then give the three scenarios equal weight. Exclude the retest of the extended-conversation scenario from these means. Table 12 summarizes the results. Table 13 contains ratings for all 405 items per AI reviewer. Selected memory excerpts appear in table 14.

## Data index

- [01 · Early design checks](data/01-早期验证.csv) — 8 rows
- [02 · Short test by question](data/02-短测逐题.csv) — 24 rows
- [03 · Short test usage](data/03-短测用量.csv) — 6 rows
- [04 · Long-horizon summary](data/04-长卷总览.csv) — 4 rows
- [05 · Long-horizon questions and rubrics](data/05-长卷题面与评分.csv) — 24 rows
- [06 · Per-question scores, time and cost](data/06-长卷逐题计量.csv) — 96 rows
- [07 · Review batches and usage](data/07-长卷整理批次.csv) — 20 rows
- [08 · Redacted answer pairs and grading notes](data/08-长卷双组答卷.csv) — 48 rows
- [09 · Review conditions](data/09-整理方式.csv) — 4 rows
- [10 · Review comparison questions and rubrics](data/10-整理实验题面与量表.csv) — 13 rows
- [11 · Content, user ratings and first choices](data/11-内容分与最终偏好.csv) — 13 rows
- [12 · Three-reviewer summary](data/12-三方评阅汇总.csv) — 4 rows
- [13 · Two AI reviews of 405 items](data/13-双评405项.csv) — 405 rows
- [14 · Selected memory excerpts](data/14-记忆样本.csv) — 9 rows
- [15 · Historical source excerpts](data/15-历史依据节录.csv) — 15 rows

[Machine-readable archive](data/评测档案.json) · [SHA-256 inventory](SHA256.txt)

Bracketed substitutions remove private details, operational settings and selected implementation wording. They preserve the distinctions used to assess errors and omissions. Readers can check the published arithmetic and compare the available evidence. The [replay reader](https://unreset.app/research/replay/) adds the redacted input conversations, all 72 short-test and 96 long-horizon responses, tool sequences, 405 reviewed items and 13 control answers. The [replay guide](replay/README.md) explains how to recompute the results and use alternative backgrounds. The original private bank and runtime are not distributed.


## Video comparison evidence / 视频双场景核验

- [Work dispatch and the Portland dinner case / 私聊派工与波特兰晚餐](cases/README.md)
