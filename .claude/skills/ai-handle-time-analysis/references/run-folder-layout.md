# Run folder layout

Every entry point of one run shares one folder: `<profile runs_root>/<YYYY-MM-DD>-<slug>/`. Create it at Step 0. Never write a run's outputs into the skill folder.

```
<run>/
├── STATUS.md                 # resume file: entry point, step, gate state, open items, next action
├── run-config.json           # Step 1 answers: window, cohorts, reader paths, floor choice, thresholds
├── preflight.json            # Step 0 read tests: tool, resource, ok, error, time
├── plan.md                   # append-only plan with dated decision entries
├── verification.md           # numbered data questions, each with its SQL file and result
├── PROMPT-time.md            # handoffs, written at the end of each entry point
├── PROMPT-failure-modes.md
├── PROMPT-report.md
├── sql/                      # every query (<name>.sql) and its result summary (<name>.result)
├── data/                     # GITIGNORED: exports, packets, reader inputs and outputs, anything with message text
│   ├── tables/               # analysis table, Control set, baseline aggregates
│   ├── jobs/<job>/           # one folder per reader job: inputs/, out_<pass>/, audit.json, merged.jsonl
│   ├── scrub/names.txt       # the names the scrub step found, one per line, for the name scan
│   └── traces/               # trace metadata and spans by day
├── time/                     # time results: CSV summaries and logs, aggregates only
├── fm/                       # situations file, catalog copy, counts.csv, agreement.csv, ranking.csv, ranking-approved.csv
├── report/                   # report_numbers.json, tab-1.md, tab-2.md, ticket-ready.md, charts/
├── examples-deidentified.md  # the only source of message examples for the report
├── source-reads/             # saved current-state, Jira and Doc reads, read time on line 1
├── exceptions.md             # Danny's listing-line exceptions, with date and his words
└── qa-reports/               # gate-<n>-round-<r>-scripts.txt and -grader.md
```

## Rules

- **Gitignore first.** Before the first export, run `git check-ignore <run>/data/probe`. If it is not ignored, stop and ask Danny to add the path to `.gitignore`. Raw exports with message text never enter the auto-synced repo.
- **Key on message ID.** Key every derived table on `message_id`, and store any hash recipe in `sql/`. A hash made in one step may not reproduce in the next.
- **Version reruns.** Rerun a corrected model into a new folder (`time/v2/`), and leave earlier outputs untouched.
- **Keep scripts.** A script that makes a table in the report lives in the skill's `scripts/` or in `<run>/sql/`, never only in a scratchpad.
- **Large pulls.** The BigQuery connector returns at most 3,000 rows per call. For larger row pulls use `scripts/pull_by_day.py`, or ask Danny to export the query to CSV into `data/`. A large connector result saved to a file can be converted to CSV without reading it.
- **Aggregate big baselines in the warehouse.** Pull counts, sums, sums of squares and medians by clinician, message type and action, then check the pooled summary against a raw benchmark.
- **Re-read before editing.** Shared files can change outside the session. Read the current state, and remove only your own edits.

## run-config.json keys

Step 1 writes these, and the scripts read them. A missing key takes the default shown.

| Key | Default | Used by |
| --- | --- | --- |
| `strip_patterns` | none; list the profile's strip rules as regexes | `gate_checks.py tables` (E4) |
| `thresholds` | `{"accepted": 0.95, "replaced": 0.3}` | `gate_checks.py tables` |
| `secs_cap` | 600 | `fit.py edits`, `size_and_rank.py` |
| `outcome_secs_cap` | none (no cap on the outcome read) | `fit.py outcome` |
| `label_qa` | `{"stage1": 0.15, "stage2": 0.10, "none_fits": 0.10}` | `gate_checks.py labels` (E7) |
| `spans_per_trace` | 0 (not checked) | `gate_checks.py coverage` |
| `count_pass`, `cross_pass` | `"p1"`, `"p2"` | `size_and_rank.py --count` |
| `rule_keys` | none; `{"<KEY>": "<placeholder text>"}` from the profile | `size_and_rank.py --count` |
| `accepted_drafts_labeled` | false | `size_and_rank.py` (rate floor or listing line) |
| `listing_line` | `{"min_drafts": 10, "min_providers": 5, "max_top_share": 0.40}` | `size_and_rank.py` |
| `rate_floor` | `{"floor": 0.10, "level": 0.95}` | `size_and_rank.py`, only when accepted drafts are labeled |
| `watch` | `{"low": 0.05, "min_providers": 3}` | `size_and_rank.py` |
| `agreement` | `{"threshold": 0.90, "sample": 10}` | `size_and_rank.py --sample`, `gate_checks.py agreement` |
| `step_up` | none; `{"<KEY>": "relabel-stepup-<KEY>:<pass>"}` after a step-up reread | `size_and_rank.py --count` |
| `sizing` | none; `drafted_sends` (the sample's, when there is one), `drafted_sends_per_task`, `handle_secs_per_task` | `size_and_rank.py` |
| `state_read` | none; `[{"item", "value", "source", "date"}]` for `window`, `headline_effect`, `experiment_key` and `models` | `gate_checks.py sql-saved` (E21) |
| `no_control_arm` | false | `gate_checks.py sql-saved` (E22) |
| `sample` | none (every draft is labeled); `{"per_10000": <n>, "seed": "<text>"}` | `gate_checks.py tables` (E23), the text query |
| `reader_paths` | none; `{"<job>": "litellm" or "claude_code"}` | the orchestrator |

## Tables the scripts read

The orchestrator builds these from saved queries and reader output. A script stops on a missing file or column.

| File | Columns | Built at |
| --- | --- | --- |
| `data/tables/analysis_table.csv` | `message_id`, `provider_id`, `arm` (treatment or control), `outcome` (accepted, edited, replaced, control or no_draft), `secs` (blank when untimed), `day`, `action`, `task_type`, `jaccard`, and for drafted rows `model`, `in_sample` (`yes` or blank; leave the column out when every draft is labeled), and for sampled rows `filled_draft`, `sent_text`, `draft_compared`, `sent_compared` | Step 3 |
| `data/tables/task_table.csv` | `task_id`, `patient_id`, `provider_id`, `arm`, `window`, `handle_secs`, and one `part_<name>` column per part, summing to `handle_secs` | Step 5 |
| `data/tables/edit_labels.csv` | `message_id`, `edit_types` (types joined by `;`, blank for unchanged drafts). Every changed draft in the labeled sample needs a row. | Step 6 |
| `time/label_qa.csv` | `stage` (stage1, stage2), `n_checked`, `n_disagree`. The "none fits" rate comes from the `assign` job's `merged.jsonl`, where each row's `type` is a codebook type or `NONE_FITS`. | Step 6 |
| `data/traces/metadata.csv` | `message_id`, `trace_id`, `span_count`, `draft_match` (true or false) | Step 7 |
| `fm/coverage-gaps.csv` | `message_id`, `reason`, for each drafted send with no matching trace | Step 7 |
| `fm/catalog.csv` | `key`, `report_label`, `owner`, `kind` (model, input_issue or known_cost), `rewrite_ok` (yes or no), `definition` | Step 8, or the profile's catalog at Step 9 |
| `fm/situations.csv` | `key`, `situation_drafts`, `top_provider_situation_drafts`, only when accepted drafts are labeled | Step 8 |
| `data/tables/habitual_rewriters.csv` | `provider_id` (optional) | Step 6 |
| `fm/ranking-approved.csv` | `key`, `report_label`, `include` (yes or no), in rank order | Gate 8 |
| `exceptions.md` | one line per exception: `- <KEY> \| <YYYY-MM-DD> \| list or veto \| "<Danny's words>"` | any gate |

Count tables get a saved count query at `sql/<table>_count.result`, except the ones scripts write (`fit_providers`, `fm_members`, `habitual_rewriters`).

## STATUS.md

```markdown
# Run status: <feature>, <window>
Updated: <YYYY-MM-DD HH:MM>
Entry point: <setup | time | failure-modes | report>; step <n>; gate <n> <passed | open | waiting on Danny>
Reader paths: <job>: <litellm | claude_code>, ...
Subagents used this session: <n> of <budget>

## Done
1. ...

## Open
- Open after QA: <eval ID>, <location>
- Waiting on Danny: ...

## Next action
<one sentence, with the exact command or entry point>
```

## PROMPT handoff template

Write this at the end of an entry point, after the plan entry and STATUS update, never before. Run `check_writing.py` on it.

```markdown
# Handoff: <feature> run <slug>, entry point <next>

Start this session with the Skill tool: `/ai-handle-time-analysis <next> <run-folder>`. Do not read SKILL.md by hand.

## Read first
- <run>/STATUS.md
- <run>/plan.md (the decision entries since <date>)
- <the outputs the next steps build on, by path>

## Already decided (do not re-ask)
- <Danny's answers, one line each, with the date>

## Rules in force
- <any run-specific ruling or exception>

## Stop and ask before
- <the gates in the next entry point that need Danny>

## Unverified claims from earlier sessions
- <claims to recheck against files before use, or "none">
```

When Danny must run a command, give one numbered, copy-paste step in a code block with the working directory, say what the screen should show and what to send back. Never put a key in the command.
