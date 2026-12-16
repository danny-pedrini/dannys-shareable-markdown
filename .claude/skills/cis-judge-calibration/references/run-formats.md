# Run folder and file formats

Every file the skill writes during a run, and the exact format the script and graders read.

`<slug>` is the judge's run-folder slug in `references/judge-map.md` (for example `done-in-one`). `<Judge>` is the judge name in title case with hyphens (for example `Done-In-One`).

- `<run>` = `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/<slug>/run-YYYY-MM-DD/`. If that folder already exists, add `-2`, `-3` and so on.
- `<deliverable>` = `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/<slug>/<Judge>-Rubric-and-Change-Spec.md`.

## Run folder

```
<run>/
├── intake.md              # Step 0 questions and Danny's answers, verbatim
├── mcp-calls.jsonl        # One line per MCP call, written as each call returns
├── preflight.md           # Step 1 tables: local sources, repos and SHAs, judge files
├── sources/               # Step 2 saved copies, one file per source
├── evidence.md            # Step 3 evidence table
├── recommendation.md      # Step 4 recommendation
├── gate-1.md              # Gate 1 decisions, written after Danny approves
├── candidates.md          # Step 5 candidate pool, IDs and locators only, no message text
├── examples.md            # Step 5 labeled examples, anonymized
├── blind-examples.md      # Step 6 rubric and examples without labels, with neutral IDs, written by the script
├── blind-map.json         # Step 6 {blind ID: examples.md ID}, written by the script; Grader C never reads it
├── source-reads/          # Round 1 grader reads, reused in round 2
├── qa-reports/            # One file per script or grader per round
├── doc-version.md         # Step 8 only: the stripped Google Doc content
├── trace.json             # Step 7, written by the trace author
├── verify.md              # Step 7 verifier report, saved verbatim
├── evals-advisor-mode2.md # Optional, after Gate 2
└── RESUME.md              # Only when a run pauses: subagent count so far, what changed, which checks must re-run
```

## intake.md

One block per question. Q0 holds Danny's invoking message verbatim, so facts he gave without being asked have a locator.

```
### Q0. Invoking message
Answer: <Danny's message, verbatim>

### Q<n>. <question text, verbatim>
Default offered: <default>
Answer: <Danny's answer, verbatim>
```

## mcp-calls.jsonl

One JSON object per line, appended the moment a call returns. `retry_of` is the `n` of the failed call this one retries, or `null`.

```json
{"n":1,"ts":"2026-12-15T17:02:11Z","step":"1","tool":"mcp__github__list_commits","resource":"your-org/ai@main","ok":true,"error":null,"retry_of":null}
```

After a stop, when Danny fixes access or pastes the source and says to resume, append one resume line before the next call:

```json
{"n":7,"ts":"2026-12-15T17:40:00Z","event":"resume","note":"Danny fixed GitHub access"}
```

Step 6 link checks and the Step 8 import also get lines, with `step` set to `"6"` or `"8"`.

## preflight.md

One labeled line, then three tables. `Result` is `OK` or `Failed: <error>`. Any `Failed` row after one retry stops the run.

`Deliverable existed at Step 1:` is `yes` when `<deliverable>` is already on disk from an earlier run, otherwise `no`. G10 checks the deliverable's creation time when it is `no`, and its modified time when it is `yes`.

```
Deliverable existed at Step 1: no

## Local sources
| # | Path | Modified | Result |
|---|---|---|---|

## Repos
| Repo | Branch | Pinned SHA | Commit time | Result |
|---|---|---|---|---|
| your-org/ai | main | <40-character SHA> | <ISO time> | OK |
| your-org/clinician-support | main | <40-character SHA> | <ISO time> | OK |

## Judge files
| Role | Repo | Path at the pinned SHA | Hint path (judge-map.md) | Moved? | Result |
|---|---|---|---|---|---|
| base | your-org/ai | ai/hdef/judges/library/tone/prompts/v1.md | same | no | OK |
| overlay | your-org/clinician-support | hdef/eval/overlays/tone_overlay_provider_draft_voice_v1.md | same | no | OK |
| wiring | your-org/clinician-support | hdef/eval/overlays/overlay_config.yaml | n/a | n/a | OK |
```

## sources/

One file per source, saved before it is used.

| Source | File name | Line 1 |
|---|---|---|
| Judge code and wiring | `code-ai-<path, "/" as "__">.md`, `code-cs-<path, "/" as "__">.md` | `> Read <ISO time> via mcp__github__get_file_contents from <repo>@<SHA>:<path>` |
| Local docs | `local-<file name>` | `> Read <ISO time> via Read from local:<workspace-relative path> (modified <ISO time>)` |
| Danny's verdict export (intake Q2) | `export-<file name>` | same as local docs |

Then the content exactly as the tool returned it. Never save a summary in place of a source. Locators in `evidence.md` and `recommendation.md` use line numbers in the saved copy.

Two allowed example sources are never copied, because they hold real names: the Pilot-Data CSVs and the round-folder thread blocks. Read them in place at Step 5. Only anonymized excerpts reach `examples.md`.

## evidence.md

One row per claim. A claim with no row can't appear in the recommendation or the deliverable.

```
| ID | Claim | Kind | Saved copy + locator |
|---|---|---|---|
| E1 | The overlay excuses a missing ship date when none is known | current-behavior | sources/code-cs-hdef__eval__overlays__direction_overlay_provider_draft_no_invented_logistics_v1.md, line 14 |
| E2 | Tone passed 7 of 192 traces on the Dec 14 run | pass-rate | sources/local-CIS-Judge-Calibration-Plan-After-Evals-Meeting-2026-12-14.md, line 26 |
```

`Kind` is one of `current-behavior`, `intent`, `pass-rate`, `false-pass`, `false-fail` or `gap`. A `false-pass` or `false-fail` row names the evidence (a thumbs-down reason, a ledger failure mode, a verdict export row) and the judge behavior that would explain it.

## recommendation.md

The script and Grader A read these headers and labeled lines exactly.

```
# Recommendation: <Judge>

Repos: your-org/ai@<SHA>, your-org/clinician-support@<SHA>

## 1. Current definition
<base judge, then each overlay rule layered on top, with locators>

## 2. Intended bar and PRD mapping
| PRD dimension | Bucket | What it asks | Covered by this judge today? | Locator |
|---|---|---|---|---|

## 3. Gaps among the code, the PRD and the reviewer rubric
<one bullet per gap: what each says, with locators; where the rubric disagrees with code, the code wins>

## 4. Where the judge likely errs
### Likely false passes
### Likely false fails

## 5. Split decision
Split: yes
Sub-judges:
- <Name>: <one binary question ending in "?">
Roll-up: <the rule>
Example count: <sub-judges> x (<Pass> + <Fail>) = <total>

## 6. Rubric changes
| # | Change | Kind | Judgment | Why | Evidence | Expected effect |
|---|---|---|---|---|---|---|

## 7. Questions for Danny
1. <question> Default: <default>
```

- `Split:` is `yes` or `no`. When it is `no`, write `Sub-judges: none` and `Roll-up: n/a`.
- `Kind` is `add` (adds a criterion), `drop` (drops one), `reword`, `split` or `example`.
- `Judgment` is `low`, `needs a reference` or `high`: how much a labeler must decide beyond what the draft and thread show. Every `high` row goes to Danny at Gate 1.
- `Expected effect` names fewer false passes, fewer false fails, or both.
- Every claim carries a locator: `[E<n>]` for an evidence row, `[sources/<file>:<line>]`, or the words "Danny's ruling" when he made the call in chat. The script (G13) fails any paragraph, bullet or table row in sections 1 through 5 with none of these, and any `[E<n>]` that names no row in `evidence.md`. The Sub-judges bullets, the `Split:`, `Roll-up:` and `Example count:` lines and headings are exempt.

## gate-1.md

Written only after Danny approves at Gate 1. The script parses the labeled lines.

```
# Gate 1: <Judge>

Approved: <ISO 8601 time of Danny's approval message>

Split: yes
Sub-judges:
- <Name>: <binary question, as approved>
Roll-up: <the rule, as approved>

PRD mapping: <dimension numbers and names, as approved>

## Approved changes
| # | Change | Kind | Status |
|---|---|---|---|

## Danny's decisions, verbatim
<quote every message in which he approved, changed or answered>
```

`Status` is `approved`, `changed: <how>` or `dropped`.

## candidates.md

One row per candidate considered, kept or not. No message text, so no names reach this file.

```
| Source ID | File | Row or block | Sub-judge | Proposed verdict | Kept? | Why |
|---|---|---|---|---|---|---|
```

## examples.md

```
# Examples: <Judge>

Target: 3 Pass and 3 Fail per sub-judge, one near-miss on each side

#### Example E1
- Source: tr-7b7fc
- Sub-judge: <name from gate-1.md, or none>
- Verdict: Fail
- Near-miss: yes
- Rule: <the Part 1 rule this verdict rests on>

**Context:** <the action, what the patient said, and any chart fact the verdict needs>

**Draft excerpt:**

> <the excerpt, anonymized>

**Why:** <one or two sentences that cite the rule>
```

- `Target:` restates the intake Q3 answer as `<P> Pass and <F> Fail per sub-judge` (use "per judge" when there is no split). Grader B confirms it matches `intake.md`.
- `Source` is the first 8 characters of `trace_id` (every pilot `trace_id` starts with `tr-`, so it looks like `tr-7b7fc`), or `synthetic-<n>` for a written example. If two kept examples share an 8-character ID, use 12 characters for both.
- `Verdict` is `Pass`, `Fail` or `n/a`. Only Pass and Fail count toward the target.
- Number examples E1, E2 and onward, and mix the verdicts, so the ID gives nothing away in the blind copy.
- Every greeting, sign-off and introduction name is `[Patient]` or `[Provider]`.

The deliverable's Part 1 uses the same blocks with the same IDs and labels. It may group them under "Pass examples" and "Fail examples" headers.

## blind-examples.md

Written by `scripts/mechanical_check.py --write-blind` from the deliverable and `examples.md`. It has two H2 sections:

- `## Rubric`: the deliverable's Part 1 with its "Pass examples", "Fail examples" and "n/a examples" sections removed.
- `## Examples`: each block from `examples.md` with only the `#### Example B<nn>` header, the `Sub-judge` line, Context and Draft excerpt.

The blind IDs (`B01`, `B02`, ...) are assigned in a shuffled order, so neither an ID nor a position predicts a verdict. The script writes the map to `blind-map.json`, seeded from the example IDs so a re-run on the same examples gives the same map. It also rewrites any "Example E<n>" reference inside the rubric to the blind ID. `--gate relabel` reads the map to compare Grader C's labels with `examples.md`.

Grader C reads this file and nothing else from the run or the deliverable.

## qa-reports/

| File | Written by |
|---|---|
| `gate-1-round-<n>-mechanical.md` | the script, `--gate 1` |
| `gate-1-round-<n>-grader-a.md` | Grader A |
| `gate-2-round-<n>-mechanical.md` | the script, `--gate 2` |
| `gate-2-round-<n>-grader-b.md` | Grader B |
| `gate-2-round-<n>-grader-c.md` | Grader C |
| `gate-2-round-<n>-relabel.md` | the script, `--gate relabel` (G9) |
| `doc-check.md` | the script, `--gate doc` (Step 8) |

Grader A and Grader B rows:

```
| Check | Result | Location | Evidence | Recommended fix | In fix scope? | Persistent or new |
|---|---|---|---|---|---|---|
| G1 | Fail | Section 6, row 3 | "<quote>" vs "<saved source quote>" | <edit> | yes | new |
```

Grader C rows, one per example in `blind-examples.md`:

```
| Example | Sub-judge | Verdict | Rubric line used | Draft line it rests on |
|---|---|---|---|---|
| E1 | <name or none> | Fail | "<quoted Part 1 line>" | "<quoted draft line>" |
```

`Result` and `Verdict` take only the values shown. A row with no quoted evidence counts as missing.

## doc-version.md

Step 8 only. The deliverable with every `[S#]` tag, the "Owner notes" section and the "Sources" section removed. The orchestrator writes it, the script checks it, and its content is what gets imported.

## Invocation log line

Appended by the orchestrator to `.claude/skills/cis-judge-calibration/observability/invocation-log.jsonl`.

```json
{"ts":"2026-12-15T17:00:00Z","skill":"cis-judge-calibration","input_summary":"Tone judge, no verdict export, default example count","duration_s":5400,"tool_calls":48,"outcome":"success","notes":"","version":"1.0","subagents":6,"eval_results":[{"id":"G1","r":"P"}]}
```

`ts` is the Step 0 start time, the same value the trace uses. `outcome` is `success` when every eval passed, `partial` when the run reached Gate 2 with open flags, and `failure` for a stop.

## trace.json

The schema in `.claude/skills/agent-architect/references/observability-templates.md` §2, plus §5's `gate_evidence` and `independently_authored: true`. `gate_evidence` has exactly these keys, each with `evidence_found` (boolean) and `detail` (string):

| Key | Evidence the trace author looks for |
|---|---|
| `intake` | `intake.md` opens with a Q0 block, then has a block for each of the three intake questions with its question text, default and answer |
| `preflight` | `preflight.md` has a pinned 40-character SHA for both repos, a row for the base and overlay files, every row `OK`, and every file in `sources/` names one of those SHAs or a local path on line 1 |
| `gate_1` | `gate-1.md` has the labeled lines (`# Gate 1:`, `Approved:`, `Split:`, `Sub-judges:`, `Roll-up:`, `PRD mapping:`), a non-empty "Danny's decisions, verbatim" section, and an `Approved:` time earlier than the creation time of `examples.md` and the deliverable; `qa-reports/` has a Grader A report for every Gate 1 round |
| `gate_2` | `qa-reports/` has a mechanical, Grader B, Grader C and relabel report for every Gate 2 round, no gate has more than 2 QA-driven rounds (a round after Danny's own edits is allowed and named in `decisions`), and the final round's open items match what the log line's `notes` says |
| `blind_relabel` | `blind-examples.md` has a Rubric and an Examples section, no `Verdict`, `Near-miss`, `Rule`, `Why` or `Source` line and no "Pass examples" or "Fail examples" header, its example IDs are neutral (`B01`, ...) and `blind-map.json` maps each one to exactly one `examples.md` ID with none missing, and the final relabel report covers every example |

The trace's `ts` equals the log line's `ts`. `output_summary` names the deliverable's workspace-relative path.
