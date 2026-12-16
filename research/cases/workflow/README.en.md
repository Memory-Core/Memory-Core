[中文](README.md)

# One workflow, from Codex to Hermes

December 17, 2026 · Beijing time (UTC+8) · Unreset release log

Would Hermes pick up our commit routine from a conversation in Codex? Follow one memory ID from the original write to the recall logs and compare it with what the tools actually did.

## 02:44 · Four separate memories

Codex recorded how we edit drafts, sync articles, push to GitHub and publish the site. At 02:44:37 the GitHub write returned HTTP 202. A subsequent read confirmed the stored memory ID `71fc3f02-cf71-49cd-8dec-e5365b132d64`.

![The request and the four routines recorded in Codex](01-codex.png)

## 02:51 · Another Codex session takes over the Mac update

The user mentioned saving the routines without repeating the instructions. Automatic recall selected GitHub, website publishing and article sync. The editor instructions stayed out of this turn.

![The Mac handoff and the publishing steps Codex chose](02-codex-session.png)

## 02:55–02:57 · What did Hermes actually check?

The first request failed. The user repeated the question without supplying a repository path, file names or commit preferences. Both recall events selected the same GitHub memory. On the second attempt, Hermes requested the general GitHub skill and a terminal check in the same turn. The terminal confirmed a Git working tree, an origin configured for Unreset/Unreset and two tracked README files.

![Hermes describes the local checks and our commit preferences](03-hermes.png)

Meanwhile, the second Codex session pushed [31eee70](https://github.com/Unreset/Unreset/commit/31eee700351d2fde0c4bbc7a3084e2ead3474be4) at 02:56:41 and read back the same commit on remote main at 02:57:21. Hermes checked local configuration only. It did not test remote authentication, push changes or deploy the site.

## Check the record

- Match the ID in the [Codex write and push receipts](05-codex-write-recall-push.json) to the retained IDs at source lines 352 and 355 in the [Hermes recall log](04-hermes-recall.json).
- The [Hermes dialogue and tool results](03-hermes-dialogue-and-tools.json) include the failed attempt, retry and follow-up. Match the call IDs in rows 16557–16559 to the actual terminal output.
- The failed request has a recorded match. The successful retry is documented by recall diagnostics, consecutive messages and tool results. No full request dump survives for that turn. GitHub independently shows the change and its parent. This field report did not isolate the effects of skills and memory in a controlled test.
- The first two screenshots are unchanged. Only unrelated tabs and the sidebar were cropped from the third. The three original evidence JSON files retain an existing path redaction and a summary and hash of the general skill. Use the [SHA-256 list](SHA256SUMS.txt) to check the downloaded files.
