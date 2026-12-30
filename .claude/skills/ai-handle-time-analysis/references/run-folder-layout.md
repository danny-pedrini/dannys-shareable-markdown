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
│   └── traces/               # trace metadata and spans by day
├── time/                     # time results: CSV summaries and logs, aggregates only
├── fm/                       # situations file, catalog copy, counts.csv, agreement.csv, ranking.csv, ranking-approved.csv
├── report/                   # report_numbers.json, tab-1.md, tab-2.md, ticket-ready.md, charts/
├── examples-deidentified.md  # the only source of message examples for the report
├── source-reads/             # saved Jira and Doc reads, read time on line 1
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
