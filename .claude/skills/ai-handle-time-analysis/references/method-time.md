# Method: Part 1, handle time by draft outcome and edit type

Steps 2 through 6. The profile supplies every table, column, threshold and fact. This file holds the method, which applies to any draft feature. Ledger IDs in brackets point to `Quality-of-Care/Phase-3/Analytics/skill-build/LEDGER.md`, for whoever maintains the skill. Never cite them in the report.

## Scope lines (state them in `plan.md`)

- Measure provider time on the message only, and say follow-up work is out of scope: patient replies to a consent question, replies for missing facts. Quality is analyzed separately. [L-002, L-051]
- Any headline effect needs a source query. If Danny gives one as a premise, record it as a premise, not a finding. [L-014]
- Re-anchor every step summary to the original question, and let any step challenge the plan. Revise the plan lightly, and keep earlier text with a dated decision entry. [L-285, L-286]

## Verification (Step 2)

Answer each profile question with one saved query. The profile lists the feature's own questions. Every run also asks these:

1. **How does the experiment randomize, and do the same providers appear in both arms?** Randomization by patient gives a same-provider Control arm, which becomes the main read. A pre-launch baseline is then secondary. With no Control arm, fall back to comparing outcomes inside the treatment arm with accepted drafts as the baseline, and say this design is weaker. [L-007, L-001]
2. **Who counts as a clinician?** Confirm the role filter with a count before any analysis. [profile]
3. **Does an older feature share the event stream?** If so, adjust the baseline. [profile]
4. **What known experiment bugs or logging fixes exist?** Filter by when the patient was bucketed, keep patients first logged after the fix, and drop patients logged in both arms. State the cutoff and whether the fix time is an estimate. Check the backfill has no day gaps. [L-009, L-011]
5. **How much contamination is there?** Count drafts shown to Control patients, by cohort. [L-012]
6. **Which cohorts exist?** Derive pilot and ramp cohorts from first-exposure dates, and have Danny confirm. Analyze pilot separately. [profile]
7. **Does each reference export reconcile to its source query?** Rerun the query without its `limit` and compare row counts. If an export drops a cohort, split the missing rows by cohort and time before asking the owner for a table. [L-143, L-149]
8. **Can every table be read?** Test access with one filtered query or a dry run before any row-level read of a table with message text. Ask before a row-level query. [L-144]
9. **Where does the headline handle-time metric live, and does a rebuild match it?** Name the unusable experiment phases. [L-013, L-148]
10. **Does the arm source have rows for both arms in the run window?** Save the query as `sql/arm_window.sql` and its result as one line per arm, `control <n>` and `treatment <n>`. A relaunched experiment can move to a new key and leave the old one empty. With no Control arm, set `no_control_arm` in `run-config.json`.
11. **Which models wrote drafts in the window, and where does each draft record its model?** Tag each draft by the model that wrote it, not by experiment arm, because fallbacks cross arms.

A number from a query that was not clinician-filtered or split by cohort is unusable. Mark it as unusable when you see the gap, and rerun with the filters. Never rewrite an earlier result. Add a dated correction instead. [L-005, L-043]

## Tables (Step 3)

- **One timer.** Use the same start and stop for every arm and period. The profile names the start event and the stop column. Draft-shown time compares outcomes inside the treatment arm only, because Control sends have no draft. [L-004]
- **Outcome from text, not flags.** Compute word-set Jaccard of the filled draft against the sent text. Reproduce the source column first (about 99% match at two decimals), then apply corrections. Strip the profile's placeholders and system-added blocks before comparing. Thresholds come from the profile (Dec default: accepted at 0.95 or more, edited from 0.3 to under 0.95, replaced under 0.3). [L-015, L-044]
- **Compare in the warehouse.** Compute similarity in the query that reads the draft and the sent text, so every drafted send gets an outcome and only the sample's text leaves the warehouse. Before trusting it, check that sends flagged unedited score accepted. The query returns every ID it was given. Leave `unmatched` rows out of the table, and write `asked <n>` and `unmatched <n>` to `sql/draft_match.result`.
- **Labeled sample.** When the window holds more drafted sends than the profile's labeled sample, keep a seeded hash sample of drafted sends, mark it `in_sample`, and record `sample.per_10000` and `sample.seed` in `run-config.json`. Outcome time, break-even and the task-level read use every send. Edit labels, traces, failure-mode counts and sizing use the sample. Set `sizing.drafted_sends` to the sample's drafted sends, and take drafted sends per task from the full window.
- **Model.** Fill the `model` column for every drafted row. Report acceptance and failure-mode counts by model, and say that the time fits pool models.
- **Drafts that can't be accepted.** Tag drafts that hold a slot the provider must fill, and model "changed" with and without them. [L-191]
- **Skip conditions.** A skip decided on one slice can be wrong for another. Re-check each one on the comparison group before you close it. [L-006]
- **Untyped drafts.** Keep "unknown" message type as its own type and report its share, or drop type matching. [L-049]
- Record every table's row count against its saved count query in `<run>/sql/<table>_count.result`, so `gate_checks.py tables` can compare them.

## Outcome time (Step 4)

Use `scripts/fit.py`: a weighted least-squares fit with one fixed effect per provider and cluster-robust intervals, using the standard library only.

1. **Intent-to-treat first.** Treatment against Control is the headline, because randomization protects only that read. Every other read is labeled "suggestive". Use provider effects plus a day flag. Provider-by-week effects collapse in a short window. Difficulty controls exist only on drafted rows, so leave them out of reads against Control. [L-016]
2. **Each outcome against the same provider's Control sends.** Fit one dummy per outcome (accepted, edited, replaced) against that provider's Control sends in the same weeks. This was the most useful number of the Dec run. Pool across message types, because slicing type by outcome starves power. [L-024, L-023]
3. **Break-even and ceiling.** Break-even acceptance is `N / (N - A)`, where A is the accepted effect and N is the edited and replaced effects averaged at today's ratio. It is defined only when A < 0 < N. The ceiling is `-A`, both in seconds and as a share of Control's mean. Bootstrap by resampling providers, with each copy getting its own fixed effect. Use 2,000 draws with a fixed seed and percentile intervals. Show the formula and its interval next to today's acceptance. [L-025, L-027, L-325]
4. **Ceiling language.** The ceiling and any rate above today's acceptance are upper bounds. Outcome is the provider's choice, so the split is descriptive. State the counterfactual of every ceiling, and scale it to every message, not only drafted ones. Run the selection checks: message type, difficulty fields, and treatment sends with no draft as a fourth group. [L-026, L-045]
5. **Sensitivity and concentration.** Keep all clinicians in the main read. Add a read at 10 or more drafted and 10 or more Control sends, call it the heavy-user effect, and say "underpowered" rather than lower the bar. Show every pilot result with and without its dominant providers. [L-008, L-021]
6. **Ranking.** Rank with intervals or not at all. Cells under 40 drafted sends are not ranked. [L-018]
7. **Reconcile first.** Each new step reproduces the earlier pooled estimate with the regression-weighted average before it is read. Cross-check each fit with a dense solve and one hand calculation. [L-030, L-027]
8. **Approve-and-send floor.** Report what share of message time accepted drafts take, so a UI fix is sized against it. [L-020]
9. **Claims stay inside the interval.** Never say a part explains "only part" of a total when the interval allows most of it. [L-028]

## Task-level handle time (Step 5)

1. **Window.** Include assignments ending on or after each patient's first exposure, because the task holding the exposure log can start before it. Check arm counts against the send-level table. [L-037]
2. **Five parts that sum to wall-clock:** assignment to first compose start, compose, last send to completion, time between sends, and whole tasks with no compose-bar send. Give prescribe-visit and no-message tasks their own groups. The sum check is 0 seconds. [L-039]
3. **Intervals.** Cluster two ways, by patient and by clinician, and take the wider. Report the smallest effect the read could detect on every null. [L-034, L-040]
4. **Reconcile to the experiment platform.** Try the unit first, then filters, then column swaps, with a gap table for each attempt. If a level gap stays, label the rebuild "doesn't match <platform>". Ask Eng for the CUPED lookback and covariate before quoting a CUPED delta, and check draft-shown events by arm in the covariate window. [L-038, L-041, L-042]
5. **Shares.** Report the share a part explains only when the total's interval excludes zero. Lead with seconds and with the share of Control, not the ratio. A point estimate inside a wide interval is not a check; report the gap. [L-033, L-035]
6. **Per send to per task.** Multiply by sends per task, counting every send in the task. The denominator comes from the profile, with the companion funnel as its source. [L-036]

## Edit labels (Step 6)

Reader setup and audits are in `references/reader-jobs.md`.

1. **Scrub, then read.** Profile the export by counts only. A model lists names, a script replaces them, and several pattern scans check the result. A reader flags `possible_name_leak`, the merge halts on any flag, and Danny reviews it. Never print flagged text. [L-192, L-216]
2. **Describers.** They see only the filled draft and the sent text, never the outcome, seconds or message type. Drafts are shuffled across describers. They write several free-text descriptions per draft, each at most 20 words, with no judging words (wrong, incorrect, mistake, error, fixed, corrected, better). They describe what changed, never why. [L-194, L-206]
3. **Grouper.** It builds types from descriptions without seeing drafts. There is no preset cap. A type under 40 changed drafts rolls up to its family. Fold "replaced" and "reworded" types into their families, and merge types that sit on nearly the same drafts (run an overlap matrix). A grouper that writes a keyword script must be checked by an independent assigner. [L-193, L-203, L-204, L-207]
4. **Courtesy edits by rule.** Tag greeting, opening, closing and sign-off edits from first-two-lines, last-line and sign-off rules. Rules agreed with labels at about 99%. [L-205]
5. **Pressure test, cheap to expensive.** Stage 1 is a script audit. Stage 2 is a blind second read, where a different agent sees no first pass; report the missing share by edit family. Stage 3 is a second reader assigning 150 drafts to the codebook with a forced "none fits" option. Seed edits that fit no type, or report the test as uninformative. Redo thresholds come from the profile, and they are uncalibrated. QA agents also read 40 drafts in full (about 8 per describer) for names, missed edits, invented edits and rule breaks. [L-197, L-200, L-201, L-198, L-294]
6. **Time model.** Run one regression on all drafts, with a "changed at all" term plus one term per edit type and provider fixed effects. Do not control for edit size. Count the cost of changing a draft only where an edit is the only change. Also report a changed-only read, so the fixed cost of changing drops out. State the "about N seconds over writing from scratch" conversion beside each result. [L-059, L-022, L-031, L-045]
7. **Kept against rewritten.** Edits inside kept drafts are stronger evidence than rewrites, because providers often rebuild from saved text. Split changed drafts into kept and rewritten, and flag mostly reused text before ranking. Never rank a group selected on the outcome (habitual rewriters) beside other items; label it "not sized". [L-053, L-055]
8. **Danny's hypotheses.** When Danny names one (for example, courtesy edits as a big opportunity), size it and report the result even if it disagrees. [L-032]
9. **Simulate a surface fix before ranking it.** Apply the fix to stored drafts, rescore against the sent text and report how many drafts flip. A changed draft carries about four edits, so one fix rarely flips a draft. [L-054]
10. **Flag text.** Every label-based result carries "checked by a second model and by rule, not by a person". Two models agreeing shows the codebook can be reproduced, not that it is correct. [L-196, L-202]
