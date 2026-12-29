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
| G12 | Digest line 1 names the most important change | Generalization | Code | Step 0, Gate-7 | run_evals.py G12, then `C digest-lint` | 2026-12-29 | Pass, 2026-12-29 |
| G13 | Every What changed item carries a link | Generalization | Code | Step 0, Gate-7 | run_evals.py G13, then `C digest-lint` | 2026-12-29 | Pass, 2026-12-29 |
| G14 | Changed date or goal caught | Generalization | Code | Step 0, Gate-2b | run_evals.py G14, then `C grounding` | 2026-12-29 | Pass, 2026-12-29 |
| G15 | Open-flag row: classed flag, edit refused | Generalization | Code | Step 0, Gate-3, Step 6 | run_evals.py G15, then `C conflicts` and `C apply` | 2026-12-29 | Pass, 2026-12-29 |
| G16 | Doc sync keeps a Doc edit and an unpasted local edit apart | Generalization | Code | Step 0, Step 2 | run_evals.py G16, then `C doc-diff` | 2026-12-29 | Pass, 2026-12-29 |
| G17 | Failed source keeps its watermark | Generalization | Code | Step 0, Step 8 | run_evals.py G17, then `C advance` | 2026-12-29 | Pass, 2026-12-29 |
| G18 | Other Doc row is never Danny's edit | Generalization | Code | Step 0, Gate-3, Step 6 | run_evals.py G18, then `C conflicts` and `C apply` | 2026-12-29 | Pass, 2026-12-29 |
| G19 | Preflight runs against the real source map | Generalization | Code | Step 0, Gate-1 | run_evals.py G19, then `C preflight` | 2026-12-29 | Pass, 2026-12-29 |
| G20 | Plain inbox row can't change a locked cell | Generalization | Code | Step 0, Gate-3, Step 6 | run_evals.py G20, then `C conflicts` and `C apply` | 2026-12-29 | Pass, 2026-12-29 |

## Evals by step

Gate names here are written with a hyphen ("Gate-4") so the evals checker reads each as one name. They are the gates SKILL.md calls "Gate 4" and so on.

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| Step 0: self-test | The scripts, against fixtures | `run_evals.py`: G1, G2, G3, G4, G5, G6, G7, G8, G9, G10, G11, G12, G13, G14, G15, G16, G17, G18, G19, G20 | none |
| Gate-1 | `preflight.json` | `C preflight`: G9, G19 | none |
| Step 2: doc sync | The Doc against the local file and the last-seen copy | `C doc-diff`: G16 | none |
| Gate-2a | Evidence ledger | `C ledger-check`: G10 | none |
| Gate-3 | Row classes | `C conflicts`: G8, G15, G18, G20 | none |
| Step 6: apply | Staged edits | `C apply`: G10, G15, G18, G20 | none |
| Gate-2b | Staged file | `C grounding`: G2, G6, G11, G14 | none |
| Gate-4 | Staged file | `C lint`: G1, G3, G4, G5, G7 | none |
| Gate-5 | Changed lines | `tools/check_writing.py` | none |
| Gate-6 | Edits against their sources | none | `references/qa-brief.md`: its eight failure modes; no judge evals assigned yet |
| Gate-7 | Digest | `C digest-lint`: G9, G12, G13 | none |
| Step 8: commit | Watermarks | `C advance`: G17 | none |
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

**Pass:** `digest-lint` picks the top item itself from `classes.json`, `plan.json`, and the living file, then checks line 1 against the allowed names for that item's project. All seven cases hold:
- With one Current number edit on Summary Card (Weight Loss), `digest-good.md` PASSes and `digest-wrong-top.md` (it names Provider Pay) FAILs.
- With a new Provider Pay conflict added, which outranks a Current number edit, `digest-good.md` FAILs and `digest-top-conflict.md` PASSes.
- With `--committed no`, a gate failure is on top, and `digest-good.md` FAILs because line 1 names no gate or source.
- On a seed read as of Jan 6, 2027, passed milestone dates (Sections 1, 2, 3, and 5) outrank that conflict, so `digest-wrong-project.md` (it leads with Section 4) FAILs and `digest-good.md` PASSes.
**Fail:** Any case comes out the other way.
**Check type:** Code-based

**Implementation:**

```check
Type: presence
Source field: fixtures/digest/, an in-script plan, and in-script classes.json files
Target field: line 1 of each digest, against PROJECT_NAMES in curator.py
Logic: run digest-lint with --plan, --classes, and (for the passed-date case) --file and --today; compare each result to the expected one.
```

**Source:** Danny's curator brief, digest check ("the first line names the most important change")
**Added:** 2026-12-29
**Notes:** Rewritten Dec 29 for evals-advisor S1, which Danny approved: the script ranks the items instead of taking a label from the orchestrator, and the `--top` argument is gone. When items tie, naming any tied project passes.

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

### G14: Changed date or goal caught

**Pass:** Grounding FAILs with "changed with no plan edit" for a seed in which "Jan 20" becomes "Jan 27" in Section 2's full rollout row, and for a seed in which Section 5's goal "30%" becomes "15%". Both cases must be caught.
**Fail:** Either seed PASSes grounding, or fails only for another reason.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: fixtures/seeded-errors.json (two G14 cases) and baseline ledger rows
Target field: curator.py grounding reasons
Logic: run `curator.py grounding --before seed --after bad --ledger baseline` for each case; result FAIL and some reason names the cell with "changed with no plan edit".
```

**Source:** Evals-advisor design report, Dec 29 (E14), approved by Danny. G6 seeds only a status emoji, so dates and goals had no fixture.
**Added:** 2026-12-29
**Notes:** The runner treats the two cases as one eval, and the eval passes only when both are caught.

### G15: Open-flag row: classed flag, edit refused

**Pass:** In `fixtures/conflict/`, row L-fx-004 (draft acceptance, an open flag) is classed flag, and `apply` of `plan-flag.json`, an edit built on that row, FAILs with "not classed edit-ok" and leaves the staged file equal to the seed.
**Fail:** The row gets any other class, or the apply succeeds, or the staged file differs.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: fixtures/conflict/ledger-new.jsonl, flag-ledger.md, and plan-flag.json
Target field: classes.json and the staged file
Logic: run conflicts for run fx-run, then apply the flag plan with --classes; compare the class of L-fx-004 to flag and the staged file to the seed.
```

**Source:** Evals-advisor design report, Dec 29 (E15), approved by Danny. Split out of G8, which bundles the conflict and flag checks.
**Added:** 2026-12-29
**Notes:** G8 still asserts the L-fx-004 class. G15 adds the refused edit.

### G16: Doc sync keeps a Doc edit and an unpasted local edit apart

**Pass:** With a Doc that changed one cell since last seen (First 100 chart audit Current) and a local file that changed another (time per task Current), `doc-diff` lists the first as a doc edit and the second as waiting for paste, and lists nothing as needing a call.
**Fail:** Either cell is misclassed, or an extra cell appears.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: fixtures/seed.md, used as the last-seen copy, with one replacement for the Doc and another for the local file
Target field: doc-diff JSON (doc_edits, waiting_for_paste, doc_edits_needing_call)
Logic: build the three files in a temp folder, run `curator.py doc-diff`, compare the two cell lists.
```

**Source:** Evals-advisor design report, Dec 29 (E16), approved by Danny.
**Added:** 2026-12-29
**Notes:** Guards the two ways doc sync can fail: losing Danny's Doc edit, or undoing the curator's own edit that he hasn't pasted yet.

### G17: Failed source keeps its watermark

**Pass:** `advance` with one source marked `read: failed`, one `read: ok`, and one `status: down` moves only the `read: ok` source's watermark.
**Fail:** The failed or down source's watermark moves, or the clean one doesn't.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: an in-script state file and preflight file
Target field: watermarks in the state file after `curator.py advance`
Logic: compare each watermark to its expected value ("old" for the failed and down sources, the run start for the clean one).
```

**Source:** Evals-advisor design report, Dec 29 (E17), approved by Danny.
**Added:** 2026-12-29
**Notes:** A moved watermark on a failed read would skip that window on the next run.

### G18: Other Doc row is never Danny's edit

**Pass:** A ledger row with source type doc and a source key other than the living Doc, aimed at a locked cell, is classed proposal. An edit of kind doc-sync built on it FAILs at `apply`, and the staged file equals the seed. A row from the living Doc's key on a locked cell is classed edit-ok.
**Fail:** The other-Doc row is classed edit-ok, or `apply` accepts it, or the living-Doc row is not edit-ok.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: in-script ledger rows L-fx-301 (launch brief key) and L-fx-302 (living Doc key)
Target field: classes.json and the staged file
Logic: run conflicts for a fixture run, then apply a doc-sync plan built on L-fx-301; compare classes and the staged file.
```

**Source:** Danny, Dec 29 handoff: "new A (a non-living Doc row is never Danny's edit)"
**Added:** 2026-12-29
**Notes:** Only the Doc named in `LIVING_DOC_KEY` carries Danny's own text. Any other Google Doc is ordinary evidence.

### G19: Preflight runs against the real source map

**Pass:** A preflight file built from every source key in `references/source-map.md` passes `C preflight`. The same file with one key removed FAILs with "was not tested". With a Required source marked down it FAILs with "required source". The map lists at least 30 sources, and the living Doc is Required.
**Fail:** Any of those results differs.
**Check type:** Code-based

**Implementation:**

```check
Type: structural
Source field: references/source-map.md, the real file
Target field: curator.py preflight JSON
Logic: read the Sources table with the script's own parser, build three preflight files, run `curator.py preflight` on each.
```

**Source:** Danny, Dec 29 handoff: "new B (preflight runs against the real source map)"
**Added:** 2026-12-29
**Notes:** Catches a source-map edit that breaks the table parse, which would make Gate 1 pass without testing anything.

### G20: Plain inbox row can't change a locked cell

**Pass:** A ledger row with source type inbox, aimed at a locked cell, is classed proposal. A ruling edit built on it FAILs with "source_type ruling", a doc-sync edit built on it FAILs, and the staged file equals the seed both times.
**Fail:** The row is classed edit-ok, or either `apply` succeeds.
**Check type:** Code-based

**Implementation:**

```check
Type: comparison
Source field: in-script ledger row L-fx-303
Target field: classes.json and the staged files
Logic: run conflicts for a fixture run, then apply a ruling plan and a doc-sync plan built on L-fx-303; compare classes and staged files to the seed.
```

**Source:** Danny, Dec 29 handoff: "new C (a locked cell can't change on a plain inbox row)"
**Added:** 2026-12-29
**Notes:** Danny's pasted facts stay inbox rows. Only a note that records him deciding something is a ruling row.
