# Design notes: cis-judge-calibration

Danny approved Phases 1 and 2 (Discover and Design) on 2026-12-14. The approved design is recorded verbatim in `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/PROMPT-Build-cis-judge-calibration-Skill.md`. This file restates his decisions, then lists the choices made at build time that the prompt didn't cover.

## Danny's decisions (2026-12-14)

**Job.** For one CIS judge, compare what the judge code runs today (base judge plus overlay) with the bar the PRD live doc sets. Recommend whether to split the judge into narrower binary judges and how to change its rubric. After his approval, write the updated rubric with labeled few-shot examples in one markdown doc for two readers: [teammate], who updates the judges, and the human labelers, who learn the rubric from it.

**Goal context.** The broader effort aims to get each judge's false-pass and false-fail rates under 10% on human labels. The skill doesn't measure those rates. It writes the rubric and examples most likely to get there, plus a test plan for [teammate].

**Scope.** The skill doesn't change judge code, run judges, measure error rates, label the golden set, judge a draft's clinical correctness, or contact [teammate]. It pushes the Google Doc only when Danny asks.

**Judges.** The eight in the CIS composite (tone, coherence, direction, done in one, drives results, doctor relationship, Rx guideline adherence, groundedness) plus completeness. Semantic coverage, clinical decision quality, text lint and question answered are out of scope, and picking one stops the run. The Dec 1 file paths are hints in `references/judge-map.md`, confirmed at preflight from `overlay_config.yaml` and `spec.yaml`.

**Sources.** The calibration plan, the judge code at a pinned SHA, the PRD live doc, and the reviewer rubric, which is a starting draft and never a rule source. Also judge-specific intent docs, the bottom-up judge design doc, and named sections of Danny's two evals guides. The failure evidence is the thumbs-down analysis, the failure-mode ledger, the plan's pass rates and an optional verdict export.

**Examples.** Allowed: the Pilot-Data CSVs, the round-folder thread blocks, and labeled synthetic examples. Banned: every Few-Shot Exemplar Library version, the AI Eng change-request exemplars, and the voice guide's examples, per the PRD's judge hygiene rule. Every name becomes `[Patient]` or `[Provider]`. An example goes in only when its verdict can be decided from what it shows.

**Roll-up rule.** A split judge still counts as one judge in CIS and fails if any sub-judge fails. Each sub-judge's verdict is still reported.

**Workflow.** A gated sequential pipeline: intake, preflight, read, evidence, recommendation (Gate 1), examples, deliverable (Gate 2), evals and observability, and the Google Doc on request. The orchestrator writes every artifact, and subagents only grade.

**Eval timing.** Per-step, at Gate 1 and Gate 2, with at most 2 QA-driven rounds per gate and fresh graders each round. A round after Danny's own edits doesn't count (revised in v1.1, row 19 below).

**Subagents.** A full run needs 8: Grader A, B and C twice each, plus the trace author and the verifier, all as `local-grader`. The cap of 8 counts per session, not per run (revised in v1.1, row 19 below).

**Fix scope and boundary.** The orchestrator fixes citations and locators, wording, anonymization misses, example counts and balance, missing source IDs, and template drift. Danny decides the split, the sub-judges, the roll-up, any change that adds or drops a criterion, the PRD mapping, and any label Grader C disputes.

**Failure modes and evals.** FM1 to FM8 and evals G1 to G12, all adopted, as recorded in `evals.md`.

**Human in the loop.** Example labels graduate after 3 judges where Danny changes no label and Grader C agrees on every example, and demote on any changed label. Everything else at the gates stays flagged.

## Build-time decisions (2026-12-14)

These were not in the approved prompt. Each one is open to Danny's review.

| # | Decision | Why |
|---|---|---|
| 1 | The two example pools (Pilot-Data CSVs, thread blocks) are read in place and never copied to `sources/`. Every other local source is copied. | The pools hold real names. Copying them would spread names into new files. |
| 2 | Source IDs are the first 8 characters of `trace_id`, which is `tr-` plus 5 hex characters, extended to 12 on a collision. | Every pilot `trace_id` starts with `tr-`, so 8 characters carry only 5 that differ. |
| 3 | The script writes `blind-examples.md`. It holds Part 1 with the example sections removed, plus the example blocks with labels stripped. | Grader C needs the rubric with no labels shown, and Part 1 shows the example verdicts. A script strips the labels the same way every time. |
| 4 | G9's comparison is done by the script (`--gate relabel`), from Grader C's labels. | It keeps the verdict away from the orchestrator, which wrote the labels. |
| 5 | Example IDs are neutral (E1, E2 and onward) with verdicts mixed. | IDs like P1 or F2 would leak the verdict into the blind copy. |
| 6 | The example text lives once, in Part 1. Each Part 2 prompt names which Part 1 example IDs to insert. | Two copies drift. The checks for banned overlap, names and IDs read one set of example blocks. |
| 7 | G6 also scans introductions ("I'm <Name>, a licensed...") and "Dr. <Name>". | Provider names appear in those lines in the pilot data, not only in greetings and sign-offs. |
| 8 | G7 also checks that each `tr-` ID matches a trace in the allowed pools, that Part 1 matches `examples.md`, and that Part 2's keep-out list names every ID. | An ID that matches no pool is no real source ID. |
| 9 | G10 uses file creation times, and modified time when the deliverable already existed from an earlier run (`preflight.md` records which). | A re-run on the same judge rewrites an existing file. |
| 10 | G11 allows a failed retry to be followed by a `resume` line in `mcp-calls.jsonl` once Danny fixes access. | Otherwise a run that stopped correctly and resumed would fail G11 forever. |
| 11 | Step 8 runs the script with `--gate doc` on the stripped copy before import. It catches source tags, owner notes, Sources, repo markdown names, session references and "Danny". | It enforces the hard constraint against citing internal markdown or session artifacts in the Doc. It isn't one of the 12 evals. |
| 12 | The reviewer rubric's examples are banned as example text, in the hard constraints but not in G5. | They come from judge rules and the voice guide. Adding the rubric to G5 would trip on the stock lines it quotes from the overlays. |
| 13 | The Dec 2 proposal (`CIS-Judge-Calibration-Proposal.md`, line 31) is read every run, as the source for the under-10% goal. | The deliverable states that goal, and the calibration plan doesn't write it down. |
| 14 | GitHub links in Part 2 are checked by the Step 2 read at the pinned SHA, not by fetching the web URL. | The repos are private, so the URL can't be fetched. A successful `get_file_contents` at that SHA confirms the path exists. |
| 15 | A grader re-spawned for a missing row uses up the gate's second round. | That keeps the run within the 8-subagent cap. |
| 16 | Label graduation is tracked in a table in `feedback-log.md`, with a row added after Gate 2. | The log line is written before Danny reviews the labels, so it can't record his changes. |
| 17 | Judge code reads are saved into the run folder in the repo. | The approved run folder is in the repo. Phase 3's CLAUDE.md says not to mirror `your-org/ai`. A pinned per-run read of a few judge files is an audit copy, not a mirror, which matches the Provider-Pay UAT run folder. |
| 18 | Example verdicts may be n/a for judges that allow it. n/a examples don't count toward the target. | The labeler rubric has to teach when to mark n/a. |
| 19 | v1.1 (Dec 15, 2026): the 2-round and 8-subagent limits above are revised. A round after Danny's own edits doesn't count toward the 2, and the 8 is per session, with the count kept in `RESUME.md`. | The Tone run used 11 subagents and 3 Gate 2 rounds because Danny kept changing the rubric after the graders ran. The hook counts per session, not per run. |
| 20 | v1.1: the default split grain is the PRD dimension, and a sub-judge may be a checklist of conditions. | Danny rejected 8 sub-judges as too much overhead for labelers and the Evals team, and approved 3 checklist sub-judges. |

## Open

- No run has happened yet. The G1, G2, G4 and G9 judge definitions have no examples. Add them from the first real run.
- G5 checks the voice guide's local mirror, `Quality-of-Care/Phase-3/Requirements/Persona-Doc-AI-Drafted-Messages.md` (v0.6). Danny pointed it out on 2026-12-14, after the build had said the guide was Confluence-only. On the same day the mirror matched the page word for word (both v0.6; only two link URLs were written differently). Danny's call: the mirror stays in sync, so G5 reads the local file and the skill adds no Confluence read.
- `NAME_STOPLIST` in the script is a first guess. Tune it from the first run's G6 report.
