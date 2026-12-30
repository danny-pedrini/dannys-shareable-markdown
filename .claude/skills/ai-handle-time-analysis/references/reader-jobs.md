# Reader jobs

A reader job is any step where a model reads many drafts: describers and the second-reader assignment (Step 6), trace readers and blind QA (Step 8), the relabel (Step 9), and the agreement reread (Step 10). Danny picks the path for each job at Step 1, and the choice is recorded in `run-config.json`.

## Paths

| Path | Reader | Runs where | Notes |
| --- | --- | --- | --- |
| `litellm` | The profile's LiteLLM reader: DeepSeek v4.1, or a newer DeepSeek when the gateway lists one | `scripts/run_reader.py` in Danny's terminal | Two passes, at temperature 0 and 0.7. The sandbox cannot reach the gateway. |
| `claude_code` | The latest Sonnet, as `aht-worker` subagents | This session | One batch per agent, at most four at a time. |
| `step_up` | Opus 5.5 through LiteLLM, or GPT-6 Sol as the second choice | `scripts/run_reader.py` in Danny's terminal | Only for keys held at the agreement check, on Danny's word. Never an Opus subagent. |

What the Dec 2026 run showed about each reader:

- DeepSeek v4.1 is a good finder and a poor counter. Its two passes agreed on 661 of 1,251 draft and key pairs, so expect held keys.
- Sonnet readers produced schema-valid output and flagged leaks the scrub missed.
- GPT-6 Sol was the better counter, with 27 of 30 sampled labels right. It needs `LITELLM_TEMPERATURE=none`.

## Job folder

`<run>/data/jobs/<job>/` holds:

- `inputs/batch_NN.md`, one record per input, each opening with `## ID <id> `
- `ids.txt`, every input ID, one per line, written by the script that built the batches
- `out_<pass>/`: for `claude_code`, one `batch_NN.jsonl` per agent; for `litellm`, `labels.jsonl`
- `audit.json`, from `reader_job.py audit`
- `merged.jsonl`, from `reader_job.py merge`, only after a clean audit

## Batch sizes

- Describers: 150 drafts per agent.
- Trace readers: parts of 10 packets, and one pattern per reader file.
- Relabel on `claude_code`: 120 drafts per agent, in 3 packet files of 40.
- `litellm`: 5 drafts per call and 8 workers.

Measure 3 inputs first and resize if a reader file would pass about 500,000 tokens. Compute the expected output-file count in code before waiting on it.

## Running a `claude_code` job

1. Launch at most four `aht-worker` subagents at a time, one batch each. Each brief names its input file, its output file, the prompt file and the output schema, and says: "Write one JSON line per input ID you read, and nothing for an ID you did not read."
2. When an agent returns, check its output file exists, is valid JSON lines and covers its batch's IDs. An agent can report success with nothing on disk. Relaunch a missing batch once with a fresh agent.
3. After every batch is in, run `python3 scripts/reader_job.py audit <job-folder> --pass <pass>`.

## Running a `litellm` job

Give Danny one numbered step like this:

```
cd <repo root>
export LITELLM_BASE_URL=<gateway>/v1  LITELLM_MODEL=<model string>   # the key is already in his shell
python3 .claude/skills/ai-handle-time-analysis/scripts/run_reader.py run --job <run>/data/jobs/<job> --tag p1 --temperature 0
python3 .claude/skills/ai-handle-time-analysis/scripts/run_reader.py run --job <run>/data/jobs/<job> --tag p2 --temperature 0.7
```

The screen should end with "<n> labeled, 0 left". Danny replies "done". You never need the pasted output, because the file is on disk. Before the first real call on a new runner or prompt, run it once with `--mock`. A rerun resumes and retries only the failed inputs.

## Audit and merge (every job, both paths)

- `reader_job.py audit` checks that every ID in `ids.txt` has exactly one output row per pass, that no output ID is unknown, and that each quote appears in its input record. It writes `audit.json` and exits non-zero on any gap.
- `reader_job.py merge` runs only after a clean audit, and it stops on the first missing ID. It never creates a row for an input with no reader output.
- `reader_job.py audit --sources <counts.csv>` checks that every count row feeding sizing has `source` set to `relabel` or `rule`.
- A part file patched by hand is disclosed in `STATUS.md` and the trace.
- After any reader session, run `git status` and make sure no scratch file landed in the repo.

## Prompt files

Each job's prompt lives in `<run>/data/jobs/<job>/PROMPT-system.md`, copied from the profile's prompt path at the start of the step. The describer prompt follows `method-time.md`, "Edit labels". The trace-reader prompt follows `method-failure-modes.md`, "Discovery". The relabel prompt is the profile's relabel prompt, with the catalog regenerated from it. The agreement brief asks for one verdict per sampled label (right, borderline, wrong) with a one-line reason that quotes the record.
