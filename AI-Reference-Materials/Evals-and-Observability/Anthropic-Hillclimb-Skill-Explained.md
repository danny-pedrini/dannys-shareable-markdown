# Anthropic's Hill-Climbing Skill, Explained

**A loop that improves a skill or AI app one change at a time against an eval, with a wall that stops it from grading its own homework.**

*Reference diagrams for `/claude-api hillclimb`. See also: [AI Evals guide](AI-Evals-Ultimate-Guide-for-PMs.md), [LLM Judges guide](AI-LLM-Judges-Ultimate-Guide-for-PMs.md), [Karpathy Autoresearch](../Agents-and-Loops/PMs-Guide-to-Karpathy-Autoresearch.md), [Autonomous Loop Architecture](../Agents-and-Loops/Autonomous-Loop-Architecture-Diagram.md).*

> **Source:** Anthropic, [`skills/claude-api/shared/evals/eval-hillclimb.md`](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/claude-api/shared/evals/eval-hillclimb.md) in the `anthropics/skills` repo, read in full at commit `c82f95bc` on 2026-12-16. Install steps come from the repo's [README](https://github.com/anthropics/skills/blob/main/README.md) and plugin marketplace file. Diagrams and the vocabulary mapping are my own reading of the guide.

---

## The idea in one paragraph

Think of tutoring a student with practice exams. You give a test, see what they missed, teach one lesson, and test again. The risk is that you end up teaching the exact answers to the practice test, so the student aces it and does no better on the real exam. The hill-climbing guide is mostly about preventing that. It splits your golden dataset into a practice pile and a final-exam pile. The thing that proposes fixes only ever reads the practice pile, and only the final-exam score counts.

---

## Translating the guide's terms into your vocabulary

The guide uses its own words for ideas you already have names for in this folder.

| Hill-climb guide says | Your term | Where you learned it |
|---|---|---|
| Eval set, cases | Golden dataset | AI Evals guide, curriculum |
| Transcripts | Traces | Observability guide, Aparna loop |
| Grader | Code-based eval or LLM-as-judge | LLM Judges guide |
| Train split | Dev set, the "practice exam." Not the Judges guide's Training Set, which is the few-shot "cheat sheet." | LLM Judges guide, Step 3 |
| Test split | Test set or holdout, the "final, proctored exam" | LLM Judges guide, Step 3 |
| Analyzer reads failures and names the one behavior costing the most | Error analysis: open coding, then picking the top failure mode | AI Evals guide, Analyze step |
| Step 4.5 categorization | Axial coding: clustering failures by root cause | AI Evals guide |
| Grader disagreement | "Was my eval wrong, or was my agent wrong?" and judge alignment (TPR/TNR) | Aparna loop, LLM Judges guide |
| Artifact gap | Roughly a specification issue (the instruction or fact was missing) | Three Gulfs |
| Structural failure | Roughly a generalization issue (the rule is there but the model didn't follow it) | Three Gulfs |
| `change.md`, `narrative.md`, status table | Experiment log | Autoresearch guide |
| Keep or revert the patch | `git commit` or `git reset` | Autoresearch guide |
| Harness paths (frozen runner and grader) | `prepare.py`, the file the agent can't touch | Autoresearch guide |
| Guardrail metrics | Guardrails | Evals and observability guides |
| Noise floor | No existing term. How much the score wobbles when you run identical code twice. A change smaller than this is a coin flip. | New |

---

## Who's who

```
 ┌──────────────┬─────────────────────────────────────────────────────────────────┐
 │ YOU          │ Set the goal, scope, off-limits list, and budget. Approve the   │
 │              │ plan before anything is edited.                                 │
 ├──────────────┼─────────────────────────────────────────────────────────────────┤
 │ ORCHESTRATOR │ The main Claude Code session. Applies changes, launches runs,   │
 │              │ keeps the experiment log. Sees SCORES ONLY while choosing       │
 │              │ changes; reads traces only for the final report.                │
 ├──────────────┼─────────────────────────────────────────────────────────────────┤
 │ ANALYZER     │ A fresh subagent every round. Does error analysis on TRAIN      │
 │              │ traces only, then proposes exactly one change.                  │
 ├──────────────┼─────────────────────────────────────────────────────────────────┤
 │ RUNNER       │ Your eval script. Runs every case in the background and saves   │
 │              │ a trace and a score for each one.                               │
 ├──────────────┼─────────────────────────────────────────────────────────────────┤
 │ GRADER       │ Code-based eval or LLM-as-judge. The only thing that holds the  │
 │              │ answer key. The skill under test can never read it.             │
 └──────────────┴─────────────────────────────────────────────────────────────────┘
```

---

## The full flow

```
═════════════════════════════════════════════════════════════════════════════════════
 PHASE 0 · IS THERE A RULER?                                                 Step 0
═════════════════════════════════════════════════════════════════════════════════════

   Is there an eval script you can run from the command line that runs the skill
   on a fixed golden dataset and prints a score?
        │
        ├── NO ──► STOP. Run /claude-api build-eval first.
        │          "Hill-climbing without an eval is just editing and hoping."
        │
        └── YES ─► Every run must save, per case: the full trace, the model that
                   answered, token usage, and the grade, all from the SAME call.
                        │
                        ▼
═════════════════════════════════════════════════════════════════════════════════════
 PHASE 1 · IS THE RULER STRAIGHT?                                          Step 0.5
 All of these must pass before round 1. A climb on a broken eval improves nothing.
═════════════════════════════════════════════════════════════════════════════════════

   ┌─ 1. CAN THE EVAL SEE THE WIN? ─────────────────────────────────────────────┐
   │    noise floor  = how much the score wobbles on identical runs             │
   │    headroom     = best possible score minus the baseline                   │
   │    smallest win = the smallest gain you would act on                       │
   │    Noise floor bigger than headroom or smallest win? ──► add reps or cases │
   ├─ 2. IS THE MECHANISM WIRED? ───────────────────────────────────────────────┤
   │    Prove the tool, file, or memory the score depends on works end to end.  │
   │    A setting that never reaches the model makes every round a no-op.       │
   ├─ 3. DOES THE HEADLINE RECOMPUTE? ──────────────────────────────────────────┤
   │    Rebuild the score yourself from the raw per-case rows. A number that's  │
   │    too good is a measurement bug until a hand check says otherwise.        │
   ├─ 4. IS THE GRADER FAIR?  (judge alignment) ────────────────────────────────┤
   │    Read the worst baseline failures: output, judge reasoning, expected     │
   │    answer. Fix a wrong rubric or answer key and re-grade the saved traces. │
   │    Sort every zero into "the harness broke" or "it really failed."         │
   ├─ 5. WHAT ACTUALLY ANSWERED? ───────────────────────────────────────────────┤
   │    Read the model name from the response, not the config. Confirm retries  │
   │    back off and get counted instead of hidden.                             │
   ├─ 6. ONLY IF THE PROMPT BUILDS SOMETHING THAT GETS SCORED ──────────────────┤
   │    Rebuild it a few times with no change. That spread is the bar any       │
   │    change has to clear.                                                    │
   └────────────────────────────────────────────────────────────────────────────┘
                        │
                        ▼
═════════════════════════════════════════════════════════════════════════════════════
 PHASE 2 · AGREE ON THE PLAN                                              Steps 1-2
 Nothing gets edited until YOU say yes.
═════════════════════════════════════════════════════════════════════════════════════

   GOAL (pick one)                        Sets the target metric for every round.
   ┌─────────────────────────────────┐    Every other metric becomes a GUARDRAIL:
   │ ▸ Raise the quality score       │    it must not get worse by more than
   │ ▸ Cut cost, hold quality        │    the noise floor.
   │ ▸ Cut latency, hold quality     │
   │ ▸ Move to a new model, recover  │
   └─────────────────────────────────┘

   SCOPE TABLE
   ┌───────────────────────────────┬─────────────────────────────────────────┐
   │ WILL CHANGE (what you allow)  │ WON'T TOUCH                             │
   ├───────────────────────────────┼─────────────────────────────────────────┤
   │ System prompt or SKILL.md     │ The answer key, which lives in the      │
   │ Reference files the skill     │   grader only                           │
   │   reads                       │ Anything you put on the off-limits list │
   │ Tool descriptions             │   (a required disclaimer, a tone rule)  │
   │ Model, effort, max tokens     │                                         │
   │ Harness code, if you allow it │                                         │
   └───────────────────────────────┴─────────────────────────────────────────┘
   Frozen files: you name the runner and grader files up front. Any edit to
   one stops the loop until you've seen the diff and approved it.

   WHO APPLIES CHANGES
     ▸ Default: Claude applies each change, you review the results
     ▸ Or: you approve each round's diff before it runs. The guide recommends
       this for medical, legal, or customer-facing copy.

   STOP RULE (also your check-in cadence)
     ▸ Until plateau: the target barely moves for 3+ rounds in a row (default)
     ▸ One round at a time
     ▸ N rounds, then check in

   BUDGET (only if cost matters)
     total ≈ (rounds + 1 baseline) × reps × cost of one full pass
                        │
                        ▼
═════════════════════════════════════════════════════════════════════════════════════
 PHASE 3 · SPLIT THE DATA, TAKE A BASELINE                                   Step 3
═════════════════════════════════════════════════════════════════════════════════════

                          GOLDEN DATASET (every case)
                                      │
             split at random, balanced by category, NEVER by score
                      ┌───────────────┴───────────────┐
                      ▼                               ▼
          ┌───────────────────────┐       ┌───────────────────────┐
          │        TRAIN          │       │         TEST          │
          │   "practice exam"     │       │  "proctored final"    │
          │                       │       │   (the holdout)       │
          │  Analyzer reads these │       │  Scored every round   │
          │  traces every round   │       │  Never read by        │
          │                       │       │  whoever picks a fix  │
          └───────────────────────┘       └───────────────────────┘
                      └───────────────┬───────────────┘
                                      ▼
            BASELINE: run the untouched skill on ALL cases × reps
              ▸ save an environment fingerprint (commit, model, lockfile)
              ▸ train and test baselines should agree; if not, re-split
              ▸ the answer key lives in the grader only

   Margin of error for a pass rate ≈ 1 / √(cases × reps)
       25 test cases × 2 reps ≈ ±14 points      50 × 2 ≈ ±10 points

   Small golden dataset? Don't split. Score everything every round, add reps,
   and label results "directional," not proof.

   Large one (about 150+ cases)? You can carve out a third slice. A
   validation slice picks each round's winner, and the test slice stays
   untouched until the very end. The guide says most evals don't need this.
                        │
                        ▼
═════════════════════════════════════════════════════════════════════════════════════
 PHASE 4 · THE LOOP:  analyze ► apply ► run ► record ► decide                Step 4
═════════════════════════════════════════════════════════════════════════════════════

  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ A. ANALYZE   fresh ANALYZER subagent, error analysis on TRAIN only          │
  │                                                                             │
  │   Gets:    train traces, train scores, each train case's score history,     │
  │            the current skill, scope and off-limits list, this round's       │
  │            target, and the guardrail metrics it must not make worse         │
  │   Does:    sorts by the target metric, reads the worst traces plus a few    │
  │            of the best, names the ONE failure mode that costs the most      │
  │   Returns: one change as a diff, plus                                       │
  │            ▸ verbatim quotes from the traces that motivated it              │
  │            ▸ how many cases show the failure mode and what it costs         │
  │            ▸ or "even a full fix would land inside the noise floor"         │
  │   Rules:   fix the BEHAVIOR, never paste wording from specific cases.       │
  │            Fix the root (rewrite a section, add a missing rule), not one    │
  │            reworded line. One hypothesis per round.                         │
  └──────────────────────────────────────┬──────────────────────────────────────┘
                                         ▼
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ B. APPLY   ORCHESTRATOR                                                     │
  │   ▸ De-fluff: cut platitudes like "be careful" or "think step by step"      │
  │   ▸ Approve-each-round mode? Show you the diff and wait for a yes           │
  │   ▸ Edit the real files; save vN/change.patch and a full snapshot           │
  │   ▸ Touched a frozen harness file? ──► loop stops until you OK the diff     │
  └──────────────────────────────────────┬──────────────────────────────────────┘
                                         ▼
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ C. RUN   RUNNER, in the background                                          │
  │   Three cheap gates first, one case each:                                   │
  │     ▸ setting change? confirm the model accepted it                         │
  │     ▸ print cases × reps × model × cost; must match the approved plan       │
  │     ▸ canary: compare one case's errors and speed to the baseline           │
  │   Then: EVERY case, train AND test, × reps. The same set every round.       │
  └──────────────────────────────────────┬──────────────────────────────────────┘
                                         ▼
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ D. RECORD   ORCHESTRATOR writes the experiment log                          │
  │   ▸ Confirm every row landed (cases × reps) before reading any score        │
  │   ▸ Add a status-table row, rewrite narrative.md, rebuild report.html       │
  │   ▸ Score jumped more than the change could explain? Flag it SUSPICIOUS     │
  │     and hand-check outputs. A gamed judge looks exactly like a breakthrough.│
  │   ▸ Track "did the mechanism fire" apart from "did the score move"          │
  └──────────────────────────────────────┬──────────────────────────────────────┘
                                         ▼
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ E. DECIDE   the TEST score rules (see the keep-or-revert table below)       │
  │                                                                             │
  │      KEEP ──► becomes the new baseline       REVERT ──► undo the patch      │
  └────────┬───────────────────────────┬────────────────────────────┬───────────┘
           │                           │                            │
     still climbing          no real gain for a              stop rule hit
           │                 few rounds in a row                    │
           ▼                           ▼                            ▼
     back to A.               PHASE 4.5 (stalled)            PHASE 5 (report)


═════════════════════════════════════════════════════════════════════════════════════
 PHASE 4.5 · STALLED? SORT THE FAILURES BEFORE GRINDING                    Step 4.5
 This is axial coding: a fresh analyzer buckets every remaining TRAIN failure.
═════════════════════════════════════════════════════════════════════════════════════

  ┌───────────────────┬────────────────────────────────┬──────────────────────────┐
  │ BUCKET            │ WHAT IT LOOKS LIKE             │ WHAT TO DO               │
  ├───────────────────┼────────────────────────────────┼──────────────────────────┤
  │ Skill gap         │ The model never had the fact   │ Keep looping. This is    │
  │ (~specification   │ or rule; you see it guessing   │ what the loop is for.    │
  │  issue)           │                                │                          │
  ├───────────────────┼────────────────────────────────┼──────────────────────────┤
  │ Grader wrong      │ Output looks right but the     │ Fix the judge, then      │
  │ ("was my eval     │ judge fails it, or the prompt  │ re-grade EVERY round.    │
  │  wrong?")         │ and rubric ask different things│ Ranking flipped? Discuss │
  │                   │                                │ restarting from baseline.│
  ├───────────────────┼────────────────────────────────┼──────────────────────────┤
  │ Harness broke     │ Timeout, auth error, or an     │ Fix the harness. Leave   │
  │                   │ empty output scored as a zero  │ those cases out of the   │
  │                   │                                │ score until it's fixed.  │
  ├───────────────────┼────────────────────────────────┼──────────────────────────┤
  │ Structural        │ The rule IS in the skill but   │ Reorganize: merge        │
  │ (~generalization  │ the model didn't reach it, or  │ duplicates into one      │
  │  issue)           │ the same miss repeats          │ table, split a huge file,│
  │                   │                                │ fix the routing.         │
  ├───────────────────┼────────────────────────────────┼──────────────────────────┤
  │ Just noise        │ Identical runs flip pass/fail  │ Report best so far. Add  │
  │                   │ as much as the rounds move     │ reps or change targets.  │
  └───────────────────┴────────────────────────────────┴──────────────────────────┘

  A long tail of tiny gaps, each too small to measure alone? Run one BREADTH
  PASS that covers them all in one round. It's the only time the loop bends
  the one-change-per-round rule.


═════════════════════════════════════════════════════════════════════════════════════
 PHASE 5 · REPORT AND HAND BACK                                              Step 5
═════════════════════════════════════════════════════════════════════════════════════

   The files are left at the round that won on TEST.

   HEADLINE:  test score, baseline ──► winner, each with its margin of error.
              Inside the noise? It says so plainly and recommends NOT merging.

   ALSO IN THE REPORT
     ▸ per-round table with train and test side by side (a widening gap = overfit)
     ▸ each kept change tagged [REQUIRED] (fixes something broken) or
       [TUNE] (a judgment call you can decline)
     ▸ failure taxonomy: refusals vs harness errors vs timeouts vs real misses
     ▸ a few before-and-after trace pairs so you can judge with your own eyes
     ▸ what to try next
     ▸ serves more than one model? the winner gets re-run on each one
```

---

## The wall: what each role can see

This table is why the final number means anything. The guide calls the train/test wall "the result's credibility."

```
                         TRAIN traces   TEST traces   Scores        Answer key
                         ────────────   ───────────   ──────        ──────────
   ANALYZER                  ✔              ✘         train only        ✘
   ORCHESTRATOR              ✘*             ✘*        all               ✘
   GRADER                    ✔              ✔         writes them       ✔
   THE SKILL UNDER TEST    (it produces the outputs)    ✘               ✘
   YOU                       ✔              ✔         all               ✔

   * While choosing changes. After the loop ends, it reads a few baseline and
     winner traces to build the report's before-and-after pairs.
```

You can look at test traces to build trust in the result. Writing a fix based on what you saw in one breaks the wall, because test content has then informed a change.

---

## Keep or revert

```
   TRAIN     TEST          VERDICT
   ─────     ────          ─────────────────────────────────────────────────────
   up        up            KEEP, if the test gain clears the noise floor
   up        flat          REVERT. The change memorized the practice exam.
   down      flat/down     REVERT before stacking anything on top of it
   down      up            Probably noise. Keep only if it repeats on a re-run.
   tie       tie           Prefer the later round
```

---

## What's on disk: the experiment log

The loop saves everything so a new session can pick up where the last one stopped. The autoresearch guide's point applies here too: the log of what was tried and failed is worth as much as the winning prompt.

```
 .claude/hillclimb/<flow>/
 │
 ├── _state.json        current round, best round, the train/test case IDs,
 │                      goal, guardrails, frozen harness paths
 ├── metrics.md         what each metric means
 ├── narrative.md       status table + one paragraph on what's winning and why,
 │                      rewritten after every round
 ├── report.html        visual report: score trends, side-by-side traces, diffs
 ├── trajectory/
 │   └── scores.tsv     one row per case, one column per round
 │
 ├── baseline/
 │   ├── results.jsonl  one row per case per rep: grade, model, tokens, cost
 │   ├── summary.json
 │   └── traces/        one full trace per case per rep
 │
 ├── v1/
 │   ├── change.md      the analyzer's rationale, with quoted traces
 │   ├── change.patch   the exact diff, so it can be reverted cleanly
 │   ├── <snapshot>     the full skill file after this round's change
 │   ├── results.jsonl
 │   ├── summary.json
 │   └── traces/
 │
 └── v2/ ...
```

A sample status-table row, in the guide's format:

```
 | round | change (one line)   | test | train | $/run | spend |
 |-------|---------------------|------|-------|-------|-------|
 | 0     | baseline            | 0.62 | 0.60  | $2.60 |  2.60 |
 | 1     | when-to-search rule | 0.70 | 0.73  | $2.97 |  9.70 |
```

---

## How it compares to autoresearch

Same core loop (change, score, keep or revert), more guard rails.

| | Autoresearch (your guide) | Hill-climb guide |
|---|---|---|
| Keep rule | Score went up | The test score went up by more than the noise floor |
| Who proposes changes | The one agent running the loop | A fresh analyzer each round, reading train traces only |
| Held-out data | Not part of the PM setup in your guide | Required unless the set is small |
| Eval trust check | Not covered in your guide | Phase 1, before round 1 |
| Other metrics | One score | Guardrails that must not get worse |
| When stuck | Not covered in your guide | Sort failures by cause first (Phase 4.5) |
| Frozen files | `prepare.py`, `program.md` | Runner and grader, enforced by a hash check |

---

## Applying it to a skill in this repo

1. Build a golden dataset of inputs for the skill, and keep the answer key or rubric in the grader only.
2. Prove the graders are fair first. Your judge calibration work (agreement with human labels) is exactly this step.
3. Split at random into train and test. For an expensive skill with only a handful of inputs, skip the split and treat results as directional.
4. Run the skill on every input, with reps, and score the outputs.
5. Do error analysis on train outputs only, then pick one failure mode and fix its root cause.
6. Re-run everything. The test score decides keep or revert, using the table above.
7. Repeat until the stop rule, sort failures by cause when stuck, and report the test change from baseline.

---

## How to get the skill

### Use it as-is

On 2026-12-16, Claude Code's skill list in this workspace included a built-in `claude-api` skill with the same description as the one in Anthropic's repo. I didn't confirm that the built-in copy has the hill-climb subcommands. Try typing:

```
/claude-api build-eval      ← if you don't have an eval yet
/claude-api hillclimb       ← once you have one
```

If your Claude Code version doesn't recognize those subcommands, install the current version from Anthropic's plugin marketplace:

```
/plugin marketplace add anthropics/skills
/plugin install claude-api@anthropic-agent-skills
```

### Read it

- The hill-climbing guide: [eval-hillclimb.md](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/evals/eval-hillclimb.md)
- Its companions in the same folder: [build-eval.md](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/evals/build-eval.md) (making the eval), [eval-audit.md](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/evals/eval-audit.md) (the full trust checklist), and [cost-hillclimb.md](https://github.com/anthropics/skills/blob/main/skills/claude-api/shared/evals/cost-hillclimb.md) (the cost-cutting version)
- The skill's entry point, which maps each subcommand to its guide: [claude-api/SKILL.md](https://github.com/anthropics/skills/blob/main/skills/claude-api/SKILL.md)

### Make it your own

The skill is Apache 2.0 licensed, so you can copy and change it as long as the license file stays with it.

1. Download the `skills/claude-api/shared/evals/` folder from the repo. It holds the four guides above plus a `report/` folder with the runner scaffold and report builder.
2. Put it in a new skill folder in this repo, for example `.claude/skills/skill-hillclimb/`, along with `skills/claude-api/LICENSE.txt`.
3. Write a short `SKILL.md` with a `name`, a `description` that says when to use it, and one instruction: read `eval-hillclimb.md` and follow it.
4. Fix the cross-references. The guide points at files outside `evals/` (`shared/model-migration.md`, `shared/cost-optimization.md`, `shared/latency-optimization.md`, and the model price table in the main `SKILL.md`). Copy the ones you want or cut the references.
5. Adapt it to how you work. Three changes to consider:
   - The guide asks questions through the multiple-choice question tool. You prefer one numbered batch in chat, so swap that instruction.
   - The guide assumes the thing being tuned is an app that calls the Claude API. To tune one of your skills, the runner has to run the skill once per input and save the output and trace. [Assumption: a headless `claude -p` call per input would work as that runner (needs validation)]
   - The guide's full HTML viewer isn't in the public repo, only the lite report builder. The guide falls back to the lite one on its own.
6. Note the commit you copied from (`c82f95bc` was current on 2026-12-16) so you can compare against later versions.
