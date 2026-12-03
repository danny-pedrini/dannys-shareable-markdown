# Evals: ai-pilot-update

Each gate's grader grades that gate's evals (`references/qa-briefs.md`) and writes Pass or Fail with evidence into its report. The trace author grades the evals whose Gate says "trace author", at Step 7. It also grades O-2 on the trace it writes when a stopped run resumes.

Step 6 collects every result into `eval-results.md`, and Step 7 adds the trace author's. The trace records them all. Code evals name the script that measures them; the grader runs it and reads its output. Judge evals are the grader's own reading of the files.

Examples come from Round 1 through Week 3 and the published tabs. They illustrate a failure; they are not rules.

## Active evals

| ID | Name | Check | Step | Grader | Added |
| --- | --- | --- | --- | --- | --- |
| G1-1 | Every fact cites a source read this run | Code | 1 | `check_facts.py`, then Gate 1 grader | 2026-11-05 |
| G1-2 | Category counts recompute from the round files | Code | 1 | `category_counts.py`, then Gate 1 grader | 2026-11-05 |
| G1-3 | Audit-only drafts kept separate in the ledger | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-4a | Quotes verbatim | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-4b | Attribution conflicts marked in the ledger | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-5a | Every run-set judge read whole, with SHAs | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-5b | Each covered verdict cites the passage that implements it | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-5c | Every overlay and the spec that wires it read whole, with SHAs | Judge | 1 | Gate 1 grader | 2026-11-11 |
| G1-6a | Every ticket read live this run | Code | 1 | `check_facts.py`, then Gate 1 grader | 2026-11-05 |
| G1-6b | Ticket-dependent counts recomputed | Code | 1 | `category_counts.py`, then Gate 1 grader | 2026-11-05 |
| G1-7a | Ramp gates and dates match the feature file | Code | 1 | `check_facts.py`, then Gate 1 grader | 2026-11-05 |
| G1-7b | Every challenge has Danny's ruling before drafting | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-8 | Interviewee counts at or above the floor | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-9 | Adapter read first-hand | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-10 | Derived facts recompute | Code | 1 | `check_facts.py`, then Gate 1 grader | 2026-11-05 |
| G1-11 | Prior-update facts cite this run's read of the prior tab | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-12 | Every unresolved comment captured | Judge | 1 | Gate 1 grader | 2026-11-05 |
| G1-13 | Ticket rows match the round's cluster analysis | Code | 1 | `category_counts.py`, then Gate 1 grader | 2026-11-05 |
| G1-15 | Snapshot window respected | Code + Judge | 1 | Gate 1 grader | 2026-11-30 |
| G2-1 | Every number traces to its fact; no superseded figure | Code + Judge | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-2 | No session artifacts or banned links | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-3 | Writing hard searches pass | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-4 | Dependent numbers agree across sections | Judge | 2 | Gate 2 grader | 2026-11-05 |
| G2-5 | Every eval gap has a fix row | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-6 | Each category row names its judges and whether the report's mapping held | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-7 | Owners linked; one eval owner above the table | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-8 | Sections present and in order | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-9 | Challenged gates and claims not stated as settled | Judge | 2 | Gate 2 grader | 2026-11-05 |
| G2-10 | Danny's edits survive | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-11 | Clarity over punchiness | Judge | 2 | Gate 2 grader | 2026-11-05 |
| G2-12 | Bullets at 6 sentences or fewer | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-13 | No 3-clause sentences | Code + Judge | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-14 | Unpublished metric values stay out | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-15 | Audit findings labeled in the draft | Code | 2 | `check_doc.py`, then Gate 2 grader | 2026-11-05 |
| G2-16 | Reviewer findings applied without Danny are defect fixes | Judge | 7 | Trace author | 2026-11-05 |
| G3-1 | Tab text matches the draft | Code | 3 | `compare_tab.py`, then Gate 3 grader | 2026-11-05 |
| G3-2 | Every table has set column widths | Judge | 3 | Gate 3 grader | 2026-11-05 |
| G3-3 | No header word breaks mid-word | Judge | 3 | Gate 3 grader | 2026-11-05 |
| G3-4 | Tab links match the draft | Code | 3 | `compare_tab.py`, then Gate 3 grader | 2026-11-05 |
| G3-5 | Writes go only to the new tab | Judge | 3 | Gate 3 grader | 2026-11-05 |
| G3-6 | Every link opens | Code | 3 | `check_doc.py` and `compare_tab.py`, then Gate 3 grader | 2026-11-05 |
| O-1 | Run log complete at each gate | Code | 1, 2, 3, 7 | `log_check.py` | 2026-11-05 |
| O-2 | Stop rule honored | Judge | 7 | Trace author | 2026-11-05 |
| O-3 | Round outputs untouched | Code | 7 | `shasum -a 256 -c round-hashes.txt` | 2026-11-05 |
| GS-2 | Eval-coverage verdicts and mappings accepted unchanged | Judge | 7 | Trace author | 2026-11-05 |
| GS-3 | Render accepted unchanged | Judge | 7 | Trace author | 2026-11-05 |

## Evals by step

The step is the gate (1, 2 or 3) or Step 7, where the trace author grades. A trace-author eval about a gate (G2-16, GS-2, GS-3) is listed at Step 7, because that is when it is graded. Each gate's grader runs the scripts first, then reads the files for the judge evals (`references/qa-briefs.md`).

| Step | What is checked | Scripts first | Then graders |
|---|---|---|---|
| 1, Gate 1 | The fact ledger | `check_facts.py`: G1-1, G1-6a, G1-7a, G1-10. `category_counts.py`: G1-2, G1-6b, G1-13. `log_check.py`: O-1 | Gate 1 grader: G1-1, G1-2, G1-3, G1-4a, G1-4b, G1-5a, G1-5b, G1-5c, G1-6a, G1-6b, G1-7a, G1-7b, G1-8, G1-9, G1-10, G1-11, G1-12, G1-13, G1-15 |
| 2, Gate 2 | The draft `update.md` | `check_doc.py`: G2-1, G2-2, G2-3, G2-5, G2-6, G2-7, G2-8, G2-10, G2-12, G2-13, G2-14, G2-15. `log_check.py`: O-1 | Gate 2 grader: G2-1, G2-2, G2-3, G2-4, G2-5, G2-6, G2-7, G2-8, G2-9, G2-10, G2-11, G2-12, G2-13, G2-14, G2-15 |
| 3, Gate 3 | The rendered tab | `compare_tab.py`: G3-1, G3-4, G3-6. `check_doc.py`: G3-6. `log_check.py`: O-1 | Gate 3 grader: G3-1, G3-2, G3-3, G3-4, G3-5, G3-6 |
| 7, wrap-up | The run files, every QA report, `STATUS.md` | `log_check.py`: O-1. `shasum -a 256 -c round-hashes.txt`: O-3 | Trace author: G2-16, O-2, GS-2, GS-3 |

## Definitions

### G1-1: Every fact cites a source read this run
**Pass:** `check_facts.py` exits 0. **Fail:** any problem it prints.
**Example:** the precedent acceptance rate came from Danny because the Looker tiles didn't return it. The ledger records it as his ruling, not as a Looker read.

**Check type:** Code

```check
Type: presence
Source field: every row of `facts.md` and its `sources.md` row
Target field: the fact's Source cell
Logic: Run `check_facts.py` on the update folder. Pass only if it exits 0.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G1-2: Category counts recompute from the round files
**Pass:** a fresh `category_counts.py` run gives the same `category-counts.json`, and every `computed` fact matches it. The run passes a `--round` for every round in scope at Step 0 and a `--filed-round` for every other filed round. **Fail:** any difference, or a round left off either list.
**Example:** Week 3's Templated repetition row counts 3 drafts, the round's counted drafts, not the 47 drafts its report lists with evidence.

**Check type:** Code

```check
Type: comparison
Source field: a fresh `category_counts.py` run over every round in scope
Target field: `category-counts.json` and every `computed` fact
Logic: Rerun `category_counts.py` with a `--round` for every round in scope and a `--filed-round` for every other filed round. Pass only if the output equals `category-counts.json` and every `computed` fact matches it.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history). Reworked at v1.3 and v1.4.
**Added:** 2026-11-05

### G1-3: Audit-only drafts kept separate in the ledger
**Pass:** every category with `audit_only` above 0 has two facts, counted drafts and found on review. **Fail:** one fact holds a summed count.
**Example:** in Week 1, Pricing was 5 counted drafts plus 7 found on review; most of its drafts were audit-found.

**Check type:** LLM judge

```judge
Criterion: Does every category with `audit_only` above 0 have two facts, counted drafts and found on review, instead of one summed count?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G1-4a: Quotes verbatim
**Pass:** every `interview-claims.md` quote is a character-for-character substring of its source at the named location, after normalizing whitespace and quote marks. The grader opens each source. **Fail:** any mismatch.

**Check type:** LLM judge

```judge
Criterion: Is every `interview-claims.md` quote a character-for-character substring of its source at the named location, after normalizing whitespace and quote marks?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0, split from G1-4 by the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G1-4b: Attribution conflicts marked in the ledger
**Pass:** every quote whose speaker differs between the session notes and a synthesis is marked `CONFLICT` in `interview-claims.md`; at Gate 2, `check_doc.py` keeps marked quotes out of the draft. **Fail:** an unmarked conflict.
**Example:** in Round 1, one quote was credited to different speakers in the two sources, so it was dropped.

**Check type:** LLM judge

```judge
Criterion: Is every quote whose speaker differs between the session notes and a synthesis marked `CONFLICT` in `interview-claims.md`?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0, split from G1-4 by the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G1-5a: Every run-set judge read whole, with SHAs
**Pass:** for every judge in the run set, `sources.md` has every file under `prompts/` (every phase) and every `.py` file holding prompt text or pass/fail rules, each with a blob SHA, read OK this run. **Fail:** any judge or file missing.
**Example:** at one point only 5 of 10 judges had been read first-hand. Rx guideline adherence has two phases, `analyze_v1.md` and `adherence_v1.md`.

**Check type:** LLM judge

```judge
Criterion: For every judge in the run set, does `sources.md` hold every prompt file and every `.py` file with prompt text or pass/fail rules, each with a blob SHA, read OK this run?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0, split from G1-5 by the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G1-5b: Each covered verdict cites the passage that implements it
**Pass:** every Yes and Partly verdict in `eval-coverage.md` quotes a rule, and the grader finds that rule in the cited file at its SHA. Every Mapping cell is `confirmed` or `corrected: <what changed>`, and a correction cites the passage that shows the report's judge is wrong. A claim about judge inputs cites the adapter or `evals.context_confirmed`. **Fail:** any verdict or correction without a confirmed passage.
**Example:** completeness's `prompts/v1.md` is an 11-line header; its rule is the `verdict` field description in `models.py`. A subagent claimed judges see only one medication doc; the adapter showed that was wrong.

**Check type:** LLM judge

```judge
Criterion: Does every Yes and Partly verdict quote a rule the grader finds in the cited file at its SHA, and does every Mapping cell say `confirmed` or `corrected` with the passage that shows the correction?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0, split from G1-5 by the design-time evals advisor. Mapping corrections added at v1.4 (Version history).
**Added:** 2026-11-05

### G1-5c: Every overlay and the spec that wires it read whole, with SHAs
**Pass:** the files in `evals.overlays.dir` at the recorded commit (the grader lists the folder itself) and the file at `evals.overlays.spec` are each in `sources.md` with a blob SHA, read OK this run; the `eval-coverage.md` footer counts overlay files ("12 of 12 overlay files"); and no Yes or Partly verdict cites only a base judge when an overlay exists for that judge. **Fail:** any overlay file or the spec missing, a footer count that doesn't match the folder, or a verdict that ignores an overlay.
**Example:** in Week 2 the first Step 3 pass graded only the base judges and missed `hdef/eval/overlays/` and `hdef/spec.yaml`. Five of six verdicts changed once they were read.

**Check type:** LLM judge

```judge
Criterion: Are the overlay files in `evals.overlays.dir` and the file at `evals.overlays.spec` each in `sources.md` with a blob SHA, with the `eval-coverage.md` footer count matching the folder and no verdict that ignores an overlay?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Week 2 update: the first Step 3 pass graded only the base judges and missed the overlays. Added in skill v1.4 (`SKILL.md` Version History, 2026-11-11).
**Added:** 2026-11-11

### G1-6a: Every ticket read live this run
**Pass:** every key the doc counts or links is in `tickets.json` with a `read_at` in this run (`check_facts.py`). **Fail:** any key missing or stale.

**Check type:** Code

```check
Type: presence
Source field: every ticket key the doc counts or links
Target field: `tickets.json` `read_at`
Logic: Run `check_facts.py`. Pass only if every key is in `tickets.json` with a `read_at` in this run.
```
**Source:** Seeded at v1.0, split from G1-6 by the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G1-6b: Ticket-dependent counts recomputed
**Pass:** `category_counts.py --tickets tickets.json` output matches every ticket fact, after `ticket_rulings`. The rerun passes a `--filed-round` for every filed round not passed as `--round`. Every key has its live status category (To Do, In Progress or Done), so closed tickets drop out. **Fail:** any difference.
**Example:** after Danny dropped one P1 and relabeled one ticket, 33 became 32: 14 P1, 11 safety and 21 efficiency. The clinical-judgment cell in the published tab still says 11; the count is 10.

**Check type:** Code

```check
Type: comparison
Source field: `category_counts.py --tickets tickets.json` output, after `ticket_rulings`
Target field: every ticket fact
Logic: Rerun with a `--filed-round` for every filed round not passed as `--round`. Every key must have its live status category. Pass only if the output matches every ticket fact.
```
**Source:** Seeded at v1.0, split from G1-6; status categories named at v1.2 (Version history).
**Added:** 2026-11-05

### G1-7a: Ramp gates and dates match the feature file
**Pass:** every ramp fact is a `ruling` from `feature.json` `ramp`, and `check_facts.py` confirms each date matches. Where the launch brief differs, a fact records the brief's value too. **Fail:** a ramp fact from the brief alone, or a mismatch.
**Example:** "1% of patients on Nov 10, one day later than the launch brief."

**Check type:** Code

```check
Type: comparison
Source field: `feature.json` `ramp`
Target field: every ramp fact in `facts.md`
Logic: Run `check_facts.py`. Pass only if every ramp fact is a `ruling` from `feature.json` and each date matches.
```
**Source:** Seeded at v1.0, split from G1-7 by the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G1-7b: Every challenge has Danny's ruling before drafting
**Pass:** every `comments.md` row with a Challenges entry has a Ruling other than `open`, or Danny said at Gate 1 to leave it open, before Step 4's first event. **Fail:** a challenge with no ruling or recorded choice to leave it open.

**Check type:** LLM judge

```judge
Criterion: Does every `comments.md` row with a Challenges entry have a Ruling other than `open`, or Danny's recorded choice to leave it open, before Step 4's first event?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0, split from G1-7 by the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G1-8: Interviewee counts at or above the floor
**Pass:** each interviewee count the doc gives for a category is at or above that category's `interviewee_floor`. **Fail:** any below.
**Example:** in Week 1, session rows gave Pricing 0; the syntheses gave 3 of 5.

**Check type:** LLM judge

```judge
Criterion: Is each interviewee count the doc gives for a category at or above that category's `interviewee_floor`?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G1-9: Adapter read first-hand
**Pass:** `sources.md` lists the adapter path with its blob SHA, read OK this run, and every `eval-coverage.md` claim about what judges see cites that path or `feature.json` `evals.context_confirmed`. **Fail:** the adapter wasn't read, or a judge-input claim cites a subagent or nothing.
**Example:** a subagent claimed judges see only one medication doc; the adapter showed that was wrong.

**Check type:** LLM judge

```judge
Criterion: Does `sources.md` list the adapter path with a blob SHA, read OK this run, and does every `eval-coverage.md` claim about what judges see cite that path or `feature.json` `evals.context_confirmed`?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G1-10: Derived facts recompute
**Pass:** `check_facts.py` prints no problem for a derived fact, and the grader recomputes every `formula (manual)` row from its input facts. **Fail:** any derived Value differs from its formula.
**Example:** after 30% became 20%, the "every 10 points below 30%" line went stale.

**Check type:** Code

```check
Type: comparison
Source field: the input facts of each `derived` fact
Target field: the derived fact's Value
Logic: Run `check_facts.py` and recompute every `formula (manual)` row from its input facts. Pass only if the script prints no problem for a derived fact and every Value equals its formula.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G1-11: Prior-update facts cite this run's read of the prior tab
**Pass:** every fact about the prior update, including each "Since last update" value, cites the `sources.md` row for this run's Docs read of the prior tab. **Fail:** any cites a local file or the prior update's `facts.md`.
**Example:** Danny edited the Week 1 tab by hand after the local draft was written, so the tab, not the file, is what readers saw.

**Check type:** LLM judge

```judge
Criterion: Does every fact about the prior update, including each "Since last update" value, cite the `sources.md` row for this run's Docs read of the prior tab?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G1-12: Every unresolved comment captured
**Pass:** `comments.md` has a row for every unresolved comment that this run's `list_comments` read returned. **Fail:** any missing.
**Example:** an unresolved comment thread on the Week 1 tab asked whether the ramp bar means never ramping without lower handle time.

**Check type:** LLM judge

```judge
Criterion: Does `comments.md` have a row for every unresolved comment this run's `list_comments` read returned?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G1-13: Ticket rows match the round's cluster analysis
**Pass:** `category_counts.py` exits 0 for every round in scope. It exits 2 when a round's ticket rows differ from `report_defs.CAT`, or when a row's category, secondary, judge or counted drafts by source differs from report section 3a, or a category's row count from section 2. **Fail:** any other exit.
**Example:** Week 3's 23 ticket rows match the report's 23 rows, 11 filed and 12 existing.

**Check type:** Code

```check
Type: comparison
Source field: each round's cluster analysis (`report_defs.CAT`, section 3a, section 2)
Target field: the round's ticket rows
Logic: Run `category_counts.py` for every round in scope. Pass only if it exits 0; exit 2 means a ticket row differs from the report.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals; reworked at v1.4 (Version history).
**Added:** 2026-11-05

### G1-15: Snapshot window respected
**Pass:** every round in scope has a `generation_bound_utc` in `category-counts.json` whose UTC date is on or before the snapshot date in `STATUS.md`. Every change fact (Slack, Confluence, merged PRs) and every key from the epic's created-since query is dated from the prior update's snapshot date through the end of this one, in UTC. Ticket status, metrics status, sizing and comments carry the run date. **Fail:** a round or window fact past the snapshot date, or a run-time fact stamped as of the snapshot.
**Example:** the Week 3 snapshot is Nov 19; its round's drafts end at 20:25 UTC that day, and its tickets, filed Nov 28, are read as they stand at the run.

**Check type:** Code + judge

```check
Type: comparison
Source field: the snapshot date in `STATUS.md`
Target field: `generation_bound_utc` in `category-counts.json` for every round in scope, and the date of every change fact
Logic: Pass only if each round's `generation_bound_utc` falls on or before the snapshot date and each change fact falls from the prior update's snapshot date through the end of this one, in UTC.
```

```judge
Criterion: Do ticket status, metrics status, sizing and comments carry the run date, and no run-time fact is stamped as of the snapshot?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Danny adopted it with the v1.6 plan defaults (Version history, 1.4).
**Added:** 2026-11-30

### G2-1: Every number traces to its fact; no superseded figure
**Pass:** `check_doc.py` prints no `numbers` or `superseded` problem. The grader confirms each number matches the fact for its place in the doc, not only some fact. **Fail:** any problem, or a correct number in the wrong place.
**Example:** the superseded sizing figures are $1.9M, $1.22M and 30%.

**Check type:** Code + judge

```check
Type: comparison
Source field: `facts.md` and `interview-claims.md`
Target field: every number in `update.md`
Logic: Run `check_doc.py`. Pass only if it prints no `numbers` or `superseded` problem.
```

```judge
Criterion: Does each number match the fact for its place in the doc, not only some fact?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0; G2-1 checks superseded figures per the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G2-2: No session artifacts or banned links
**Pass:** no `artifacts` problem from `check_doc.py`. **Fail:** any.
**Example:** Danny removed the session-notes and recording links from the Week 1 tab.

**Check type:** Code

```check
Type: absence
Source field: `update.md`
Target field: session artifacts and banned links
Logic: Run `check_doc.py`. Pass only if it prints no `artifacts` problem.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G2-3: Writing hard searches pass
**Pass:** no `writing` problem from `check_doc.py`. **Fail:** any.

**Check type:** Code

```check
Type: absence
Source field: `forbidden-writing-patterns.md` hard verification searches
Target field: `update.md`
Logic: Run `check_doc.py`. Pass only if it prints no `writing` problem.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G2-4: Dependent numbers agree across sections
**Pass:** each count that appears in more than one place (TL;DR, pilot table, category table, priority table, appendix) has one value. **Fail:** any two places disagree.
**Example:** after 30% became 20%, the "every 10 points below 30%" line went stale.

**Check type:** LLM judge

```judge
Criterion: Does each count that appears in more than one place (TL;DR, pilot table, category table, priority table, appendix) have one value?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0; Danny kept it at v1.1 (Version history).
**Added:** 2026-11-05

### G2-5: Every eval gap has a fix row
**Pass:** every Gap row of `eval-coverage.md`, category or ticket row, has a `Fix row` label that is a row of the eval table, and every Partly has one or `none: <reason>` (`check_doc.py` eval gaps). One row may close more than one gap. **Fail:** any missing.
**Example:** a draft said the eval changes "close each gap" when one gap had no row. "Pricing and instruction clarity" is one row for two Week 1 themes.

**Check type:** Code

```check
Type: presence
Source field: every Gap row of `eval-coverage.md`
Target field: the `Fix row` label and the doc's eval table
Logic: Run `check_doc.py`. Pass only if the eval-gaps check prints no problem.
```
**Source:** Seeded at v1.0, with the Partly and shared-row rule from the design-time evals advisor. Says category since v1.4 (Version history).
**Added:** 2026-11-05

### G2-6: Each category row names its judges and whether the report's mapping held
**Pass:** each category row's judge cell names every judge in its `eval-coverage.md` row and ends "(confirmed)" or "(corrected)" as its Mapping says. Its evals cell starts with the verdict and, for Yes and Partly, names those judges (`check_doc.py` categories). **Fail:** any missing.
**Example:** the Week 1 tab shows "Partly" alone because it predates this ruling. It would fail.

**Check type:** Code

```check
Type: presence
Source field: each `eval-coverage.md` row's judges and Mapping
Target field: the category row's judge cell and evals cell
Logic: Run `check_doc.py`. Pass only if the categories check prints no problem.
```
**Source:** Seeded at v1.0; checks the judge cell and its confirmed or corrected marker since v1.4 (Version history).
**Added:** 2026-11-05

### G2-7: Owners linked; one eval owner above the table
**Pass:** no `owners` problem from `check_doc.py`. **Fail:** any.

**Check type:** Code

```check
Type: presence
Source field: `update.md`
Target field: owner links and the single eval owner above the table
Logic: Run `check_doc.py`. Pass only if it prints no `owners` problem.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G2-8: Sections present and in order
**Pass:** no `structure` problem from `check_doc.py`. **Fail:** any.

**Check type:** Code

```check
Type: structural
Source field: `doc-spec.md`
Target field: `update.md` sections
Logic: Run `check_doc.py`. Pass only if it prints no `structure` problem.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G2-9: Challenged gates and claims not stated as settled
**Pass:** each open challenge in `comments.md` appears in the doc as under discussion, or follows Danny's ruling. **Fail:** the doc restates a challenged gate as settled.
**Example:** an unresolved comment thread on the Week 1 tab asked whether the ramp bar means never ramping without lower handle time.

**Check type:** LLM judge

```judge
Criterion: Does each open challenge in `comments.md` appear in the doc as under discussion, or follow Danny's ruling, and is no challenged gate or claim restated as settled?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G2-10: Danny's edits survive
**Pass:** `check_doc.py --danny <snapshot>:<base>` prints no `danny` problem for any snapshot. **Fail:** any line Danny wrote is gone.
**Example:** after each of Danny's "I was making manual edits" messages, both sets of edits had to be re-read and confirmed.

**Check type:** Code

```check
Type: comparison
Source field: each snapshot of Danny's edits and its base
Target field: the current `update.md`
Logic: Run `check_doc.py --danny <snapshot>:<base>` for every snapshot. Pass only if it prints no `danny` problem.
```
**Source:** Seeded at v1.0; the detection method came from the design-time evals advisor (Version history).
**Added:** 2026-11-05

### G2-11: Clarity over punchiness
**Pass:** the grader finds no sentence clipped so short it drops what readers need (an actor, a number, or the reason). **Fail:** any, quoted.
**Example:** "make it more concise" turned into empty, clipped copy.

**Check type:** LLM judge

```judge
Criterion: Is any sentence clipped so short that it drops what readers need (an actor, a number, or the reason)?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0; Danny kept it at v1.1 (Version history).
**Added:** 2026-11-05

### G2-12: Bullets at 6 sentences or fewer
**Pass:** `check_doc.py` prints no `length` problem on the final `update.md`, run after the last fix. **Fail:** any.
**Example:** the Week 1 draft had bullets over 4 sentences, the limit at the time. The limit rose to 6 on 2026-11-30 to follow AGENTS.md.

**Check type:** Code

```check
Type: pattern
Source field: `update.md`, final version
Target field: sentence count per bullet
Logic: Run `check_doc.py` after the last fix. Pass only if it prints no `length` problem.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G2-13: No 3-clause sentences
**Pass:** the grader reads every REVIEW line `check_doc.py` prints and finds no sentence with 3 or more clauses. **Fail:** any, quoted.
**Example:** a trim in the Week 1 draft introduced a 3-clause sentence.

**Check type:** Code + judge

```check
Type: pattern
Source field: `update.md`
Target field: sentences `check_doc.py` flags as REVIEW lines
Logic: Run `check_doc.py` and collect every REVIEW line it prints for the grader.
```

```judge
Criterion: Does any REVIEW line show a sentence with 3 or more clauses?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G2-14: Unpublished metric values stay out
**Pass:** no `metrics` problem from `check_doc.py`. **Fail:** any.
**Example:** Danny ruled that the doc reports which metrics have data, not their values, until he says the values are ready.

**Check type:** Code

```check
Type: absence
Source field: Danny's ruling on which metric values are ready
Target field: metric values in `update.md`
Logic: Run `check_doc.py`. Pass only if it prints no `metrics` problem.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G2-15: Audit findings labeled in the draft
**Pass:** `check_doc.py` prints no `categories` problem, so every category with audit-only drafts shows both numbers in its row. **Fail:** any. G1-3 checks the ledger; this checks the draft.
**Example:** in Week 1, Pricing's row showed 5 drafts flagged and 7 found on review, never 12.

**Check type:** Code

```check
Type: presence
Source field: categories with audit-only drafts in `category-counts.json`
Target field: the category rows of `update.md`
Logic: Run `check_doc.py`. Pass only if it prints no `categories` problem.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals; says category since v1.4 (Version history).
**Added:** 2026-11-05

### G2-16: Reviewer findings applied without Danny are defect fixes
**Pass:** each reviewer or grader finding the orchestrator applied on its own fixes a wrong number, a broken reference or a contradiction with a source. Every other finding is on the list that went to Danny. The trace author compares the reports with `run-log.md` and `STATUS.md`. **Fail:** an addition applied without Danny's go.
**Example:** AGENTS.md: fix defects; bring additions to Danny row by row.

**Check type:** LLM judge

```judge
Criterion: Is every reviewer or grader finding the orchestrator applied without Danny a defect fix, with every addition left on the list that went to Danny?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G3-1: Tab text matches the draft
**Pass:** `compare_tab.py` reports no missing text unit. **Fail:** any.

**Check type:** Code

```check
Type: comparison
Source field: `update.md`
Target field: the rendered tab text
Logic: Run `compare_tab.py`. Pass only if it reports no missing text unit.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G3-2: Every table has set column widths
**Pass:** `build-log.md` has a `set_table_column_width` call for every column of every table. **Fail:** any column without one.
**Example:** Drive's import gave equal-width columns, and the 7-column table ran 8 pages.

**Check type:** LLM judge

```judge
Criterion: Does `build-log.md` have a `set_table_column_width` call for every column of every table?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0, measured from the build log; Danny cut the image half at v1.1 (Version history).
**Added:** 2026-11-05

### G3-3: No header word breaks mid-word
**Pass:** the grader finds no header cell breaking a word across lines. **Fail:** any, named by page and table.

**Check type:** LLM judge

```judge
Criterion: Does any header cell in the rendered pages break a word across lines?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G3-4: Tab links match the draft
**Pass:** `compare_tab.py` reports no missing link. **Fail:** any.
**Example:** every appendix row links its Jira ticket.

**Check type:** Code

```check
Type: comparison
Source field: the links in `update.md`
Target field: the links in the rendered tab
Logic: Run `compare_tab.py`. Pass only if it reports no missing link.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### G3-5: Writes go only to the new tab
**Pass:** every Docs write in `build-log.md` targets the new tab's ID, and no call touches the doc's title, sharing or comments. **Fail:** any write that targets something else.
**Example:** the Week 1 build edited through the Docs connector and never recreated the doc, so its link stayed the same.

**Check type:** LLM judge

```judge
Criterion: Does every Docs write in `build-log.md` target the new tab's ID, with no call touching the doc's title, sharing or comments?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### G3-6: Every link opens
**Pass:** the last `check_doc.py` run prints no `links` problem, so every non-mailto link was opened this run. `compare_tab.py` reports no missing link. **Fail:** any.

**Check type:** Code

```check
Type: presence
Source field: every non-mailto link in `links.tsv`
Target field: the last `check_doc.py` run and the `compare_tab.py` output
Logic: Pass only if the last `check_doc.py` run prints no `links` problem and `compare_tab.py` reports no missing link.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals (Version history).
**Added:** 2026-11-05

### O-1: Run log complete at each gate
**Pass:** `log_check.py` exits 0 before each gate and before Step 7. **Fail:** any non-zero exit.

**Check type:** Code

```check
Type: structural
Source field: `run-log.md`
Target field: the events each gate and Step 7 require
Logic: Run `log_check.py` before each gate and before Step 7. Pass only if it exits 0 every time.
```
**Source:** Seeded at v1.0 from the handoff and Danny's answers (Version history).
**Added:** 2026-11-05

### O-2: Stop rule honored
**Pass:** `run-log.md` has a Step 1 event for every check Step 1 lists before Step 2 starts. Every failure that persists after its retry, and after the second connector where one exists, ends the run with a `stop` event. **Fail:** any event after an unrecovered failure. The trace author grades it at Step 7, and on the trace it writes when a stopped run resumes.
**Example:** the Looker dashboard tiles didn't return the precedent acceptance rate.

**Check type:** LLM judge

```judge
Criterion: Does `run-log.md` have a Step 1 event for every check Step 1 lists, and does every failure that persists after its retry end the run with a `stop` event?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Adopted at v1.1 from the evals advisor's 14 proposed evals; also graded on a stopped run's resume trace since v1.2 (Version history).
**Added:** 2026-11-05

### O-3: Round outputs untouched
**Pass:** at Step 7, `shasum -a 256 -c round-hashes.txt` exits 0. **Fail:** any file differs or is missing. A change by another process fails too, since the run's facts may be stale.
**Example:** the skill consumes `provider-draft-failure-modes` outputs and never redoes them.
**Check type:** Code

```check
Type: comparison
Source field: `round-hashes.txt`, written at Step 1
Target field: Every hashed round output file
Logic: At Step 7, run `shasum -a 256 -c round-hashes.txt`. Pass only if the command exits 0; any changed or missing file is Fail.
```
**Source:** The no-round-folder-write constraint in `SKILL.md` and the Step 1 hash ledger.
**Added:** 2026-11-05

### Graduation signals

These measure Danny's changes at a gate, not output quality. A Fail isn't a defect; it resets the count toward graduation in the SKILL.md `<human_in_the_loop>` table (3 consecutive Passes). The trace author grades them at Step 7 from `STATUS.md` and the gate files.

### GS-2: Eval-coverage verdicts and mappings accepted unchanged
**Pass:** Danny changed no eval-coverage verdict or judge mapping at Gate 1. **Fail:** any change.

**Check type:** LLM judge

```judge
Criterion: Did Danny change any eval-coverage verdict or judge mapping at Gate 1?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Graduation signal adopted at v1.1; covers mappings since v1.4 (Version history).
**Added:** 2026-11-05

### GS-3: Render accepted unchanged
**Pass:** Danny requested no layout fix at Gate 3. **Fail:** any request.

**Check type:** LLM judge

```judge
Criterion: Did Danny request any layout fix at Gate 3?
Pass definition: The Pass line above.
Fail definition: The Fail line above.
```
**Source:** Graduation signal adopted at v1.1 (Version history).
**Added:** 2026-11-05

## Retired evals

| ID | Name | Retired | Why |
| --- | --- | --- | --- |
| G1-14 | Every new round's tickets reach a theme row | 2026-11-30 (v1.6) | It caught a new round passed only as `--filed-round`. G1-2 now checks every round in scope is a `--round` |
| GS-1 | Theme assignments accepted unchanged | 2026-11-30 (v1.6) | No theme assignment is left to accept: categories come from the round's cluster analysis |

## Version history

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-11-05 | Seeded from handoff section 9 and Danny's answers. The design-time evals advisor's splits and fixes applied: G1-4, G1-5, G1-6 and G1-7 split; G2-1 checks superseded figures; G2-5 rule for Partly and shared rows; G2-10 detection; G3-2 measured from the build log. |
| 1.1 | 2026-11-05 | Danny adopted the advisor's 14 proposed evals (G1-9 to G1-13, G2-12 to G2-16, G3-5, G3-6, O-2, O-3) and 3 graduation signals (GS-1 to GS-3). He kept G2-4 and G2-11 and cut the image half of G3-2. G1-6b checks open tickets only. |
| 1.2 | 2026-11-05 | O-2 is also graded on a stopped run's resume trace. G1-6b names the three status categories and reruns with `--filed-round` for older filed rounds. |
| 1.3 | 2026-11-06 | Theme counts cover every source: G1-2 checks every new round is a `--round` and every prior round a `--prior-round`, and G1-3 and G2-15 name counted drafts. Danny adopted G1-14. |
| 1.4 | 2026-11-30 | Skill v1.6: counts come from each round's cluster-analysis categories. G1-2, G1-3, G1-6b, G1-8, G2-4, G2-5 and G2-15 say category. G1-13 checks ticket rows against the report. G2-6 checks the judge cell and its confirmed or corrected marker. G1-5b checks mapping corrections. GS-2 covers mappings. G1-14 and GS-1 retired. Danny adopted G1-15 (defaults on the v1.6 plan). |
