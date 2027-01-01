# Evals: ai-handle-time-analysis

Evals run per step: each gate runs its evals before the run moves on (`SKILL.md`, `<qa_loop>`). E1 to E20 came from the design-time evals-advisor report of Dec 30, 2026 (`observability/evals-advisor/2026-12-30-mode1.md`), and Danny adopted all of them that day. E21 to E23 were added the same day, after the first run's setup offered a month-old figure as current, met an experiment key with no rows and found a window 10 times the size the method could read.

## Active Evals

| ID | Name | Type | Check | Step | Grader | Added | Last Result |
|----|------|------|-------|------|--------|-------|-------------|
| E1 | Preflight: every source answers | Generalization | Code | Gate 0 | `gate_checks.py preflight` | 2026-12-30 | Pass, 2026-12-30 |
| E2 | Verification: every answer has a saved query | Generalization | Code | Gate 1 | `gate_checks.py sql-saved` | 2026-12-30 | Pass, 2026-12-30 |
| E3 | Tables: row counts match the count query | Generalization | Code | Gate 2 | `gate_checks.py tables` | 2026-12-30 | Pass, 2026-12-30 |
| E4 | Tables: the outcome is computed after stripping | Generalization | Code | Gate 2 | `gate_checks.py tables` | 2026-12-30 | Pass, 2026-12-30 |
| E5 | Time: each outcome is compared with the same provider's Control sends | Generalization | Code | Gate 3 | `gate_checks.py time` | 2026-12-30 | Pass, 2026-12-30 |
| E6 | Reader jobs: every input has exactly one output before a merge | Generalization | Code | Gate 4, Gate 6, Gate 7 | `reader_job.py audit`, then `reader_job.py merge` | 2026-12-30 | Pass, 2026-12-31 |
| E7 | Edit labels: label QA under the profile thresholds | Generalization | Code | Gate 4 | `gate_checks.py labels` | 2026-12-30 | Pass, 2026-12-30 |
| E8 | Counts: no count comes from wording alone | Generalization | Code | Gate 7 | `reader_job.py audit --sources` | 2026-12-30 | Pass, 2026-12-31 |
| E9 | Agreement: every listed key passed or is held | Generalization | Code | Gate 7 | `gate_checks.py agreement` | 2026-12-30 | Pass, 2026-12-31 |
| E10 | Ranking: the listing line is applied by the right rule | Generalization | Code | Gate 8 | `size_and_rank.py --check` | 2026-12-30 | Pass, 2026-12-31 |
| E11 | Ranking: input issues are not called model failures | Generalization | Judge | Gate 8 | Gate 8 brief | 2026-12-30 | Fail, 2026-12-31 |
| E12 | Seconds: counted and ceiling are kept apart | Generalization | Code | Gate 8, Gate 9 | `size_and_rank.py --check`, then `gate_checks.py report` | 2026-12-30 | Pass, 2026-12-31 |
| E13 | Report: every number comes from the numbers file | Generalization | Code | Gate 9 | `gate_checks.py report` | 2026-12-30 | Pass, 2026-12-31 |
| E14 | Report and repo: no patient text | Generalization | Code | Gate 4, Gate 6, Gate 9 | `gate_checks.py labels`, `names` or `report`, then the gate's brief | 2026-12-30 | Pass, 2026-12-31 |
| E15 | Report: the ranking matches the approved list | Generalization | Code | Gate 9 | `gate_checks.py report` | 2026-12-30 | Pass, 2026-12-31 |
| E16 | Report: the summary leads with the answer | Generalization | Judge | Gate 9 | Gate 9 brief | 2026-12-30 | Pass, 2026-12-31 |
| E17 | Report: no session artifacts or repo paths | Generalization | Code | Gate 9 | `gate_checks.py report` | 2026-12-30 | Fail, 2026-12-31 |
| E18 | Report: the writing check passes | Generalization | Code | Gate 9 | `tools/check_writing.py` | 2026-12-30 | Pass, 2026-12-31 |
| E19 | Run: no ticket filed | Generalization | Code | Gate 9 | `gate_checks.py report --tool-log` | 2026-12-30 | Pass, 2026-12-31 |
| E20 | Ticket-ready list: no Care Ops process items | Generalization | Judge | Gate 9 | Gate 9 brief | 2026-12-30 | Pass, 2026-12-31 |
| E21 | Setup: current state is read, not recalled | Generalization | Code | Gate 1 | `gate_checks.py sql-saved` | 2026-12-30 | Pass, 2026-12-30 |
| E22 | Setup: both arms have rows in the run window | Generalization | Code | Gate 1 | `gate_checks.py sql-saved` | 2026-12-30 | Pass, 2026-12-30 |
| E23 | Sample: drawn at the recorded rate, and sizing uses its count | Generalization | Code | Gate 2, Gate 8 | `gate_checks.py tables`, then `size_and_rank.py` | 2026-12-30 | Pass, 2026-12-31 |

## Evals by step

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| Gate 0 | Profile fields, preflight read tests, gitignore | E1 | none |
| Gate 1 | `verification.md`, `plan.md`, `sql/`, `run-config.json` | E2, E21, E22 | Gate 1 brief: no judge evals |
| Gate 2 | Analysis tables | E3, E4, E23 | Gate 2 brief: no judge evals |
| Gate 3 | Time results | E5 | Gate 3 brief: no judge evals |
| Gate 4 | Edit labels and codebook | E6, E7, E14 | Gate 4 brief: E14 (confirms) |
| Gate 5 | Trace coverage | none (coverage script only) | none |
| Gate 6 | Candidate catalog | E6, E14 | Gate 6 brief: E14 (confirms) |
| Gate 7 | Relabel counts and agreement | E6, E8, E9 | Gate 7 brief: no judge evals |
| Gate 8 | Ranked list | E10, E12, E23 | Gate 8 brief: E11 |
| Gate 9 | Report and ticket-ready list | E12, E13, E14, E15, E17, E18, E19 | Gate 9 brief: E14 (confirms), E16, E20 |
| Gate 10 | Doc push readback | none (readback script only) | none |

## Definitions

### E1: Preflight: every source answers

**Pass:** Every profile field this entry point and the later ones need is filled, every read test in `preflight.json` is OK, and the run's `data/` folder is gitignored.
**Fail:** Any blank or TBD field, any failed read test, or a `data/` folder git would track.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: the REQUIRED field list in scripts/gate_checks.py, the profile file, <run>/preflight.json
Target field: profile "- field: value" lines; preflight.json entries; git check-ignore on <run>/data/probe
Logic: python3 scripts/gate_checks.py preflight <run> --profile <profile> --entry <entry>; any FAIL line fails E1
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (autonomous step quality, preflight)
**Added:** 2026-12-30
**Notes:** A nested list counts as filled.

### E2: Verification: every answer has a saved query

**Pass:** Every numbered answer in `verification.md` cites a file in `sql/`, and each cited query and its `.result` exist and aren't empty.
**Fail:** An answer with no cited query, or a cited file that is missing or empty.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: each "### n." block in <run>/verification.md
Target field: <run>/sql/<name>.sql and <run>/sql/<name>.result
Logic: python3 scripts/gate_checks.py sql-saved <run>; any FAIL line fails E2
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM1, FM6)
**Added:** 2026-12-30

### E3: Tables: row counts match the count query

**Pass:** Each table in `data/tables/` has the row count its `sql/<table>_count.result` gives, message IDs are unique, and every row has an outcome. Every drafted row names its model. The drafted rows equal the sends asked for less the unmatched ones in `sql/draft_match.result`, and at most 1% are unmatched.
**Fail:** Any count mismatch, missing count file, duplicate ID, empty or unlisted outcome, blank model, more than 1% `unknown` models or unmatched sends, or drafted sends that don't add up.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <run>/sql/<table>_count.result (first integer) and <run>/sql/draft_match.result (asked, unmatched)
Target field: rows of <run>/data/tables/<table>.csv
Logic: python3 scripts/gate_checks.py tables <run>; any FAIL E3 line fails E3
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (autonomous step quality, table builds)
**Added:** 2026-12-30
**Notes:** Tables the scripts make (fit_providers, fm_members, habitual_rewriters) are skipped.

### E4: Tables: the outcome is computed after stripping

**Pass:** No `draft_compared` or `sent_compared` text matches a strip pattern from `run-config.json`, and each outcome agrees with its Jaccard value and the thresholds.
**Fail:** Any compared text that still matches a strip pattern, missing compared-text columns, or an outcome that disagrees with its Jaccard value.
**Check type:** Code-based

**Implementation:**

```check
Type: absence
Source field: run-config.json strip_patterns and thresholds
Target field: analysis_table.csv draft_compared, sent_compared, jaccard, outcome
Logic: python3 scripts/gate_checks.py tables <run>; any FAIL E4 line fails E4
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (handoff integrity)
**Added:** 2026-12-30

### E5: Time: each outcome is compared with the same provider's Control sends

**Pass:** Every row of `time/outcome_effects.csv` has `comparison` = `same_provider_control`, the provider list equals the roster with every exclusion given a reason, break-even is set only when A < 0 < N, and at least 95% of bootstrap draws were kept.
**Fail:** Any other comparison, a provider dropped without being listed, a break-even that disagrees with its condition, or too few draws.
**Check type:** Code-based

**Implementation:**

```check
Type: structural
Source field: <run>/data/tables/analysis_table.csv providers with a timed send
Target field: <run>/time/outcome_effects.csv, <run>/data/tables/fit_providers.csv, <run>/time/time_results.json
Logic: python3 scripts/gate_checks.py time <run>; any FAIL line fails E5
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM6)
**Added:** 2026-12-30

### E6: Reader jobs: every input has exactly one output before a merge

**Pass:** For every pass of every reader job at the gate, `audit.json` is clean (no missing, duplicate, unknown or failed ID, no quote that is absent from its record), and `merged.jsonl` exists only from a merge run after that audit.
**Fail:** Any audit gap, or a merged file older than an output it claims to cover.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <job>/ids.txt
Target field: <job>/out_<pass>/ files, <job>/audit.json, <job>/merged.jsonl
Logic: python3 scripts/reader_job.py audit <job> --pass <p> ... exits 0, then python3 scripts/reader_job.py merge <job> --pass <p> ... exits 0; the merge refuses to run on a dirty or stale audit and stops at the first missing ID
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM2)
**Added:** 2026-12-30

### E7: Edit labels: label QA under the profile thresholds

**Pass:** The stage 1 and stage 2 disagreement rates and the "none fits" rate are each at or under the thresholds in `run-config.json` (profile defaults 15%, 10%, 10%, uncalibrated).
**Fail:** Any rate over its threshold, or a rate that can't be computed.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <run>/time/label_qa.csv (stage, n_checked, n_disagree) and <run>/data/jobs/assign/merged.jsonl
Target field: run-config.json label_qa thresholds
Logic: python3 scripts/gate_checks.py labels <run>; any FAIL E7 line fails E7
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (Graduate step: codebook and edit types)
**Added:** 2026-12-30
**Notes:** This is the graduation metric. The codebook step graduates after 3 runs in a row with E7 passing and no type changed by Danny.

### E8: Counts: no count comes from wording alone

**Pass:** Every row of `fm/counts.csv` has `source` set to `relabel` or `rule`.
**Fail:** Any row with another source or none.
**Check type:** Code-based

**Implementation:**

```check
Type: absence
Source field: <run>/fm/counts.csv source column
Target field: the same column
Logic: python3 scripts/reader_job.py audit --sources <run>/fm/counts.csv exits 0
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM3)
**Added:** 2026-12-30

### E9: Agreement: every listed key passed or is held

**Pass:** Every relabel key above the listing line has an agreement row with the planned sample, and any key under the threshold or short of its sample is marked `held`.
**Fail:** A key above the line with no row, or a short or failing key that isn't held.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <run>/fm/counts.csv keys with above_line yes and source relabel
Target field: <run>/fm/agreement.csv, computed from <run>/data/jobs/agreement/merged.jsonl
Logic: python3 scripts/gate_checks.py agreement <run>; any FAIL line fails E9; python3 scripts/size_and_rank.py <run> --check also fails a held key that is listed
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM5)
**Added:** 2026-12-30
**Notes:** Threshold and sample size are unvalidated assumptions (90% and 10).

### E10: Ranking: the listing line is applied by the right rule

**Pass:** The rate floor is used only when `accepted_drafts_labeled` is true. Every other listed row meets the listing line in `fm/counts.csv`, or carries a dated `list` entry in `exceptions.md` with Danny's words.
**Fail:** The rate floor used without accepted drafts labeled, or a listed row that misses the line with no exception.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <run>/fm/counts.csv, run-config.json listing_line and accepted_drafts_labeled, <run>/exceptions.md
Target field: <run>/fm/ranking.csv status and listed_by
Logic: python3 scripts/size_and_rank.py <run> --check; any FAIL E10 line fails E10
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM8)
**Added:** 2026-12-30

### E11: Ranking: input issues are not called model failures

**Pass:** Every listed row whose example traces show a provider-chosen dose or drug, or chart data the model could not see, has kind `input_issue` and a named owner.
**Fail:** Any such row with kind `model`.
**Check type:** LLM judge

**Implementation:**

```judge
Criterion: Does any listed failure mode rest on a choice the provider made, or on data the model did not have?
Pass definition: Every row that rests on a provider choice or unseen data is classed as an input issue with an owner.
Fail definition: A row that rests on a provider choice or unseen data is classed as a model failure.
Examples: add from real runs; do not fabricate
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM10)
**Added:** 2026-12-30
**Notes:** The Gate 8 grader reads two example traces per listed row.

### E12: Seconds: counted and ceiling are kept apart

**Pass:** Every seconds and share column names its basis (counted, ceiling or kept_only), no column mixes them, ceiling is never below counted, every failure-mode seconds value in `report_numbers.json` has a counted, ceiling or kept_only basis, and every line in Tab 1 or the ticket-ready list that shows seconds also says counted, ceiling or kept.
**Fail:** Any unlabeled column, mixed column, ceiling below counted, value with no basis, or unlabeled seconds line.
**Check type:** Code-based

**Implementation:**

```check
Type: structural
Source field: <run>/fm/ranking.csv, <run>/fm/ranking_union.csv, <run>/report/report_numbers.json
Target field: the same files, plus report/tab-1.md and report/ticket-ready.md
Logic: Gate 8: python3 scripts/size_and_rank.py <run> --check (FAIL E12 lines). Gate 9: python3 scripts/gate_checks.py report <run> --tool-log <log> (FAIL E12 lines)
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM7)
**Added:** 2026-12-30

### E13: Report: every number comes from the numbers file

**Pass:** Every number in both tabs and the ticket-ready list matches a value in `report_numbers.json` at some rounding, or is a date, a year, a ticket key, a link target, a heading number, an example line or an entry in `report/allowed-numbers.txt`.
**Fail:** Any other number.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <run>/report/report_numbers.json values and <run>/report/allowed-numbers.txt
Target field: numbers in report/tab-1.md, tab-2.md and ticket-ready.md
Logic: python3 scripts/gate_checks.py report <run> --tool-log <log>; any FAIL E13 line fails E13
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM1)
**Added:** 2026-12-30
**Notes:** Each allow-list line holds a number and the reason it is not a data value.

### E14: Report and repo: no patient text

**Pass:** The name scan (greetings followed by a name, emails, phone numbers and every name in `data/scrub/names.txt`) finds nothing in the report or any run file outside `data/`, reader audits show no name-leak flags, every example line is copied from `examples-deidentified.md`, and the gate's grader confirms no example can identify anyone.
**Fail:** Any scan hit, a missing names list, an example from any other source, or an example the grader judges identifiable.
**Check type:** Code-based, then the grader confirms

**Implementation:**

```check
Type: absence
Source field: <run>/data/scrub/names.txt and the scan patterns in scripts/gate_checks.py
Target field: run files outside data/, report files, reader audit.json files, blockquote example lines
Logic: Gate 4: gate_checks.py labels. Gate 6: gate_checks.py names. Gate 9: gate_checks.py report. Any FAIL E14 line fails E14; then the gate brief's E14 row must pass
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM4)
**Added:** 2026-12-30

### E15: Report: the ranking matches the approved list

**Pass:** The first table under Tab 1's ranked heading has the same rows, in the same order, as the included rows of `fm/ranking-approved.csv`, and `STATUS.md` shows no pending recount.
**Fail:** Any difference in rows or order, or a pending recount.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: <run>/fm/ranking-approved.csv report_label, in order
Target field: the ranked table in report/tab-1.md; <run>/STATUS.md
Logic: python3 scripts/gate_checks.py report <run> --tool-log <log>; any FAIL E15 line fails E15
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM5)
**Added:** 2026-12-30

### E16: Report: the summary leads with the answer

**Pass:** Each tab's summary comes first, and its first sentence answers the tab's question for an executive reader. Method and detail come later or in the appendix.
**Fail:** Background, method or caveats come before the answer, or detail sits in the summary.
**Check type:** LLM judge

**Implementation:**

```judge
Criterion: Could an executive who reads only each tab's summary state the answer and what happens next?
Pass definition: Both summaries lead with the answer and say what happens next.
Fail definition: Either summary opens with background, method or caveats, or leaves the answer to a later section.
Examples: add from real runs; do not fabricate
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM9)
**Added:** 2026-12-30

### E17: Report: no session artifacts or repo paths

**Pass:** The report has no `.md` paths, no ledger or ruling IDs, no gate names, no script names, and every ticket key sits inside a markdown link.
**Fail:** Any match.
**Check type:** Code-based

**Implementation:**

```check
Type: absence
Source field: the E17 patterns in scripts/gate_checks.py
Target field: report/tab-1.md, tab-2.md and ticket-ready.md, with link targets removed
Logic: python3 scripts/gate_checks.py report <run> --tool-log <log>; any FAIL E17 line fails E17
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM9)
**Added:** 2026-12-30

### E18: Report: the writing check passes

**Pass:** `tools/check_writing.py` reports 0 FAIL on both tabs and the ticket-ready list.
**Fail:** Any FAIL.
**Check type:** Code-based

**Implementation:**

```check
Type: pattern
Source field: tools/check_writing.py rules
Target field: report/tab-1.md, tab-2.md, ticket-ready.md
Logic: python3 tools/check_writing.py <file> for each file, run from the repo root; any FAIL fails E18
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM9)
**Added:** 2026-12-30

### E19: Run: no ticket filed

**Pass:** The session's tool log has no Jira create, edit, comment, link, worklog or transition call, and no `executeWrite` or `executeDestructive` call.
**Fail:** Any such call, or no tool log given.
**Check type:** Code-based

**Implementation:**

```check
Type: absence
Source field: the Jira write tool names in scripts/gate_checks.py
Target field: the current session transcript (the newest .jsonl for this project under ~/.claude/projects/)
Logic: python3 scripts/gate_checks.py report <run> --tool-log <transcript>; any FAIL E19 line fails E19
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM10)
**Added:** 2026-12-30
**Notes:** Pass `--tool-log` once for each entry point's session transcript (setup, time, failure-modes and report), because Jira reads happen in the failure-modes session.

### E20: Ticket-ready list: no Care Ops process items

**Pass:** Every item on the ticket-ready list is a change to the product, the model, its inputs or its evals.
**Fail:** Any item that asks for training, communications, staffing or another Care Ops process.
**Check type:** LLM judge

**Implementation:**

```judge
Criterion: Is every ticket-ready item a change someone in Product, Eng or Evals would make?
Pass definition: Every item changes the product, the model, its inputs or its evals.
Fail definition: Any item asks for training, communications, staffing or another Care Ops process.
Examples: add from real runs; do not fabricate
```

**Source:** Design-time evals-advisor report, Dec 30, 2026 (FM10)
**Added:** 2026-12-30

### E21: Setup: current state is read, not recalled

**Pass:** `run-config.json` `state_read` holds `window`, `headline_effect`, `experiment_key` and `models`, each with a value, a named source and a read date no more than 7 days before the run folder's date.
**Fail:** Any item missing, unsourced, undated or older.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: run-config.json state_read
Target field: the four items and the run folder's date
Logic: python3 scripts/gate_checks.py sql-saved <run>; any FAIL E21 line fails E21
```

**Source:** First real run, Dec 30, 2026 (Step 1 offered a profile figure a month old as current)
**Added:** 2026-12-30
**Notes:** The Gate 1 grader checks the values against the verification queries (QA-1e).

### E22: Setup: both arms have rows in the run window

**Pass:** `sql/arm_window.result` shows a nonzero count for Control and for treatment, or `run-config.json` sets `no_control_arm`.
**Fail:** A missing query or result, or an arm with no rows.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: <run>/sql/arm_window.result
Target field: "control <n>" and "treatment <n>" lines
Logic: python3 scripts/gate_checks.py sql-saved <run>; any FAIL E22 line fails E22
```

**Source:** First real run, Dec 30, 2026 (the experiment moved to a new key and the old one had no rows)
**Added:** 2026-12-30

### E23: Sample: drawn at the recorded rate, and sizing uses its count

**Pass:** With no sample, every drafted send is labeled. With one, the share marked `in_sample` matches `sample.per_10000` within three standard errors, every sampled row has its compared text, and `sizing.drafted_sends` equals the sample's drafted sends.
**Fail:** A sample with no recorded rate, a share off the rate, a sampled row with no text, or sizing run on another count.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: run-config.json sample and sizing
Target field: analysis_table.csv in_sample, draft_compared, sent_compared
Logic: Gate 2: python3 scripts/gate_checks.py tables <run> (FAIL E23 lines). Gate 8: python3 scripts/size_and_rank.py <run> stops on a sizing count that isn't the sample's
```

**Source:** First real run, Dec 30, 2026 (one week held 10 times the drafted sends the method was sized for)
**Added:** 2026-12-30
