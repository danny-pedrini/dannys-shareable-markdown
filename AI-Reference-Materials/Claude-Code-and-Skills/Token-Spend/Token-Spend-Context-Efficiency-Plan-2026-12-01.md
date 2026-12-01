# Token spend plan: pull less into context across Claude Code, Cursor, and VS Code

**Status:** Plan, not yet executed. Written 2026-12-01.
**Owner:** Danny Pedrini
**Goal:** Cut what enters context and gets re-read on every turn, without dropping a QA gate, a reviewer, or a check.

## What to do first

Three habits move the most tokens: sessions that run far past 250k, subagents that reread the same file, and Jira reads that return every field. Each fix is a one-line setting or one added rule, and each can be checked against the skill evals before it stays.

The talk's two biggest ideas already work for you. Claude Code does prompt caching and defers MCP tool definitions by default. The one place caching is unproven is VS Code through LiteLLM (change 6).

The fixed load at the start of a Claude Code session is 52k tokens. Only 22.5k of it is yours to change, and it is re-read at the cheap cached rate, so trimming it comes last.

## What I measured

> **Source:** Claude Code transcripts in `~/.claude/projects/-Users-dpedrini-Projects-dannys-pm-workspace-care`, sessions on disk since Nov 1 (80 parent sessions, 835 subagent transcripts), read with `context-pull-report.py` in this folder. Frozen copy: `context-baseline-2026-12-01.json`. Fresh-session breakdown from `claude -p "/context"` on 2026-12-01. Cursor from `state.vscdb` (same method as `token-spend-report.py`). VS Code from the LiteLLM usage panel, 2026-12-01. Talk: `Getting-More-Out-of-the-Claude-Platform-Transcript.md` in this folder.

| What | Result | Harness |
| --- | --- | --- |
| Parent-session tokens re-read above 250k of context | 36% of all parent tokens (45% above 200k) | Claude Code |
| Parent sessions that peaked above 200k | 50 of 80. Median peak 271k, 90th percentile 739k | Claude Code |
| Identical file re-reads (same file and range, no edit between, same transcript) | 38% of the 214 MB that Read returned. 79% of that is in subagents | Claude Code |
| Jira ticket reads with no field filter | 66% of 3,188 reads. 16.2 KB each, against 7.1 KB filtered | Claude Code |
| Same Jira key read again in the same session | 75% of reads | Claude Code |
| Fresh parent session, before I type | 52k tokens: system prompt 9.6k, tools 20k, agents 6.6k, memory files 10.1k, skills 5.8k | Claude Code |
| Fresh subagent, first call | 28.7k tokens (median) | Claude Code |
| Chats at or above 150k of context | September 41 of 287, October 45 of 233, November 49 of 194 (14%, 19%, 25%) | Cursor |
| LiteLLM key | $313.62 spent of $2,500, 4,595 requests, 17% "cache hit rate" (meaning unclear) | VS Code |
| `forbidden-writing-patterns.md` and the voice exemplar | 179 and 23 reads, under 1% of read bytes | Claude Code |

Two limits on these numbers. Claude Code deletes transcripts after 30 days, so I can only measure November onward. And Cursor and VS Code have no per-request token log I can read, so their rows are chat size and key spend, not what each request carried.

## What applies from the talk, and what doesn't

| Talk idea | For me |
| --- | --- |
| Prompt caching | Claude Code and Cursor do it. Check it once in VS Code (change 6). Skip the cache-control markers, the Console dashboard, and the "improve my cache hit rate" skill. They are for apps that call the API directly. |
| Tool search tool | Claude Code already defers MCP definitions. `/context` lists 219.9k tokens of them outside the session. The same problem in VS Code and Cursor is change 4. |
| Programmatic tool calling | An API feature. My version is what the AI-drafts analysis did: SQL and Python return only the numbers. Extend it to Jira by saving an extract and reading the extract (change 3). |
| Compaction at a lower threshold | Applies. Change 1. |
| Advisor (cheap model works, Opus advises) | An API tool. I already run Sonnet by default, subagents on Sonnet, and reviewer personas at gates. One check remains: that VS Code chats default to Sonnet, not Opus. |
| Look at the full context | Applies. `/context` and `/usage` in Claude Code, the LiteLLM logs for VS Code. The VS Code debug logs on this machine record no token counts. |
| Workload identity federation, Ant CLI | Not relevant. |

## The plan

### 1. Cap how long a session runs

Claude Code compacts at about 967k by default, so nothing stops a 700k session. The 200k notification fires, but 50 of 80 parent sessions passed 200k anyway. Make the cap automatic.

- **Claude Code:** update first. I run 2.1.224, and the cache line in `/usage` needs 2.1.251 and the per-model compact window changed in 2.1.288. Then run `/autocompact 250k` for each model I use. 250k because 36% of parent tokens sit above it and the median peak is 271k, so most sessions would compact once.
- **VS Code:** every model has `context_length` set to 1,000,000 in the LiteLLM settings. Set Sonnet and Opus to 250,000. [Assumption: VS Code decides when to summarize from this number (needs validation)]. Test it in one long chat and watch whether a summary fires.
- **Cursor:** I can't verify a compaction setting. Lower the existing Cursor nudge from 200k to 150k and start a new chat with `/handoff` when it fires.
- **Quality guard:** skill runs keep state in run folders, so a compaction at a gate loses little. Run the `prd-generator` replay (`replays/prd-generator` in this folder) once with the cap and once without. QA gate results must match.

### 2. Stop subagents rereading the same file

Within a single subagent, the same file and range gets read again with no edit between. The worst case is `provider-draft-failure-modes/references/rules-core.md` (16 KB): 359 subagent transcripts read it, 679 reads in all, and the median transcript reads it twice. `ledger-schema.md`, `prd-generator/evals.md`, and `clinical-rules.md` follow the same pattern.

- Add one line to the brief templates that fan out (`extraction-briefs.md` and `ticket-qa-briefs.md` in `provider-draft-failure-modes`, plus the `prd-generator` and `dashboard-requirements` briefs) and to the AGENTS.md rule that governs briefs: "Read each file once. Re-read only a file you edited."
- Second step, only if the numbers still show it: give each role the `rules-core.md` sections it cites instead of all 16 KB. Check what each role cites first.
- **Quality guard:** don't change batch size, the blind re-extractor, the second opinion, or the QA rounds. Run the skill's evals before and after on the same inputs.

### 3. Ask Jira for fields, and read each ticket once

Add one line to AGENTS.md so all three harnesses load it: "Request only the Jira fields the task needs. Read each ticket once per run, save it to the run folder, and have later agents read the saved copy." The parameter name differs by server (`fields` on the claude.ai connector, `responseFields` or a compact `view` on the VS Code Atlassian server). Confirm on first use.

- **Quality guard:** dedup and ticket QA still read the full ticket once (description, comments, development field). Filter only the reads that need status, labels, or links.

### 4. Prune MCP servers where definitions load up front

Claude Code defers them, so there it's tidiness. VS Code and Cursor are where it costs.

- **VS Code:** nine servers push past the 128-tool cap, so tools collapse into groups that have to be opened one at a time. This session lists two Atlassian servers (`atlassian-mc2` and `atlassian-mcp`) while `mcp.json` lists one (`atlassian-hh`). Find the second and remove it. Turn off servers a chat doesn't need.
- **Cursor:** `~/.cursor/mcp.json` has 11 servers. Neon is 143 tools and had no calls in November in the Claude Code logs. It was on the Nov 6 to-do and is still there. Remove Neon and Snyk. Open a fresh chat, read the context indicator before and after, and confirm Cursor loads definitions up front.
- **Claude Code:** disable the claude.ai Airtable, Neon, and GitHub connectors. None had a call, and GitHub duplicates `github`.
- **Quality guard:** none of these had calls in the logs, so no workflow changes.

### 5. Trim the fixed load in files all three harnesses read

- **Reviewer descriptions.** The 12 reviewer agents cost 6.0k tokens in a fresh session because each description lists everything it covers. Skills call them by name, so cut each `description` to what it reviews and when to use it. Leave the body alone. [Assumption: about 100 tokens each, saving about 4.8k per parent request (needs validation)]. VS Code lists the same descriptions.
- **`MEMORY.md`.** 4.8k tokens across 57 notes. Drop notes about finished runs and shorten the index lines. [Assumption: saves about 2k (needs validation)].
- **Oversized skills.** `agent-architect` (1,472 lines), `feature-impact-sizing` (1,260), and `acceptance-testing-generator` (795) are over the 500-line guidance in `Anthropic-Skills-Authoring-Best-Practices.md`. Move rarely used branches into `references/` the next time I edit each one, with that skill's evals. Not a standalone project.
- **Leave alone:** the writing rules and voice exemplar (under 1% of reads, and where quality lives), and `disable-model-invocation` on gated skills (saves about 2k tokens but risks skipping a gate when I forget the slash command).

### 6. Verify caching and keep measuring

- **Claude Code:** after updating, `/usage` shows a `Prompt cache (main)` line. Check it once in a long session.
- **VS Code:** `chat.promptCaching` is on, but LiteLLM reports a 17% cache hit rate over 4,595 requests, and I don't know whether that field measures prompt caching. In the LiteLLM logs for one long chat, look at cache-read tokens on the third request. If they're zero, ask the platform owner why the proxy or extension isn't passing cache markers.
- **Reporting:** `token-spend-report.py` exits at its first check because the September and October sessions are gone. Change it to compare against `baseline.json`. Run `context-pull-report.py --since <first of month> --write <date>` monthly, and add the LiteLLM spend figure beside it.
- **VS Code habits:** one chat per task. This chat opened with the 50 KB analytics plan attached twice (selection and active file) for an unrelated request, so drop the active-file attachment or close the tab first. For docs, `curl` and `grep` locally beat `fetch_webpage`, which returned long repeated text for three pages.

## Order of work

- **Today:** `claude update`, `/autocompact 250k`, remove Neon and Snyk from Cursor, add the two AGENTS.md lines (Jira and read-once), set the VS Code `context_length` test.
- **This week:** the read-once line in the skill briefs, the reviewer descriptions, the `MEMORY.md` prune, the cache check in LiteLLM.
- **As I touch them:** oversized skill bodies, the second `rules-core.md` step.
- **Recheck on Dec 31:** rerun `context-pull-report.py --since 2026-12-01 --write 2026-12-31` and compare to the bars below.

## Proposed bars for Dec 31

| Measure | Now | Bar |
| --- | --- | --- |
| Parent tokens re-read above 250k | 36% | under 15% |
| Identical re-reads, share of Read bytes | 38% | under 20% |
| Jira reads with no field filter | 66% | under 20% |
| Same Jira key read again in a session | 75% | under 40% |
| Fresh parent session | 52k | under 48k |
| Cursor chats at or above 150k | 25% | under 15% |
| Skill eval pass rates and QA gate results on replay | baseline | equal or better |

If a token bar is met and the quality row isn't, roll back that change, not the others.

## Open questions

- Does VS Code summarize based on the `context_length` the LiteLLM extension reports? Change 1 tests it.
- What does the LiteLLM "cache hit rate" measure? Change 6 checks it.
- Does Cursor load MCP definitions up front, and does it honor `.cursorignore` for the agent's reads? Change 4 checks the first. I haven't tested the second.
- Where does the second Atlassian server in VS Code come from?
