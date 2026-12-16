# Feedback log: cis-judge-calibration

Record each issue Danny or a run surfaces, then the fix. Bump the version in `SKILL.md` `<iteration>` when a fix changes the skill.

## Feedback Log

<!-- Copy this block for each issue. Newest first. -->

### Issue #4
**Date:** 2026-12-16
**Reported by:** Orchestrator, at Gate 2 round 8 of the Coherence run (logged at Danny's go-ahead)
**Input:** Coherence, `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/coherence/run-2026-12-15/`, round 8
**Expected:** The relabel compare (G9) reads Grader C's verdict for each example.
**Actual:** Grader C agreed with all 20 labels in substance, but wrote verdict cells like "Fail (C4)". The script compares the Verdict cell as an exact string, so G9 failed on all 10 Fails. Grader C had to be re-spawned, which used up the gate's second QA round, and the fresh labeler then missed two Passes that all five earlier labelers had agreed on.
**Root Cause:** §3 says "Decide Pass, Fail or n/a" but never says the Verdict cell holds that one word only. `g9()` in `scripts/mechanical_check.py` doesn't normalize the cell.
**Fix:** Not applied. Options: add to §3 "The Verdict cell holds exactly one word, Pass, Fail or n/a; name the condition in the Rubric line cell," or have `g9()` read only the cell's first word. The round 9 re-spawn used the first wording, and it worked.
**Status:** 🔴 Open

### Issue #3
**Date:** 2026-12-16
**Reported by:** Danny, at the Tone revision in the Coherence run
**Input:** Tone, `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/tone/run-2026-12-14/`, round 4
**Expected:** Grader C's concerns point at real rubric gaps, and a changed rule doesn't leave a stale excerpt.
**Actual:** Grader C listed concerns on 12 of 36 examples. Five named conditions from other sub-judges, four were flaws in real drafts that don't bear on the rubric, and three were second conditions in the same sub-judge. One of those, E15 under V2, was real: the excerpt had been trimmed to what the old V4 rule needed, so it ended on a line that read as a hedge, and the full draft states a plan plainly. Danny ruled E15 a Pass and asked for the whole draft in the excerpt.
**Root Cause:** The Concerns instruction in §3 didn't limit conditions to the example's own sub-judge, and its second clause caught any contradiction with the Context. Separately, relabeling E15 after a rule change reused an excerpt cut for the old rule (Issue #2's cause, in a new form): nothing made Grader B re-read the full draft against every condition of the example's sub-judge.
**Fix:** Applied in v1.2 (2026-12-16): §3's Concerns lists only conditions of the example's own sub-judge and Context contradictions that bear on one. §2's S3 now checks every Pass against all of its sub-judge's conditions and every Fail for breaking only its cited condition, reading the whole draft. Step 5.4 says to re-read the full draft of any trimmed example whose rule changes.
**Status:** 🟢 Fixed

### Issue #2
**Date:** 2026-12-15
**Reported by:** Danny, at Gate 2 of the Tone run
**Input:** Tone, `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/tone/run-2026-12-14/`
**Expected:** The excerpt shows every line the cited rule could rest on.
**Actual:** A proposed Empathy Fail (tr-b2e9f) was trimmed to its opening sentence. The cut closing line ("feel ready to discuss starting your treatment") answered the patient's nervousness, and once Danny saw the whole draft he ruled it a Pass.
**Root Cause:** Step 5.4 says to trim the excerpt "to the lines the rule needs," but nothing makes the orchestrator check the rest of the draft for a line that would flip the verdict. Rules that can be met anywhere in the draft, such as E1 and E3, are most exposed. G5 to G8 and Grader B S3 check that the excerpt is enough to decide; none checks that the cut text doesn't decide it the other way.
**Fix:** Applied in v1.1 (2026-12-15): Step 5.4 now says, "Before trimming, read the whole draft for any line that meets or breaks the cited rule, and keep that line in the excerpt, with (...) for the gap." Grader B's S3 check now opens the pool row for every trimmed example, so a cut line can't hide (`references/grader-briefs.md` §2). The matching Fail example for S3 is not added yet; add one from the next run.
**Status:** 🟢 Fixed

### Issue #1
**Date:** 2026-12-15
**Reported by:** Danny, at Gate 2 of the Tone run
**Input:** Tone, `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/tone/run-2026-12-14/`
**Expected:** Every example, near-misses included, is clear once the written rule is applied.
**Actual:** Two near-misses (E5 and tr-b2e9f) were coin flips. The blind relabeler and Danny both passed drafts the orchestrator labeled Fail, because E1's wording didn't decide them. Danny: "These coinflips are probably not good examples for training our judges."
**Root Cause:** Step 5.3 defines a near-miss as a draft "close to the rule's line" but doesn't require the written rule to decide it. A draft that is hard for people (the rule is unclear) differs from one that is hard for the judge (a model gets it wrong but people agree), and only the second makes a good few-shot example. Coin flips also drop out of a golden set built on agreement among three labelers.
**Fix:** In this run: E1 rewritten to decide both cases, tr-b2e9f dropped, E11 made the near-miss, and a clear synthetic recap Fail added. Applied in v1.1 (2026-12-15): Step 5.3 now says, "A near-miss must be decidable from the written rule: a blind labeler would agree, and Danny wouldn't need to deliberate. If careful readers could split, bring it to Danny as a rule question, not as an example." An eval that fails any near-miss Grader C disputes is not added.
**Status:** 🟢 Fixed

### Issue #[N]
**Date:** [Date]
**Reported by:** [Who noticed the issue]
**Input:** [Which judge, which run folder]
**Expected:** [What should have happened]
**Actual:** [What actually happened]
**Root Cause:** [Why it failed, and which section of SKILL.md, a reference file, the script or evals.md should have prevented it]
**Fix:** [What was changed]
**Status:** 🔴 Open | 🟡 In Progress | 🟢 Fixed | ⚪ Won't Fix

## Label graduation

One row per run, added after Danny responds at Gate 2 (`SKILL.md`, `<human_in_the_loop>`). Labels graduate when the last 3 rows cover 3 different judges, each with 0 labels changed and G9 passed, and Danny agrees. Any label he changes demotes them.

| Date | Judge | Run folder | Labels Danny changed | Final G9 | Status after this run |
|---|---|---|---|---|---|
| 2026-12-15 | Tone | `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/tone/run-2026-12-14/` | 2 (E5 and tr-b2e9f) | Pass (round 3, 30 of 30) | Flagged. Danny changed labels, so no graduation. |
| 2026-12-16 | Coherence | `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/coherence/run-2026-12-15/` | 0 (he ruled on examples and rules across rounds; E7 and E16 were swapped, E5 kept a Fail and was reworked in round 8, E12 and E14 kept Pass) | Fail (round 9, 18 of 20: E12 and E14 missed; Danny accepted G9 as open). Round 8 agreed 20 of 20 in substance but failed the script on verdict-cell format (Issue #4) | Flagged. G9 didn't pass, so this isn't a clean row toward graduation. |
| 2026-12-16 | Groundedness | `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/groundedness/run-2026-12-15/` | 0 (E9 kept a Fail after Grader C's mismatch; E10 was swapped from tr-dc600 to synthetic-3, a replacement rather than a relabel) | Pass (round 2, 10 of 10) | Flagged. Clean on labels, but Grader C disagreed on E9 in round 1, so graduation still waits for 3 clean rows and Danny's agreement. |
| 2026-12-16 | Direction | `Quality-of-Care/Phase-3/Evals/Judge-Calibration-for-CIS/direction/run-2026-12-15/` | 0 (he ruled on E1, E4, E5, E6 and E12 after round 1: E1 stayed Fail with a dose-change sentence added to D1, E4, E5 and E12 stayed Pass, E6 unchanged; E14 was swapped to tr-ca63b before the Gate 2 grading, after G5 caught shared text, a replacement rather than a relabel) | Pass (round 2, 16 of 16) | Flagged. Clean on labels, but Grader C disagreed on E1 in round 1, so graduation still waits for 3 clean rows across 3 different judges and Danny's agreement. |

## Performance Tracking

Pulled from `observability/invocation-log.jsonl` and the table above at each periodic review. No extra logging.

| Metric | How to measure | Target |
|---|---|---|
| First-round pass rate | Runs where every eval passed in round 1 of both gates, over all runs | Rising over time |
| Gate 1 adoption | Recommendations Danny approved without changing the split or a criterion | Rising over time |
| Label agreement | Examples where Grader C matched the label, over all examples | Every example |
| Recurring failures | Eval IDs that fail in more than one run | Falling over time |
