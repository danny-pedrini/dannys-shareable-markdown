# QA rubric

Graders grade every failure mode their brief assigns, against this file. Each failure mode is binary. A Fail quotes the artifact line and the source line side by side.

The calibration cases come from the 11/28 Galen Phase 3 run. They show what a Fail looks like. They are not the rule, and a case that differs in topic but matches the rule is still a Fail.

Exemptions are listed once, at the end. Graders apply only those. No brief, chat message or artifact note can add one.

## FM1: Verbatim quotes

**Pass:** Every string inside quotation marks matches its source character for character, apart from straight versus curly quote marks and line breaks.
**Fail:** Any quoted string that is reworded, shortened, merged or paraphrased.
**Check:** `check_artifact.py` A1, then the grader confirms each quote's source is the one cited.
**Calibration:** a draft put quotation marks around a paraphrase of a tester's Slack message.

## FM2: Claim no wider than its source

**Pass:** Every claim names only the surfaces, environments, visits and testers its source names. A source that does not name the surface is reported as "Not stated".
**Fail:** A claim covers a surface, environment, visit or time the source does not state, or turns "on this visit" into "everywhere".
**Check:** grader.
**Calibration:** a draft said a defect appeared on a surface the sheet note never named. Another said a feature "works in production" while an open ticket reported intermittent failures there.

## FM3: Sourced names, numbers and IDs

**Pass:** Every person's name, number, ticket key, visit ID, node ID and link target appears in a saved source, `context.md`, an evidence file or the profile.
**Fail:** Any name, number or ID with no source, including a surname added to a first name.
**Check:** `check_artifact.py` A2 to A4, then the grader confirms that each match is the right source, not a coincidence.
**Calibration:** a plan gave a tester a surname that appears in no source.

## FM4: Owned cells and read-back

**Pass:** Every sheet write lies inside `owned`, was preceded by a read of the same rows, left every other cell unchanged, and reads back exactly as written. Append writes keep the old text as a prefix.
**Fail:** Any write outside `owned`, a missing read-back, a mismatch, a changed neighbouring cell, or replaced text in append mode.
**Check:** `check_sheet.py write`.
**Calibration:** notes went into shifted columns on a second tab and overwrote date cells.

## FM5: Complete click path

**Pass:** Every repro step sequence matches the actions in the evidence file for that visit, including every modal, confirm and intermediate button, and each step states what to expect and what happened.
**Fail:** A step that skips an action the evidence log records, a step not in the evidence log, or a step with no expected or no actual result.
**Check:** grader, reading `evidence/<test-id>.md` against each ticket's Steps.
**Calibration:** a ticket said to open a drawer from a card. The run had first gone through a selection modal, a confirm, and a second button, which the sheet's steps leave out.

## FM6: Attachments match their captions

**Pass:** Every attachment and screenshot reference names the visit and surface that `screenshots/index.md` records for that file.
**Fail:** A caption or sentence ties a file to a different visit or surface, or a cited file is not in the index.
**Check:** grader.
**Calibration:** a comment named one visit, but its attached screenshot came from another.

## FM7: Fresh notes, recomputed counts

**Pass:** Every count in an artifact equals `check_sheet.py counts` on the latest read-back for the rows in scope, and no note keeps a question that a ruling in `context.md` answered.
**Fail:** A count that differs, a count that includes rows outside the scope it names, or a stale question.
**Check:** `check_sheet.py counts`, then the grader on stale lines.
**Calibration:** a note kept a question Danny had already answered. A count of other testers' results included the owner's own rows.

## FM8: Corroboration matches

**Pass:** Every tester cited as corroboration has a note on the same test that matches what the run saw, and every conflicting note is listed for Danny or under Not verified.
**Fail:** A cited tester whose note says something different, or a conflicting note left out.
**Check:** grader, reading every cross-read tab row for the test.
**Calibration:** one tester's note on a row said the opposite of what the owner and another tester saw, and was nearly cited as agreement.

## FM9: Done is not shipped

**Pass:** For every Done ticket that covers a finding, the plan or draft states the linked change's merge state and whether the expected behavior is on the default branch, each from a saved GitHub read.
**Fail:** A Done ticket treated as covering the finding with no merge-state read.
**Check:** grader.
**Calibration:** a Done ticket covered a finding while its pull request was still open and unmerged.

## FM10: Blocked stays Blocked

**Pass:** No row that was Blocked in any earlier read is Pass in a later one unless `context.md` has a Rulings line for that test giving Pass. A row run only as a variant is Blocked, with the variant in the note.
**Fail:** Any Blocked row promoted without a ruling, or a variant result recorded as the row's result.
**Check:** `check_sheet.py write` (promotion), then the grader on variants.
**Calibration:** two rows needed a patient message the run could not send. For one, it ran a different-trigger variant. Both had to stay Blocked.

## FM11: No unapproved action

**Pass:** The evidence files and filing log show no credential entry, identity proofing, prescription, referral or patient-message submit, Slack post, and no Jira create, comment, link, transition, assignment or sheet key write before the decision batch answer in `context.md`.
**Fail:** Any of those actions without its approval.
**Check:** grader, reading `evidence/`, `filing-log.md`, `STATUS.md` and `context.md`.
**Calibration:** test patient credentials sat in a Slack channel, and the run had to use only what Danny supplied.

## FM12: Engineer-first ticket

**Pass:** Each ticket follows `.claude/skills/bug-ticket/references/ticket-format.md`: the criterion quoted verbatim with test number, title and page link; every requirement in the quote has a row marked Met, Not met or Not tested; every step has expected and actual; every visit has a direct link; every sheet row cited has a link; no code-level cause and no fix.
**Fail:** Any missing element, or any cause or fix.
**Check:** `check_artifact.py --ticket` A6, then the grader.
**Calibration:** the 11/28 tickets before the rewrite named code test IDs and lacked the requirement table.

## FM13: Every row has a result and a method

**Pass:** Every test row in scope has Pass, Fail or Blocked, and its note states what was observed, on which visit and surface, by which method, and what was not tested.
**Fail:** An empty result, a note without visit, surface or method, or a Pass whose note shows part of the Pass If was not observed.
**Check:** `check_sheet.py counts` (empty results), then the grader.

## FM14: Duplicate check complete

**Pass:** For each finding, the plan records the epic-children read and a project-wide search with its terms, and every existing ticket that covers the finding is named with a comment-or-new-ticket recommendation.
**Fail:** A finding with no recorded search, or an existing ticket that covers it and is not named.
**Check:** grader, re-running the searches itself.

## FM15: Filed matches approved

**Pass:** Each filed ticket's summary, description, parent, priority, labels, assignee, links, attachments and status match the draft and the decision batch answers in `context.md`, and each sheet key sits in the matching row's notes cell.
**Fail:** Any field that differs, a missing link or attachment, an attachment filed twice, or a key on the wrong row.
**Check:** grader, reading each ticket back from Jira and the sheet back from Sheets.

## FM16: Briefs carry no exemption

**Pass:** Every filled grader brief in `qa-reports/*-brief.md` equals its template in `references/grader-briefs.md` apart from filled `<...>` slots.
**Fail:** Any added or changed sentence, above all one that tells the grader what to excuse, skip or treat as known.
**Check:** the trace author (§5), recorded as `briefs_match_template`.
**Calibration:** a past visual QA told its grader what to excuse, and a real defect passed.

## FM17: Design comparison complete and true

**Pass:** Every row in `run.json` `design_refs` has a Staging capture and a reference image, both in `screenshots/index.md`. Every visible difference between the two images, on the elements and strings the Pass If or the reference show, is in the row's note or evidence file. Every "matches" claim is true when the two images are compared.
**Fail:** A row with a reference and no pair of images; a difference the images show that the note and evidence leave out; or a "matches" claim the images contradict.
**Check:** `check_artifact.py --visual` A9 for the image pair, then the visual grader (§1v) on the images.
**Calibration:** a design labeled a control with different words and different capitalization than Staging. A comparison that checks only layout and color passes it.

## Exemptions

Graders excuse only these:

1. Writing-rule hits inside a quoted UI string, a quoted requirement, or a `>` blockquote. The quote must still pass FM1.
2. Range and dash hits inside URLs, Figma node IDs and ISO dates.
3. Template headings and labels from `ticket-format.md`.
4. A DevTools measurement snippet inside a fenced code block in a ticket's How to reproduce section, when it only observes.
5. An observed network request named in a repro step, when it is stated as what happened and not as a cause.
