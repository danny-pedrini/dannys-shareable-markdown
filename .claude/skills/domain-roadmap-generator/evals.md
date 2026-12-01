# Evals: domain-roadmap-generator

Per-step evals. Each eval runs at the gate in its Step column, before the run moves on. Gate 2 (Step 4) runs the forecast evals on the script output, before any document exists, so a scheduling error is fixed before it reaches the document. Gate 3 (Step 7) runs the document evals. Each gate's existing validation or QA subagent grades its evals in the same report, so no gate spawns an extra grader. A failure goes through the gate's fix loop in `SKILL.md`: fix, re-run the script, spawn a fresh subagent that re-checks everything, at most 2 rounds, then flag it for the user.

These evals were adopted on 2026-06-08 and 2026-06-09 with plain numeric IDs. On 2026-12-01 each took a G prefix in the same order (eval 1 became G1), so the standard checks can read them. The definitions below restate each original pass criterion; nothing about what passes changed.

## Active Evals

| ID | Name | Type | Check | Step | Grader | Added | Last Result |
|----|------|------|-------|------|--------|-------|-------------|
| G1 | initiative_data_matches_source | Generalization | Judge | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G2 | delivery_forecast_math_correct | Generalization | Judge | 4, 7 | Gate 2 validation subagent; Gate 3 QA subagent | 2026-06-08 | Not run |
| G3 | h2_savings_sum_correct | Generalization | Judge | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G4 | north_star_math_correct | Generalization | Judge | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G5 | no_fabricated_numbers | Generalization | Judge | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G6 | losses_header_present | Generalization | Code | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G7 | below_line_has_descriptions | Generalization | Code | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G8 | no_post_hj_mvp_rationale | Generalization | Code | 7 | Gate 3 QA subagent | 2026-06-08 | Not run |
| G9 | delivery_forecast_script_ran | Generalization | Code | 4 | orchestrator, from the script's exit code and output | 2026-06-09 | Not run |

## Evals by step

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| 4, Gate 2 | `delivery_forecast.py` output and its config | G9 | Gate 2 validation subagent: G2 |
| 7, Gate 3 | the generated document | none | Gate 3 QA subagent: G1, G2, G3, G4, G5, G6, G7, G8 |

## Definitions

### G1: initiative_data_matches_source

**Pass:** every initiative name, impact figure and eng estimate in the document matches the Google Sheet source exactly.
**Fail:** any initiative name, impact figure or eng estimate that differs from the sheet.
**Check type:** LLM judge

```judge
Criterion: Does every initiative name, impact figure and eng estimate in the document match the initiative sheet read in Step 2?
Pass definition: each value matches the sheet exactly.
Fail definition: any value differs; quote the document value and the sheet value.
Examples: add from real runs; do not invent.
```

**Source:** adopted 2026-06-08 as eval 1; how it was identified is not recorded. **Added:** 2026-06-08

### G2: delivery_forecast_math_correct

**Pass:** each initiative's delivery month is consistent with the stated capacity assumptions and sequencing: in the forecast output at Gate 2, and in the document at Gate 3.
**Fail:** any delivery month that the capacity assumptions and dependencies do not support.
**Check type:** LLM judge

```judge
Criterion: Is each initiative's delivery month consistent with the capacity assumptions from Step 1 and the stated dependencies?
Pass definition: an independent recalculation gives the same month for every initiative, within plus or minus 2 weeks.
Fail definition: any initiative whose month differs; give both values and the reason.
Examples: add from real runs; do not invent.
```

**Source:** adopted 2026-06-08 as eval 2; how it was identified is not recorded. **Added:** 2026-06-08

### G3: h2_savings_sum_correct

**Pass:** the H2 savings goal equals the sum of annual impact for the initiatives with 2026 delivery dates.
**Fail:** the goal differs from that sum.
**Check type:** LLM judge

```judge
Criterion: Does the H2 savings goal equal the sum of annual impact for initiatives with 2026 delivery dates?
Pass definition: the recomputed sum equals the stated goal.
Fail definition: it differs; give both numbers and the initiatives summed.
Examples: add from real runs; do not invent.
```

**Source:** adopted 2026-06-08 as eval 3; how it was identified is not recorded. **Added:** 2026-06-08

### G4: north_star_math_correct

**Pass:** the per-shipment target equals the H2 savings goal divided by annual shipment volume.
**Fail:** the stated target differs from that division.
**Check type:** LLM judge

```judge
Criterion: Does the per-shipment target equal the H2 savings goal divided by annual shipment volume?
Pass definition: the recomputed value equals the stated target, at the document's rounding.
Fail definition: it differs; give both values and the inputs.
Examples: add from real runs; do not invent.
```

**Source:** adopted 2026-06-08 as eval 4; how it was identified is not recorded. **Added:** 2026-06-08

### G5: no_fabricated_numbers

**Pass:** every metric in the goals table traces to a named data source, or is flagged `[TBD]`.
**Fail:** any metric in the goals table with no named source and no `[TBD]` flag.
**Check type:** LLM judge

```judge
Criterion: Does every metric in the goals table trace to a named data source from Step 2?
Pass definition: each metric names its source, or is flagged [TBD].
Fail definition: any metric with no source; quote it.
Examples: add from real runs; do not invent.
```

**Source:** adopted 2026-06-08 as eval 5; how it was identified is not recorded. **Added:** 2026-06-08

### G6: losses_header_present

**Pass:** a "Losses" header exists in Section 5, even when it has no entries.
**Fail:** Section 5 has no "Losses" header.
**Check type:** Code-based

```check
Type: presence
Source field: none
Target field: Section 5 of the generated document
Logic: grep Section 5 for a heading or bold label reading "Losses"; FAIL if absent.
```

**Source:** adopted 2026-06-08 as eval 6; how it was identified is not recorded. **Added:** 2026-06-08

### G7: below_line_has_descriptions

**Pass:** every appendix item has both a Description and a Current Status.
**Fail:** any appendix item missing either.
**Check type:** Code-based

```check
Type: structural
Source field: none
Target field: the "Appendix: Below-the-Line Initiatives" section
Logic: for each appendix item, confirm a non-empty Description and a non-empty Current Status; FAIL per item missing one.
```

**Source:** adopted 2026-06-08 as eval 7; how it was identified is not recorded. **Added:** 2026-06-08

### G8: no_post_hj_mvp_rationale

**Pass:** no below-the-line item uses "post-HighJump MVP enhancement" as its rationale.
**Fail:** any appendix item that does.
**Check type:** Code-based

```check
Type: absence
Source field: none
Target field: the "Appendix: Below-the-Line Initiatives" section
Logic: case-insensitive search for "post-HighJump MVP enhancement"; FAIL per hit.
```

**Source:** adopted 2026-06-08 as eval 8; how it was identified is not recorded. **Added:** 2026-06-08

### G9: delivery_forecast_script_ran

**Pass:** `delivery_forecast.py` executed successfully and produced valid JSON with a `schedule` array and a `capacity_by_month` object.
**Fail:** a non-zero exit, output that is not valid JSON, or JSON missing either key.
**Check type:** Code-based

```check
Type: structural
Source field: the Step 4 run of delivery_forecast.py
Target field: its exit code and stdout
Logic: exit code 0; stdout parses as JSON; it has a list under "schedule" and an object under "capacity_by_month". FAIL otherwise.
```

**Source:** adopted 2026-06-09 as eval 9; how it was identified is not recorded. **Added:** 2026-06-09
