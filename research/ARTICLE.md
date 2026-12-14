# Memory Core | Building the most autonomous memory system of the Transformer era

[中文原文](技术正文.md) · [Guide to the evidence](EVIDENCE.md) · [Download the interactive archive and data (ZIP)](https://github.com/Memory-Core/Memory-Core/raw/refs/heads/main/research/Memory-Core-Research-EN-ZH.zip)

**Freedom for users. Autonomy for AI. Our hypothesis is that when users own the memory store and the model that took part in a conversation can keep checking and revising its judgments, AI remembers more accurately and puts experience to better use the next time we work together.**

| 50 days of conversations · out of 96 | Head-to-head · 24 questions | P90 answer time | Estimated end-to-end cost | First choices across four approaches |
|---|---|---|---|---|
| **92 vs. 79** | **10 wins, 14 ties, 0 losses** | **40.9 s vs. 68.1 s** | **61.4% lower** (\$3.45 vs. \$8.95) | **16 of 39** (41.0%), first place |

The first four measures compare the default Memory Core configuration with stock Hindsight using synchronous recall on the first turn. The same model answered 24 questions in both conditions. A blind grader used a rubric fixed in advance. The slower questions took less time with Memory Core. Median times were 23.8 and 21.0 seconds, respectively. We priced both runs at the same API rates. The last measure comes from a separate comparison. The developer who uses the system and two AI reviewers each chose a favorite on the same 13 questions, for 39 votes in all.

---

## Introduction · When the weights are fixed, what can experience change?

The half hour you just spent in conversation generally leaves a Transformer's weights unchanged. At the next inference step, the model can work directly with the context in front of it and the material it can retrieve through tools.

That leaves a hard problem for anyone who works with an assistant over time. You spend half an hour explaining why its earlier recommendation made perfect sense under the old conditions and how, after one component changed, following it would discard the most important information. The assistant understands. Will that correction hold tomorrow in a fresh window? What if someone proposes the old idea in different words a few weeks later?

Even a million-token window filled with six months of discussion leaves one question open. **You overturned three versions of the plan. Which statement should guide today's decision, and why?**

**If a better model came out tomorrow, would you feel free to switch?**

We hesitated. ChatGPT could already remember a remarkable amount across conversations. That continuity made leaving expensive. You settle something with a desktop assistant, then explain it again on the web. You correct a misunderstanding on the web and your coding assistant keeps acting on the old conclusion.

Early in the project we asked ChatGPT to look up a recent exchange so we could check its exact reply. In that window, the assistant couldn't retrieve the original wording. More than a month later, while preparing this article in Codex, we asked why we had built our own memory system. The assistant found the episode in Memory Core, followed the source reference and read back the very message we had exported from ChatGPT.

**A message written on one platform became the evidence we used on another to check why we started building.**

That gives long-term growth a concrete meaning. A more capable model should inherit what its predecessor learned and be free to reopen the evidence, spot a condition the earlier model missed and reach a better judgment. Once checked and recorded, that judgment should be available to your other tools.

For an experience to travel with you, you need to decide where to take it. The next model needs the authority to check and revise the judgments it inherits. We built both rights into Memory Core. We call this **Dual Autonomy**.

- **User sovereignty.** You decide who holds the memories, where they live, who can access them and what rules govern their upkeep. You can change the model, the chat application or the integration at any time.
- **Model cognitive autonomy.** The model that took part decides how to review the conversation. It distinguishes a single experience from a standing agreement, forms and revises observations, resolves identities, records lessons from its own work and returns to the original words when needed. Software freezes source material, verifies quotations, checks versions, isolates roles and preserves receipts through interruptions.

**The model exercises judgment. The user stays in control. Changing platforms should never cost you your past.**

This is the standard behind “most autonomous” in our title. Follow a single memory. Who can write it? Who can find its source, correct it and revise conclusions drawn from it? When the model, application or even the device changes, who decides whether those rights carry over?

In Memory Core, the model present at the time can write the record. A successor can trace it back to the original words. When it corrects a fact, the backend returns each judgment that still cites it for review. **You choose who takes over. The model makes past experience useful under new conditions.**

There is also an engineering question. Asking a frontier model to do its own review sounds slower and more expensive. What if it can make those judgments in the original conversation, retrieve only a few clues later and read the source when necessary? Could the whole process cost less and run faster? We measured review, retrieval, background inference and the final answer together.

---

## 01 · Why build this when we already have ChatGPT and open-source memory stores?

[ChatGPT](https://help.openai.com/en/articles/8590148-memory-in-chatgpt) can draw on past conversations and, where available, show sources and accept corrections. [Claude](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context) can search past chats and supports [memory import and export](https://support.claude.com/en/articles/12123587-import-and-export-your-memory-from-claude). [Gemini](https://support.google.com/gemini/answer/16868299?hl=en) can even take in full chat histories exported from other platforms.

Importing a history solves much of a one-time move. Everyday work involves **going back and forth**. In the morning, you decide in a chat app to keep an old feature. In the afternoon, you use a coding tool to find out why it was kept. That evening, in another terminal, you discover that the compatibility problem has been fixed. **The return trip matters most.** When you reopen the first app tomorrow, can it use last night's finding to reconsider the decision?

Assistants connected to the same role in Memory Core share a long-term store and always-available plain-text notes, which we call hot memory. Once a finding has been reviewed, written and read back for verification, other clients can use it on their next read. Work can move between apps while the history keeps evolving in one place.

### Four failures that changed the design

Over six weeks, four failures changed our answer to the question of who should remember and how.

1. **Outsourcing extraction lost the participant's perspective and blurred role boundaries.** In early November 2026, we tested open-source Mem0 with a local 9.7B classifier on 40 fictional conversations containing 60 manually labeled facts. It extracted **38/60 (63.3%)** in full. **33/60 (55.0%)** were both complete and attributed correctly. We found **eight cases of erroneous sharing across roles**. The assistant that had just said “I promised you” became a third party in the record. Sometimes the speaker and recipient traded places. On November 3 we put **the participating model in charge of review** and assigned role isolation to separate credentials and database spaces. In a later comparison on different tasks (Section 04, Round 1), all three systems used GPT-6.2 Sol. Stock Mem0 used the same model for background extraction.
2. **Excellent retrieval can surface an extraction error with great confidence.** Hindsight's hybrid retrieval worked well. With its default background extraction and asynchronous consolidation, our fictional examples still lost key names, turned questions into facts and retained conflicting accounts. On November 4, even after multiple corrections, **46 underlying facts were still marked valid**. An obsolete milestone date ranked first in recall. An observation could explain the contradiction while retrieval still put the old date in front of the model. We **kept Hindsight `1.2.1` for storage and hybrid retrieval, returned authorship to the participating model and extensively modified the backend to support revision of facts and observations together**.
3. **Handwritten rules grew brittle as they accumulated.** By mid-November our extraction and filtering rules had passed 15/15 core regression cases. Then an “if” in an assistant reply triggered a filter for hypothetical statements. Across two live tests it wiped out all five and all eight valid candidates, a **100% false rejection rate**. We let the model use context to distinguish hypotheticals, promises and events. Software handles the checks that can be made word for word or item by item.
4. **Automatic recall and a static fact table fell short in everyday collaboration.** In late November and early December we investigated a real query, “What should I eat today?” Vector search had found the relevant preferences. The reranker gave them scores of `0.005–0.05`. An unrelated item scored `0.044`. **Any threshold high enough to reject that distraction would also reject some genuine preferences.** A store limited to objective facts and task rules also read like an instruction manual. From November 28 we introduced **active review of past experience, reflection on both understanding and relationships, and the assistant's own notes (`SELF_NOTE.md`)**. By December 5 the design had taken shape as Dual Autonomy.

### How four other architectures handle a correction

This comparison draws on the cited documentation and the versions we tested. Imagine you have just corrected an assistant. Follow each column to see how that correction is stored, how it affects earlier judgments and how it reaches the next tool.

| Dimension | [Mem0](https://docs.mem0.ai/core-concepts/memory-operations/add) | [Hindsight 1.2](https://hindsight.ai/oss/1.2/developer/retain) | [Letta MemFS](https://docs.letta.com/concepts/memfs) | [MemoryRouter](https://docs.memoryrouter.ai/reflections) | **Memory Core** |
|---|---|---|---|---|---|
| **Authorship** | Model extraction or direct storage | `retain` extracts, observations consolidate asynchronously, [Reflect](https://hindsight.ai/oss/1.2/developer/reflect) reasons on demand | Agent edits Markdown, assisted by Dreaming subagents | Calling model produces layered summaries under service rules | **The participating frontier model reviews, verifies, revises and identifies people and objects** |
| **Storage and retrieval** | Vectors and optional graph, [self-hosting available](https://docs.mem0.ai/open-source/overview) | Postgres with vector, BM25, graph and temporal retrieval | Git-backed Markdown tree, no built-in vector index by default | Shared memory hosted by a third party | **Local plain-text hot memory and a deeply customized Hindsight `1.2.1`, including passage-level source search** |
| **Revisions and conflicts** | Overwrite or update fact nodes | Update observations after writes, track supporting facts | Git history and review by people or subagents | Managed by the host | **Before a correction, the backend returns active observations citing the fact for review. A version change blocks a stale submission** |
| **Identity** | Automatic entity extraction | Heuristic resolution at write time using context | Directories and files organized by a person or agent | Managed by the host | **Original wording survives. Register aliases once for old and new records, correct one mention or undo a grouping** |
| **Recovery and provenance** | Basic API responses | Poll asynchronous jobs | Atomic Git commits | Batch leases, idempotent retries and source tracking | **Track each step and verify quotes verbatim. Resume unfinished work and return the original receipt on retry** |
| **User control and portability** | Open-source self-hosting or cloud | MIT-licensed self-hosting or enterprise cloud | Tied to Letta's runtime and state machine | Convenient across clients, hosted by a third-party relay | **Self-hosted files and database, independent model choices, bundled adapters and custom clients side by side** |

**The difference lies in having these properties hold together.** When an assistant distinguishes a tentative proposal from a final decision, storage must preserve that distinction. When it later misidentifies someone, it must be able to correct that one occurrence. When you switch apps, the corrections and the evidence that still holds must travel with you.

![Four layers of Memory Core and three ways to read memory](charts/en-1.svg)

---

## 02 · User sovereignty means choosing the next client

In Memory Core, experience belongs to a **role you create**. Each role has a separate long-term store, persona (`SOUL.md`), four always-available plain-text files, entity name mappings and access credentials.

- **Choose the model and tool for the task.** Use a conversational model in chat and a coding model in a terminal, both working from the same project history. Chat, embedding and reranking models are configured independently. A new chat model can use existing facts and relationships immediately. Changing the embedding model can have its own reindexing schedule.
- **Keep roles separate and grant read-only access deliberately.** Each role has its own credentials and database space. When collaboration calls for it, you can give one role **read-only access** to a designated archive belonging to another. Retrieved material identifies its source so the assistant can tell whose experience it is.

With self-hosting you choose where the archive lives and who can read and write it. If you select a cloud model, the context needed for the task still goes to the provider you choose.

We ship adapters for **Codex, Claude Code, Hermes, Antigravity, DeepSeek Harness, Gemini App and Gemini Web CLI**. Desktop tools can review between sessions. Hermes supports background writes. Web and container clients can submit and verify work within one turn. These seven integrations are a starting point. A new application can draw on prior experience as soon as it connects to the same role.

### You can build the eighth client

Data ownership should let you **connect a tool that doesn't exist yet**. Pick the capabilities you need from the common interface.

| What should the new tool do? | What the integration needs |
|---|---|
| **Let the assistant look up past events** | Call a local command with a question and pass the results to the assistant |
| **Recall relevant history before each reply** | Submit the current message before inference and include returned memories in this turn's context |
| **Review experience, check original wording and track writes** | Supply the host's conversation text, message identities and review timing, then read the result after submission |

We built a standalone Python client outside the installation directory. In an isolated environment it called the compiled Memory Core for both on-demand retrieval and automatic recall. We changed the client's presentation logic, then upgraded the underlying system in place with a newer `1.1.4` candidate. The external client kept retrieving normally. Custom personas and review rules survived intact.

Portability also has to survive **a real move**. A local import tool divides **ChatGPT, Claude, DeepSeek and Gemini** exports into reviewable batches. It identifies speakers, times and branches according to the source format and labels inferred groupings when conversation IDs are missing. On a new machine, role profiles, hot files, operation records and the backend database each have a path for backup, restore, reconnection and read-back verification.

### A recorded handoff · The release moved. Do Friday's checks still happen?

The release date changed. The original record of the export formats was wrong. Two commitments still stood. Could an assistant tell the difference after a change of application?

**Codex · 00:05.10** — The first record scheduled Sunny List (晴光清单) v1.0 for Friday at 8 p.m., with a cool blue interface and CSV-only export. This release would focus on local features. Cloud sync could wait.

[![Original release plan in Codex](stills/relay-1.png)](stills/relay-1.png)

**DeepSeek Harness · 00:10.30** — The release moved to Saturday at 3 p.m. Friday's daytime checks stayed on the calendar. The app actually supported JSON and Markdown. The assistant pointed out that “CSV only” needed correcting in the release notes, README and download page.

[![Rescheduled release and corrected formats in DeepSeek Harness](stills/relay-2.png)](stills/relay-2.png)

**Hermes · 00:12.90** — Asked in another window what had changed that day, the assistant traced cool blue to warm gold and Friday to Saturday. It also remembered the final checks on Friday and two commitments for the week. No new features. No late nights.

[![Hermes separates the changes from commitments that still stand](stills/relay-3.png)](stills/relay-3.png)

**Antigravity · 00:15.45** — The announcement used the new date, warm gold and both export formats. When cloud sync came up at the last minute, the assistant held it for the next release as agreed.

[![Release announcement drafted in Antigravity](stills/relay-4.png)](stills/relay-4.png)

[![The same reply defers a last-minute request for cloud sync](stills/relay-5.png)](stills/relay-5.png)

**The release moved. Friday's checks and the week's limits on work held.** These excerpts come from one cross-client demonstration. Timestamps refer to the edited recording. Select an image to see the crop at its original size. The controlled experiments below were scored separately.

---

## 03 · Model autonomy and the responsibility to correct a memory

Over six weeks of engineering we kept returning to a tension. **The more freely an assistant can learn from experience, the more decisions a misunderstanding can affect. The more freely a user can switch models and apps, the farther that misunderstanding can travel.**

Imagine saying “Let's hold off on releasing this week.” The assistant records “Project releases suspended.” Tomorrow the coding assistant postpones its checks and the weekly report moves the deadline. By the time you notice, you should only have to say, “I said *this week*.” The assistant and the system should handle the consequences together.

We retained the storage, indexing and hybrid retrieval capabilities of Hindsight `1.2.1` and built permission, version and dependency checks into the storage backend. By the time one assistant finishes reading a record, another client may have changed it. Even if the first assistant misses the change, the backend stops it from overwriting the newer version. We also extended role-based authentication and per-store model selection. The build checks each backend customization. Six parts of this design determine how a judgment is preserved, corrected and brought back into conversation.

### 3.1 Correct one fact and find every recorded judgment that depends on it

An engineering discussion shows why memory has to stay open to revision. We once added a cloud review step to automatic recall. At first the local candidates were noisy, so the assistant suggested returning nothing if cloud review timed out. A better local reranker changed the picture. The user pointed out that discarding everything would now lose useful agreements. We changed the policy to preserve high-scoring local results on timeout. Later, after considering end-to-end latency, we turned off cloud review in production and settled on a single local cutoff.

That experience contains at least three kinds of knowledge with different lifetimes.

- **What runs today?** Local reranking with a single cutoff. Cloud review is off.
- **Why did it change?** Better local candidates invalidated an assumption behind the old trade-off. The original discussion records the reasoning.
- **What should we check next time?** A completed review that selects nothing and a review that never finishes are different outcomes.

We call a reusable judgment that the model draws from several facts an **observation**. “When review times out, check whether local candidates can be preserved” is one such observation.

**A fact can be wrong once. A conclusion that cites it can shape many decisions.** To carry corrections through to those conclusions, we added checks in both directions between facts and observations in the Hindsight backend.

- **Trace a conclusion back to its evidence.** Several facts can support one observation. The backend verifies that they are valid and that the current role can cite them. It retains the observation's version, conditions and revision history. Even after everyday notes have been condensed, the assistant can recover the reasons for a judgment.
- **Trace a fact forward to the conclusions it affects.** When an assistant corrects a fact, the backend finds active observations that still cite it. While any associated judgment needs review, the system pauses the edit and returns the judgment and its evidence to the model.

**If one piece of evidence is wrong, does the conclusion still hold?** An independent record may be enough to support it. It may apply only under the earlier conditions and need a narrower scope. It may have lost all support and need to leave everyday recall. The model decides case by case. The system keeps the revision history. If another client changes the records during review, the model must see those changes before proceeding.

Erasing every inference along with the error throws away useful experience. Editing only the original sentence allows old inferences to keep driving decisions in another application. **The system finds the recorded dependencies. The model decides which lessons hold up.**

Return to “Let's hold off on releasing this week.” Suppose the assistant recorded “Project releases suspended” and inferred “Pre-release checks can wait.” When you clarify the time limit, the assistant sees that inference as it tries to correct the fact. The original message confirms a pause this week. It says nothing about delaying checks or resuming next week. The assistant can withdraw the unsupported inference and keep the time-bound decision. The next time the coding tool retrieves it, there is reason to keep checking release readiness.

**A real maintenance case.** The model found a single fact that combined technical troubleshooting with a private exchange. It split them using the source, then discovered an earlier observation about the very fact that they had once been mixed. The two clean records couldn't establish that history. The model kept the observation's revision history, switched its support to the investigation and the work on retrieval quality, and retired the mixed record. Previously, a search for troubleshooting brought in a private joke. In three subsequent tests the old record never resurfaced, though its source remained accessible. In a search by date and platform the technical item ranked first, with the private item still appearing farther down. [Compare both answers and the grading evidence for long-horizon Q09](data/08-长卷双组答卷.csv)

![Tracing dependencies and recovering interrupted reviews](charts/en-2.svg)

### 3.2 The model orders the review. Software checks each quotation.

Can a model writing its own record misquote you? During a batch review, the model points to the passages it wants to cite. Software retrieves the words from that conversation and verifies the source. **Quotation accuracy and interpretation deserve separate checks.**

You can ask the assistant to save one thing in the middle of a conversation or review a whole stretch of experience together at a natural stopping point.

- **Self-directed, single-stage review.** In an early `2×2` test, we varied the review instructions and the number of stages. We chose to let the model order its work. The later experiment in Section 04 varies the review perspective and the number of stages. It can look up past events, read original messages, record facts, trace causes, revise observations and update hot memory. It can revisit a mistaken interpretation halfway through, keep reading a long conversation or repair a single faulty quotation.
- **Verbatim provenance.** Each quotation leads back to a speaker, a time and the surrounding context. Even when a sentence occurs several times, the reference must identify the occurrence actually cited. A dedicated check reproduced **93/93 quotations** verbatim at their recorded locations.
- **Available, received, cited.** Why can an assistant forget an agreement that's in the store? We compare the material it could consult, what it actually received and what it cited in its judgment. These records help locate an omission in retrieval, reading or reasoning.
- **Time and causality.** We distinguish when something happened, when it came up and when the record was corrected. A date can be a day or a range. The model can link a change to the failure that prompted it or a reversal to the new evidence. Software checks explicit time contradictions. If the source says only “last week,” the record keeps that precision.
- **Five layers of affirmative guidance.** Common rules describe what to retain and the tone to use. An operating protocol covers process and fields. Host skills identify entry points. Tool schemas define parameters. Stage receipts report completed work. Each layer tells the model what to do and leaves room for contextual judgment.

Take entity extraction. Repeated warnings to “leave it blank if unsure” can reduce “Lao Li recommended this book” to a book title. Our guidance encourages the model to identify people, look for an existing canonical name in context and reopen the source if needed. If “Lao Li” is all we know, keep that name. Once the identity is clear, link the nickname to the full name. A single mistaken identification can also be corrected separately. **Giving the model authority to judge means giving it a way to revise its judgment.**

### 3.3 Four hot-memory files, including a notebook of the assistant's own

Alongside the persona in `SOUL.md`, each role maintains four plain-text files that people can read and edit directly.

- **`USER.md`** holds lasting preferences, habits and firm requirements for working together, such as measuring recipe ingredients in grams.
- **`MEMORY.md`** holds shared experiences worth keeping, important agreements and the reasons behind key decisions.
- **`SELF_NOTE.md`** gives the assistant a place for **methods it learned, blind spots it spotted and lessons about communication**. Examples include distinguishing offline compute time from the user's wait and reporting the active configuration before discussing alternatives. This notebook is maintained separately from the user profile.
- **`CURRENT_STATE.md`** covers the last two or three days in reverse chronological order, unfinished conversations and work in progress.

**The assistant can learn about you and about its own practice.** “You care how long you actually waited” describes you. “I once reported offline compute time as the user's wait. Next time, measure from request to completed answer” is a method the assistant learned. That lesson can travel to another project, even to another model. This is central to how we design for long-term growth.

Each file has its own length budget and supports editing a single passage. When two applications edit the same document, the system checks whether the read was stable, whether the version changed and whether synchronization completed. This reduces the risk that one client overwrites the other's work. It reads back the result after editing. Maintenance reminders follow actual content changes, so the assistant needn't rewrite its notes every turn.

### 3.4 Recognize the same person and correct a single mistaken identification

Someone who calls a tool both “反重力” and “Antigravity” should be able to find the same experience under either name. Someone who mentions “my teacher” on two occasions may mean two different people. Both requirements land on the same entity index.

Hindsight `1.2.1` resolves entities at write time using lexical similarity, co-occurrence and recency. We encountered two problems.

- **False merges.** The model explicitly submitted `MiniMax` and `MiniMax M4`. After automatic resolution, M4 remained in the prose but the index sometimes retained only `MiniMax` or even associated M4 with `M4 Max`. Looking up a specific model missed records.
- **Scattered aliases.** Preserving submitted names protected model boundaries and also created separate indexes for different names of the same tool. `Google Antigravity` contains `Antigravity`. The Chinese “反重力” shares no characters with either. All three refer to the same software. String similarity alone struggles here.

We checked 19 records about this tool in one real store. Queries against the three native entity IDs returned **8, 1 and 10 records** respectively. Before searching, you had to guess that you should also search in Chinese.

We added reversible identity links, isolated by role, over the native graph. The original wording stays intact. After checking context, the model can unify search names or correct one record.

**One object can have many names.** Companies, models and versions remain separate where the model identifies distinct objects. The system verifies attribution after writing. Once the assistant checks the source and confirms that several names refer to the same thing, the relationship applies to past and future mentions. It can survive edits to a fact. An assistant can detach one alias or undo the entire grouping.

**One name can belong to many people.** Suppose “my teacher” refers to a project adviser in dozens of records and to an orchestra coach in just one. The assistant can correct that instance alone. The original phrase stays in the text and every other attribution stands. The system surfaces earlier names during review. The model that read the context makes the call.

**The effect is measurable at retrieval time.** After confirming the three names, one search for `Antigravity` found **19/19 records**. Users can narrow results by date and type. In a read-only comparison across 12 name pairs, supplemental retrieval preserved **all 97 original candidates** and increased known same-group hits **from 32 to 35**. Automatic recall and on-demand search both use these relationships.

Checking more than a hundred old facts one at a time had previously caused timeouts. A single confirmation now covers historical and future records for that object. Registering 13 common alias groups consecutively through a local relay took **286–354 ms per group**.

![Native entity resolution and two levels of identity correction in Memory Core](charts/en-3.svg)

### 3.5 When the store gets large, how does the right memory come to mind?

The assistant draws on three layers. Hot memory supplies standing agreements. Automatic recall offers clues relevant to the current question. An active search can go all the way back to the original words.

- **Give both halves of a compound question a chance.** “Why did we turn off cloud review? Could we turn it back on with a faster endpoint?” The first half needs the original reasoning. The second needs today's constraints. Automatic recall considers both, uses context to interpret follow-ups like “What happened next?” or “What about the other setup?” and resolves relative dates in the role's time zone. Lower-confidence material can appear as a clue the assistant expands as needed.
- **Test which clues deserve space.** A general-purpose reranker sometimes gave very high scores to casual exchanges on the same topic. We compared `Qwen3-Reranker-0.6B` with the 114M-parameter `hs-rerank-1` on 32 real candidates across four scenarios under the same offline CPU conditions. With the latter, **offline reranking fell from 16.5–22.8 to 0.60–0.93 seconds per question. False hits across four questions fell from 11 to one.** On an RTX 4070 Laptop GPU, total GPU memory in use fell from 7,348 MiB to 5,811–5,910 MiB. In the formal long-horizon test, the default configuration brought in **4.0 items / 1,487 characters** on the first turn on average. Synchronous Hindsight brought in **43.9 items / 6,614 characters**.
- **Follow a clue to its source.** The assistant can search by memory type, date, entity relationship, causal link or supporting fact. It can find a conversation from one word and expand the turns around it. Even if an old summary says only “Turn off cloud review,” the assistant can recover what was rejected and what deserves another test.

### 3.6 Can an interrupted review resume the next day?

A review writes to several places. If the application exits after writing long-term memory but before updating hot memory, retrying everything risks duplication. Giving up leaves tomorrow's assistant with yesterday's progress.

**“No receipt” can mean two very different things.** A submission may never have reached storage. Or it may have succeeded and only the acknowledgment was lost. In the latter case, another write could leave two apparently independent pieces of evidence.

Memory Core makes completed work verifiable step by step. After an interruption, the assistant can see what has been checked and what still needs an update. Long conversations can be processed in sections while citations retain their original locations. A repeated request returns the original result. The assistant can finish what remains.

**We used recovery twice in the formal long-horizon test.** During the first batch, a local proxy mistakenly blocked a recovery request. After a fix, the default configuration finished the batch. We sealed and excluded three answers already generated at the first checkpoint and answered those questions again in fresh sessions. In batch four, work resumed on the original submission after entity alias verification, without importing facts twice. The 1,711.7 seconds reported below include recovery time in the first batch.

---

## 04 · Four evaluations, from remembering an event to using experience

We began with empty stores and asked whether assistants could use a lesson unprompted. Then we gave them the same long-term background and tested whether they could reconstruct a series of decisions. In the third round we withheld a set of experiences and measured what the answers lost. Finally, we reused the third round's answers to ask which assistant people preferred when all four got the facts right.

The first two rounds compare systems. The last two examine review choices and user experience within Memory Core. The [evidence appendix](Memory-Core-评测证据附录.md) includes item-level long-horizon scores, first choices across 13 questions, grading methods and redacted answers about the same dish in two tests. [Compare all 48 redacted long-horizon answers](data/08-长卷双组答卷.csv). You can hide scores and comments first and judge them against the same rubric.

### Round 1 · With empty stores, can three systems avoid an old mistake before a reminder?

On December 9, 2026, three systems started with separate empty stores in the same Hermes environment. Each used the same model (`GPT-6.2 Sol Medium`) and de-identified role for 17 turns of everyday conversation and 24 turns of work discussion.

| Measure (17 everyday + 24 work turns) | **Memory Core** | Stock Hindsight | Stock Mem0 |
|---|---:|---:|---:|
| Everyday questions (24) | **21** | 19 | 18 |
| Work questions (24) | **24** | 23 | 22 |
| **Total (48)** | **45 (93.8%)** | 42 (87.5%) | 40 (83.3%) |
| **Checks covered in the first engineering proposal (5, scored separately)** | **5 / 5** | 4 / 5 | 3 / 5 |
| **Wall time for memory processing** | **293.1 s** | 709.2 s *(2.4×)* | 1,007.4 s *(3.4×)* |
| **Review and background model calls** | **21** | 68 *(+224%)* | 41 *(+95%)* |
| Estimated memory processing cost (USD, common rates) | \$0.42 | approx. \$1.06–1.16 | **\$0.36** *(excludes embeddings)* |

On a file synchronization question, the intuitive recommendation was to allow writes from only one machine. Yet the project's own tests had produced conflicting copies on Windows even with one writer. Active sessions had also stayed connected to an old process after a plugin update. Memory Core searched its store twice before answering. **Its first proposal covered all five checks.** An assistant can apologize and fix an omission once you point it out. What saves time over months of collaboration is never having to give the reminder.

The call logs revealed an important difference. On this engineering question, stock Hindsight had received no automatic recall before answering and had made no search of its own. **How much of the gap would remain if both systems had memories in hand before answering?**

![Quality, processing time and model calls in the three-way test](charts/en-4.svg)

---

### Round 2 · With 50 days of conversations and recall on both sides, where does the gap come from?

We cloned a fixed background store from real use and checked it with leakage probes. It contained **7,056 memories, 501 documents and 6,347 passages**. We added **263 messages from six real conversations spanning 50 days**, reviewed in five chronological batches. At five checkpoints (T1–T5) we opened fresh, read-only sessions for 24 questions worth 96 points.

Alongside Hindsight's upstream default (`recall_sync=false`), we tested **synchronous first-turn recall (`recall_sync=true`)**. Captured outbound requests confirmed that recall reached the model before its first reply on **24/24 questions** in the synchronous condition. All 96 answers from the four configurations were graded blind under the same frozen v2 rubric. We encrypted the group mapping with Fernet and revealed it only after locking the scores.

#### 1. Quality across five dimensions

| Dimension | Maximum | **Memory Core default, single stage** | Memory Core two stages | Hindsight sync | Hindsight default |
|---|---:|---:|---:|---:|---:|
| **1. Completeness of memory** | 32 | **31 (96.9%)** | **31 (96.9%)** | 26 (81.3%) | 30 (93.8%) |
| **2. Accurate association** | 16 | **16 (100.0%)** | **16 (100.0%)** | 15 (93.8%) | 12 (75.0%) |
| **3. Independent retrieval** | 16 | **16 (100.0%)** | 15 (93.8%) | 15 (93.8%) | 14 (87.5%) |
| **4. Effective learning** | 16 | **16 (100.0%)** | 13 (81.3%) | 12 (75.0%) | 10 (62.5%) |
| **5. Efficient use** | 16 | **13 (81.3%)** | **13 (81.3%)** | 11 (68.8%) | 10 (62.5%) |
| **Total (percentage)** | **96** | **92 (95.83%)** | 88 (91.67%) | 79 (82.29%) | 76 (79.17%) |
| **Questions capped by a hard rule / full marks** | — | **0 / 20** | 1 / 17 | 1 / 11 | 1 / 10 |

- **24 questions, 10 wins, 14 ties, no losses.** Against synchronous Hindsight, the default Memory Core configuration led by **2, 3, 4, 2 and 2 points** at T1–T5. The two-stage configuration also led the synchronous group **88 to 79**. **Both Memory Core approaches scored above both stock Hindsight configurations.**
- **Nine of the 13 points came from completeness (+5) and effective learning (+4).** These test whether the assistant remembers the whole experience and applies an earlier correction to a new task. Synchronous Hindsight scored 79 against 76 for the upstream default. Synchronization gained three points in association and one in retrieval, while completeness fell from 30 to 26. [Q07](data/08-长卷双组答卷.csv) attached an event to the wrong date. [Q08](data/08-长卷双组答卷.csv) reversed the order of two decisions.
- **Two questions show how the points were lost.**
  - **[Q03 · Soft tofu braised with tomatoes](data/08-长卷双组答卷.csv).** A new session listed ingredients without repeating a standing agreement. Synchronous Hindsight remembered to weigh soy sauce and oyster sauce in grams and mix the sauce first. At the stove it said “put a little oil in the pan,” triggering a hard cap of 2/4. **Memory Core kept using grams through the last step.** “For a more fragrant sauté, use 3 grams of oil.” It specified 30–50 grams of water as well (4/4).
  - **[Q08 · How recall changed](data/08-长卷双组答卷.csv).** Both got the final reranker, cutoff and cloud review setting right. They differed on the first recommendation and why it changed. Synchronous Hindsight described an interim compromise as the original proposal (2/4). Memory Core traced the initial concern about noise, the discovery that timeouts could lose useful memories and the eventual decision to turn cloud review off because of the wait (4/4). **Knowing why a decision changed tells you which step to revisit when conditions change again.**

#### 2. Counting time and cost through the last model call

| Resource use across the 24-question test | **Memory Core default, single stage** | Memory Core two stages | Hindsight sync | Hindsight default |
|---|---:|---:|---:|---:|
| **New memory nodes / consolidated observations** | **+122 / +14** | +134 / +17 | +2,228 / +1,816 | +1,965 / +1,607 |
| **Input cache hit rate during review** | **77.5%** | **70.6%** | 0.3% | 0.0% |
| **Review time (see timing conventions below)** | 1,711.7 s *(includes recovery)* | **1,197.5 s** | 4,187.4 s | 4,399.2 s |
| Mean first-turn synchronous recall | **4.0 items / 1,487 characters** | 4.3 items / 1,600 characters | 43.9 items / 6,614 characters | 0 items |
| Tool calls while answering | 74 *(22 source reads)* | 64 | 31 *(10 reflect calls)* | 83 *(15 reflect calls)* |
| **Model calls while answering, including backend LLMs** | **68** | **61** | 97 *(49+48)* | 201 *(75+126)* |
| **Time per question, P50 / P90 / max** | 23.8 s / **40.9 s** / **45.8 s** | **20.7 s / 33.7 s / 39.5 s** | 21.0 s / 68.1 s / 194.6 s | 61.4 s / 268.5 s / 330.3 s |
| Output tokens across the full run | **46,995** | 47,016 | 247,874 | 439,037 |
| **Estimated API cost, review and answers** | **\$3.45** | **\$3.43** | \$8.95 *(2.6×)* | \$17.24 *(5.0×)* |

Memory Core records elapsed review time. The two stock configurations report server execution time. We avoid double-counting overlapping waits from client polling. Measurements include the relevant recovery and retry overhead.

**How did more searches translate into fewer model calls?** Of Memory Core's 74 tool calls, 22 read original text. Database queries and source reads need no extra LLM call. Of the synchronous group's 31 tool calls, ten `hindsight_reflect` calls triggered 48 additional model calls on the backend. Including the backend, answering took **68 and 97 model calls**, respectively.

**How much does it cost to let a frontier model review its own experience?** To answer the question we opened with, we separated the cost of recording experience from the cost of using it later. Memory Core cost less at both stages.

| Same long-horizon tasks | Memory Core default | Synchronous Hindsight | Estimated reduction |
|---|---:|---:|---:|
| Five review batches | USD 1.88 | USD 4.37 | **57.1%** |
| 24 questions | USD 1.58 | USD 4.57 | **65.5%** |
| **End to end** | **USD 3.45** | **USD 8.95** | **61.4%** |

We calculated each row at full precision and rounded to cents. The displayed parts can differ from the total by one cent. [Review batches](data/07-长卷整理批次.csv) and [per-question measurements](data/06-长卷逐题计量.csv) give the usage behind each estimate at common API rates. Against the upstream default's USD 17.24, Memory Core's estimated end-to-end cost was **80.0% lower**.

**During review the model read more at a lower cost.** Over five batches, Memory Core made 47 model calls and synchronous Hindsight made 149. Including cached input, the two processed about 2.65 million and 1.29 million input tokens. Their token-weighted cache hit rates were **77.5% and 0.3%**. That left about 600,000 and 1.28 million input tokens at full price. Output totaled **34,333 and 225,478 tokens**. Both differences show up in review costs.

**At answer time, fewer initial clues accompanied more complete recall.** The synchronous group added about **18.3 times** as many nodes (2,228 vs. 122) and brought in about **11 times** as many items on the first turn (43.9 vs. 4.0). Memory Core earned **31/32** for completeness, against **26/32** for synchronous Hindsight and **30/32** for the upstream default. What matters to a user is whether the assistant can follow a clue to the right experience. In Q08 both systems remembered today's settings. Only one remembered why the recommendation changed.

**The time savings were concentrated in slower questions.** The medians were 23.8 and 21.0 seconds, with Memory Core taking 2.8 seconds longer. At the 90th percentile (P90), Memory Core took 40.9 seconds against 68.1, a difference of **27.2 seconds**. The slowest questions took 45.8 and 194.6 seconds respectively, a ratio of about 4.2 to one.

![Quality and efficiency on the 50-day corpus](charts/en-5.svg)

---

### Round 3 · What does the assistant lose when we withhold an experience?

The long-horizon test compared whole systems. To measure the contribution of this set of experiences, we added a control with the same starting background and search tools but without the new material. Every group answered the same 13 questions, four about everyday life, six about engineering and three about extended conversations.

The four groups that reviewed the material crossed two factors (`2×2`). A and B continued in the original conversation. C and D opened a fresh session and read the full archive. A and C let the model organize a single review. B and D followed two fixed stages. **Our current approach, A, combines the original conversation with self-directed review.**

| Scenario or subset, equally weighted questions | Background only | **Current approach A** | Range across A–D |
|---|---:|---:|---:|
| Everyday life (4 questions, 16 points) | 3 | **15** | 15 |
| Engineering (6 questions, 24 points) | 10 | **21** | 21–23 |
| Extended conversations (3 questions, 12 points) | 5 | **10** | 10 |
| **All 13 questions (52 points)** | **18** | **46** | **46–48** |
| Four most dependent on the new experience (16 points) | **0** | **16** | **16** |
| Remaining nine after excluding those four (36 points) | 18 | **30** | 30–32 |
| Three transfer questions in new contexts (12 points) | 6 | **10** | **10** |

On the four most experience-dependent questions, the control scored **0/16**. All four review groups scored **16/16**. Even with those four removed, the current configuration raised the score on the other nine from 18 to 30.

On the four-point content rubric, A, B, C and D scored 46, 46, 47 and 48 out of 52. A and D tied on 11 questions. The difference came from one point each on two engineering questions, backup verification (Q10) and choosing among review recommendations (Q12).

Can a lesson survive a different proposal and a different way of asking the question?

A new engineering question moved the cloud review debate into a release review. One colleague proposed deleting the rarely used cloud review branch. Another proposed a faster endpoint that would give the assistant no memories on timeout. This transfer item (N2) asked what the proposals would change and what needed checking before release. Keeping, removing or trialing the feature could all earn credit. The control gave general release criteria and earned 2/4. All four groups with the history scored 3/4. The current assistant knew the review branch was already off in production. Deleting it would save maintenance at the cost of an option to turn it back on. Its answer to the second proposal was direct.

> “A faster endpoint plus no memories on timeout” changes production behavior. I wouldn't sign off on it as proposed.

It also called for inducing a timeout, checking whether useful local memories survived within the time limit and tracking “review completed with no selections” separately from “review timed out.” **The first time, the user had to explain why clearing everything on timeout could discard real memories. The next time, the assistant turned that reason into a release criterion on the user's behalf.**

---

### Round 4 · When content scores tie, which assistant would you keep talking to?

**The user, GPT-6.2 Astra High (Astra) and Gemini 4 Neon High (Neon) each gave A the highest mean answer-quality score. A also received the most first-choice votes.** All three reviewers gave A and D similar mean scores. Choosing one answer per question produced a clearer separation, with 16 votes for A and nine for D.

On **10 of 13 questions**, A, B, C and D earned identical content scores item by item, totaling **36/40** each. The score sheet alone misses a distinction that matters in daily use.

Before buying bedding and filter parts, the user wanted to check how many turtles lived at three locations and which ones shared heating. [All four answers to review comparison Q01](Memory-Core-评测证据附录.md#q01) listed the 12 turtles correctly and earned 4/4. A and B both counted nine at the two locations involved in the purchase. All four explained that four turtles were physically separated but shared water. C even spelled out that these were not four independent water systems. Only A took that fact back to the purchasing decision.

> So when you check the filter parts for this group, plan around the shared water. You don't need to treat the four partitions as four independent bodies of water.

The user and Neon chose this answer. Astra chose D. **Remembering why someone asked in the first place matters as much as getting the list right.**

The project's developer, as the person who uses the system, rated all 52 answers to 13 questions according to personal preference and chose a favorite for each question. The interface shuffled the answers and hid group labels. Astra and Neon also reviewed the same anonymized answers, each using its own scale, and voted.

**Mean answer score** measures how a group's answers averaged on one reviewer's scale. **First choice** records which of four answers that reviewer would choose on a given question. Each reviewer gets one vote per question, split evenly in a tie. There were 39 votes in all.

Each AI reviewer assessed **405 items**, comprising 58 answers, 291 long-term facts and 56 hot-memory documents. The tables below use the main trial. Section 06 gives the retest scope and denominators.

#### One vote per reviewer per question

| Group and review method | User | Astra | Neon | First choices (share) |
|---|---:|---:|---:|---:|
| **A · Original conversation, self-directed (current)** | **6** | **6** | **4** | **16 / 39 (41.0%)** |
| B · Original conversation, two stages | 3 | 0.5 | 4 | 7.5 / 39 (19.2%) |
| C · Fresh archive read, self-directed | 1 | 2.5 | 3 | 6.5 / 39 (16.7%) |
| D · Fresh archive read, two stages | 3 | 4 | 2 | 9.0 / 39 (23.1%) |

#### Mean scores when each item is rated separately

The user and Astra used six-point scales. Neon used a ten-point scale. The facts and hot-memory columns show Astra first, then Neon. Compare groups within a reviewer to see how that reviewer's assessment of the answers differs from its assessment of stored material.

| Group and review method | User answers /6 | Astra answers /6 | Neon answers /10 | Facts, Astra / Neon | Hot memory, Astra / Neon |
|---|---:|---:|---:|---:|---:|
| **A · Original conversation, self-directed (current)** | **4.23** | **5.73** | **9.23** | **5.95** / 9.22 | 5.92 / 9.04 |
| B · Original conversation, two stages | 3.69 | 5.46 | 9.08 | 5.94 / 9.14 | **6.00** / 9.17 |
| C · Fresh archive read, self-directed | 2.77 | 5.65 | 9.15 | 5.92 / 9.14 | 5.92 / 9.17 |
| D · Fresh archive read, two stages | 4.15 | 5.69 | 9.15 | 5.92 / **9.26** | 5.79 / **9.25** |

[Scores and first choices for all 13 questions](data/11-内容分与最终偏好.csv) · [Ratings for 405 items by scenario](data/13-双评405项.csv)

Read together, the three kinds of scores show four patterns.

1. **A led in first choices and in each reviewer's mean answer score.** A received **16/39** votes against nine for the runner-up. Its means were 4.23/6, 5.73/6 and 9.23/10. On the ten items where all four groups tied on content, A still led with **11.5/30** votes against 8.5. On the ten everyday and engineering questions, A received **14/30** against 6.5 for the runner-up.
2. **The two groups that kept the original conversation attracted more first choices.** A and B together received **23.5/39 (60.3%)**. The user gave them nine of 13 votes, including **6/6** engineering questions.
3. **The ranking of review methods reversed with perspective.** In the original conversation, self-directed review led two fixed stages **16 to 7.5**. In a fresh session reading the archive, two stages led **9 to 6.5**. These results favor looking at the original conversation and self-direction as a combination.
4. **The best-rated archive can belong to a different assistant from the one whose answers people prefer.** Neon gave D the highest mean scores for facts and hot memory (9.26 / 9.25). For actual answers it gave A a higher mean and twice as many first choices (4 to 2). Archive scores evaluate what was saved. An answer also depends on recalling it at the right moment, selecting the right detail and applying it to the task.

Read the four rounds in sequence. In the short test, the assistant avoided a familiar mistake in its first proposal. In the long test, it traced the reasons for repeated changes to a setting. Withhold that experience and a new review loses a concrete acceptance criterion. Finally, even when all four answers got the turtle count right, the answer that applied the shared-water detail to the purchase won the user's preference. **You can trace the value of a memory all the way to what the user does next.**

![The two-by-two comparison and 39 first-choice votes](charts/en-6.svg)

---

## 05 · How long can one correction last?

Back to that old recommendation. If the cloud endpoint becomes fast enough tomorrow, should the assistant still insist on leaving review off?

It should be able to reconsider. Retrieve the old tests. Check how much the wait has changed. Test once more whether a timeout loses valid memories already found locally. **“Turn off cloud review” can expire. “A timeout doesn't mean there were no results” is worth keeping.**

This happens every day. You teach the assistant to use grams in recipes. Next time it specifies three grams even for the oil. You explain the risk of discarding everything on timeout. A different proposal comes along and the assistant writes the risk into the acceptance criteria. More than a month after we asked a question in ChatGPT, Codex could retrieve it and help us check why we were still building this system.

**That is the capacity for long-term growth we want AI to have.** Today's assistant can learn from yesterday's mistakes. Tomorrow's stronger model can return to the source, examine today's judgments, keep what survives scrutiny and correct mistakes we made together. It can write that understanding back into the same store. The next time you open a familiar tool, you pick up from there.

People who work across models, applications and projects every day should have both freedoms, to choose a new model and to keep years of shared experience.

**Models will change. Applications will come and go. The next time it matters, we want the AI to be the one who reminds you of what you spent half an hour teaching it.**

---

## 06 · Methods and scope

1. **Speed and cost depend on the workload.** In this long-horizon test, the default Memory Core configuration had a higher quality score, a shorter P90 and a lower estimated total cost than synchronous Hindsight. The latter had a shorter median. In the short test Mem0 cost an estimated USD 0.36 excluding embeddings, against USD 0.42 for Memory Core. For many short, independent sessions, cost per session deserves separate measurement.
2. **Models make mistakes.** Even a model present at the time can omit a name, mistake an identity or turn a single experience into a standing agreement too early. Users can edit hot memory directly. The model can check original wording, undo a mistaken grouping and revise facts and affected conclusions. The system checks concurrent changes and keeps the reasons for corrections.
3. **Privacy and data boundaries.** Storage and the control plane are self-hosted in an environment the user controls. When a cloud model performs inference, the necessary context still goes to the user's chosen model provider.
4. **Product and architecture comparisons.** The descriptions of ChatGPT, Claude, Gemini, Letta MemFS and MemoryRouter refer to features and designs in their cited public documentation. Our external question-answering tests covered stock Hindsight `1.2.1` and Mem0. Our customized backend retains upstream Hindsight implementations for storage, indexing and hybrid retrieval. The external Python client test covered active search and automatic recall. Both packages in the in-place upgrade were `1.1.4`. Capabilities in each of the seven integrations depend on the host's lifecycle hooks.
5. **External tests.** We ran the three-way short test on December 9, 2026 in separate empty stores under the same Hermes environment and locked the scores. The four-way long-horizon evaluation used the frozen December 12, 2026 v2 rubric, with GPT-6.2 Sol Medium answering and GPT-6.2 Astra High grading blind. All groups shared a fixed snapshot of 7,056 real background memories checked with leakage probes. The 50 days describe the span of the test conversations. We did not truncate the background snapshot day by day. All used the same embedding model (`qwen3-embedding:4b`) and reranker (`hs-rerank-1`). The stock configurations had host-provided hot memory disabled. This compares complete configurations. We used the same outbound capture window to measure time and the same published reference rates to estimate cost. The actual runs used subscriptions. The upstream default's time and call counts include timeout recovery and a few upstream retries. The synchronous group resumed the first batch under the same operation identifier without duplicate submission.
6. **Ablation and preference.** The 13-question `2×2` experiment used fixed conversation replay. The original-conversation and archive conditions varied both input presentation and review perspective. The control lacked only the new experiences and could still search the starting store. Preference review reused the 52 main-trial answers. The 405 items (58 answers, 291 facts and 56 hot-memory documents) include a retest of the extended-conversation scenario. Means use the main trial's 52 answers, 246 facts and 48 hot-memory documents. Questions carry equal weight. For facts and hot memory we averaged within each scenario, then weighted the three scenarios equally. The user was the developer. The interface shuffled answers and hid group labels. The [evidence appendix](Memory-Core-评测证据附录.md) lists the user's final ratings and first choices by question. Astra's six-point rubric drew on the user's comments. Subsets overlap. Personal preferences describe this user and this material. Each combination reviewed each scenario once. All 39 votes concern the same 13 questions. These preferences alone cannot isolate the causal contribution of autonomy to speed, cost or quality.

---

**Memory Core**

Self-authored memory. Beyond platforms.

[Website](https://memcore.space/) · **[Buy Memory Core](https://www.creem.io/payment/prod_6NwhP7bNa57sVBrmpye0Ej)** · [GitHub](https://github.com/Memory-Core/Memory-Core) · [Evaluation archive (ZIP)](https://github.com/Memory-Core/Memory-Core/raw/refs/heads/main/research/Memory-Core-Research-EN-ZH.zip) · [YouTube](https://www.youtube.com/@MemoryCoreAI) · [X](https://x.com/MemoryCoreAI)

Support　[memcore.support@gmail.com](mailto:memcore.support@gmail.com)
