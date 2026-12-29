# Formats

The shapes `curator.py` reads, plus the digest and trace Danny reads.

## Living file format rules

Section 1 of `Project-Updates-Current.md` is the target. `C lint` enforces every rule here.

- Five sections, `## N. Title EMOJI`, in order: Summary Card (Weight Loss), AI-Drafted Messages, Provider Pay, Summary Card Expansion (Sexual Health and Hair), AI-Recommended Next Actions (Weight Loss). The emoji is 🟢 (on track), 🟡 (not tracking to the planned dates), or 🔴 (off track). Titles spell names out.
- Each section has a "**What it is:**" paragraph, a "**Docs:**" line of links separated by " · ", and a Milestones table (Milestones | Date | State).
- Each section then has either a Metric table (Metric | Goal | Current | Drivers) or "**Goal:**" and "**Guardrails:**" lines. Today Sections 1, 2, and 3 have the table. Sections 4 and 5 have the Goal and Guardrails lines instead.
- Date cells read "Mon D," "Mon D through Mon D," or a bare month with an optional parenthetical, optionally followed by "(tentative)." Never "was X" or "proposed."
- State cells start with Done, On track, Scheduled, or Pending. One caveat sentence may follow ("Pending. Lower confidence in this date, based on…"). For a shaky date, keep the planned date in the date cell and put the caveat in the State cell.
- Current stays short (20 words at most, no bullets). The why goes in Drivers, as `<br>- ` bullets inside the cell.
- First mention of Weight Loss (WL), Sexual Health (SH), Clinical Quality Score (CQS), Clinical Interaction Score (CIS), and Submit to Subscribe (S2S) is the full name with the short form in parentheses. After that, use the short form.
- Say "time per task," never AHT or handle time. Use "Analytics requirements," "Experiment results" (no GrowthBook label), and "First 100 chart audit."
- Write dates as "Mon D," never numeric ("12/22") and never a full month name with a day.
- Bold and italic markers have no space just inside them.

## Ledger row (`curator/evidence-ledger.jsonl`, one JSON object per line)

```json
{"id": "L-2026-12-29-0712-001", "run_id": "2026-12-29-0712", "project": 2,
 "target": "S2/metrics/time per task/current",
 "claim": "Drafts time per task -1.4% vs control, Dec 14 to Dec 28",
 "value": "-1.4%", "source_type": "growthbook",
 "source_key": "growthbook:exp_19g6dmx7ue7a1",
 "source_id": "growthbook:exp_19g6dmx7ue7a1:2026-12-14..2026-12-28",
 "author": "GrowthBook ([teammate]'s analysis)", "timestamp": "2026-12-28T09:00:00-08:00",
 "link": "https://app.growthbook.io/experiment/exp_19g6dmx7ue7a1#results",
 "quote": "Time per task -1.4% (CI -3.9% to +1.1%)", "status": "new", "note": ""}
```

| Field | Rule |
| --- | --- |
| `id` | `L-<run-id>-<NNN>`, unique. Baseline rows are `B-NNN`. |
| `target` | A cell ID from `C parse`, or `S<n>/milestones/new-row` or `S<n>/metrics/new-row` for a proposed row. |
| `value` | The number or state word as it would appear in the cell. For a Drivers fact, the key number. |
| `source_type` | slack, gmail, drive, sheet, doc, confluence, jira, growthbook, inbox, ruling, or baseline. A ruling row is Danny deciding something in chat; its link is `inbox-archive.md#<run-id>`. |
| `source_key` | The source map key it came from. Gate 3 compares this with the canonical source. |
| `source_id` | Unique per message or read, so the same evidence never lands twice. |
| `timestamp` | ISO 8601 with offset: when the source said it, not when you read it. |
| `link` | A URL that opens to the quoted content. Inbox rows use `inbox-archive.md#<run-id>`. |
| `quote` | The shortest exact excerpt that carries the fact. No patient data. |
| `status` | `new` when written. `commit` sets applied, conflict, flag, proposal, corroborates, or dropped. `void` after a failed gate. |

## Plan (`runs/<run-id>/plan.json`)

```json
{"run_id": "2026-12-29-0712", "edits": [
  {"edit_id": "E1", "target": "S3/milestones/first deposits/state",
   "old": "Pending. After Accounting review", "new": "Done",
   "kind": "state", "ledger_ids": ["L-2026-12-29-0712-004"]}
]}
```

`old` must equal the cell's current text exactly. `kind` is `number` (a Current cell), `state`, `drivers`, `docs-link`, `doc-sync`, or `ruling`. A `ruling` edit carries out Danny's call in chat and needs a `source_type` ruling row. It is the only kind besides `doc-sync` that may change a locked cell.

## Digest (`daily/YYYY-MM-DD-digest.md`)

Written for Danny, in his voice, and checked by `tools/check_writing.py`. Line 1 is one sentence naming the most important item. No heading above it.

```markdown
Provider Pay's first deposits went out, so the deposits row now says Done.

## What changed

- E1 Provider Pay, "First deposits" State: Pending to Done. [#provider-pay-rebuild, Dec 23](https://...) said all deposits cleared.

## Needs your call

- **Status:** ...
- **Date proposals:** ...
- **Conflicts:** C2 re-raised. Experiment results now say -1.4% ([link, Dec 28](https://...)); the Dec 17 AI Business Review deck still says -2.5% ([link, Dec 17](https://...)). Which should the file use?
- **Flags:** F3 touched by ... (no edit made).
- **Waiting for your paste:** 3 cells in the local file aren't in the Doc yet: ...
- **Open after QA:** ...

## Source failures

- `slack:C0C0JBY81NX` (#provider-pay-rebuild): [Source unreadable: paste, export, or fix MCP access] Auth error on slack_read_channel.
```

Omit an empty "Needs your call" bullet, but keep all three headings. Write "None." under a heading with nothing in it. When nothing changed, line 1 is "Nothing changed today." and "What changed" says "None."

## Trace (`logs/YYYY-MM-DD-trace.md`)

```markdown
# Curator trace, <run-id>

## Read
- <source key>: up, read ok, <N> items since <watermark>. Kept <K>.
- <source key>: down. <error>.

## Dropped
- <item>: <why> (not about the five projects, patient data, deck date contradicted by Slack, ...)

## Gates
- Gate 1: PASS. <reason or counts>
- Gate 2a: PASS
- Gate 3: PASS. edit-ok 2, conflict 1, flag 1, proposal 3
- Gate 2b: PASS
- Gate 4: PASS
- Gate 5: PASS
- Gate 6: PASS (round 1)
- Gate 7: PASS

## Edits
- E1 <cell>: <old> to <new>. Ledger rows L-...-004.

## Cost
- Cost: <N> subagents, <the Agent result's reported total, or "not reported"> tokens for the grader; orchestrator tokens not measured.
```

A gate the run never reached reads "Gate N: not run."
