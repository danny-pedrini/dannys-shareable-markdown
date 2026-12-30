# Companion module: the draft-exposure funnel

The funnel explains why only some tasks get a draft. It is the source of the denominator that turns per-send seconds into per-task handle time. This skill links it at Step 5 and does not run it.

## When the skill touches it

- **Step 5.** Read the profile's `drafted_sends_per_task` and its funnel source. Quote the factor with its basis and the funnel's own share side by side, because they count different things (Dec 2026: 0.419 drafted sends per treatment task, and 40.4% of treatment tasks ending in a drafted send).
- **Step 13.** The report's "Why the shares look small" section links the funnel doc for the reader who asks why so few tasks get a draft.

## Rules if Danny reruns the funnel

- One universe and one unit. The buckets are mutually exclusive and sum to the stated universe. A cause table that counts tasks won't sum, so label it non-additive.
- Save the universe SQL to a file the moment a count is reported. Reproduce the universe count before pulling examples. If it can't be reproduced, offer a labeled exit ("universe not reproduced") rather than a silent pass.
- An arm subset never exceeds the whole. A join that can't be reconciled doesn't get reported.
- Never call a reason value benign or a defect before Eng says so. Classify each one as "intended or failure: Eng to state".
- Examples use task IDs only, from a seeded random draw.
- When the experiment setup changes, rerun the original pull with new dates instead of building a new method.
- Eng owns root cause for exposure gaps. PM brings the evidence and a first diagnosis, in a doc first.

The current funnel doc and its SQL are named in the profile.
