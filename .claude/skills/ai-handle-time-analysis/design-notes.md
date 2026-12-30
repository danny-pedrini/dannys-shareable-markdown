# Design notes

For whoever maintains this skill. The build record (ledger, design, QA ledger) is in `Quality-of-Care/Phase-3/Analytics/skill-build/`.

## Decisions Danny made at build time (Dec 30, 2026)

- **Scope.** Both tabs of the Dec report. Readers from both VS Code (LiteLLM) and Claude Code sessions were reviewed. One profile per feature, with AI-drafted messages first. The skill ends at the report and a ranked, ticket-ready list, and filing goes through `provider-draft-failure-modes`.
- **Readers.** DeepSeek v4.1, or a newer DeepSeek, in LiteLLM. The latest Sonnet in Claude Code, as `aht-worker`.
- **Eval timing: per step.** The skill has 11 gates, so each gate runs its evals before the run moves on. Danny took this default.
- **Evals.** All 20 design-time evals and all 5 prompt fixes adopted.
- **Step-up reader.** When a key fails the agreement check, Danny can send it to a stronger model. AGENTS.md bans Opus subagents, so the step-up runs as `run_reader.py` in Danny's terminal with Opus 5.5 through LiteLLM, and GPT-6 Sol as the second choice. It is never a subagent.
- **Observability: Full.** Log, independent trace and verifier for every entry point.

## Script names: design to build

`DESIGN.md` named one script per check. The build folds them into fewer files:

| Design name | Built as |
| --- | --- |
| `preflight.py` | `gate_checks.py preflight` |
| `check_sql_saved.py` | `gate_checks.py sql-saved` |
| `check_tables.py` | `gate_checks.py tables` |
| `check_time.py` | `gate_checks.py time` |
| `check_labels.py` | `gate_checks.py labels` |
| `check_agreement.py` | `gate_checks.py agreement` |
| `check_report.py` | `gate_checks.py report` |
| `audit_reader_job.py`, `merge_reader_job.py` | `reader_job.py audit`, `reader_job.py merge` |

## Assumptions to confirm on the first real run

- `[Assumption: 90% agreement on a sample of 10 yes labels per key (needs validation)]`, from 27 of 30 labels confirmed on Dec 4.
- **Watch tier without a rate.** Danny's Watch bounds (low end at least 5%, at least 3 providers) assume a rate. Under the listing line there is no rate, so `size_and_rank.py` puts a key on Watch when it misses the line and has at least 3 providers. `[Assumption: providers-only Watch rule (needs validation)]`
- **Count pass.** Counts come from pass `p1` (temperature 0), and pass `p2` (temperature 0.7) is reported as a cross-check. The Dec run used GPT-6 Sol as the counter, so set `count_pass` to that pass when it exists.
- **Step-up scope.** A step-up job rereads only the key's candidate drafts (yes or partial in the count pass). It can remove false yeses, but it can't find drafts the first reader missed.
- **Quote check is strict.** `reader_job.py audit` fails on any quote missing from its record. If paraphrased quotes are common on the first run, ask Danny whether to allow a small miss rate.
- **Name scan.** The profile has no name list of its own, so the scan uses the scrub step's `data/scrub/names.txt` plus generic patterns for greetings with a name, emails and phone numbers.
- **E19 needs transcripts.** The report gate reads one session transcript per entry point, from `~/.claude/projects/<project>/`.

## Smoke test (Dec 30, 2026)

Every script ran on synthetic data in a scratchpad: the fits (`fit.py selftest` matches a dense solve and a hand calculation), the mock reader, the audit and merge, counts, the agreement sample, sizing, `--check`, `--numbers`, and the gate checks. Negative cases (a stray number, an unlinked ticket key, a script name, a planted name, an invented example and a Jira write call) each failed as they should. Nothing ran against real data, BigQuery or the LiteLLM gateway.

## Open items outside the skill

- Danny adds `ai-handle-time-analysis` to FANOUT_SKILLS in `~/.claude/hooks/subagent-guard.py`, or tells the next session to. Until then a session that needs more than 8 subagents stops at the 9th.
- `Quality-of-Care/Phase-3/Evals/Failure-Mode-Definition.md` still names the 10% rate floor and needs its versioned update.
