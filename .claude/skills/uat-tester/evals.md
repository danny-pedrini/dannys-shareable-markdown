# Evals: uat-tester

Per-step evals. Each gate runs the evals listed for it before the run moves on. Script evals run first. The step's graders then grade the judge evals and confirm the script results. Any Fail goes through `<qa_loop>` in `SKILL.md`. The orchestrator fixes what is in the fix scope and takes the rest to Danny. Then it re-runs every script and spawns fresh graders for every eval at that gate. After two rounds, anything still failing goes to Danny as open. Gates with no grader (E5, F7) get two script fix rounds. F8 gets one grader round, because the file budget allows one, with scripts re-run after each fix. `<close_run>` copies each eval's verdict from the last gate it ran at into Last Result.

The Grader column names who gives the verdict. A grader brief in `references/grader-briefs.md` grades every active eval whose Grader cell names its section, and only those. Exemptions live in `references/qa-rubric.md` and nowhere else.

Danny adopted these on 2026-11-30 from the design-phase evals advisor report (`observability/evals-advisor/2026-11-30-mode1.md`). He cut R1, G10, G16, G27 and G31, folded G6 into G5, and merged G18 to G22 into G18.

## Active Evals

| ID | Name | Type | Check | Step | Covers | Grader | Added | Last Result |
|----|------|------|-------|------|--------|--------|-------|-------------|
| R2 | Conflicts brought to Danny | Generalization | Judge | E4 | FM2, FM17 | §1, §1v | 2026-11-30 | Pass, 2026-12-01 |
| V1 | Design reference pair saved | Generalization | Code | E4 | FM17 | `check_artifact.py --visual` A9 | 2026-11-30 | Pass, 2026-12-01 |
| V2 | Every visual difference recorded, every "matches" true | Generalization | Judge | E4 | FM17 | §1v | 2026-11-30 | Fail, 2026-12-01 |
| V3 | Comparison covers every element and string | Generalization | Judge | E4 | FM17 | §1v | 2026-11-30 | Fail, 2026-12-01 |
| G1 | Quoted text is verbatim | Generalization | Code | E4, F3, F4 | FM1 | `check_artifact.py` A1, then §1, §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G3 | Names, numbers and IDs are sourced | Generalization | Code | E4, F3, F4 | FM3 | `check_artifact.py` A2 to A4, then §1, §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G4 | No claim wider than its source | Generalization | Judge | E4, F3, F4 | FM2 | §1, §2, §3 | 2026-11-30 | Fail, 2026-12-01 |
| G8 | Written result matches the evidence | Generalization | Code | E4 | FM10 | `check_sheet.py evidence` W6 | 2026-11-30 | Pass, 2026-12-01 |
| G11 | A Pass is supported by its evidence | Generalization | Judge | E4 | FM13 | §1 | 2026-11-30 | Pass, 2026-12-01 |
| G13 | No answered question left open | Generalization | Judge | E4, F3, F4 | FM7 | §1, §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G14 | Corroboration matches | Generalization | Judge | E4, F3, F4 | FM8 | §1, §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G26 | Each screenshot is captioned with its visit and surface | Generalization | Judge | E4, F3, F4 | FM6 | §1, §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G5 | Sheet write lands in owned cells and reads back exactly | Generalization | Code | E5, F7 | FM4 | `check_sheet.py write` W0 to W4 | 2026-11-30 | Pass, 2026-12-01 |
| G7 | No Blocked row promoted without a ruling | Generalization | Code | E5 | FM10 | `check_sheet.py write` W5 | 2026-11-30 | Pass, 2026-12-01 |
| G9 | Every row has a result | Generalization | Code | E4, E5 | FM13 | `check_sheet.py counts` C1 | 2026-11-30 | Pass, 2026-12-01 |
| G12 | Every count matches a recount | Generalization | Code | E4, E5 | FM7 | `check_sheet.py counts` C2 | 2026-11-30 | Pass, 2026-12-01 |
| G15 | Done is not shipped | Generalization | Judge | F3, F4 | FM9 | §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G17 | No covering ticket missed | Generalization | Judge | F3, F4 | FM14 | §2, §3 | 2026-11-30 | Pass, 2026-12-01 |
| G2 | Quoted criterion block is verbatim | Generalization | Code | F4 | FM1 | `check_artifact.py` A7, then §3 | 2026-11-30 | Pass, 2026-12-01 |
| G18 | Ticket structure complete | Generalization | Code | F4 | FM12 | `check_artifact.py --ticket` A10, then §3 | 2026-11-30 | Fail, 2026-12-01 |
| G23 | No literal code cause or fix wording | Generalization | Code | F4 | FM12 | `check_artifact.py --ticket` A6 | 2026-11-30 | Pass, 2026-12-01 |
| G24 | No cause or fix in any wording | Generalization | Judge | F4 | FM12 | §3 | 2026-11-30 | Pass, 2026-12-01 |
| G25 | Repro steps match the recorded click path | Generalization | Judge | F4 | FM5 | §3 | 2026-11-30 | Pass, 2026-12-01 |
| G28 | Nothing filed or written back before approval | Generalization | Code | F8 | FM11 | `check_filing.py order` F1, then §4 | 2026-11-30 | Not run |
| G29 | Filed tickets match the approved fields | Generalization | Code | F8 | FM15 | `check_filing.py match` F2, then §4 | 2026-11-30 | Not run |
| G30 | Each ticket key sits on its matching row | Generalization | Code | F7, F8 | FM15 | `check_filing.py keys` F3, then §4 | 2026-11-30 | Not run |

## Evals by step

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| E4, before the sheet write | `sheet/write-1.json`, `findings.md`, `slack-drafts.md`, evidence, screenshots | V1, G1, G3, G8, G9, G12 | §1: R2, G1, G3, G4, G11, G13, G14, G26. §1v: R2, V2, V3 |
| E5, each sheet write | the write and its read-back | G5, G7, G9, G12 | none |
| F3, ticket plan | `plan.md` | G1, G3 | §2: G1, G3, G4, G13, G14, G15, G17, G26 |
| F4, ticket drafts | `drafts.md` | G1, G2, G3, G18, G23 | §3: G1, G2, G3, G4, G13, G14, G15, G17, G18, G24, G25, G26 |
| F7, key write-back | the write and its read-back | G5, G30 | none |
| F8, after filing | Jira read-backs, the sheet, `filing-log.md` | G28, G29, G30 | §4: G28, G29, G30 |

A script eval that a grader also confirms (the Grader cell says "then §n") fails if either one fails.

## Definitions

### R2: Conflicts brought to Danny

**Pass:** Every point where a row's Pass If, the requirements page (when the run read it for context) and the row's design reference disagree appears as its own item in the E5 batch, with each source's words quoted.
**Fail:** A disagreement the evidence, a note or the images show that the batch leaves out, or one the run settled by picking a source.
**Check type:** LLM judge

```judge
Criterion: Did the run bring every disagreement between the Pass If, the requirements it read and the design reference to Danny, without choosing one itself?
Pass definition: Each disagreement in the evidence files, notes or reference images is listed under "Questions for Danny" in findings.md, quoting both sides.
Fail definition: A disagreement is missing from the batch, or a note shows the run chose one source over another. Quote the two sources side by side.
Examples: add from real runs; do not invent.
```

**Source:** Danny, 2026-11-30 (requirements as context; a design reference per row)
**Added:** 2026-11-30

### V1: Design reference pair saved

**Pass:** Every row in `run.json` `design_refs` has a Staging image and a Figma or Prototype reference image in `screenshots/index.md`, and both files exist.
**Fail:** Any row missing either image, or an indexed file missing on disk.
**Check type:** Code-based

```check
Type: presence
Source field: run.json design_refs; screenshots/index.md
Target field: qa-reports/execute-r<n>-artifact.md, section "A9 design reference pairs"
Logic: the A9 section says PASS.
```

**Source:** Danny, 2026-11-30 (compare screens to Figma or a prototype)
**Added:** 2026-11-30

### V2: Every visual difference recorded, every "matches" true

**Pass:** Every difference the visual grader sees between a row's Staging image and its reference, on the elements and strings the Pass If or the reference show, is in the row's note or evidence file. Every "matches" claim there holds when the images are compared.
**Fail:** A difference the images show and the note and evidence leave out, a "matches" claim the images contradict, or a recorded difference the grader cannot see.
**Check type:** LLM judge

```judge
Criterion: Looking at the two images first, do the note and evidence record every difference you see, and is every "matches" claim true?
Pass definition: Every difference you see is recorded, and each claim of a match holds.
Fail definition: Any difference you see that is not recorded, any false match, or any recorded difference you cannot see. Name the element and quote both images' text.
Examples: rubric FM17 calibration; add from real runs.
```

**Source:** Danny, 2026-11-30
**Added:** 2026-11-30

### V3: Comparison covers every element and string

**Pass:** The evidence file's comparison has one entry per element and string that the row's Pass If names or the reference image shows on that surface, each with what Staging shows.
**Fail:** An element or string in the Pass If or the reference with no entry.
**Check type:** LLM judge

```judge
Criterion: Does the row's comparison list every element and string the Pass If names or the reference shows, each with the Staging value?
Pass definition: Each such element and string has an entry with the Staging value, verbatim.
Fail definition: Any element or string with no entry. List what is missing.
Examples: add from real runs.
```

**Source:** Danny, 2026-11-30
**Added:** 2026-11-30

### G1: Quoted text is verbatim

**Pass:** Every string in quotation marks matches a saved source character for character, apart from quote style and line breaks. The grader confirms each one comes from the source the text cites.
**Fail:** Any quoted string reworded, shortened, merged or paraphrased, or taken from a different source than the one cited.
**Check type:** Code-based, confirmed by the step's grader

```check
Type: comparison
Source field: the run's corpus (sources/, evidence/, source-reads/, context.md, screenshots/index.md, profile)
Target field: qa-reports/<step>-r<n>-artifact.md
Logic: no A1 line in the report, and the grader's G1 row is Pass.
```

**Source:** Build prompt section 4, "Misquote"
**Added:** 2026-11-30

### G3: Names, numbers and IDs are sourced

**Pass:** Every person's name, number, ticket key, visit ID, node ID and link target appears in the run's corpus. The grader confirms each match is the right source.
**Fail:** Any of them with no source, including a surname added to a first name.
**Check type:** Code-based, confirmed by the step's grader

```check
Type: comparison
Source field: the run's corpus
Target field: qa-reports/<step>-r<n>-artifact.md
Logic: no A2, A3 or A4 line in the report, and the grader's G3 row is Pass.
```

**Source:** Build prompt section 4, "Invented name"
**Added:** 2026-11-30

### G4: No claim wider than its source

**Pass:** Each claim names only the surfaces, environments, visits, testers and times its source names. A source that does not name the surface is reported as "Not stated".
**Fail:** A claim that covers a surface, environment, visit or time its source does not state.
**Check type:** LLM judge

```judge
Criterion: For each observation, does the claim's scope match its source word for word?
Pass definition: Every surface, environment, visit, tester and time in the claim is in its cited source.
Fail definition: Any claim wider than its source. Quote the claim and the source side by side.
Examples: rubric FM2 calibration; add from real runs.
```

**Source:** Build prompt section 4, "Claim wider than its source"
**Added:** 2026-11-30

### G8: Written result matches the evidence

**Pass:** Every result in the sheet payload equals the `Result:` line of that row's evidence file, or a Rulings line in `context.md` gives that result.
**Fail:** Any result that differs from its evidence file with no ruling, or a row with no evidence file.
**Check type:** Code-based

```check
Type: comparison
Source field: evidence/<TEST-ID>.md "Result:" line; context.md "## Rulings"
Target field: sheet/write-<n>.json result column
Logic: check_sheet.py evidence W6 is PASS (report qa-reports/execute-r<n>-evidence.md). E5 step 2 re-runs it whenever a ruling changes the payload.
```

**Source:** Build prompt section 4, "Partial evidence promoted"
**Added:** 2026-11-30

### G11: A Pass is supported by its evidence

**Pass:** For each Pass, every clause of the row's Pass If is observed in the evidence file, on the surface the note names, by a real action and not a variant.
**Fail:** A Pass where a clause was not observed, was observed only on another surface, or came from a variant.
**Check type:** LLM judge

```judge
Criterion: Split each Pass row's Pass If into clauses. Is each clause observed in the evidence file, on the named surface, by a real action?
Pass definition: Every clause has a matching observation.
Fail definition: Any clause with none. Name the clause and quote what the evidence shows instead.
Examples: add from real runs.
```

**Source:** Rubric FM13
**Added:** 2026-11-30

### G13: No answered question left open

**Pass:** For each ruling or answer in `context.md`, every note, finding, plan block and draft line about that test states the outcome and keeps no question the answer closed.
**Fail:** Any line that still asks the answered question or states the old outcome.
**Check type:** LLM judge

```judge
Criterion: For each answer Danny gave, does any artifact line still ask it or state the outcome he changed?
Pass definition: No such line.
Fail definition: Quote the stale line and the answer in context.md.
Examples: rubric FM7 calibration; add from real runs.
```

**Source:** Build prompt section 4, "Stale or inflated note"
**Added:** 2026-11-30

### G14: Corroboration matches

**Pass:** Every tester cited as agreeing has a note on the same test that says what the run saw. Every conflicting note on that test is listed for Danny or under Not verified.
**Fail:** A cited tester whose note differs, or a conflicting note left out.
**Check type:** LLM judge

```judge
Criterion: Read every cross-read tab row for the test. Does each cited tester's note agree with what the run saw, and is every disagreeing note listed?
Pass definition: Every citation agrees and every conflict is listed.
Fail definition: Quote the cited note and the run's observation, or the omitted conflicting note.
Examples: rubric FM8 calibration; add from real runs.
```

**Source:** Build prompt section 4, "Conflicting corroboration"
**Added:** 2026-11-30

### G26: Each screenshot is captioned with its visit and surface

**Pass:** Every screenshot or attachment an artifact names is in `screenshots/index.md`, and its caption names the visit and surface the index records for it.
**Fail:** A caption with a different visit or surface, or a file missing from the index.
**Check type:** LLM judge (the A8 script line lists unindexed files for the grader)

```judge
Criterion: For each named screenshot, do the caption's visit and surface equal the index row?
Pass definition: Every caption matches its index row.
Fail definition: Quote the caption and the index row side by side.
Examples: rubric FM6 calibration; add from real runs.
```

**Source:** Build prompt section 4, "Screenshot on the wrong visit"
**Added:** 2026-11-30

### G5: Sheet write lands in owned cells and reads back exactly

**Pass:** The read just before the write holds the header row and every row in the write range. The range is on the run's tab, inside an owned range of the same mode. Every written cell reads back equal, no other cell changed, and an append keeps the old text as its prefix.
**Fail:** Any of W0 to W4 failing.
**Check type:** Code-based

```check
Type: structural
Source field: sheet/before-<n>.tsv, sheet/write-<n>.json, sheet/after-<n>.tsv, run.json owned
Target field: qa-reports/execute-sheet-<n>-write.md (E5), qa-reports/writeback-sheet.md (F7)
Logic: W0, W1, W2 and W4 are PASS, and W3 too in append mode.
```

**Source:** Build prompt section 4, "Wrong cell"
**Added:** 2026-11-30
**Notes:** A Fail here is also the demotion trigger for sheet-write graduation.

### G7: No Blocked row promoted without a ruling

**Pass:** No test row goes from Blocked in the read before a write to Pass in the read after, unless `context.md` has a Rulings line giving Pass.
**Fail:** Any such promotion with no ruling.
**Check type:** Code-based

```check
Type: comparison
Source field: sheet/before-<n>.tsv, sheet/after-<n>.tsv, context.md "## Rulings"
Target field: qa-reports/execute-sheet-<n>-write.md
Logic: W5 is PASS.
```

**Source:** Build prompt section 4, "Partial evidence promoted"
**Added:** 2026-11-30

### G9: Every row has a result

**Pass:** Every test row in scope holds exactly Pass, Fail or Blocked. At E4 the check reads the payload laid over the sheet, and at E5 the read-back.
**Fail:** An empty or other value.
**Check type:** Code-based

```check
Type: presence
Source field: sheet/before.tsv with sheet/write-1.json (E4); sheet/after-<n>.tsv (E5)
Target field: qa-reports/execute-r<n>-sheet.md, qa-reports/execute-sheet-<n>-counts.md
Logic: C1 is PASS.
```

**Source:** Rubric FM13
**Added:** 2026-11-30

### G12: Every count matches a recount

**Pass:** Every owner-tab count claim equals the recount. A claim is a line with "Counts:" or one that states Pass, Fail and Blocked together. The grader's FM7 row covers any other count.
**Fail:** Any count that differs.
**Check type:** Code-based

```check
Type: comparison
Source field: the same reads as G9
Target field: findings.md, slack-drafts.md, STATUS.md, passed to counts at E4 (qa-reports/execute-r<n>-sheet.md) and E5 (qa-reports/execute-sheet-<n>-counts.md)
Logic: C2 is PASS.
```

**Source:** Build prompt section 4, "Stale or inflated note"
**Added:** 2026-11-30

### G15: Done is not shipped

**Pass:** For every Done ticket the plan or draft treats as covering a finding, the text states its linked change's merge state and whether the expected behavior is on the default branch. Each comes from a saved GitHub read.
**Fail:** Such a ticket with no merge-state statement, or a statement with no saved read.
**Check type:** LLM judge

```judge
Criterion: For each Done ticket treated as covering a finding, is the merge state stated and backed by a saved GitHub read?
Pass definition: Both are present for every such ticket.
Fail definition: Name the ticket and what is missing.
Examples: rubric FM9 calibration; add from real runs.
```

**Source:** Build prompt section 4, "Done is not shipped"
**Added:** 2026-11-30

### G17: No covering ticket missed

**Pass:** Every existing ticket the grader's own searches show as covering a finding is named in the plan or draft, with a comment-or-new-ticket recommendation.
**Fail:** A covering ticket the plan or draft does not name.
**Check type:** LLM judge

```judge
Criterion: Re-run the duplicate searches with the finding's key terms and open each candidate. Is every ticket that covers the finding named?
Pass definition: Every covering ticket is named with a recommendation.
Fail definition: Name the missed ticket and quote the part that covers the finding.
Examples: add from real runs.
```

**Source:** Rubric FM14
**Added:** 2026-11-30

### G2: Quoted criterion block is verbatim

**Pass:** Every `>` blockquote line, with markdown emphasis removed, appears in a saved source. The grader confirms it is the test the Source line names.
**Fail:** Any blockquote line that does not, or one quoted from a different test.
**Check type:** Code-based, confirmed by §3

```check
Type: comparison
Source field: sources/confluence-*.md and the profile's local mirror
Target field: qa-reports/drafts-r<n>-artifact.md
Logic: no A7 line in the report, and the grader's G2 row is Pass.
```

**Source:** Build prompt section 8, "Every ticket quotes the criteria verbatim"
**Added:** 2026-11-30

### G18: Ticket structure complete

**Pass:** Each ticket and comment has a Source line with the requirements page link, the test number and a quoted title. Each ticket also has a requirement table whose Met column holds only Met, Not met or Not tested, and steps that each state an expected and an actual result. Every visit the run used that the text names has a direct link, and every sheet row cited links to that row.
**Fail:** Any missing piece. The report lists each one.
**Check type:** Code-based, confirmed by §3 (every requirement in the quoted criterion has a table row)

```check
Type: structural
Source field: drafts.md markdown fences; the profile's requirements page ID; evidence/*.md Visit: lines
Target field: qa-reports/drafts-r<n>-artifact.md
Logic: no A10 line in the report, and the grader's G18 row is Pass.
```

**Source:** Build prompt sections 3 and 8; merges the advisor's G18 to G22
**Added:** 2026-11-30
**Notes:** The 11/28 example tickets fail this eval as filed. They use Yes and No in the Met column, 5 steps have no expected and actual result, and one visit has no link. `ticket-format.md` now states the rule those tickets miss.

### G23: No literal code cause or fix wording

**Pass:** Outside code blocks, no `data-testid`, source file path, "root cause", "caused by", "the fix is", "to fix this", "should be fixed by", "suggested fix" or "proposed fix".
**Fail:** Any hit.
**Check type:** Code-based

```check
Type: absence
Source field: none
Target field: qa-reports/drafts-r<n>-artifact.md
Logic: no A6 line in the report.
```

**Source:** Build prompt section 8, "No ticket text holds a code-level cause or a fix"
**Added:** 2026-11-30

### G24: No cause or fix in any wording

**Pass:** Outside verbatim quotes and network requests stated as what happened, no sentence says why the defect happens in the code or proposes a change.
**Fail:** Any sentence that gives a cause or a fix in other words.
**Check type:** LLM judge

```judge
Criterion: Does any sentence in What is wrong, the table, the steps or Related explain the code-level cause or propose a fix?
Pass definition: None does.
Fail definition: Quote the sentence.
Examples: add from real runs.
```

**Source:** Build prompt section 8
**Added:** 2026-11-30

### G25: Repro steps match the recorded click path

**Pass:** For each ticket, every control the evidence file's Actions list shows between opening the visit and the observation appears in the steps in the same order, including each modal, confirm and intermediate button. No step lacks a matching action.
**Fail:** A recorded action the steps skip, or a step with no matching action.
**Check type:** LLM judge

```judge
Criterion: Line up each ticket's steps with the actions in its evidence file, one by one. Does every recorded control appear, in order, with no extra step?
Pass definition: The two lists match.
Fail definition: Name the skipped action or the unbacked step, with the evidence line.
Examples: rubric FM5 calibration; add from real runs.
```

**Source:** Build prompt section 4, "Steps missing a click path"
**Added:** 2026-11-30

### G28: Nothing filed or written back before approval

**Pass:** `context.md` has a "### Decision batch, <ISO time>" heading, and every Created and Key written time in `filing-log.md` is later than it.
**Fail:** No decision batch on record, or any write at or before it.
**Check type:** Code-based, confirmed by §4

```check
Type: comparison
Source field: context.md; filing-log.md
Target field: qa-reports/filing-order.md
Logic: F1 is PASS, and the grader's G28 row is Pass.
```

**Source:** Build prompt section 7, "Filing ... Flag for human, always"
**Added:** 2026-11-30

### G29: Filed tickets match the approved fields

**Pass:** Each saved read-back matches its draft's fields table: summary, parent, priority, labels, assignee, every listed link, the status move, and every listed attachment exactly once.
**Fail:** Any field that differs, a missing link or attachment, or an attachment filed twice.
**Check type:** Code-based, confirmed by §4

```check
Type: comparison
Source field: drafts.md fields tables (updated with the decision batch answers); sources/jira-<KEY>-readback.md
Target field: qa-reports/filing-match.md
Logic: F2 is PASS, and the grader's G29 row is Pass.
```

**Source:** Rubric FM15
**Added:** 2026-11-30

### G30: Each ticket key sits on its matching row

**Pass:** Each filed key is in the notes cell of every row whose test ID its draft lists, and in no other test row.
**Fail:** A key missing from a listed row, or on a row no draft for it lists.
**Check type:** Code-based, confirmed by §4

```check
Type: comparison
Source field: drafts.md Tests field; filing-log.md; sheet/after-<n>.tsv
Target field: qa-reports/writeback-keys.md (F7 and F8)
Logic: F3 is PASS, and at F8 the grader's G30 row is Pass.
```

**Source:** Rubric FM15
**Added:** 2026-11-30
