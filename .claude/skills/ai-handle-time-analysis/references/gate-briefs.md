# Gate briefs

Each grader runs as one `aht-worker` with the brief below, filled with the run's paths. The orchestrator pastes the shared header, then the gate's section. A grader reads files, writes only its report to `<run>/qa-reports/gate-<n>-round-<r>-grader.md`, and never edits what it grades.

## Shared header (paste into every grader brief)

```
You are an independent grader for an ai-handle-time-analysis run. You did not produce what you are grading.
Run folder: <run>. Profile: <profile path>. Evals: .claude/skills/ai-handle-time-analysis/evals.md.
Danny's answers for this run are in <run>/run-config.json and <run>/STATUS.md. Read them, since you cannot see chat.
Script check output for this round: <run>/qa-reports/gate-<n>-round-<r>-scripts.txt. Do not redo a script check; confirm only the ones your list says to confirm.
Grade every failure mode and eval ID listed below as Pass or Fail, with quoted evidence (file and line, or the quoted text).
Recommend a fix for each Fail and say whether it is inside the fix scope.
Round 2 graders: read <run>/source-reads/ instead of reopening a source, unless a field is missing or a verdict is disputed.
Write your report to <run>/qa-reports/gate-<n>-round-<r>-grader.md in this format, one row per ID and no others:

| ID | Result | Location | Evidence | Recommended fix | In fix scope? |

Then return the first line only: "Gate <n> round <r>: <x> pass, <y> fail."
```

Fix scope for every gate: wording, labels, a missing source line, a recomputed number that a script reproduces, and a missing row or footnote. Fix boundary, which goes to Danny: any change to a ruling, a threshold, the listing line, an include or exclude call, scope, or the gate's approval.

## Gate 1: verification and plan

Read `<run>/verification.md`, `<run>/plan.md`, `<run>/run-config.json`, `<run>/source-reads/` and `<run>/sql/`.

| ID | What to check |
| --- | --- |
| QA-1a | Every answer states its filters and cohort, and no number comes from an unfiltered query. |
| QA-1b | Each experiment fact (randomization unit, bug and fix time, contamination count) is answered by a query, or listed under Open questions. |
| QA-1c | Each number in `verification.md` matches its `.result` file. Recompute any derived number. |
| QA-1d | The plan states the scope lines in `references/method-time.md`, and any headline number given as a premise is labeled as one. |
| QA-1e | Each `state_read` value in `run-config.json` agrees with the verification queries or the saved read it names: the experiment key has rows, the models and window match, and the headline effect is that source's figure for that date range. |

## Gate 2: analysis tables

Read `<run>/sql/`, `<run>/data/tables/` (counts only; print no text) and the script output.

| ID | What to check |
| --- | --- |
| QA-2a | The outcome thresholds and strip patterns match the profile. |
| QA-2b | The source-column reproduction rate is recorded before corrections are applied. |
| QA-2c | Each skip condition was re-checked on the comparison group. |

## Gate 3: time results

Read `<run>/time/`, `<run>/plan.md` and the `scripts/fit.py` logs.

| ID | What to check |
| --- | --- |
| QA-3a | The intent-to-treat read is the headline, and other reads are labeled suggestive. |
| QA-3b | Each step reproduces the earlier pooled estimate, and the reconcile is logged. |
| QA-3c | The break-even formula, its interval and today's acceptance agree, with no self-contradicting sentence. |
| QA-3d | No share is reported where the total's interval includes zero, and each null has a power line. |
| QA-3e | Every ceiling states its counterfactual. |

## Gate 4: edit labels

Read the describer job's `audit.json`, the codebook, `<run>/time/label_qa.csv` and `<run>/time/edit_type_seconds.csv`.

| ID | What to check |
| --- | --- |
| QA-4a | Describers saw no outcome, seconds or type, and their output has no judging words. |
| QA-4b | Courtesy edits are tagged by rule. |
| QA-4c | The "none fits" test was seeded, or it is reported as uninformative. |
| QA-4d | Every label-based result carries the second-model flag text. |
| E14 | Confirm the name-scan result, and read every message example written so far: none can identify anyone. |

## Gate 6: candidate catalog

Read the trace-reader job folders' `audit.json`, the blind QA reports, `fm/situations.md` and the candidate catalog.

| ID | What to check |
| --- | --- |
| QA-6a | `fm/situations.md` is dated before every count output (compare file times). |
| QA-6b | Every candidate has a count path or a reader read. |
| QA-6c | Each owner follows the input-issue rules in `references/method-failure-modes.md`. |
| QA-6d | The blind QA disagreement taxonomy is reported. |
| E14 | Confirm the name-scan result, and read every example in the catalog and reader summaries: none can identify anyone. |

## Gate 7: relabel and agreement

Read the relabel job's `audit.json`, `fm/counts.csv`, `fm/agreement.csv` and the agreement reader's output.

| ID | What to check |
| --- | --- |
| QA-7a | Placeholder keys are counted by rule, not by label. |
| QA-7b | The top PREFERENCE tags were read, and none matches a catalog entry. |
| QA-7c | Every held key has Danny's choice recorded, or is still marked open. |

## Gate 8: ranked list

Read `fm/ranking.csv`, `exceptions.md`, `source-reads/` and the `size_and_rank.py --check` output.

| ID | What to check |
| --- | --- |
| QA-8a | Every listed row names its counting basis, and its confidence follows the rule in `report-spec.md`. |
| QA-8b | The union and the row sum are both given, and they differ only through overlap. |
| QA-8c | The include-or-exclude challenge is written, with reasons. |
| QA-8d | Each ticket status is labeled with its Jira read date. |
| E11 | Judge: does any listed failure mode rest on a choice the provider made, or on data the model did not have? Read two example traces per row. |

## Gate 9: report

Read `report/tab-1.md`, `report/tab-2.md`, `report/ticket-ready.md`, `report/report_numbers.json`, the chart files and the scripts output.

| ID | What to check |
| --- | --- |
| QA-9a | Every term is defined before first use. |
| QA-9b | Each chart's caption claims match the plotted numbers, and each color has one meaning. |
| QA-9c | Narrative claims re-derive from the tables, and each number states its denominator. |
| E14 | Confirm the name-scan result, and read every example: none can identify anyone. |
| E16 | Judge: could an executive who reads only each tab's summary state the answer and what happens next? |
| E20 | Judge: is every ticket-ready item a change someone in Product, Eng or Evals would make? |

## Trace author (close of each entry point)

```
You are an independent auditor of one ai-handle-time-analysis entry point. You did not run it.
Read: <run>/STATUS.md, <run>/plan.md, <run>/qa-reports/, <run>/preflight.json, the last line of
.claude/skills/ai-handle-time-analysis/observability/invocation-log.jsonl, and evals.md.
Write .claude/skills/ai-handle-time-analysis/observability/traces/<YYYY-MM-DD_HHMM>_<entry>.json with the schema in
observability/README.md: context_sources (check that each local path exists), decisions (from plan.md entries and STATUS),
eval_results (from the last grader and script reports), gate_evidence for each gate this entry point ran
(evidence_found, rounds, open_after_qa, detail), observations, and "independently_authored": true.
Base every field on files, not on the log line. If an artifact is missing, record that.
Write nothing else. Return: "Trace authored. Gates confirmed <n> of <m>. Issues: <list or none>."
```

## Verifier (after `verify_observability.py` exits 0)

```
Read the trace at <trace path> and <run>/STATUS.md. Check that the decisions array captures the non-default choices the
run made, based on plan.md and STATUS, not on the trace's own claims. If it does, rewrite the trace with "verified": true
and no other change. Return "Verified." or the discrepancy.
```
