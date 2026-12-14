# Deliverable template

The skeleton of `<Judge>-Rubric-and-Change-Spec.md`. Keep the H2 headers exactly as written, in this order, because the script finds Part 1, Part 2, Owner notes and Sources by them. Text in `<angle brackets>` is filled in. Lines starting `Guidance:` are instructions for you and never appear in the deliverable.

The style model for Part 1 is the Direction section of `Quality-of-Care/Phase-3/Evals/CIS-Reviewer-Rubric.md` (its section 1): bold lead-ins, short plain sentences, and a source tag at the end of each block. Copy its moves, not its content. Its rules come from a Dec 1 read and are never a source here.

---

~~~~markdown
# <Judge> judge: rubric and change spec

> **Status:** Draft, <Mon D, YYYY>. Judge code read from `your-org/ai` @ `<SHA 7>` and `your-org/clinician-support` @ `<SHA 7>`. Master copy with source tags. The Google Doc drops the tags, the owner notes and the Sources section.

<Two or three sentences. What this doc is: the rubric for the <Judge> judge, rewritten to cut false passes and false fails. Who reads it: the human labelers learn the rubric from Part 1, and [teammate] updates the judge from Part 2. The goal behind it, with its tag: each judge wrongly passes a bad message less than 10% of the time and wrongly fails a good one less than 10% of the time, on messages it has never seen. [S#]>

## Part 1: How to label <Judge>

Guidance: When gate-1.md says Split: no, write the six blocks below once. When it says Split: yes, open with one sentence on the roll-up ("The judge fails when any of its <N> checks fails"), then write one H3 per sub-judge, "### <Sub-judge name>", each with all six blocks.

**What it asks:** <one binary question> [S#]

**Pass requires:** <what must be true, plain, with bullets when there are parts> [S#]

**Fail when any of these is true:** [S#]
- <condition>

**Do not fail for:** <what looks like a break and isn't> [S#]

**When to mark n/a:** <the stated conditions, or "Never. This check always gives Pass or Fail."> [S#]

**What you need open:** <the thread, the chart, the protocol: only what the verdict needs>

### Pass examples

Guidance: Copy each Pass block from examples.md unchanged, same ID, same lines. When split, label each with its Sub-judge line. Add one plain sentence above the first block: these come from real pilot drafts with names removed, unless a block says synthetic.

#### Example E<n>
- Source: <source ID>
- Sub-judge: <name or none>
- Verdict: Pass
- Near-miss: <yes or no>
- Rule: <the Part 1 rule>

**Context:** <...>

**Draft excerpt:**

> <...>

**Why:** <...>

### Fail examples

Guidance: Same as Pass examples, with the Fail blocks. n/a examples, if any, go in a third H3, "### n/a examples".

## Part 2: Change spec for [teammate]

### Current files

Guidance: One bullet per file, as a GitHub link at the pinned SHA: https://github.com/your-org/<repo>/blob/<SHA>/<path>. Open each link with get_file_contents at that SHA before it goes in (Step 6).

- [<path>](https://github.com/your-org/<repo>/blob/<SHA>/<path>): <what it holds, one phrase>

### What changes and why

| # | Change | Why | Evidence | Expected effect |
|---|---|---|---|---|
| 1 | <change, as approved in gate-1.md> | <reason> | <the evidence in plain words> [S#] | <fewer false passes / fewer false fails / both> |

Guidance: One row per approved change in gate-1.md, in its order. A change that adds or drops a criterion says so in the Change cell.

### Proposed judge prompt: <Judge or sub-judge name>

Guidance: One H3 per judge or sub-judge. The full prompt text in one fenced block, ready to paste. It holds the role, the one binary question, the Pass, Fail, do-not-fail and n/a rules from Part 1, and the output instruction. End the block with an examples slot that names the Part 1 example IDs to insert, for example "Examples: insert Part 1 examples E2, E5, E6 here as Context, Draft excerpt, Verdict and Why." Never paste example text into the prompt block; the examples live once, in Part 1.

```text
<full prompt text>
```

### Output schema

Guidance: For each judge or sub-judge, a fenced JSON block with exactly these fields.

```json
{"judge": "<name>", "verdict": "Pass | Fail | n/a", "evidence": "<the draft line the verdict rests on, quoted exactly>"}
```

### Roll-up rule

Guidance: When split, state Danny's ruling as approved in gate-1.md: the split judge counts as one judge in CIS and fails when any sub-judge fails, and each sub-judge's verdict is still reported so it can be measured on its own. When not split, write "No split. The judge returns one verdict."

### Example IDs to keep out of tuning and test sets

<every source ID in Part 1, one line, comma-separated>. These examples calibrate the judge, so a trace with one of these IDs can't also measure it.

### How to test the change

Guidance: Plain numbered steps for [teammate]. Run the current and proposed judge on the same traces. Keep the examples' source IDs out. When human labels exist, report two numbers per judge or sub-judge, as the PRD asks: the share of true Passes caught and the share of true Fails caught [S#]. Name the interim yardstick when no golden labels exist yet, from the calibration plan [S#]. Name which pass rates should move and in which direction, from the changes table.

## Owner notes (kept out of the Google Doc)

Guidance: Numbered notes for Danny. Where the code, the PRD and the reviewer rubric disagree and how the doc resolved it; open questions from gate-1.md; anything a source left unclear.

## Sources

Guidance: State the pinned SHAs with commit times first, then the table. Every [S#] in the body appears here, and every row is used in the body.

| Tag | What | Path and SHA, or local file |
|---|---|---|
| S1 | <what> | `<repo>@<SHA 7>:<path>` or `<workspace-relative path>`, line <n> |
~~~~
