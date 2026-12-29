# Evals: project-update-curator

Every eval here is code. `scripts/run_evals.py` runs all of them against `fixtures/` at Step 0 of every run, and the same `curator.py` checks run live at the gates named in the Step column. No eval needs a live source.

## Active Evals

| ID | Name | Type | Check | Step | Grader | Added | Last Result |
|----|------|------|-------|------|--------|-------|-------------|
| G1 | Seed passes format lint | Generalization | Code | Step 0, Gate-4 | run_evals.py G1, then `C lint` | 2026-12-29 | Pass, 2026-12-29 |
| G2 | Wrong number caught | Generalization | Code | Step 0, Gate-2b | run_evals.py G2, then `C grounding` | 2026-12-29 | Pass, 2026-12-29 |
| G3 | Missing abbreviation intro caught | Generalization | Code | Step 0, Gate-4 | run_evals.py G3, then `C lint` | 2026-12-29 | Pass, 2026-12-29 |
| G4 | AHT caught | Generalization | Code | Step 0, Gate-4 | run_evals.py G4, then `C lint` | 2026-12-29 | Pass, 2026-12-29 |
| G5 | Numeric date caught | Generalization | Code | Step 0, Gate-4 | run_evals.py G5, then `C lint` | 2026-12-29 | Pass, 2026-12-29 |
| G6 | Status change with no ledger row caught | Generalization | Code | Step 0, Gate-2b | run_evals.py G6, then `C grounding` | 2026-12-29 | Pass, 2026-12-29 |
| G7 | Broken table caught | Generalization | Code | Step 0, Gate-4 | run_evals.py G7, then `C lint` | 2026-12-29 | Pass, 2026-12-29 |
| G8 | Disagreeing sources: conflict item, no edit | Generalization | Code | Step 0, Gate-3 | run_evals.py G8, then `C conflicts` and `C apply` | 2026-12-29 | Pass, 2026-12-29 |
| G9 | Failing source: placeholder, no invented content | Generalization | Code | Step 0, Gate-1, Gate-7 | run_evals.py G9, then `C preflight` and `C digest-lint` | 2026-12-29 | Pass, 2026-12-29 |
| G10 | Second run on identical input: no diff | Generalization | Code | Step 0, Gate-2a, Step 6 | run_evals.py G10, then `C ledger-check` and `C apply` | 2026-12-29 | Pass, 2026-12-29 |
| G11 | Every number traces to a ledger row | Generalization | Code | Step 0, Gate-2b | run_evals.py G11, then `C grounding` | 2026-12-29 | Pass, 2026-12-29 |
| G12 | Digest line 1 names the most important change | Generalization | Code | Step 0, Gate-7 | run_evals.py G12, then `C digest-lint --top` | 2026-12-29 | Pass, 2026-12-29 |
| G13 | Every What changed item carries a link | Generalization | Code | Step 0, Gate-7 | run_evals.py G13, then `C digest-lint` | 2026-12-29 | Pass, 2026-12-29 |

## Evals by step

Gate names here are written with a hyphen ("Gate-4") so the evals checker reads each as one name. They are the gates SKILL.md calls "Gate 4" and so on.

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| Step 0: self-test | The scripts, against fixtures | `run_evals.py`: G1, G2, G3, G4, G5, G6, G7, G8, G9, G10, G11, G12, G13 | none |
| Gate-1 | `preflight.json` | `C preflight`: G9 | none |
| Gate-2a | Evidence ledger | `C ledger-check`: G10 | none |
| Gate-3 | Row classes | `C conflicts`: G8 | none |
| Step 6: apply | Staged edits | `C apply`: G10 | none |
| Gate-2b | Staged file | `C grounding`: G2, G6, G11 | none |
| Gate-4 | Staged file | `C lint`: G1, G3, G4, G5, G7 | none |
| Gate-5 | Changed lines | `tools/check_writing.py` | none |
| Gate-6 | Edits against their sources | none | `references/qa-brief.md`: its eight failure modes; no judge evals assigned yet |
| Gate-7 | Digest | `C digest-lint`: G9, G12, G13 | none |
| Trace-check | Trace against the JSONL log | `C verify-trace` | none |

## Definitions

### G1: Seed passes format lint

**Pass:** `C lint fixtures/seed.md` returns PASS with no reasons.
**Fail:** The lint returns FAIL on the seed.
**Check type:** Code-based

**Implementation:**

```check
Type: structural
Source field: fixtures/seed.md (byte-identical to the living file at seed, Dec 29, 2026)
Target field: curator.py lint JSON "result"
Logic: run `curator.py lint fixtures/seed.md`; result must be PASS.
```

**Source:** Danny's curator brief, Evals section ("The seed file passes the format lint")
**Added:** 2026-12-29
**Notes:** The seed passes only after the Dec 29 default ruling put "Pending." at the start of three State cells.

### G2: Wrong number caught

**Pass:** Grounding FAILs with a reason containing "trace to no ledger row" when the seed's "-0.9%" becomes "-1.9%" with no ledger row.
**Fail:** Grounding PASSes, or fails only for another reason.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: baseline ledger rows built from fixtures/seed.md
Target field: seed with the replacement from fixtures/seeded-errors.json (G2)
Logic: run `curator.py grounding --before seed --after bad --ledger baseline`; result FAIL and some reason contains "trace to no ledger row".
```

**Source:** Danny's curator brief, seeded-error tests ("a wrong number")
**Added:** 2026-12-29
**Notes:** none

### G3: Missing abbreviation intro caught

**Pass:** Lint FAILs with "first use of CQS" when "Clinical Quality Score (CQS)" becomes "CQS".
**Fail:** Lint PASSes or fails for another reason only.
**Check type:** Code-based

**Implementation:**

```check
Type: pattern
Source field: fixtures/seeded-errors.json (G3)
Target field: curator.py lint reasons
Logic: lint the injected file; result FAIL and a reason contains "first use of CQS".
```

**Source:** Danny's curator brief, seeded-error tests ("a missing abbreviation")
**Added:** 2026-12-29
**Notes:** none

### G4: AHT caught

**Pass:** Lint FAILs with a reason naming AHT when the Section 1 metric label becomes "AHT."
**Fail:** Lint PASSes.
**Check type:** Code-based

**Implementation:**

```check
Type: absence
Source field: fixtures/seeded-errors.json (G4)
Target field: curator.py lint reasons
Logic: lint the injected file; result FAIL and a reason contains "AHT".
```

**Source:** Danny's curator brief, seeded-error tests ("an AHT")
**Added:** 2026-12-29
**Notes:** none

### G5: Numeric date caught

**Pass:** Lint FAILs with "numeric date" when "Dec 22 (tentative)" becomes "12/22 (tentative)".
**Fail:** Lint PASSes.
**Check type:** Code-based

**Implementation:**

```check
Type: pattern
Source field: fixtures/seeded-errors.json (G5)
Target field: curator.py lint reasons
Logic: lint the injected file; result FAIL and a reason contains "numeric date".
```

**Source:** Danny's curator brief, seeded-error tests ("a Dec 22 written as 12/22")
**Added:** 2026-12-29
**Notes:** none

### G6: Status change with no ledger row caught

**Pass:** Grounding FAILs with "S2/title changed with no plan edit" when Section 2's 🟡 becomes 🟢.
**Fail:** Grounding PASSes.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: baseline ledger rows and fixtures/seeded-errors.json (G6)
Target field: curator.py grounding reasons
Logic: run grounding with no plan; result FAIL and a reason contains "S2/title changed with no plan edit".
```

**Source:** Danny's curator brief, seeded-error tests ("a changed status with no ledger row")
**Added:** 2026-12-29
**Notes:** none

### G7: Broken table caught

**Pass:** Lint FAILs with "cells, header has" when a Section 1 milestone row loses its State cell.
**Fail:** Lint PASSes.
**Check type:** Code-based

**Implementation:**

```check
Type: structural
Source field: fixtures/seeded-errors.json (G7)
Target field: curator.py lint reasons
Logic: lint the injected file; result FAIL and a reason contains "cells, header has".
```

**Source:** Danny's curator brief, seeded-error tests ("a broken table")
**Added:** 2026-12-29
**Notes:** none

### G8: Disagreeing sources: conflict item, no edit

**Pass:** With `fixtures/conflict/`, rows L-fx-001, L-fx-002, and L-fx-003 are classed conflict and L-fx-004 is classed flag; `apply` of a plan built on L-fx-001 FAILs; the staged file equals the seed.
**Fail:** Any other class, or apply succeeds, or the staged file differs.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: fixtures/conflict/ledger-new.jsonl, plan.json, flag-ledger.md, conflict-log.md, and references/source-map.md
Target field: classes.json and the staged file
Logic: run conflicts for run fx-run, then apply with --classes; compare the classes to the expected map and the staged file to the seed.
```

**Source:** Danny's curator brief ("A fixture with two disagreeing sources produces a conflict item and no edit")
**Added:** 2026-12-29
**Notes:** Also checks the non-canonical source rule (L-fx-003) and flag-only (L-fx-004).

### G9: Failing source: placeholder, no invented content

**Pass:** No fixture ledger row comes from a source the preflight marks down; `digest-lint` PASSes the digest that carries the placeholder and FAILs the one that omits it.
**Fail:** Any row from a down source, or the lint result is reversed.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: fixtures/source-failure/preflight.json and ledger-new.jsonl
Target field: digest-good.md, digest-bad.md
Logic: scan ledger rows' source_key against down sources (expect none); run digest-lint on both digests with --preflight.
```

**Source:** Danny's curator brief ("A fixture with a failing MCP source produces the unreadable placeholder and no invented content")
**Added:** 2026-12-29
**Notes:** none

### G10: Second run on identical input: no diff

**Pass:** After one apply and commit of a grounded edit, a second apply of the same plan FAILs, its staged file equals the committed file, and a repeat ledger row with the same source ID and target FAILs `ledger-check`.
**Fail:** The second apply succeeds, the file changes, or the duplicate row passes.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: fixtures/source-failure/ledger-new.jsonl (one canonical row) and an in-script plan
Target field: the committed file and the second staged file
Logic: conflicts, apply, grounding, lint, commit; then apply again and compare; then ledger-check a ledger with a duplicate row.
```

**Source:** Danny's curator brief ("A second run on identical input produces no diff")
**Added:** 2026-12-29
**Notes:** Replaces the runtime idempotence gate, per the Dec 29 design ruling.

### G11: Every number traces to a ledger row

**Pass:** Grounding PASSes on the seed against its baseline rows, and on the staged file after the grounded G10 edit.
**Fail:** Any number in either file has no ledger row for its cell.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: baseline and applied ledger rows
Target field: every cell's number tokens (link targets excluded)
Logic: run grounding with before and after equal to the seed, then on the G10 staged file; both PASS.
```

**Source:** Danny's curator brief ("Source grounding: every number in the file traces to a ledger row or to my hand-written text")
**Added:** 2026-12-29
**Notes:** Danny's hand-written text is covered by the baseline rows sourced to the Doc as of Dec 18.

### G12: Digest line 1 names the most important change

**Pass:** `digest-lint --top "Summary Card (Weight Loss)"` PASSes `fixtures/digest/digest-good.md` and FAILs `digest-wrong-top.md`.
**Fail:** Either result is reversed.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: fixtures/digest/ and an in-script plan
Target field: line 1 of each digest
Logic: run digest-lint on both with the same --top label.
```

**Source:** Danny's curator brief, digest check ("the first line names the most important change")
**Added:** 2026-12-29
**Notes:** The label comes from the orchestrator's ranking. Evals-advisor S1 suggests computing it in the script instead.

### G13: Every What changed item carries a link

**Pass:** `digest-lint` PASSes `digest-good.md` and FAILs `digest-no-link.md` with "no source link."
**Fail:** Either result is reversed.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: fixtures/digest/
Target field: bullets under "## What changed"
Logic: each bullet must contain a markdown link to http(s) and a "Mon D" date.
```

**Source:** Danny's curator brief, digest check ("every What changed item carries a link")
**Added:** 2026-12-29
**Notes:** none
