# Run formats

Every file a uat-tester run writes, and its format. Paths are relative to the run folder unless they start with `observability/`.

## Run folder

`<profile runs_root>/<YYYY-MM-DD>-<tab-slug>/`, for example `Quality-of-Care/Phase-3/Launch/UAT-runs/2026-11-28-danny/`. The execute and file entry points share one folder.

```
run.json            profile, tab, rows, environment, owned cells, entry points run
STATUS.md           state, decisions, Next line
context.md          Danny's words verbatim, rulings, transcript excerpts graders need
preflight.md        one row per tool or link check
sources/            every source as the tool returned it
sheet/              before.tsv, before-<n>.tsv, write-<n>.json, after-<n>.tsv
evidence/           <test-id>.md, one per row run
screenshots/        Staging and Figma PNGs, plus index.md (git-ignored, kept on disk)
findings.md         execute triage
slack-drafts.md     asks Danny may send
plan.md             file plan
drafts.md           ticket and comment text
filing-log.md       what was filed and the read-back
qa-reports/         every script and grader report, and each filled grader brief as <report>-brief.md
source-reads/       graders' saved reads of external sources
trace.json          written by the trace author
verify.md           observability verifier report
```

Screenshots stay on disk in the repo folder, so Danny can open or forward them, and they are attached to the tickets. The workspace `.gitignore` keeps `UAT-runs/*/screenshots/` out of git.

## run.json

```json
{
  "skill": "uat-tester",
  "version": "1.1",
  "ts": "<Step 0 start, ISO 8601>",
  "profile": ".claude/skills/uat-tester/references/profiles/<profile>.md",
  "sheet_id": "<id>",
  "tab": "<tab name>",
  "tab_gid": "<gid>",
  "header_row": 5,
  "test_rows": [6, 40],
  "columns": {"test_id": "A", "visit": "H", "result": "I", "notes": "J"},
  "owned": [{"range": "H6:J40", "mode": "replace"}, {"range": "J6:J40", "mode": "append"}, {"range": "A42:B47", "mode": "replace"}],
  "environment": "Staging",
  "design_refs": {"<TEST-ID>": [{"type": "figma", "ref": "<node>"}, {"type": "prototype", "ref": "<URL or file:// path>"}]},
  "entry_points": [{"name": "execute", "ts": "...", "outcome": "..."}]
}
```

`design_refs` lists only rows that have a reference. A row with none is not compared to a design.

`owned` is filled at E1 from the header read. Replace mode is for results and notes the run writes. Append mode is for ticket keys added to an existing note.

## STATUS.md

```markdown
# STATUS: <tab> UAT run, <date>

Entry point: <execute | file> | Profile: <name> | Environment: <env>
Next: <the one next action>

## Done
- <step> (<time>): <one line>

## Decisions (Danny's words, verbatim)
| Date | Item | Danny said | Effect |
| --- | --- | --- | --- |

## Stops and resumes
- <time>: <what stopped, e.g. session expired> / <time>: resumed after "<Danny's words>"

## Gotchas
- <anything a resuming session must know>
```

## context.md

Graders cannot see chat. Everything they need from it goes here.

```markdown
# Context for graders

## Invocation (verbatim)
<Danny's message>

## Answers (verbatim, by batch)
### <batch name>, <ISO time>
1. <question> / Danny: "<answer>"

The F5 batch is always named `Decision batch`, so its heading reads `### Decision batch, <ISO time>`. The name is reserved for F5: the E5 batch is `### Sheet batch, <ISO time>`. `scripts/check_filing.py order` checks every Jira and sheet-key write against the first Decision batch heading.

## Rulings
- <TEST-ID>: <Pass | Fail | Blocked> (Danny, <date>): "<his words>"

## Transcript excerpts
- <file>:<line>: <excerpt, verbatim>
```

`scripts/check_sheet.py` reads the Rulings lines. Only a ruling lets a Blocked row become Pass.

## sources/

One file per read: `<tool>-<resource>.md`, for example `sheet-danny-A1-K47.md`, `confluence-3447291919.md`, `jira-QCARE-240.md`, `slack-search-<slug>.md`, `github-pr-4929.md`. Line 1: `Read <ISO time> with <tool> on <resource>.` Then the tool's output, unchanged.

## sheet/

- `before.tsv`: the tester tab read from column A at E1, as the tool returned it.
- `before-<n>.tsv`: the same range read again just before write `<n>`. The write check compares against this file.
- `write-<n>.json`: `{"range": "<Tab>!H6:J40", "mode": "replace" | "append", "values": ["...", "..."]}`. `write-1.json` is the execute payload, built at E2 and graded at E4 before anything is written. For append mode, `values` holds the full new cell text (old text plus the appended key), so the check can confirm the old text is still its prefix.
- `after-<n>.tsv`: the read-back of the same range as `before-<n>.tsv`, from column A.

## evidence/<test-id>.md

```markdown
# <TEST-ID>: <test title>
Visit: <visit ID> (<visit URL>) | Surface(s): <surfaces> | Result: <Pass | Fail | Blocked>

## Actions
1. <time> <method: click | scripted click | fill | value set by script | keys | navigate | reload> <control as named on screen>. Page after: <what it showed, verbatim UI text in quotes>.
2. ...

## Measurements
<sampling script, samples kept, timings, limits>

## Comparison
(only for rows with a design reference)
| Element or string | Pass If or reference says | Staging shows (verbatim) | Match |
| --- | --- | --- | --- |

## Screenshots
- `<file>`: <what it shows>

## Not tested
- <what the run could not do, and why>
```

## screenshots/index.md

```markdown
| File | Test | Visit | Surface | Shows | Source |
| --- | --- | --- | --- | --- | --- |
| <TEST-ID>-<visit>-<surface>-<n>.png | <TEST-ID> | <visit> | <surface> | <one line> | Staging |
| ref-<TEST-ID>-figma-<node>.png | <TEST-ID> | n/a | <frame name> | <one line> | Figma <file>/<node> |
| ref-<TEST-ID>-proto-<n>.png | <TEST-ID> | n/a | <screen name> | <one line> | Prototype <URL or path> |
| figma-<node>.png | <TEST-IDs> | n/a | <frame name> | <one line> | Figma <file>/<node> |
```

The Source column starts with the run's environment (`Staging`, or whatever `run.json` `environment` says, for example `Production`), `Figma` or `Prototype`. `check_artifact.py --visual` reads it. On a Production run, write `Production` in the Source column and read "Staging" in `qa-rubric.md`, `evals.md` and `execute-method.md` as the run's environment.

## findings.md

```markdown
# Findings: <tab>, <date>
Counts: <n> Pass, <n> Fail, <n> Blocked (from check_sheet.py counts --write on sheet/write-1.json)

## Bugs
### <TEST-ID>: <one line>
- Observed: <what, on which visit and surface, by which method>
- Expected: the Pass If; test <n> ("<title>") on the requirements page when the Pass If was silent; design reference <node, URL or path>
- Evidence: evidence/<TEST-ID>.md, <screenshot files>
- Other testers: <tab and row, matching or conflicting, quoted>

## Questions for Danny
- <TEST-ID>: <the question, or the conflict between the Pass If, the requirements and the design reference, quoting each side>

## Needs data
## Needs another person
```

## slack-drafts.md

One block per ask: who it goes to, the channel, the searches run first and what they found, then the draft text. A line at the top says: "Drafts only. Danny sends."

## plan.md

Follow `Quality-of-Care/Phase-3/Launch/UAT-2026-11-28-ticket-plan-example.md`: source reads done, Jira facts, then one block per ticket with title, proposed priority and reason, duplicate check, evidence with the surface each observation covers, expected, actual, and what Danny decides. Then a block per finding not filed.

## drafts.md

A header listing link targets (requirements page, sheet row URL pattern, visit URL pattern), then one `## <draft name>` section per ticket or comment. Each section has a fields table first, then the exact Jira text inside a ```` ```markdown ```` fence.

```markdown
| Field | Value |
| --- | --- |
| Type | ticket |
| Key | (blank for a new ticket; the existing key for a comment) |
| Tests | FBK-21.1, FBK-21.3 |
| Summary | [Surface] What is wrong |
| Parent | <epic key> |
| Priority | <exact Jira priority name> |
| Labels | <label>, <label> |
| Assignee | <display name> |
| Links | <key>, <key> (or none) |
| Status move | <target status> (or none) |
| Attachments | <file>.png, <file>.png |
```

Attachment names are exactly as `screenshots/index.md` lists them. After the decision batch, update each table with Danny's answers before filing. `scripts/check_filing.py` compares Jira against these tables, and the filing grader reads them.

## sources/jira-<KEY>-readback.md

Line 1: `Read <ISO time> with getJiraIssue (view full) on <KEY>.` Then the JSON the tool returned, unchanged. `check_filing.py match` reads summary, parent, priority, labels, assignee, status, attachments and issue links from it.

## filing-log.md

```markdown
| Draft | Type | Key | Created | Key written | Read back |
| --- | --- | --- | --- | --- | --- |
| <draft name, as its drafts.md heading> | ticket or comment | <key> | <ISO time of the first Jira write> | <ISO time of the sheet key write> | sources/jira-<KEY>-readback.md |
```

## Invocation log line

```json
{"ts":"<run.json ts>","skill":"uat-tester","input_summary":"<entry point>, <profile>, <tab>, <rows>","duration_s":0,"tool_calls":0,"outcome":"success | partial | failure","notes":"","version":"1.1","sheet_batch_unchanged":true,"eval_results":[{"id":"G1","r":"P"}]}
```

Omit `sheet_batch_unchanged` on file runs and `eval_results` when `evals.md` has no active evals.
