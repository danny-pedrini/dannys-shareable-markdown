# Evals: cis-judge-calibration

Per-step evals at two gates. Gate 1 (Step 4) checks the recommendation before Danny decides the split and the rubric changes. Gate 2 (Step 6) checks the deliverable and its examples before Danny approves them. Each gate runs its row of "Evals by step" on every round, with at most 2 QA-driven rounds plus a round after Danny's own edits (`SKILL.md`, `<qa_loop>`). Step 7 records each eval's verdict from the final round of the last gate it ran at. Graders read only the definitions their briefs name (`references/grader-briefs.md`).

All 12 evals were adopted by Danny on 2026-12-14, in the Phase 2 design.

## Active Evals

| ID | Name | Type | Check | Step | Covers | Grader | Added | Last Result |
|----|------|------|-------|------|--------|--------|-------|-------------|
| G1 | Every rule sourced | Generalization | Judge | 4, 6 | FM1 | Grader A at Gate 1 (§1), Grader B at Gate 2 (§2) | 2026-12-14 | Pass, 2026-12-16 |
| G2 | No silent scope change | Generalization | Judge | 4, 6 | FM2 | Grader A (§1), Grader B (§2) | 2026-12-14 | Pass, 2026-12-16 |
| G3 | Split has a roll-up | Generalization | Code | 4, 6 | FM3 | `scripts/mechanical_check.py` | 2026-12-14 | Pass, 2026-12-16 |
| G4 | One question per sub-judge | Generalization | Judge | 4, 6 | FM3 | Grader A (§1), Grader B (§2) | 2026-12-14 | Pass, 2026-12-16 |
| G5 | No banned-source overlap | Generalization | Code | 6 | FM4 | `scripts/mechanical_check.py` | 2026-12-14 | Pass, 2026-12-16 |
| G6 | No real names | Generalization | Code | 6 | FM4 | `scripts/mechanical_check.py` | 2026-12-14 | Pass, 2026-12-16 |
| G7 | Every example has a source ID | Generalization | Code | 6 | FM4 | `scripts/mechanical_check.py` | 2026-12-14 | Pass, 2026-12-16 |
| G8 | Example counts and near-misses | Generalization | Code | 6 | FM5 | `scripts/mechanical_check.py`, then Grader B (§2, S4) confirms the target line | 2026-12-14 | Pass, 2026-12-16 |
| G9 | Blind relabel reproduces every label | Generalization | Judge | 6 | FM5 | Grader C (§3) labels; `scripts/mechanical_check.py --gate relabel` compares | 2026-12-14 | Fail, 2026-12-16 |
| G10 | Nothing written before Gate 1 approval | Generalization | Code | 6 | FM6 | `scripts/mechanical_check.py` | 2026-12-14 | Pass, 2026-12-16 |
| G11 | Stop discipline | Generalization | Code | 6 | FM7 | `scripts/mechanical_check.py` | 2026-12-14 | Pass, 2026-12-16 |
| G12 | Part 1 passes the writing checks | Generalization | Code | 6 | FM8 | `scripts/mechanical_check.py` (runs `tools/check_writing.py --skip-quotes`) | 2026-12-14 | Pass, 2026-12-16 |
| G13 | Every recommendation claim carries a locator | Generalization | Code | 4 | FM1 | `scripts/mechanical_check.py` | 2026-12-15 | Pass, 2026-12-16 |

## Evals by step

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| 4, Gate 1 | `recommendation.md` and `evidence.md` | G3, G13 (`--gate 1`) | Grader A: G1, G2, G4, plus check S1 |
| 6, Gate 2 | the deliverable, `examples.md` and the run files | G3, G5, G6, G7, G8, G10, G11, G12 (`--gate 2`) | Grader B: G1, G2, G4, plus checks S2 to S6. Grader C: the blind labels for G9, then the script compares them (`--gate relabel`) |

G5 to G12 first have something to check at Gate 2, because the examples and the deliverable don't exist until after Danny's Gate 1 approval. G11 also covers the preflight and read steps, since `mcp-calls.jsonl` holds every call from Step 1 on.

The S checks in the grader briefs are QA failure modes, not adopted evals: S1 (recommendation structure and PRD mapping), S2 (template structure), S3 (examples decidable), S4 (target line matches intake), S5 (Gate 1 decisions carried) and S6 (pinned links).

## Definitions

### G1: Every rule sourced

**Pass:** Every rule, change and claim about current behavior traces to the saved judge code at the pinned SHA, the saved PRD, a ruling in `gate-1.md`, or an `evidence.md` row whose saved copy says the same thing. Where the reviewer rubric disagrees with the code, the code wins and the gap is listed.
**Fail:** Any rule, change or claim with no such source; a source that says something different; or a rule resting on the reviewer rubric alone.
**Check type:** LLM judge

```judge
Criterion: Does every rule, change and claim about current behavior trace to the code at the pinned SHA, the PRD, a Gate 1 ruling, or an evidence row that says the same thing?
Pass definition: Each one maps to a saved source at a locator that supports it as worded. At Gate 2, every [S#] tag resolves to a Sources row that supports it. The reviewer rubric is never enough on its own.
Fail definition: Quote the claim and the source side by side, or say no source was found. A rule taken from the reviewer rubric that the code doesn't carry fails.
Examples: Add from real runs. Do not invent.
```

**Source:** Phase 1 D4, FM1. Adopted 2026-12-14.
**Added:** 2026-12-14

### G2: No silent scope change

**Pass:** Every criterion the new rubric measures that the current judge (base plus overlay) doesn't, and every criterion it drops, has a row in the changes table with Kind `add` or `drop` and a reason.
**Fail:** The new rubric adds or drops a criterion with no changes-table row, or the row gives no reason.
**Check type:** LLM judge

```judge
Criterion: Does the new rubric measure only what the current judge measures, apart from changes listed with a reason?
Pass definition: Comparing the current definition (recommendation.md section 1) with the proposed rubric (recommendation.md at Gate 1, Part 1 and Part 2 at Gate 2), each added or dropped criterion has a changes-table row of Kind add or drop with its reason. Rewording that keeps the meaning needs no add or drop row.
Fail definition: Name the criterion, quote where the new rubric adds or drops it, and say which changes-table row is missing.
Examples: Add from real runs. Do not invent.
```

**Source:** Phase 1 D4, FM2. Adopted 2026-12-14.
**Added:** 2026-12-14

### G3: Split has a roll-up

**Pass:** When the split is "no", nothing more is needed. When it is "yes", there are at least 2 sub-judges, each with a question ending in "?", a roll-up rule, and at Gate 2 a Part 1 section and a Part 2 prompt for each sub-judge.
**Fail:** A split with fewer than 2 sub-judges, a sub-judge with no question, no roll-up rule, or a sub-judge missing from Part 1 or Part 2.
**Check type:** Code-based

```check
Type: structural
Source field: Gate 1: recommendation.md lines "Split:", "Sub-judges:" (bullets "- <Name>: <question>"), "Roll-up:". Gate 2: the same lines in gate-1.md.
Target field: Gate 1: recommendation.md. Gate 2: the deliverable's Part 1 H3s, Part 2 "### Proposed judge prompt: <Name>" H3s and "### Roll-up rule" section.
Logic: Split must be "yes" or "no". If "no", Pass. If "yes": at least 2 bullets under Sub-judges, each "<Name>: <question ending in ?>" (Gate 1); Roll-up non-empty and not "n/a", "none" or "TBD". At Gate 2 also: gate-1.md lists at least 2 sub-judges and a Roll-up; Part 2's "### Roll-up rule" has text that doesn't start "No split"; every sub-judge name is a Part 1 H3 and a Part 2 "Proposed judge prompt" H3.
```

**Source:** Phase 1 D4, FM3. Roll-up rule per Danny's ruling, 2026-12-14. Adopted 2026-12-14.
**Added:** 2026-12-14

### G4: One question per sub-judge

**Pass:** When split, each sub-judge asks exactly one binary question, answered by conditions that each test one failure mode. Each condition is an observable test: it says what to look for and what it is compared with, with no "in proportion", "appropriate" or "reasonable" unless a reference is named. No two conditions in different sub-judges can fail on the same draft line for the same reason. When not split, Pass with "no split".
**Fail:** A sub-judge that asks two things (an "and" or "or" joining two checks), a question that isn't Pass or Fail, a condition with no named comparison, a condition that tests two failure modes, or two conditions in different sub-judges that overlap.
**Check type:** LLM judge

```judge
Criterion: Is each sub-judge one binary question answered by observable conditions, with no overlap between sub-judges?
Pass definition: Each sub-judge's question can be answered Pass or Fail, and each of its conditions tests one failure mode and names what to look for and what it is compared with. For any draft line, at most one sub-judge fails for a given reason. No split passes with the note "no split".
Fail definition: Quote the sub-judge question and name the second question inside it; quote a condition that has no named comparison ("in proportion", "appropriate", "reasonable"); or quote the two conditions in different sub-judges and a draft line both would fail for the same reason.
Examples: Add from real runs. Do not invent.
```

**Source:** Phase 1 D4, FM3; `Quality-of-Care/Phase-3/Evals/Bottom-Up-Judge-Design-ML-Engineer.md` on narrow eval factors. Adopted 2026-12-14.
**Added:** 2026-12-14

### G5: No banned-source overlap

**Pass:** No example shares a 12-word sequence with any banned source.
**Fail:** Any 12-word overlap, or no Few-Shot Exemplar Library file found to check against.
**Check type:** Code-based

```check
Type: absence
Source field: every Quality-of-Care/Phase-3/Requirements/Few-Shot-Exemplar-Library-AI-Drafted-Messages*.md, Quality-of-Care/Phase-3/Requirements/AI-Eng-Change-Requests-v4-Exemplars.md, the voice guide at Quality-of-Care/Phase-3/Requirements/Persona-Doc-AI-Drafted-Messages.md, and any other voice guide copy in <run>/sources/
Target field: the prose (Context, Draft excerpt, Why) of every "#### Example E<n>" block in examples.md and in the deliverable's Part 1
Logic: Lowercase, normalize curly quotes, split into words ([a-z0-9']+). Build every 12-word sequence from the banned files. Fail on any example block that contains one, naming the sequence and the file. Fail (ambiguous) if no exemplar library file or no voice guide file exists.
```

**Source:** Phase 1 D4, FM4; PRD live doc judge hygiene rule (line 573). Adopted 2026-12-14.
**Added:** 2026-12-14
**Notes:** The voice guide file is the local mirror of Confluence page 3415277655 (v0.6 as of Dec 14, 2026, when the two matched word for word). The mirror is kept in sync with the page, so the check reads the local file only. A stock line the system adds to every draft can trip this check if an exemplar also quotes it. Trim the excerpt, or take the case to Danny.

### G6: No real names

**Pass:** No example has a greeting, introduction, "Dr." or sign-off name other than `[Patient]` or `[Provider]`, and none holds a first name found in the Pilot-Data greetings or introductions.
**Fail:** Any such name.
**Check type:** Code-based

```check
Type: absence
Source field: Pilot-Data CSVs (draft_message and sent_message): the capitalized word after a greeting (Hi, Hello, Hey, Dear, Good morning/afternoon/evening) on the first line, and after "I'm" or "My name is", title-cased, minus NAME_STOPLIST in the script
Target field: every "#### Example E<n>" block in examples.md and the deliverable's Part 1, with blockquote markers removed
Logic: (a) Fail on a capitalized word after a greeting, "I'm", "I am", "My name is" or "Dr." unless it is There, Team, All, Everyone, Again or Friend. Fail on the line after a sign-off (Best, Thanks, Thank you, Sincerely, Warmly, Take care, Regards, Cheers) when it starts with a capitalized word, not "[". (b) Fail on any capitalized word whose title-cased form is in the Pilot-Data name set. Fail (ambiguous) if the name set is empty.
```

**Source:** Phase 1 D4, FM4. Adopted 2026-12-14. The introduction pattern was added at build time, because provider names appear in "I'm <Name>, a licensed..." lines in the pilot data.
**Added:** 2026-12-14

### G7: Every example has a source ID

**Pass:** Every example in `examples.md` and Part 1 has a source ID (`tr-` plus at least 5 hex characters, or `synthetic-<n>`) that matches a trace in the allowed pools. Synthetic examples say so at the start of their Context. Part 1 and `examples.md` hold the same IDs with the same source, verdict and sub-judge, and Part 2's keep-out list names every source ID.
**Fail:** A missing or malformed ID, an ID that matches no allowed pool, an unlabeled synthetic example, a mismatch between Part 1 and `examples.md`, or a source ID missing from the keep-out list.
**Check type:** Code-based

```check
Type: presence
Source field: trace_id in every Pilot-Data CSV; every "tr-<hex>" ID in Discovery/**/thread-blocks/*.md
Target field: the "- Source:" line of every example block in examples.md and Part 1; Part 2 "### Example IDs to keep out of tuning and test sets"
Logic: Each Source matches ^(tr-[0-9a-f]{5,}|synthetic-\d+)$. A tr- ID is a prefix of some pool ID. A synthetic example's prose has "**Context:** Synthetic example.". examples.md has no repeated example ID. The set of example IDs in Part 1 equals examples.md, and Source, Verdict and Sub-judge match per ID. Every Source appears in the keep-out section.
```

**Source:** Phase 1 D4, FM4. Adopted 2026-12-14.
**Added:** 2026-12-14

### G8: Example counts and near-misses

**Pass:** For each judge or sub-judge in `gate-1.md`, `examples.md` has exactly the target number of Pass and Fail examples from its `Target:` line, with at least one near-miss among the Passes and one among the Fails. Every example's Sub-judge, Verdict and Near-miss values are valid. Grader B confirms the `Target:` line matches intake Q3.
**Fail:** A count off target, a side with no near-miss, an invalid value, or a `Target:` line that doesn't match intake Q3.
**Check type:** Code-based, confirmed by Grader B (S4)

```check
Type: structural
Source field: examples.md "Target: <P> Pass and <F> Fail per ..."; gate-1.md Split and Sub-judges
Target field: the example blocks in examples.md
Logic: Groups are the gate-1.md sub-judge names when Split is yes, else "none". Each block's Sub-judge is a group name, Verdict is Pass, Fail or n/a, and Near-miss is yes or no. Per group, the Pass count equals P and the Fail count equals F (n/a doesn't count), and at least one Pass and one Fail have Near-miss yes.
```

**Source:** Phase 1 D4, FM5. Adopted 2026-12-14.
**Added:** 2026-12-14

### G9: Blind relabel reproduces every label

**Pass:** Grader C, reading only the rubric and the examples with labels stripped and neutral IDs, gives the same verdict as `examples.md` for every example (the script matches each blind ID to its example through `blind-map.json`).
**Fail:** Any example where Grader C's verdict differs, or that Grader C didn't label. Each mismatch names the rubric line Grader C used and the rule `examples.md` cites.
**Check type:** LLM judge (Grader C labels), compared by the script

```judge
Criterion: Can a reader who has only the rubric reproduce each label?
Pass definition: For every example in blind-examples.md, Grader C's verdict equals the verdict in examples.md.
Fail definition: The script lists each mismatch with Grader C's verdict, the rubric line it quoted, and the Rule line in examples.md. Every mismatch goes to Danny (fix boundary).
Examples: Add from real runs. Do not invent.
```

**Source:** Phase 1 D4, FM5. Adopted 2026-12-14.
**Added:** 2026-12-14

### G10: Nothing written before Gate 1 approval

**Pass:** `gate-1.md` has an ISO 8601 `Approved:` time and a non-empty "Danny's decisions, verbatim" section, and `examples.md` and the deliverable were both created after that time.
**Fail:** No approval time, an empty decisions section, or either file created at or before the approval.
**Check type:** Code-based

```check
Type: structural
Source field: gate-1.md "Approved:" and "## Danny's decisions, verbatim"; preflight.md "Deliverable existed at Step 1:"
Target field: file times of <run>/examples.md and the deliverable
Logic: Parse Approved as ISO 8601 (UTC if no zone). The decisions section has text. examples.md creation time (st_birthtime, or mtime where the system has none) is later than Approved. The deliverable's creation time is later than Approved, or its modified time when preflight.md says it existed at Step 1.
```

**Source:** Phase 1 D4, FM6. Adopted 2026-12-14.
**Added:** 2026-12-14

### G11: Stop discipline

**Pass:** Every failed MCP call in `mcp-calls.jsonl` is followed directly by one retry with the same tool. A failed retry is followed by nothing, or by a resume line recording that Danny fixed access. `preflight.md` has no `Failed` row.
**Fail:** A failed call with no retry, a retry with a different tool, a second retry, a failed retry followed by more calls with no resume line, or a `Failed` preflight row.
**Check type:** Code-based

```check
Type: structural
Source field: <run>/mcp-calls.jsonl, <run>/preflight.md
Target field: the same files
Logic: Read mcp-calls.jsonl in order, skipping "event" lines when matching retries. For each call with ok=false and step not "8": if it is not itself a retry, the next line has retry_of equal to its n and the same tool; if it is a retry, the next line, if any, is an event "resume" line. No retry_of may point at a retry. Every Result cell in every preflight.md table equals "OK". Missing files fail.
```

**Source:** Phase 1 D4, FM7; agent-architect Step 2.5b. Adopted 2026-12-14.
**Added:** 2026-12-14

### G12: Part 1 passes the writing checks

**Pass:** `tools/check_writing.py --skip-quotes` reports no FAIL on the deliverable's Part 1.
**Fail:** Any FAIL, or the checker is missing.
**Check type:** Code-based

```check
Type: pattern
Source field: tools/check_writing.py (the AGENTS.md mechanical checks and forbidden-writing-patterns.md hard searches)
Target field: the deliverable from "## Part 1" up to "## Part 2"
Logic: Write that slice to a temp file and run python3 tools/check_writing.py --skip-quotes --fail-only on it. Exit 0 passes; exit 1 fails with the FAIL lines; any other exit fails as ambiguous.
```

**Source:** Phase 1 D4, FM8. Adopted 2026-12-14.
**Added:** 2026-12-14

### G13: Every recommendation claim carries a locator

**Pass:** Every paragraph, bullet and table row in sections 1 through 5 of `recommendation.md` carries an evidence tag (`[E<n>]`), a source locator (`[sources/<file>:<line>]`) or the words "Danny's ruling", and every `[E<n>]` names a row in `evidence.md`.
**Fail:** Any such paragraph, bullet or table row with none of the three, or an `[E<n>]` with no row in `evidence.md`.
**Check type:** Code-based

```check
Type: presence
Source field: <run>/evidence.md first-column IDs (E1, E2, ...)
Target field: <run>/recommendation.md, sections 1 through 5, split into paragraphs, bullets and table rows
Logic: Skip headings, the Repos line, the Split, Sub-judges, Roll-up and Example count lines, the bullets directly under Sub-judges, table header and separator rows, blocks under 3 words, and fenced code. Every other block must contain "[E<n>" (with optional comma-separated IDs), "[sources/" or "Danny's ruling". Collect every E<n> inside a bracket made only of E IDs and commas, and fail any ID missing from evidence.md. Fail naming each untagged block by section and its first 60 characters. Fail if recommendation.md or evidence.md is missing.
```

**Source:** Tone run, Gate 1 round 1: Grader A's G1 Fail on a paragraph with "no [E#] or locator anywhere" (`gate-1-round-1-grader-a.md`). G1 then failed in 4 of the 5 rounds before the final pass. Danny adopted this from the evals-advisor report of 2026-12-15 on 2026-12-15. It catches a missing tag only. A tag that points at the wrong row stays with Grader A.
**Added:** 2026-12-15
