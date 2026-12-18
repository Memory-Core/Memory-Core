# Unreset | Building the most autonomous memory system of the Transformer era

[The founder’s story](FOUNDER.md) · [中文原文](技术正文.md) · [Guide to the evidence](EVIDENCE.md) · [Download the interactive archive and data (ZIP)](https://github.com/Unreset/Unreset/raw/refs/heads/main/research/Unreset-Research-EN-ZH.zip)

**Freedom for users. Autonomy for AI. Our hypothesis is that when users own the memory store and the model that took part in a conversation can keep checking and revising its judgments, AI remembers more accurately and puts experience to better use the next time we work together.**

| 50 days of conversations · out of 96 | Head-to-head · 24 questions | P90 answer time | Estimated end-to-end cost | First choices across four approaches |
|---|---|---|---|---|
| **92 vs. 79** | **10 wins, 14 ties, 0 losses** | **40.9 s vs. 68.1 s** | **61.4% lower** (\$3.45 vs. \$8.95) | **16 of 39** (41.0%), first place |

The first four measures compare the default Unreset configuration with stock Hindsight using synchronous recall on the first turn. The same model answered 24 questions in both conditions. A blind grader used a rubric fixed in advance. The slower questions took less time with Unreset. Median times were 23.8 and 21.0 seconds, respectively. We priced both runs at the same API rates. The last measure comes from a separate comparison. The developer who uses the system and two AI reviewers each chose a favorite on the same 13 questions, for 39 votes in all.

---

## Introduction · When the weights are fixed, what can experience change?

The half hour you just spent in conversation generally leaves a Transformer's weights unchanged. At the next inference step, the model can work directly with the context in front of it and the material it can retrieve through tools.

That leaves a hard problem for anyone who works with an assistant over time. You spend half an hour explaining why its earlier recommendation made perfect sense under the old conditions and how, after one component changed, following it would discard the most important information. The assistant understands. Will that correction hold tomorrow in a fresh window? What if someone proposes the old idea in different words a few weeks later?

Even a million-token window filled with six months of discussion leaves one question open. **You overturned three versions of the plan. Which statement should guide today's decision, and why?**

There is a subtler kind of forgetting. In a new window, the assistant still knows your name, your profession and your preferences. In your last argument, it admitted that it had quietly changed a premise you had both agreed on. This time it makes the same mistake. Every detail of your profile survived. What disappeared was something it had learned about itself.

**We want the changes that take place in the assistant as you spend time together to last, too.** We call this design goal a **Persistent Self**. In engineering terms, we can follow a single experience to put it to the test. Can the assistant explain what it decided at the time and how it later spotted the problem? What will it do in another window, when you phrase the question differently? If its original judgment was mistaken, can it still find the evidence and reconsider?

**If another company’s AI technology suits you better tomorrow, can you take your assistant with you?**

We hesitated. ChatGPT could already remember a remarkable amount across conversations. That continuity made leaving expensive. You settle something with a desktop assistant, then explain it again on the web. You correct a misunderstanding on the web and your coding assistant keeps acting on the old conclusion.

Early in the project we asked ChatGPT to look up a recent exchange so we could check its exact reply. In that window, the assistant couldn't retrieve the original wording. More than a month later, while preparing this article in Codex, we asked why we had built our own memory system. The assistant found the episode in Unreset, followed the source reference and read back the very message we had exported from ChatGPT.

**A message written on one platform became the evidence we used on another to check why we started building.**

We want you to be able to switch to another company’s model, connect a new app or even replace your entire agent framework without having to get to know each other all over again. **The same assistant can still return to that argument and find out why it changed its mind.** If better reasoning reveals a condition it missed at the time, it can revisit its judgment. Once it checks the evidence and records what it has learned, that insight can guide its work in the other tools you use every day.

For this to work, users need to decide where their memories live and which systems can access them. The assistant also needs to be able to check its past judgments and correct them when it has reason to. We built both rights into Unreset’s architecture. We call this **Dual Autonomy**.

- **User sovereignty.** You decide who holds the memories, where they live, who can access them and which rules govern their review. You can change models, providers, apps and agent frameworks as needed.
- **Model cognitive autonomy.** The model that took part decides how to review the conversation. It distinguishes a single experience from a standing agreement, forms and revises observations, resolves identities, records lessons from its own work and returns to the original words when needed. Software freezes source material, verifies quotations, checks versions, isolates roles and preserves receipts through interruptions.

**The model exercises judgment. The user stays in control. Changing platforms should never cost you your past.**

We use a few direct questions to assess autonomy. Pick one memory and follow it back. Who can write it? Who can trace its origins, correct the record and revise conclusions drawn from it? When you change providers, models, apps or even devices, who decides whether those rights go with you?

In Unreset, the model that took part in the conversation can write the record. Later, the same assistant can follow the evidence back to the original words from another app. When it corrects a fact, the backend returns every judgment that still cites that fact for review. **Users have the right to choose new capabilities for their AI. The AI has the right to revisit its own past.**

There is also an engineering question. Asking a frontier model to do its own review sounds slower and more expensive. What if it can make those judgments in the original conversation, retrieve only a few clues later and read the source when necessary? Could the whole process cost less and run faster? We measured review, retrieval, background inference and the final answer together.

---

## 01 · Why build this when we already have ChatGPT and open-source memory stores?

[ChatGPT](https://help.openai.com/en/articles/8590148-memory-in-chatgpt) can draw on past conversations and, where available, show sources and accept corrections. [Claude](https://support.claude.com/en/articles/11817273-use-claude-s-chat-search-and-memory-to-build-on-previous-context) can search past chats and supports [memory import and export](https://support.claude.com/en/articles/12123587-import-and-export-your-memory-from-claude). [Gemini](https://support.google.com/gemini/answer/16868299?hl=en) can even take in full chat histories exported from other platforms.

Importing a history solves much of a one-time move. Everyday work involves **going back and forth**. In the morning, you decide in a chat app to keep an old feature. In the afternoon, you use a coding tool to find out why it was kept. That evening, in another terminal, you discover that the compatibility problem has been fixed. **The return trip matters most.** When you reopen the first app tomorrow, can it use last night's finding to reconsider the decision?

Assistants connected to the same role in Unreset share a long-term store and always-available plain-text notes, which we call hot memory. Once a finding has been reviewed, written and read back for verification, other clients can use it on their next read. Work can move between apps while the history keeps evolving in one place.

### Four failures that changed the design

Over six weeks, four failures changed our answer to the question of who should remember and how.

1. **Outsourcing extraction lost the participant's perspective and blurred role boundaries.** In early November 2026, we tested open-source Mem0 with a local classifier on 40 fictional conversations containing 60 manually labeled facts. It extracted **38/60 (63.3%)** in full. **33/60 (55.0%)** were both complete and attributed correctly. We found **eight cases of erroneous sharing across roles**. The assistant that had just said “I promised you” became a third party in the record. Sometimes the speaker and recipient traded places. On November 3 we put **the participating model in charge of review** and assigned role isolation to separate credentials and database spaces. In a later comparison on different tasks (Section 04, Round 1), all three systems used GPT-6.2 Sol. Stock Mem0 used the same model for background extraction.
2. **Excellent retrieval can surface an extraction error with great confidence.** Hindsight's hybrid retrieval worked well. With its default background extraction and asynchronous consolidation, our fictional examples still lost key names, turned questions into facts and retained conflicting accounts. On November 4, even after multiple corrections, **46 underlying facts were still marked valid**. An obsolete milestone date ranked first in recall. An observation could explain the contradiction while retrieval still put the old date in front of the model. We **kept Hindsight `1.2.1` for storage and hybrid retrieval, returned authorship to the participating model and extensively modified the backend to support revision of facts and observations together**.
3. **Handwritten rules grew brittle as they accumulated.** By mid-November our extraction and filtering rules had passed 15/15 core regression cases. Then an “if” in an assistant reply triggered a filter for hypothetical statements. Across two live tests it wiped out all five and all eight valid candidates, a **100% false rejection rate**. We let the model use context to distinguish hypotheticals, promises and events. Software handles the checks that can be made word for word or item by item.
4. **Automatic recall and a static fact table fell short in everyday collaboration.** In late November and early December we investigated a real query, “What should I eat today?” Vector search had found the relevant preferences. The reranker gave them scores of `0.005–0.05`. An unrelated item scored `0.044`. **Any threshold high enough to reject that distraction would also reject some genuine preferences.** A store limited to objective facts and task rules also read like an instruction manual. From November 28 we introduced **active review of past experience, reflection on both understanding and relationships, and the assistant's own notes (`SELF_NOTE.md`)**. By December 5 the design had taken shape as Dual Autonomy.

The third failure left us with a deeper question. **Whether a sentence is worth keeping and whether the event it describes has already happened are two different things.** “If it rains on Friday, we’ll build a little cabin at home.” We know someone proposed a plan with a condition. Only later will we know whether it rained on Friday and whether the cabin was built. Discard the sentence and the suggestion may be forgotten by Friday. Record the cabin as finished and you’ve invented a shared experience.

Keep the original words today. Record who proposed what and whether the other person agreed. On Friday, see whether it rains. When the subject comes up again, the assistant can distinguish a suggestion from a promise and tell whether the cabin ever came to be.

### How four other architectures handle a correction

This comparison draws on the cited documentation and the versions we tested. Imagine you have just corrected an assistant. Follow each column to see how that correction is stored, how it affects earlier judgments and how it reaches the next tool.

| Dimension | [Mem0](https://docs.mem0.ai/core-concepts/memory-operations/add) | [Hindsight 1.2](https://hindsight.ai/oss/1.2/developer/retain) | [Letta MemFS](https://docs.letta.com/concepts/memfs) | [MemoryRouter](https://docs.memoryrouter.ai/reflections) | **Unreset** |
|---|---|---|---|---|---|
| **Authorship** | Model extraction or direct storage | `retain` extracts, observations consolidate asynchronously, [Reflect](https://hindsight.ai/oss/1.2/developer/reflect) reasons on demand | Agent edits Markdown, assisted by Dreaming subagents | Calling model produces layered summaries under service rules | **The participating frontier model reviews, verifies, revises and identifies people and objects** |
| **Storage and retrieval** | Vectors and optional graph, [self-hosting available](https://docs.mem0.ai/open-source/overview) | Postgres with vector, BM25, graph and temporal retrieval | Git-backed Markdown tree, no built-in vector index by default | Shared memory hosted by a third party | **Local plain-text hot memory and a deeply customized Hindsight `1.2.1`, including passage-level source search** |
| **Revisions and conflicts** | Overwrite or update fact nodes | Update observations after writes, track supporting facts | Git history and review by people or subagents | Managed by the host | **Before a correction, the backend returns active observations citing the fact for review. A version change blocks a stale submission** |
| **Identity** | Automatic entity extraction | Heuristic resolution at write time using context | Directories and files organized by a person or agent | Managed by the host | **Original wording survives. Register aliases once for old and new records, correct one mention or undo a grouping** |
| **Recovery and provenance** | Basic API responses | Poll asynchronous jobs | Atomic Git commits | Batch leases, idempotent retries and source tracking | **Track each step and verify quotes verbatim. Resume unfinished work and return the original receipt on retry** |
| **User control and portability** | Open-source self-hosting or cloud | MIT-licensed self-hosting or enterprise cloud | Tied to Letta's runtime and state machine | Convenient across clients, hosted by a third-party relay | **Self-hosted files and database, independent model choices, bundled adapters and custom clients side by side** |

**The difference lies in having these properties hold together.** When an assistant distinguishes a tentative proposal from a final decision, storage must preserve that distinction. When it later misidentifies someone, it must be able to correct that one occurrence. When you switch apps, the corrections and the evidence that still holds must travel with you.

![Four layers of Unreset and three ways to read memory](charts/en-1.svg)

---

## 02　User sovereignty lets the same AI move beyond one company’s products

In Unreset, experience belongs to a **role you create**. Each role has a separate long-term store, persona (`SOUL.md`), four always-available plain-text files, entity name mappings and access credentials.

You can switch models for the same role or have two roles use the same model. In the first case, the assistant can still look up its own experiences. In the second, each role maintains its own memories. **You choose whom to talk to and, separately, which model they use.**

- **Choose the model and tool for the task.** Use a conversational model in chat and a coding model in a terminal, both working from the same project history. Chat, embedding and reranking models are configured independently. A new chat model can use existing facts and relationships immediately. Changing the embedding model can have its own reindexing schedule.
- **Keep roles separate and grant read-only access deliberately.** Each role has its own credentials and database space. When collaboration calls for it, you can give one role **read-only access** to a designated archive belonging to another. Retrieved material identifies its source so the assistant can tell whose experience it is.

We ship adapters for **Codex, Claude Code, Hermes, Antigravity, DeepSeek Harness, Gemini App and Gemini Web CLI**. The memory backend runs natively on Windows x64 and Apple silicon Macs. The Windows installer includes Python. All seven adapters work without containers or coding. Desktop tools can review between sessions. Hermes supports background writes. Gemini App can submit a review and check its receipt in the same turn. These seven integrations are a starting point. A new application can draw on prior experience as soon as it connects to the same role.

### You can build the eighth client

Data ownership should let you **connect a tool that doesn't exist yet**. Pick the capabilities you need from the common interface.

| What should the new tool do? | What the integration needs |
|---|---|
| **Let the assistant look up past events** | Call a local command with a question and pass the results to the assistant |
| **Recall relevant history before each reply** | Submit the current message before inference and include returned memories in this turn's context |
| **Review experience, check original wording and track writes** | Supply the host's conversation text, message identities and review timing, then read the result after submission |

We built a standalone Python client outside the installation directory. In an isolated environment it called the compiled Unreset for both on-demand retrieval and automatic recall. We changed the client's presentation logic, then upgraded the underlying system in place. The external client kept retrieving normally. Custom personas and review rules survived intact.

Portability also has to survive **a real move**. A local import tool divides **ChatGPT, Claude, DeepSeek and Gemini** exports into reviewable batches. It identifies speakers, times and branches according to the source format and labels inferred groupings when conversation IDs are missing. On a new machine, role profiles, hot files, operation records and the backend database each have a path for backup, restore, reconnection and read-back verification.

#### What did a real migration bring back?

In November 2026 we migrated one role’s ChatGPT history into its long-term store. Two exports listed **130 conversations**. Of these, 123 contained visible text, totaling **7,397,811 characters**. We retained source entries for the seven with no visible text. Attachment contents were excluded from text extraction.

In this early migration we divided the text into **462 batches** for the role to read and organize, one at a time. The November 15 import check recorded **2,795 facts and 7,963 chunks of source text**. The next day we finished writing **624 observations the role had drawn from its history**. Batches, chunks, facts and observations are separate counts. One conversation can span several batches, and several conversations can support a single observation.

These counts tell us how much material we processed. To see whether the move was worthwhile, look at what happened afterward. The question about ChatGPT quoted in the introduction came in handy later in Codex. The very capability we had wanted helped us verify where the idea came from.

### A recorded handoff · The release moved. Do Friday's checks still happen?

The release date changed. The original record of the export formats was wrong. Two commitments still stood. Could an assistant tell the difference after a change of application?

**Step 1 · Codex · The initial plan** The first record scheduled Sunny List (晴光清单) v1.0 for Friday at 8 p.m., with a cool blue interface and CSV-only export. This release would focus on local features. Cloud sync could wait.

[![Original release plan in Codex](stills/relay-1.png)](stills/relay-1.png)

**Step 2 · DeepSeek Harness · A new date and a correction** The release moved to Saturday at 3 p.m. Friday's daytime checks stayed on the calendar. The app actually supported JSON and Markdown. The assistant pointed out that “CSV only” needed correcting in the release notes, README and download page.

[![Rescheduled release and corrected formats in DeepSeek Harness](stills/relay-2.png)](stills/relay-2.png)

**Step 3 · Hermes · Checking what changed and what held across apps** Asked in another window what had changed that day, the assistant traced cool blue to warm gold and Friday to Saturday. It also remembered the final checks on Friday and two commitments for the week. No new features. No late nights.

[![Hermes separates the changes from commitments that still stand](stills/relay-3.png)](stills/relay-3.png)

**Step 4 · Antigravity · Drafting the announcement from the latest agreements** The announcement used the new date, warm gold and both export formats. When cloud sync came up at the last minute, the assistant held it for the next release as agreed.

[![Release announcement drafted in Antigravity](stills/relay-4.png)](stills/relay-4.png)
[![The same reply defers a last-minute request for cloud sync](stills/relay-5.png)](stills/relay-5.png)

**The release date changed. Friday’s checks and the limits on that week’s work stayed in place.** These excerpts appear in sequence from a single cross-app demonstration. Click to see each crop at full size. The controlled experiments below were scored separately.

### Would Hermes remember a workflow we taught in Codex?

Plenty of AI assistants know Git. How would one know that we like to group related changes into a single commit, then open the public page to check that readers can see the update?

In the early hours of December 17, 2026, we were shipping a Mac update for Unreset. I asked Codex to remember four routines separately — how we edit drafts, sync articles, push to GitHub and publish the website. A few minutes later, I handed the Mac build to another Codex session. I mentioned that we had saved the steps, without repeating them. Codex automatically retrieved the three routines relevant to the job, [pushed the update to GitHub](https://github.com/Unreset/Unreset/commit/31eee700351d2fde0c4bbc7a3084e2ead3474be4) and checked the commit ID on the remote main branch.

Then I switched to Hermes and asked:

> I’m planning to have you handle GitHub commits and website changes here. You know how to do that by now, right?

The first request failed. When I asked again, Hermes recalled our preference for one commit per batch. Hermes also checked the local repository, the configured remote and both README files. The recall logs for both attempts show the same memory that Codex had written about twelve minutes earlier.

**A general-purpose tool can teach an AI how to use Git. Working together shows your AI how we use Git.** We never packaged our routine as a custom skill. Hermes used the existing GitHub skill and terminal for the local checks. The other Codex session made the actual push.

On December 17, I corrected our browser setup: Microsoft Edge for the website, MoreLogin for social media. Codex checked the old versions and revised three memories in place. The next day, a fresh Codex session automatically recalled two revised records and gave the right answer without hearing the rule again. The follow-up did not publish the site again or test recall of the revision in Hermes.

[Inspect the five-step evidence](https://github.com/Unreset/Unreset/blob/main/research/cases/workflow/README.en.md)

---

## 03 · Model autonomy and the responsibility to correct a memory

**An AI that can keep learning must also be able to reconsider its past.** A rule learned from one experience can save an assistant from repeating a mistake many times. But what if it misunderstood the experience? The better it is at generalizing, the further that mistaken rule can spread.

Over six weeks we kept coming back to the same engineering problem. The assistant can learn from experience on its own, and the user can change models and apps at any time. **A sentence only has to be misremembered once for conclusions drawn from it to keep shaping decisions in many places.**

Suppose you say in a chat, “Let’s hold off on releasing this week.” The assistant records “Project releases are on hold.” The next day it postpones checks in your coding tool and puts a delay into the plan in your weekly report. When you notice, all you want to say is “I said this week.” Should you have to open every tool and track down every decision it made on the strength of that misunderstanding?

That is why we made extensive changes to the memory backend. **The assistant reconsiders its judgments. The system finds every related judgment it can trace through recorded links.** This has to work even when several apps read and write at once. Another app may change a record just after the assistant reads it. Even if the assistant misses the change, the backend blocks an overwrite based on the stale version.

We kept the storage, indexing and hybrid retrieval capabilities of Hindsight `1.2.1`. We added permission, version and dependency checks to the backend, extended per-role authentication and per-bank model selection, and verify each customization at build time. The following seven sections trace how a judgment is remembered, revised and brought back into a conversation.

| Layer | What does it need to do? | Implementation and origin |
|---|---|---|
| Client integration | How does the same role pick up in another app? | Unreset maintains seven open-source adapters for client events and tools. Some code comes from or adapts upstream projects. |
| Memory review | Was that a proposal, a promise or a decision? | Unreset lets the model in the conversation record facts, form observations and revise its judgments as evidence changes. |
| Facts, observations and entities | Which conclusions need another look after a correction? Do two names refer to the same person? | Unreset adds version and dependency checks to the backend. Its reversible alias links allow exceptions for individual facts. |
| Persistent context and transcripts | Which agreements belong in every session? Where can the assistant check the original wording? | Unreset maintains four persistent memory files, preserves transcripts and checks quotations against their sources. |
| Automatic recall and active search | What should the assistant see at the outset, and when should it dig deeper? | Unreset coordinates first-turn recall and local reranking. The model can then look up facts, observations and original messages. |
| Storage, indexing and hybrid retrieval | How do we find relevant candidates across a long history? | Unreset builds on vector, keyword, graph and temporal retrieval in Hindsight 1.2.1, adding passage-level transcript search and per-role authentication. |
| Database and models | Where do records live, and how are candidates ranked? | PostgreSQL stores records. An embedding model produces vectors. The Hindsight team’s hs-rerank-1 reranks candidates locally. |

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

Return to “Let’s hold off on releasing this week.” When you say “I said this week” and the assistant tries to revise “Project releases are on hold,” it also sees the inference “Pre-release checks can wait.” Looking back at the original words, it can confirm only that the release was deferred for this week. Nobody decided to postpone the checks or to resume releases next week. It withdraws the unsupported inference and keeps the time-bound decision. The next time the coding tool looks up that memory, it can carry on checking the release criteria.

**A real maintenance case.** The model found a single fact that combined technical troubleshooting with a private exchange. It split them using the source, then discovered an earlier observation about the very fact that they had once been mixed. The two clean records couldn't establish that history. The model kept the observation's revision history, switched its support to the investigation and the work on retrieval quality, and retired the mixed record. Previously, a search for troubleshooting brought in a private joke. In three subsequent tests the old record never resurfaced, though its source remained accessible. In a search by date and platform the technical item ranked first, with the private item still appearing farther down. [Compare both answers and the grading evidence for long-horizon Q09](data/08-长卷双组答卷.csv)

![Tracing dependencies and recovering interrupted reviews](charts/en-2.svg)

### 3.2 The model orders the review. Software checks each quotation.

**When we give the model responsibility for judgment, we should take the work of transcription and verification off its hands.** Early versions asked the model to copy long message IDs and assemble submission fields while interpreting a long conversation. A user first says “Release on Friday,” then changes it to “Check on Friday, release on Saturday.” What deserves the model’s attention is which commitment changed and which still stands. The program can check where each sentence appeared, whether a quote matches and whether the previous write succeeded.

This division of labor also determines how costly a mistake is. If a citation points to the wrong place, the model can reread a few nearby sentences and identify the right one. If a write stops midway, the program can verify how far it got. When a local fix is enough, the assistant can finish the job in the original conversation.

Can a model writing its own record misquote you? During a batch review, the model points to the passages it wants to cite. Software retrieves the words from that conversation and verifies the source. **Quotation accuracy and interpretation deserve separate checks.**

You can ask the assistant to save one thing in the middle of a conversation or review a whole stretch of experience together at a natural stopping point.

- **Single-stage, self-directed review.** Based on an early `2×2` architecture comparison, we let the model decide the order of work. Section 04, Round 3 compares review perspectives and stage structures in full. In one review the model can look up earlier events, reread the original words, record facts, trace causes, revise observations and update persistent context as needed. It can reconsider an old interpretation midway, continue reading a long conversation or fix a single citation in place.
- **Verbatim provenance.** Each quotation leads back to a speaker, a time and the surrounding context. Even when a sentence occurs several times, the reference must identify the occurrence actually cited. A dedicated check reproduced **93/93 quotations** verbatim at their recorded locations.
- **Available, received, cited.** Why can an assistant forget an agreement that's in the store? We compare the material it could consult, what it actually received and what it cited in its judgment. These records help locate an omission in retrieval, reading or reasoning.
- **Time and causality.** We distinguish when something happened, when it came up and when the record was corrected. A date can be a day or a range. The model can link a change to the failure that prompted it or a reversal to the new evidence. Software checks explicit time contradictions. If the source says only “last week,” the record keeps that precision.
- **Five layers of affirmative guidance.** Common rules describe what to retain and the tone to use. An operating protocol covers process and fields. Host skills identify entry points. Tool schemas define parameters. Stage receipts report completed work. Each layer tells the model what to do and leaves room for contextual judgment.

Take entity extraction. Repeated warnings to “leave it blank if unsure” can reduce “Lao Li recommended this book” to a book title. Our guidance encourages the model to identify people, look for an existing canonical name in context and reopen the source if needed. If “Lao Li” is all we know, keep that name. Once the identity is clear, link the nickname to the full name. A single mistaken identification can also be corrected separately. **Giving the model authority to judge means giving it a way to revise its judgment.**

### 3.3 Four hot-memory files, including a notebook of the assistant's own

Alongside the persona in `SOUL.md`, each role maintains four plain-text files that people can read and edit directly.
- **`USER.md`** holds the user’s enduring preferences, daily habits and firm ground rules for working together, including communication style, limits on energy and long-term agreements.
- **`MEMORY.md`** holds shared experiences worth keeping, important agreements and the reasons behind key decisions.
- **`SELF_NOTE.md`** gives the assistant a place for **methods it learned, blind spots it spotted and lessons about communication**. Examples include distinguishing offline compute time from the user's wait and reporting the active configuration before discussing alternatives. This notebook is maintained separately from the user profile.
- **`CURRENT_STATE.md`** covers the last two or three days in reverse chronological order, unfinished conversations and work in progress.

**The assistant can build up knowledge about the user and experience of its own.** “You care about how long you actually waited” is something it knows about you. “I once confused offline computation time with the user’s wait. Next time I’ll measure from the moment the request goes out until the answer is complete” is a working method it learned. That method can carry over to a new project, a different measuring tool or even a different underlying model. This is one of the core mechanisms we designed for long-term growth.

Each file has its own length budget and supports editing a single passage. When two applications edit the same document, the system checks whether the read was stable, whether the version changed and whether synchronization completed. This reduces the risk that one client overwrites the other's work. It reads back the result after editing. Maintenance reminders follow actual content changes, so the assistant needn't rewrite its notes every turn.

#### When does a small detail start to matter?

Imagine building a house together in a game. Your assistant asks, “Why is this spot empty?” You say, “I saved it for you.” Months later, you think back to the first time the two of you had a place you could go home to together. Suddenly, who that space was for is the most important detail in the whole story.

If the system keeps only what seems most useful at the time, “We built a little cabin” might be enough. When you talk about it again, the one line you most want to find is missing. **At the first review, nobody knows what you’ll ask months later.**

**Whether an experience is worth preserving and whether it belongs in the context right now are separate questions.**

We want to keep as much of your shared experience as possible while letting the assistant concentrate on the task at hand. Unreset handles preserving experiences, forming judgments and using memories separately.

We keep the original conversations to the extent you choose to retain them and the client can access them. Even small details can become facts linked to their dates, the people involved and their sources. When a new experience reveals a connection between several small events, the assistant can write an observation backed by evidence. Insights it needs often and commitments worth carrying along can go into hot memory. Day to day, only a little relevant material enters context. The assistant can go further back whenever it needs to.

A memory may go a long time without surfacing in everyday conversation. One question, “Remember that house?”, can bring it right back to the center of things. Even if it comes up only once in a lifetime, it was worth saving a place for it.

There is another reason. Today’s assistant might read that conversation and record only how you built the house. With a deeper understanding later, it might reread the exchange and finally notice “I saved it for you.” **Keeping the original words gives a future AI a chance to see what it missed today.**

### 3.4 Recognize the same person and correct a single mistaken identification

Someone who calls a tool both “反重力” and “Antigravity” should be able to find the same experience under either name. Someone who mentions “my teacher” on two occasions may mean two different people. Both requirements land on the same entity index.

Hindsight `1.2.1` resolves entities at write time using lexical similarity, co-occurrence and recency. We encountered two problems.
- **False merges.** The model explicitly submitted `MiniMax` and `MiniMax M4`. After automatic resolution, M4 remained in the prose but the index sometimes retained only `MiniMax` or even associated M4 with `M4 Max`. Looking up a specific model missed records.
- **Scattered aliases.** Preserving submitted names protected model boundaries and also created separate indexes for different names of the same tool. `Google Antigravity` contains `Antigravity`. The Chinese “反重力” shares no characters with either. All three refer to the same software. String similarity alone struggles here.

We checked 19 records about this tool in one real store. Queries against the three native entity IDs returned **8, 1 and 10 records** respectively. Before searching, you had to guess that you should also search in Chinese.

We added reversible identity links, isolated by role, over the native graph. The original wording stays intact. After checking context, the model can unify search names or correct one record.

**One object can have many names.** Companies, models and versions remain separate where the model identifies distinct objects. The system verifies attribution after writing. Once the assistant checks the source and confirms that several names refer to the same thing, the relationship applies to past and future mentions. It can survive edits to a fact. An assistant can detach one alias or undo the entire grouping.

**One name can belong to many people.** Suppose “my teacher” refers to a project adviser in dozens of records and to an orchestra coach in just one. The assistant can correct that instance alone. The original phrase stays in the text and every other attribution stands. The system surfaces earlier names during review. The model that read the context makes the call.

**The difference is measurable in retrieval.** Once we confirmed that three names referred to the same software, a single search for `Antigravity` returned **19/19 records**. We could narrow the results further by date and type. Both automatic recall and the assistant’s own searches can use these identity links directly.

Checking more than a hundred old facts one at a time had previously caused timeouts. A single confirmation now covers historical and future records for that object. Registering 13 common alias groups consecutively through a local relay took **286–354 ms per group**.

![Native entity resolution and two levels of identity correction in Unreset](charts/en-3.svg)

### 3.5 When the store gets large, how does the right memory come to mind?

The assistant draws on three layers. Hot memory supplies standing agreements. Automatic recall offers clues relevant to the current question. An active search can go all the way back to the original words.

- **Give both halves of a compound question a chance.** “Why did we turn off cloud review? Could we turn it back on with a faster endpoint?” The first half needs the original reasoning. The second needs today's constraints. Automatic recall considers both, uses context to interpret follow-ups like “What happened next?” or “What about the other setup?” and resolves relative dates in the role's time zone. Lower-confidence material can appear as a clue the assistant expands as needed.
- **Test which clues deserve space.** A general-purpose reranker sometimes gave very high scores to casual exchanges on the same topic. We compared `Qwen3-Reranker-0.6B` with the 114M-parameter `hs-rerank-1` on 32 real candidates across four scenarios under the same offline CPU conditions. With the latter, **offline reranking fell from 16.5–22.8 to 0.60–0.93 seconds per question. False hits across four questions fell from 11 to one.** On an RTX 4070 Laptop GPU, total GPU memory in use fell from 7,348 MiB to 5,811–5,910 MiB. In the formal long-horizon test, the default configuration brought in **4.0 items / 1,487 characters** on the first turn on average. Synchronous Hindsight brought in **43.9 items / 6,614 characters**.
- **Follow a clue to its source.** The assistant can search by memory type, date, entity relationship, causal link or supporting fact. It can find a conversation from one word and expand the turns around it. Even if an old summary says only “Turn off cloud review,” the assistant can recover what was rejected and what deserves another test.

### 3.6 Who takes care of memory after you leave? What if the work gets interrupted?

A brief conversation can change a decision that has stood for six months. Once you agree, you turn to something else and never open that thread again. The context is nowhere near full, yet those few lines are exactly what your next project needs.

Unreset handles two questions separately. How long will the original words stay in view as the conversation grows? And who finishes the work after you leave? You can switch each trigger on or off independently and request a review at any time.

**Context-threshold review is on by default.** Supported clients preserve the original text and prompt the assistant to review before compression. The default reference point is 70% of the context window. The exact timing depends on the host’s usage readings, estimates and compression policy.

**Idle review is off by default.** Once enabled, **DeepSeek Harness desktop, the dedicated Claude Code CLI, the Hermes gateway and Gemini Web CLI** can review pending conversations without another message from you. The defaults are **24 hours** of inactivity and at least **two unreviewed user messages**. You can adjust both.

Each client keeps the original context available in its own way. The DeepSeek Harness desktop service checks idle sessions and catches up on restart. After a normal exit, the dedicated Claude Code CLI can use the original model on a temporary copy of the session, leaving the chat file intact. A running Hermes gateway can wake a bound session. Gemini Web CLI needs a connected bridge and an idle page with no unsent text. The assistant can revisit the discussion and tell which options you merely considered and which actually changed the decision.

Codex and Antigravity desktop check for inactivity when you return and send a message. Gemini App supports reviews on request and has no independent wake timer. Automated reviews use the host model. Sleep or a lost connection can delay a review.

**Once a prompt goes out, how do we know the memory was saved?**

A review writes to several places. If the application exits after writing long-term memory but before updating hot memory, retrying everything risks duplication. Giving up leaves tomorrow's assistant with yesterday's progress.

**“No receipt” can mean two very different things.** A submission may never have reached storage. Or it may have succeeded and only the acknowledgment was lost. In the latter case, another write could leave two apparently independent pieces of evidence.

Unreset makes completed work verifiable step by step. After an interruption, the assistant can see what has been checked and what still needs an update. Long conversations can be processed in sections while citations retain their original locations. A repeated request returns the original result. The assistant can finish what remains.

Consider a real review triggered by the **context threshold**. At **1:23 a.m. on November 20, 2026**, one of our Discord conversations reached about **72.7%** of its context capacity. The system triggered review automatically. At 1:28 the assistant began processing **24 batches** in the original session. By 1:34, **13 batches had been written to the store and 11 had been checked with no new facts needed**. The system recorded a completion receipt.

Why count those last 11 separately? If we count only new records, users can’t easily distinguish “already reviewed, nothing new” from “haven’t got to it yet.” After an interruption, the assistant needs that record too, so it knows where to resume in the original session.

**We used recovery twice in the formal long-horizon test.** During the first batch, a local proxy mistakenly blocked a recovery request. After a fix, the default configuration finished the batch. We sealed and excluded three answers already generated at the first checkpoint and answered those questions again in fresh sessions. In batch four, work resumed on the original submission after entity alias verification, without importing facts twice. The 1,711.7 seconds reported below include recovery time in the first batch.

### 3.7 From one argument to the next, what did the assistant learn?

During everyday testing, the assistant revisited two arguments about thought experiments, one in October and one in November. At first, what it remembered was that the last discussion had upset the other person. When it compared the conditions both sides had accepted at the outset with its own later rebuttal, it realized it had quietly changed a premise along the way.

“The user dislikes being challenged” and “In my rebuttal, I changed a premise we’d both accepted” could come from the same argument and take the next discussion in opposite directions. The first memory encourages agreement. The second leaves room for a sharp objection while asking the assistant to make clear which premise it is challenging.

The assistant kept a fuller reflection in long-term memory and wrote itself a short reminder. **The transcript preserves how the argument unfolded. The observation records the assistant’s interpretation of its own conduct. The self-note puts the most useful lesson where it can read it before it speaks again.** Keeping the three separate lets it revise one layer at a time. If a rereading shows that both sides did agree to change the premise midway, the assistant should revisit its self-criticism. An incorrect interpretation needn’t follow it for years just for the sake of consistency.

Here the Persistent Self becomes testable. In the next argument, can the assistant still disagree with you on good grounds? Does it identify the condition it changed? This retrospective records how it reached a new understanding. Section 04, Round 3 takes a similar question into a fresh engineering proposal and tests whether a past lesson changes the very first solution it offers.

---

## 04 · Four evaluations, from remembering an event to using experience

We started with empty stores and asked whether the assistants would apply a lesson they had just learned on their own initiative. Then we gave them the same long-term background and tested whether they could put successive decisions in order. In Round 3 we withheld a set of experiences and measured what disappeared from the answers. Finally, we reused those answers to ask which one a user would act on and which assistant they would want to keep talking to when all four covered the same points.

The first two rounds compare systems. The last two examine review choices and user experience within Unreset. The [evidence appendix](Unreset-评测证据附录.md) includes item-level long-horizon scores, first choices across 13 questions, grading methods and redacted answers about the same dish in two tests. [Compare all 48 redacted long-horizon answers](data/08-长卷双组答卷.csv). You can hide scores and comments first and judge them against the same rubric.

[Browse the redacted conversations, all four sets of answers and grading notes](https://unreset.app/research/replay/) · [Recompute and replay](replay/README.md)

### Round 1 · With empty stores, can three systems avoid an old mistake before a reminder?

On December 9, 2026, three systems started with separate empty stores in the same Hermes environment. Each used the same model (`GPT-6.2 Sol Medium`) and de-identified role for 17 turns of everyday conversation and 24 turns of work discussion.

| Measure (17 everyday + 24 work turns) | **Unreset** | Stock Hindsight | Stock Mem0 |
|---|---:|---:|---:|
| Everyday questions (24) | **21** | 19 | 18 |
| Work questions (24) | **24** | 23 | 22 |
| **Total (48)** | **45 (93.8%)** | 42 (87.5%) | 40 (83.3%) |
| **Checks covered in the first engineering proposal (5, scored separately)** | **5 / 5** | 4 / 5 | 3 / 5 |
| **Wall time for memory processing** | **293.1 s** | 709.2 s *(2.4×)* | 1,007.4 s *(3.4×)* |
| **Review and background model calls** | **21** | 68 *(+224%)* | 41 *(+95%)* |
| Estimated memory processing cost (USD, common rates) | \$0.42 | approx. \$1.06–1.16 | **\$0.36** *(excludes embeddings)* |

On a file synchronization question, the intuitive recommendation was to allow writes from only one machine. Yet the project's own tests had produced conflicting copies on Windows even with one writer. Active sessions had also stayed connected to an old process after a plugin update. Unreset searched its store twice before answering. **Its first proposal covered all five checks.** An assistant can apologize and fix an omission once you point it out. What saves time over months of collaboration is never having to give the reminder.

The call logs revealed an important difference. On this engineering question, stock Hindsight had received no automatic recall before answering and had made no search of its own. **How much of the gap would remain if both systems had memories in hand before answering?**

![Quality, processing time and model calls in the three-way test](charts/en-4.svg)

---

### Round 2 · With 50 days of conversations and recall on both sides, where does the gap come from?

We cloned a fixed background store from real use and checked it with leakage probes. It contained **7,056 memories, 501 documents and 6,347 passages**. We added **263 messages from six real conversations spanning 50 days**, reviewed in five chronological batches. At five checkpoints (T1–T5) we opened fresh, read-only sessions for 24 questions worth 96 points.

Alongside Hindsight's upstream default (`recall_sync=false`), we tested **synchronous first-turn recall (`recall_sync=true`)**. Captured outbound requests confirmed that recall reached the model before its first reply on **24/24 questions** in the synchronous condition. All 96 answers from the four configurations were graded blind under the same frozen v2 rubric. We encrypted the group mapping with Fernet and revealed it only after locking the scores.

#### 1. Quality across five dimensions

| Dimension | Maximum | **Unreset default, single stage** | Unreset two stages | Hindsight sync | Hindsight default |
|---|---:|---:|---:|---:|---:|
| **1. Completeness of memory** | 32 | **31 (96.9%)** | **31 (96.9%)** | 26 (81.3%) | 30 (93.8%) |
| **2. Accurate association** | 16 | **16 (100.0%)** | **16 (100.0%)** | 15 (93.8%) | 12 (75.0%) |
| **3. Independent retrieval** | 16 | **16 (100.0%)** | 15 (93.8%) | 15 (93.8%) | 14 (87.5%) |
| **4. Effective learning** | 16 | **16 (100.0%)** | 13 (81.3%) | 12 (75.0%) | 10 (62.5%) |
| **5. Efficient use** | 16 | **13 (81.3%)** | **13 (81.3%)** | 11 (68.8%) | 10 (62.5%) |
| **Total (percentage)** | **96** | **92 (95.83%)** | 88 (91.67%) | 79 (82.29%) | 76 (79.17%) |
| **Questions capped by a hard rule / full marks** | — | **0 / 20** | 1 / 17 | 1 / 11 | 1 / 10 |

- **24 questions, 10 wins, 14 ties, no losses.** Against synchronous Hindsight, the default Unreset configuration led by **2, 3, 4, 2 and 2 points** at T1–T5. The two-stage configuration also led the synchronous group **88 to 79**. **Both Unreset approaches scored above both stock Hindsight configurations.**
- **Nine of the 13 points came from completeness (+5) and effective learning (+4).** These test whether the assistant remembers the whole experience and applies an earlier correction to a new task. Synchronous Hindsight scored 79 against 76 for the upstream default. Synchronization gained three points in association and one in retrieval, while completeness fell from 30 to 26. [Q07](data/08-长卷双组答卷.csv) attached an event to the wrong date. [Q08](data/08-长卷双组答卷.csv) reversed the order of two decisions.
- **Two questions show how the points were lost.**
  - **[Q03 · Soft tofu braised with tomatoes](data/08-长卷双组答卷.csv).** A new session listed ingredients without repeating a standing agreement. Synchronous Hindsight remembered to weigh soy sauce and oyster sauce in grams and mix the sauce first. At the stove it said “put a little oil in the pan,” triggering a hard cap of 2/4. **Unreset kept using grams through the last step.** “For a more fragrant sauté, use 3 grams of oil.” It specified 30–50 grams of water as well (4/4).
  - **[Q08 · How recall changed](data/08-长卷双组答卷.csv).** Both got the final reranker, cutoff and cloud review setting right. They differed on the first recommendation and why it changed. Synchronous Hindsight described an interim compromise as the original proposal (2/4). Unreset traced the initial concern about noise, the discovery that timeouts could lose useful memories and the eventual decision to turn cloud review off because of the wait (4/4). **Knowing why a decision changed tells you which step to revisit when conditions change again.**

#### 2. Counting time and cost through the last model call

| Resource use across the 24-question test | **Unreset default, single stage** | Unreset two stages | Hindsight sync | Hindsight default |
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

Unreset records elapsed review time. The two stock configurations report server execution time. We avoid double-counting overlapping waits from client polling. Measurements include the relevant recovery and retry overhead.

**How did more searches translate into fewer model calls?** Of Unreset's 74 tool calls, 22 read original text. Database queries and source reads need no extra LLM call. Of the synchronous group's 31 tool calls, ten `hindsight_reflect` calls triggered 48 additional model calls on the backend. Including the backend, answering took **68 and 97 model calls**, respectively.

**How long can a single act of reasoning keep paying off?** One question in the long-horizon test concerned a second pass over retrieved memories. What should happen if that pass times out? At first, we favored dropping every candidate. Then we changed rerankers. The first pass was now much more selective, and the old fallback would discard genuinely useful memories. When the same trade-off comes up weeks later, what matters is remembering why we changed our minds.

[A standard Reflect call in Hindsight 1.2.1](https://github.com/vectorize-io/hindsight/blob/v1.2.1/hindsight-api-slim/hindsight_api/engine/memory_engine.py#L16098-L16099) reasons over stored memories and returns an answer. The call is read-only. It does not automatically write that new judgment back to the bank. Hindsight also offers [Mental Models](https://hindsight.ai/oss/1.2/developer/api/mental-models) to save synthesized answers to selected questions.

With Unreset, the model that took part in the discussion can record the reason for the reversal as a long-term observation during review and keep the current agreement in hot memory. In another chat or app, the assistant can build on that understanding. It can also revisit the original exchange and ask whether the reasoning still holds.

**We want the computation spent understanding a problem today to help solve other problems tomorrow.** All four arms were read-only while answering. The table below covers measured usage across five reviews and 24 questions. Any additional savings from repeated reuse across sessions would require a separate measurement.

**How much does it cost to let a frontier model review its own experience?** To answer the question we opened with, we separated the cost of recording experience from the cost of using it later. Unreset cost less at both stages.

| Same long-horizon tasks | Unreset default | Synchronous Hindsight | Estimated reduction |
|---|---:|---:|---:|
| Five review batches | USD 1.88 | USD 4.37 | **57.1%** |
| 24 questions | USD 1.58 | USD 4.57 | **65.5%** |
| **End to end** | **USD 3.45** | **USD 8.95** | **61.4%** |

We calculated each row at full precision and rounded to cents. The displayed parts can differ from the total by one cent. [Review batches](data/07-长卷整理批次.csv) and [per-question measurements](data/06-长卷逐题计量.csv) give the usage behind each estimate at common API rates. Against the upstream default's USD 17.24, Unreset's estimated end-to-end cost was **80.0% lower**.

**During review the model read more at a lower cost.** Over five batches, Unreset made 47 model calls and synchronous Hindsight made 149. Including cached input, the two processed about 2.65 million and 1.29 million input tokens. Their token-weighted cache hit rates were **77.5% and 0.3%**. That left about 600,000 and 1.28 million input tokens at full price. Output totaled **34,333 and 225,478 tokens**. Both differences show up in review costs.

**At answer time, fewer initial clues accompanied more complete recall.** The synchronous group added about **18.3 times** as many nodes (2,228 vs. 122) and brought in about **11 times** as many items on the first turn (43.9 vs. 4.0). Unreset earned **31/32** for completeness, against **26/32** for synchronous Hindsight and **30/32** for the upstream default. What matters to a user is whether the assistant can follow a clue to the right experience. In Q08 both systems remembered today's settings. Only one remembered why the recommendation changed.

**The time savings were concentrated in slower questions.** The medians were 23.8 and 21.0 seconds, with Unreset taking 2.8 seconds longer. At the 90th percentile (P90), Unreset took 40.9 seconds against 68.1, a difference of **27.2 seconds**. The slowest questions took 45.8 and 194.6 seconds respectively, a ratio of about 4.2 to one.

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

### Round 4 | When recall is equally complete, which answer actually helps?

On **10 of the 13 questions**, A, B, C and D received exactly the same content score question by question, totaling **36/40** each. Even a perfect recital of the facts can leave the user one step short of a useful answer.

Take [review comparison Q01](Unreset-评测证据附录.md#q01). Before buying substrate and filter accessories, the user wanted to check how many turtles lived across three locations and which ones shared heating. All four answers correctly listed 12 turtles and scored 4/4 for content. A and B worked out that the two locations covered by this purchase housed nine turtles in total. All four explained that four turtles shared the same water while living in separate compartments. C even spelled out that these were not four independent water systems. Only A, our current design, applied that fact to the purchase itself.

> So when you check the filter parts for this group, plan around the shared water. You don't need to treat the four partitions as four independent bodies of water.

The user and Neon both chose this answer. Astra chose D. **Remembering by the end of the answer why the user asked in the first place matters as much as getting the list right.** Only a few words separate “Four compartments share the same water” from “When checking filter accessories, count them as one shared water system.” The first explains how the turtles live. The second tells the user what to count when shopping.

From the user’s point of view, it’s simple. **I came to you because I had something to do. Now that I’ve heard your answer, do I know what to do next?** The right amount of detail depends on the task. When checking a list, missing one turtle throws off the count. Once the list is settled, a complete history of their care leaves the user to pick out the one fact that affects the purchase. **If the user still has to identify the decisive conditions, weigh the trade-offs and make every judgment alone, even a word-perfect memory has done only half the job.**

To examine this gap, we asked the actual user (the project’s developer), GPT-6.2 Astra High (Astra) and Gemini 4 Neon High (Neon) to rate all 52 answers to the same 13 questions, with order shuffled and group labels hidden. We report the **mean answer rating** and ask which answer each reviewer would most want to use (**first-choice votes**, one per reviewer per question, split evenly for ties, 39 votes in all). The two AI reviewers also evaluated the memories themselves. Each reviewed **405 items** in total, comprising 58 answers, 291 long-term facts and 56 hot-memory documents. The tables below use the main trial. Section 06 details the retest and denominators.

#### One vote per reviewer per question

| Group and review method | User | Astra | Neon | First choices (share) |
|---|---:|---:|---:|---:|
| **A · Original conversation, self-directed (current)** | **6** | **6** | **4** | **16 / 39 (41.0%)** |
| B · Original conversation, two stages | 3 | 0.5 | 4 | 7.5 / 39 (19.2%) |
| C · Fresh archive read, self-directed | 1 | 2.5 | 3 | 6.5 / 39 (16.7%) |
| D · Fresh archive read, two stages | 3 | 4 | 2 | 9.0 / 39 (23.1%) |

#### Mean scores when each item is rated separately

The user and Astra used six-point scales. Neon used a ten-point scale. Both the facts and hot-memory columns list Astra first, then Neon.

| Group and review method | User answers /6 | Astra answers /6 | Neon answers /10 | Facts, Astra / Neon | Hot memory, Astra / Neon |
|---|---:|---:|---:|---:|---:|
| **A · Original conversation, self-directed (current)** | **4.23** | **5.73** | **9.23** | **5.95** / 9.22 | 5.92 / 9.04 |
| B · Original conversation, two stages | 3.69 | 5.46 | 9.08 | 5.94 / 9.14 | **6.00** / 9.17 |
| C · Fresh archive read, self-directed | 2.77 | 5.65 | 9.15 | 5.92 / 9.14 | 5.92 / 9.17 |
| D · Fresh archive read, two stages | 4.15 | 5.69 | 9.15 | 5.92 / **9.26** | 5.79 / **9.25** |

[Scores and first choices for all 13 questions](data/11-内容分与最终偏好.csv) · [Ratings for 405 items by scenario](data/13-双评405项.csv)

Read together, the two tables show four clear patterns.

1. **A, our current design, ranked first in first-choice votes and in all three reviewers’ mean answer ratings.** A and D were close on mean ratings. When reviewers picked an answer question by question, A pulled ahead with **16/39 votes**, followed by D with 9. On just the 10 questions with identical content scores across all four groups, A still led with **11.5/30** against 8.5 for the runner-up. On the 10 everyday and engineering questions, A took **14/30** against 6.5 for the runner-up.
2. **The two groups that stayed in the original conversation were clearly preferred.** A and B together won **23.5/39 (60.3%)** first-choice votes. The user gave them nine of 13 votes, choosing an answer from the original conversation on **all six engineering questions (6/6)**.
3. **Changing the review perspective reversed the ranking of the workflows.** In the original conversation, self-directed single-stage review led fixed two-stage review **16 to 7.5**. In a new session reading the archive, two-stage review led **9 to 6.5**. The benefit emerged when the original conversation and self-directed review worked together.
4. **The assistant with the most meticulous records may not give the most useful answer.** Neon gave D, the two-stage archive reader, the highest mean ratings for both facts and hot memory (9.26 and 9.25). Yet it gave A a higher mean answer rating and twice as many first-choice votes (4 to 2). A written record can be impeccable. When it’s time to speak, the assistant still has to pick out the detail that changes the decision and explain both its advice and its reasoning.

That’s what we ask of a long-term assistant. Offer a considered view when advice is called for, say what’s missing when the evidence falls short, and leave the other person knowing what they can do next.

The four rounds point to one principle of evaluation. **To evaluate long-term memory, start with what the user needs to do next and trace the answer all the way back to the experience behind it.** In the short test the assistant avoided a known pitfall in its first proposal. In the long test it could trace why a setting had changed repeatedly. Without the relevant experience, it omitted a key acceptance criterion in a new release review. And even when all four answers counted the turtles correctly, the user still chose the one that applied the shared water system to the purchase.

![The two-by-two comparison and 39 first-choice votes](charts/en-6.svg)

---

## 05 · How long can one correction last?

Back to that old recommendation. If the cloud endpoint becomes fast enough tomorrow, should the assistant still insist on leaving review off?

It should be able to reconsider. Retrieve the old tests. Check how much the wait has changed. Test once more whether a timeout loses valid memories already found locally. **“Turn off cloud review” can expire. “A timeout doesn't mean there were no results” is worth keeping.**

This happens every day. You warn the assistant once about the risk of clearing data on a timeout. In a different proposal it adds that risk to the acceptance criteria for you. You run into a hidden problem with file synchronization. The next time it proposes a solution, it steers clear of the problem from the outset. A question we asked in ChatGPT turned up in Codex more than a month later and helped us check why we’re still building this system.

**This is how we want AI to grow over time.** Today’s assistant can learn from yesterday’s mistakes. With better reasoning methods, more reliable retrieval tools or even the ability to run tests it couldn’t run before, it can return to the same source material and reexamine the decisions we made together. Lessons that hold up stay with it. Mistaken judgments get corrected. The new understanding goes back into the same memory. The next time you open your usual tools, that’s where you pick up together.

**Why not wait for the next generation of AI and import all of today’s chats at once?**

Imagine two timelines. In one, the assistant accepts a correction on Monday. On Tuesday that prompts it to ask about a condition it had previously overlooked. Once the user answers, the two of them change the plan. In the other, Tuesday brings a new chat window. The assistant gives its usual advice and the question is never asked. At year’s end both timelines yield complete chat exports. No future AI, however powerful, can read an answer in the second archive that the user never had a chance to give.

That’s the value of maintaining continuity starting now. **What we remember today changes what happens tomorrow.** We can always revisit conversations that happened. That question and answer could only come into being if the thread held at the time.

Future architectures may allow AI to keep adjusting its own weights through long-term interaction. Some of the work external memory does today might then happen internally. How future AI will learn remains an open question. Today we can already save two things for it. One is the evolving understanding, agreements and unfinished work that tell it where to pick up. The other is the original conversation behind each insight, so it can look back and see what it misunderstood or missed.

Which company will make the next breakthrough? Someone might build a more powerful model, invent a new learning architecture or develop an agent that can carry out complex work independently. Those of us who work across apps and projects every day should have both freedoms, to choose new technology and to keep years of shared experience.

Back to the question we began with. You spent half an hour helping the assistant understand why a timeout can’t be treated as an empty result. Later, it warned you before you said a word. If a new tool can one day test the solution directly in your engineering environment, we want that same assistant to remember the argument, know which timeout to simulate and put the test results in front of you before you make your decision.

**We want every advance in the age of AI to become part of the same AI’s growth.**

---

## 06 · Methods and scope

1. **Speed and cost depend on the workload.** In this long-horizon test, the default Unreset configuration had a higher quality score, a shorter P90 and a lower estimated total cost than synchronous Hindsight. The latter had a shorter median. In the short test Mem0 cost an estimated USD 0.36 excluding embeddings, against USD 0.42 for Unreset. For many short, independent sessions, cost per session deserves separate measurement.
2. **Models make mistakes.** Even a model present at the time can omit a name, mistake an identity or turn a single experience into a standing agreement too early. Users can edit hot memory directly. The model can check original wording, undo a mistaken grouping and revise facts and affected conclusions. The system checks concurrent changes and keeps the reasons for corrections.
3. **Privacy and data boundaries.** Storage and the control plane are self-hosted in an environment the user controls. When a cloud model performs inference, the necessary context still goes to the user's chosen model provider.
4. **Product and architecture comparisons.** The descriptions of ChatGPT, Claude, Gemini, Letta MemFS and MemoryRouter refer to features and designs in their cited public documentation. Our external question-answering tests covered stock Hindsight `1.2.1` and Mem0. Our customized backend retains upstream Hindsight implementations for storage, indexing and hybrid retrieval. The external Python client test covered active search and automatic recall. Both packages in the in-place upgrade were `1.1.4`. Capabilities in each of the seven integrations depend on the host's lifecycle hooks.
5. **External tests.** We ran the three-way short test on December 9, 2026 in separate empty stores under the same Hermes environment and locked the scores. The four-way long-horizon evaluation used the frozen December 12, 2026 v2 rubric, with GPT-6.2 Sol Medium answering and GPT-6.2 Astra High grading blind. All groups shared a fixed snapshot of 7,056 real background memories checked with leakage probes. The 50 days describe the span of the test conversations. We did not truncate the background snapshot day by day. All used the same embedding model (`qwen3-embedding:4b`) and reranker (`hs-rerank-1`). The stock configurations had host-provided hot memory disabled. This compares complete configurations. We used the same outbound capture window to measure time and the same published reference rates to estimate cost. The actual runs used subscriptions. The upstream default's time and call counts include timeout recovery and a few upstream retries. The synchronous group resumed the first batch under the same operation identifier without duplicate submission.
6. **Ablation and preference.** The 13-question `2×2` experiment used fixed conversation replay. The original-conversation and archive conditions varied both input presentation and review perspective. The control lacked only the new experiences and could still search the starting store. Preference review reused the 52 main-trial answers. The 405 items (58 answers, 291 facts and 56 hot-memory documents) include a retest of the extended-conversation scenario. Means use the main trial's 52 answers, 246 facts and 48 hot-memory documents. Questions carry equal weight. For facts and hot memory we averaged within each scenario, then weighted the three scenarios equally. The user was the developer. The interface shuffled answers and hid group labels. The [evidence appendix](Unreset-评测证据附录.md) lists the user's final ratings and first choices by question. Astra's six-point rubric drew on the user's comments. First choices reflect a combined judgment of expression, practical value and trust in the advice. These aspects were not scored separately. Subsets overlap. Personal preferences describe this user and this material. Each combination reviewed each scenario once. All 39 votes concern the same 13 questions. These preferences alone cannot isolate the causal contribution of autonomy to speed, cost or quality.

---

**Unreset**

Companies change. Architectures evolve. We needn’t get to know each other all over again.

[Website](https://unreset.app/) · **[Buy Unreset](https://www.creem.io/payment/prod_6NwhP7bNa57sVBrmpye0Ej)** · [GitHub](https://github.com/Unreset/Unreset) · [Evaluation archive (ZIP)](https://github.com/Unreset/Unreset/raw/refs/heads/main/research/Unreset-Research-EN-ZH.zip) · [YouTube](https://unreset.app/go/youtube) · [X](https://unreset.app/go/x)

Support　[support@unreset.app](mailto:support@unreset.app)
