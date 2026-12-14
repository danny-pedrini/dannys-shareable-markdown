# Feedback log: cis-judge-calibration

Record each issue Danny or a run surfaces, then the fix. Bump the version in `SKILL.md` `<iteration>` when a fix changes the skill.

## Feedback Log

<!-- Copy this block for each issue. Newest first. -->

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

## Performance Tracking

Pulled from `observability/invocation-log.jsonl` and the table above at each periodic review. No extra logging.

| Metric | How to measure | Target |
|---|---|---|
| First-round pass rate | Runs where every eval passed in round 1 of both gates, over all runs | Rising over time |
| Gate 1 adoption | Recommendations Danny approved without changing the split or a criterion | Rising over time |
| Label agreement | Examples where Grader C matched the label, over all examples | Every example |
| Recurring failures | Eval IDs that fail in more than one run | Falling over time |
