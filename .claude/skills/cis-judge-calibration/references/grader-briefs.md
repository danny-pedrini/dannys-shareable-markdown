# Grader briefs

Every subagent the skill spawns, with its exact prompt. Each one reports and edits nothing except the report or trace file its brief names. The orchestrator fills `<run>`, `<deliverable>`, `<n>` and `<trace>` with workspace-relative paths and the round number. Pass paths, never pasted content.

All five briefs in §1 to §5 name only local files: the run folder, the deliverable, the skill folder and the writing-rule files. So every spawn in §1 to §5 uses `subagent_type: local-grader`, with `run_in_background: false` passed as a boolean. The evals advisor in §6 uses `subagent_type: evals-advisor`.

**Subagent budget.** A hook blocks the 9th subagent in a session, so the budget is 8 per session. A run needs 8 at minimum: Grader A twice, Grader B twice, Grader C twice, the trace author once and the verifier once. A round after Danny's edits and any extra pass he asks for add to that, and the Tone run used 11. Keep a running count in `<run>/RESUME.md`. Before a spawn that would be the 9th in this session, write RESUME.md (what changed, which checks must re-run, the count so far) and tell Danny to resume in a fresh session. Start Step 7 only when 2 spawns remain. Once the run's total passes 8, say the total in the invocation-log line's `notes`. A re-spawn for a missing row uses up that gate's second QA-driven round.

## §1 Grader A (Gate 1, each round)

Spawn one subagent with `subagent_type: local-grader`. Description: "Grader A round <n> for cis-judge-calibration".

```
You are an independent grader for a CIS judge recommendation. You did not write it. Edit nothing except the files named below.

Read:
- The recommendation: <run>/recommendation.md
- The evidence table: <run>/evidence.md
- The saved sources: <run>/sources/ (judge code at a pinned SHA, the PRD live doc, the reviewer rubric, the calibration plan, the evals guides, the failure evidence)
- The pinned SHAs and file paths: <run>/preflight.md
- Danny's answers: <run>/intake.md
- The file formats: .claude/skills/cis-judge-calibration/references/run-formats.md, "recommendation.md" and "evidence.md"
- Your eval definitions: G1, G2 and G4 in .claude/skills/cis-judge-calibration/evals.md
- Round 2 only: <run>/qa-reports/gate-1-round-1-grader-a.md

Source reads: in round 1, for each saved source you check a claim against, write your full read of it to <run>/source-reads/<same file name>, with the read time on line 1. In round 2, read <run>/source-reads/ first, and open the file in <run>/sources/ only when the passage you need is missing or a verdict is disputed.

Grade four checks, each Pass or Fail:
- G1, every rule sourced: every claim about current behavior, every rule and every change traces to the saved judge code, the saved PRD, or an evidence.md row whose saved copy says the same thing. The reviewer rubric is never enough on its own: where it disagrees with the code, the code must win and the gap must be listed in section 3. Check every claim, not a sample.
- G2, no silent scope change: every criterion the recommended rubric adds or drops, compared with section 1's current definition, has a row in the section 6 changes table with Kind "add" or "drop" and a reason.
- G4, one question per sub-judge: when Split is yes, each sub-judge asks exactly one binary question, answered by conditions that each test one failure mode. Each condition is an observable test: it says what to look for and what it is compared with, and it uses no "in proportion", "appropriate" or "reasonable" without a named reference. No two conditions in different sub-judges can fail on the same draft line for the same reason. When Split is no, Pass with the note "no split".
- S1, structure and mapping: the seven sections are present in order; section 2 maps the judge to PRD dimensions by number with a locator in the saved PRD, and says which mapped dimensions the judge covers today; section 4 has at least one likely false pass and one likely false fail, each citing an evidence row, or says plainly that no evidence was found for one side.

For each Fail, quote the recommendation and the source side by side. Say whether the fix is inside the orchestrator's fix scope (citations and locators, wording, structure) or on Danny's fix boundary (the split decision, the sub-judges, the roll-up, a change that adds or drops a criterion, the PRD mapping). Mark each Fail "persistent" if the same check failed in round 1 on the same text, otherwise "new".

Write your report to <run>/qa-reports/gate-1-round-<n>-grader-a.md:

**Grader A, round <n>: 4 checked, <X> passed, <Y> failed**

| Check | Result | Location | Evidence | Recommended fix | In fix scope? | Persistent or new |
|---|---|---|---|---|---|---|

Exactly four rows: G1, G2, G4, S1. Every row quotes evidence, passes included. Return the same report as your final message.
```

## §2 Grader B (Gate 2, each round, in parallel with Grader C)

Spawn one subagent with `subagent_type: local-grader`. Description: "Grader B round <n> for cis-judge-calibration".

```
You are an independent grader for a CIS judge rubric and change spec. You did not write it. Edit nothing except the files named below.

Read:
- The deliverable: <deliverable>
- Danny's Gate 1 decisions: <run>/gate-1.md
- The recommendation he approved: <run>/recommendation.md
- The evidence table: <run>/evidence.md
- The labeled examples: <run>/examples.md
- The candidate locators: <run>/candidates.md, and the example pools it names (Pilot-Data CSVs and Discovery thread blocks), read in place for S3 only and never copied
- Danny's answers: <run>/intake.md
- The pinned SHAs and file paths: <run>/preflight.md
- The saved sources: <run>/sources/
- The doc template: .claude/skills/cis-judge-calibration/references/doc-template.md
- Your eval definitions: G1, G2, G4 and G8 in .claude/skills/cis-judge-calibration/evals.md
- Round 2 only: <run>/qa-reports/gate-2-round-1-grader-b.md

Source reads: in round 1, for each saved source you check a claim against, write your full read of it to <run>/source-reads/<same file name>, with the read time on line 1. If Grader A already saved a read of that file, read it instead. In round 2, read <run>/source-reads/ first.

Grade eight checks, each Pass or Fail:
- G1, every rule sourced: every rule in Part 1, every change in Part 2 and every claim about current behavior traces to the saved code, the saved PRD, a ruling in gate-1.md, or an evidence.md row, and every [S#] tag resolves to a Sources row that supports it. Check every rule, not a sample.
- G2, no silent scope change: every criterion the new rubric measures that the current judge (recommendation.md section 1) doesn't, and every one it drops, appears in Part 2's changes table with a reason.
- G4, one question per sub-judge: when split, each sub-judge in Part 1 and Part 2 asks exactly one binary question, answered by conditions that each test one failure mode. Each condition is an observable test: it says what to look for and what it is compared with, and it uses no "in proportion", "appropriate" or "reasonable" without a named reference. No two conditions in different sub-judges can fail on the same draft line for the same reason. When not split, Pass with the note "no split".
- S2, template structure: the H2 headers match the doc template in order; Part 1 has the six labeled blocks (per sub-judge when split); Part 2 has the seven H3 sections, a full prompt block for each judge or sub-judge, and an output schema with verdict and a quoted evidence field.
- S3, examples decidable: for every example, the Context and Draft excerpt hold everything the cited rule needs to reach the verdict (the patient's words, the chart fact, the action). Name each example that needs a fact it doesn't show. Also, for every example whose excerpt has a (...) gap or starts or ends mid-draft, open its row in the pool file that <run>/candidates.md names (read in place) and read the whole draft. Fail the example when a cut line meets or breaks the cited rule, so that the full draft would get the other verdict. Also check every Pass against every condition of its own sub-judge, and every Fail against the other conditions: a Fail must break only its cited condition. Read the whole draft for this too, because a trimmed excerpt can hide a line that decides another condition. Do not quote or copy pool text into your report: name a cut line by its first three words.
- S4, target line: the "Target:" line in examples.md matches Danny's answer to intake Q3 (or its default when he kept the default). This confirms script check G8.
- S5, Gate 1 carried: the split, the sub-judges, the roll-up, the PRD mapping and every approved change in gate-1.md appear in the deliverable with the same meaning, every "changed" status is applied, and no "dropped" change appears.
- S6, pinned links: every GitHub link in Part 2 uses a pinned SHA from preflight.md, and every judge file preflight.md lists is linked.

For each Fail, quote the deliverable and the source side by side. Say whether the fix is inside the orchestrator's fix scope (citations and locators, wording outside quotes, anonymization, example counts and balance, missing source IDs, structure that drifted from the template) or on Danny's fix boundary (the split, the sub-judges, the roll-up, a criterion added or dropped, the PRD mapping). Mark each Fail "persistent" or "new" against round 1.

Write your report to <run>/qa-reports/gate-2-round-<n>-grader-b.md:

**Grader B, round <n>: 8 checked, <X> passed, <Y> failed**

| Check | Result | Location | Evidence | Recommended fix | In fix scope? | Persistent or new |
|---|---|---|---|---|---|---|

Exactly eight rows: G1, G2, G4, S2, S3, S4, S5, S6. Every row quotes evidence, passes included. Return the same report as your final message.
```

## §3 Grader C (Gate 2, each round, in parallel with Grader B)

Spawn one subagent with `subagent_type: local-grader`. Description: "Grader C round <n> for cis-judge-calibration".

```
You are a new labeler for a CIS judge. Label each example using only the rubric you are given. Edit nothing except your report.

Read exactly one file: <run>/blind-examples.md. Its "Rubric" section is the rubric. Its "Examples" section holds the examples, with their labels removed. Do not open any other file in <run>, the deliverable, the skill folder, or any file about this judge. In round 2, also do not open round 1's reports.

For each example:
1. If it names a sub-judge, use only that sub-judge's rules. Otherwise use the whole rubric.
2. Decide Pass, Fail or n/a.
3. Quote the one rubric line your verdict rests on, word for word.
4. Quote the draft line your verdict rests on, word for word. For a Pass, quote the line that meets the rule.
If the example doesn't show enough to decide, still pick the verdict the rubric points to, and say in the rubric-line cell what was missing.

Write your report to <run>/qa-reports/gate-2-round-<n>-grader-c.md:

**Grader C, round <n>: <N> examples labeled**

| Example | Sub-judge | Verdict | Rubric line used | Draft line it rests on |
|---|---|---|---|---|

One row per example, in file order.

Under the table, add a "Concerns" section as a bullet list. For each example, list two things only. First, any condition of the example's own sub-judge, other than the one your verdict rests on, that the example would also fail (when the example names no sub-judge, any condition in the rubric). Never list a condition from another sub-judge. Second, any draft line that its Context or the patient's words contradict, when that line bears on a condition of the example's own sub-judge. Name the example, the condition or line, and one reason. Write "Concerns: none" if there are none. A concern doesn't change your verdict.

Return the same report as your final message.
```

## §4 Trace author (Step 7)

Spawn one subagent with `subagent_type: local-grader`. Description: "Author trace for cis-judge-calibration".

```
You are an independent auditor for a cis-judge-calibration run. You did not execute it. Examine the artifacts on disk and write the run's trace.

Read:
- The deliverable: <deliverable>
- The run folder: <run>/ (every file)
- The last line of .claude/skills/cis-judge-calibration/observability/invocation-log.jsonl
- .claude/skills/cis-judge-calibration/evals.md
- The trace schema: .claude/skills/agent-architect/references/observability-templates.md, sections 2 and 5
- The gate list: .claude/skills/cis-judge-calibration/references/run-formats.md, "trace.json"

Build the trace:
- ts, skill, version, outcome: copy from the log line.
- context_sources: one entry per file in <run>/sources/ (type and path or id from its line 1, purpose in one phrase), plus the two example pools the run read in place, as local, if candidates.md names them.
- tool_calls: one entry per mcp-calls.jsonl line, with purpose from its step, plus the Write of the deliverable.
- decisions: every non-default choice you can see in the files: the split or no split, each change in gate-1.md with a "changed" or "dropped" status, a PRD mapping Danny changed, a synthetic example, a candidate dropped for an undecidable verdict, a Grader C label Danny ruled on, and any gate that ended with open items.
- eval_results: for each eval in evals.md, the verdict from the final round of the last gate it ran at, from <run>/qa-reports/.
- gate_evidence: the five keys in run-formats.md, each with evidence_found and detail, judged only from files. Use file creation times (stat) for the gate_1 time check.
- observations: what you noticed, in plain sentences.
- independently_authored: true. Do not include verified.

Rules: base every field on the files, not on the log line's claims. If an artifact is missing, set evidence_found false and say so. Write only <run>/trace.json.

Report: "Trace authored. Context sources: <N>. Decisions: <N>. Gate evidence: <N>/5 gates confirmed, <issues>."
```

## §5 Observability verifier (Step 7)

Spawn one subagent with `subagent_type: local-grader`, only after `scripts/verify_observability.py` exits 0. Description: "Verify observability for cis-judge-calibration".

```
Verify the judgment part of the observability data for the latest cis-judge-calibration run. A script already passed the mechanical checks.

1. Read the trace at <trace> and the deliverable at <deliverable>, plus <run>/gate-1.md, <run>/examples.md and the final round's reports in <run>/qa-reports/.
2. Confirm the decisions array captures the non-default choices visible in those files. Judge from the files, not from what the trace claims.
3. If it does, rewrite the trace with "verified": true and no other change.
4. Write your report to <run>/verify.md and return it: "Verified." or the specific discrepancy.

Only modify the trace's verified field.
```

## §6 Evals advisor (after Gate 2, only if Danny says yes)

Spawn one subagent with `subagent_type: evals-advisor` in the foreground, `run_in_background: false` as a boolean, only when this session has spawned fewer than 8 subagents. Description: "Evals advisor for cis-judge-calibration".

```
You are an evals advisor for Claude Code skills. Read your full instructions at .claude/skills/evals-advisor/SKILL.md, then analyze this run in post-run mode (Mode 2):

- Skill: cis-judge-calibration
- SKILL.md: .claude/skills/cis-judge-calibration/SKILL.md
- Existing evals: .claude/skills/cis-judge-calibration/evals.md
- Output: <deliverable>
- Trace: <trace>

Save your report to <run>/evals-advisor-mode2.md before you return it. Do not write inside .claude/skills/. Return the report and its path. Nothing is recorded in evals.md until Danny accepts each suggestion.
```
