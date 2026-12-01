# Data methods

How each fact in the update is produced. Rules are general; lines marked *Example (Round 1)* are eval examples from the Week 1 update, not rules.

## 0. Snapshot date and run date

An update reports as of its snapshot date, set at Step 0 (feature `rulings[]`, 2026-11-30: "All end dates should be 11/19 (this is intended to be a snopshot in time)"). The run date is the day the folder is created, and can be later.

- **Ends on the snapshot date:** the round's drafts (its `round.json` `generation.bound_utc`, whose UTC date must be on or before the snapshot date), the change window (section 6), and the epic's created-since query for tickets filed outside a round (section 5). Each window starts at the prior update's snapshot date and runs through the whole snapshot day, in UTC.
- **Read as it stands at the run:** the round's own tickets and comments, whenever they were filed ("The tickets are filed after 11/19 for failure modes observed between 11/11 and 11/19 (it's not that complicated)", Danny, 2026-11-30). Also every ticket's status and priority, the ramp-gate query, metrics status, sizing and doc comments. Each of these carries the run date.
- **In the doc:** the folder, the tab title, the week and the byline use the snapshot date. When the run date differs, one line under the byline names both, for example "Drafts through Nov 19; tickets, metrics and ramp status as of Nov 30".

## 1. Category rollup

- **Scope.** Counts cover the rounds new since the prior update (`feature.json` `rounds[]` with `first_update` empty, confirmed at Step 0). Each round gets its own table; rounds are never pooled. If no round is new, the feedback section says so and shows no counts.
- **Categories and ticket rows come from the round.** The round's cluster analysis (provider-draft-failure-modes Step 5) groups its ticket rows into categories: `report_defs.py` `CATEGORIES`, `CAT` (each row's primary category, secondary category and the judge string the report proposes) and `EXISTING` (existing tickets that got the round's evidence). A ticket row is a ticket filed by the round or an existing ticket it commented on. `category_counts.py` reads these and never edits them. A failure mode with no ticket and no comment is not a row; the lessons (section 2) cover it.
- **Checked against the report.** `category_counts.py` compares each ticket row with report section 3a (category, secondary, judge, counted drafts by source) and each category's row count with section 2. Any difference exits 2, and the run stops. That catches a merge in the report the script doesn't model.
- **Drafts.** Distinct counted drafts per category from the round's own `row-map.md` (Counted `yes`). Audit rows (source `audit`) count separately as "found on review" (`audit_only`). Never present audit findings as what providers flagged.
- **Where the report and the count differ.** The report's Drafts column counts every draft with evidence, counted or not, plus drafts the round carries from an earlier round. Those carried drafts have no row in this round's `row-map.md`, so they never count. The report's Reviewers column counts every handle, including `sender_n` and `unresolved`. The doc's Providers column credits counted rows only, by the rubric (`priority-rubric.md` section 2). The report's priority is as filed; the doc reads live Jira. `category-counts.md` prints each ticket row's report Drafts next to its counted drafts, and Gate 1 shows every gap. *Example (Week 3): QCARE-363 shows 13 drafts in the report, 11 in this round and 4 counted; the other 2 are Week 2 drafts.*
- **Primary only.** A ticket row counts under its primary category. A sentence after the table names how many rows carry each category as a secondary (`secondary_rows`). A draft behind rows in two categories counts under each.
- **Evidence beyond the counted drafts.** `evidence_drafts` counts every in-round draft with a row in the category, counted or not. It stays out of the table. A lesson may cite it, labeled as not counted. *Example (Week 3): Templated repetition has 3 counted drafts and 47 drafts with the same edit.*
- **Order.** The round's `CATEGORIES` order, clinical first. A category with no ticket rows is left out of the table and named in one sentence.
- **Interviewees.** When the doc gives a category an interviewee count, count the people from the syntheses and session notes (section 4). The script's session-row count is a floor. *Example (Round 1): session rows gave Pricing 0 and Clinical judgment 1; the syntheses gave 3 of 5 for each.*
- **Open tickets per category.** The distinct keys of the category's ticket rows, open and counted in `tickets.json` (section 5), with the P0 and P1 split. Existing tickets the round commented on count here even when they sit outside the doc-wide count.
- **Split by source.** Show the split by source (`by_source`) where it helps a reader, for example when one source drives a category. A draft two sources back counts under each, so the split can sum past the total.
- **No comparison across rounds.** Categories are per round. The doc says in one sentence that they aren't comparable to the Week 1 and Week 2 themes, or to an earlier round's categories.
- **Carrying a round's section forward** (Step 0 ruling). Rebuild it from the sources Danny names, read this run. Never copy the prior tab's text or numbers into it. When a ruling links the prior tab's section instead, keep the section's heading and put only that link under it.
- **No cluster analysis.** A round in scope without `report_defs.py` or its report stops the run at Step 0. Name provider-draft-failure-modes.

`themes.md` in the feature folder is the Week 1 record. Nothing reads it from v1.6 on.

## 2. Lessons worth computing every round

From `category-counts.json`, for each new round:

- Held one-offs (`held.one_offs`): this round's failure modes held at one counted instance (`failure-modes.md` Band `one-off`, Filing call `hold`). A high share argues for fixing classes of failure, not one ticket at a time. *Example (Week 3): 38 of 106.*
- Drafts with only input issues (`input_only_drafts`): no row maps to a failure mode and at least one is an input issue. These need EMR or Care Ops owners, not prompt fixes. Name the input problems from the round's `input-issues.md`. *Example (Round 1): 15 of 77.*
- How sensitive the signal is, from how the round was collected (for example, providers coached to flag a single sentence). State it only from a source read this run.

## 3. Since last update

- Build every number fresh from this run's sources. Never carry a number forward from the prior tab or the prior `facts.md` as a current value.
- When a prior update exists, add a "Since last update" block under the TL;DR: what changed in tickets, gates, metric status, model and content changes, and eval coverage.
- Compare against what readers saw: the prior tab, read this run (`prior-tab.md`). Each prior value the block uses enters this run's `facts.md` as a `read` fact cited to the prior tab, and appears only in the block.
- When the prior update has a folder (`feature.json` `updates[].folder`), list at Gate 1 each published number that differs from its `facts.md`. They may be Danny's hand edits; the block compares against the published number either way.
- Where this run's sources contradict a published number for the same period, list it at Gate 1 for Danny's ruling. *Example (Round 1): the filing ledger and Jira give 33 tickets and 13 safety; the published tab says 32 and 11, after Danny's two ticket rulings.*

## 4. Interviews

- Read every interview source each new round lists: its `round.json` `sources[]` entries of kind `interviews`, or `extra_sources` in an older round. Read syntheses and session notes both.
- Write one `interview-claims.md` row per claim per speaker. Count each claim by who said it, not how often it appears.
- Copy every quote character for character, with its location in the source (quote index number or heading).
- Compare attributions across sources. When the notes and a synthesis credit the same words to different people, mark the conflict and leave the quote out.
- A finding backed only by thin data stays in the doc only when two sources support it, and the doc says how many.
- Attribute quotes in the doc by provider name and date. Never link session notes or recordings.

## 5. Tickets

- Read keys from the merged `filing-ledger.md` (with its Amendments section) of every filed round in `feature.json` `rounds[]`, in scope or not, and evidence comments from `comment-ledger.md`, never from draft files. `category_counts.py` checks every `Filed:` key in a round's `failure-modes.md` is in its ledger.
- Query the epic in `feature.json` `jira` for every key created from the prior update's snapshot date through this one (section 0), and for every open ticket a ramp gate names (for example, open P0s). A key from the created-since query that is in no round's ledger is "filed outside a round" and gets its own line in the doc. Keys from the gate query feed only the gate's status.
- Carry forward every key the prior update listed as filed outside a round, so it stays counted while open. Take those keys from the prior update's `tickets.json`, or from `prior-tab.md` when the prior update has no folder.
- Read every key live in Jira into `tickets.json`, with its status category. Include every existing ticket a round in scope commented on (`report_defs.EXISTING`), so its category's open count can be read. Apply `feature.json` `ticket_rulings` (`counted`, `category`). Jira wins over the ledgers for status, priority and labels; a ruling wins over Jira, and the doc reflects the ruling.
- **Which tickets count** (`feature.json` `rulings[]`, 2026-11-05). Ticket counts cover open tickets only: Jira status category not Done. Doc-wide counts and Appendix A cover every filed round plus tickets filed outside a round, so they update even when no round is new. A category's count covers the open tickets of its ticket rows (section 1). A Done ticket drops out of every count, and the "Since last update" block gives the open count's change from the prior tab.
- **Snapshot** (section 0). The created-since query runs from the prior update's snapshot date through this one. A round's own tickets and comments are in scope whenever they were filed. Every key is read as it stands at the run.
- Recompute every dependent count from `category_counts.py` output: TL;DR, pilot table, priority table, category table and appendix.
- Use `feature.json` `priority_scale`, and name the efficiency issues raised to P1.
- Re-read every key at Step 5, before the push. If anything changed since Gate 2, go back to Gate 2 with the changes.

## 6. Model and content changes

- Read the Slack channels and Confluence pages in `feature.json` `change_sources` for the window from the prior update's snapshot date through this one (section 0), plus any source Danny adds at Step 0.
- Cite each Slack fact to the specific message's permalink, not the thread root. Record each cited message in `sources.md`.
- Each content change gets a status and an ask to a named owner from `feature.json` `owners`, with a mailto link.

## 7. Metrics status

- Read the metrics status sheet and the definitions page live.
- Report which metrics have data, not their values, until Danny rules `values_publishable` true at Gate 1.
- Stamp the status with an "as of" time from the read, which is the run date, not the snapshot date (section 0). Name the instrumentation owner.

## 8. Sizing and precedents

- Read the sizing sheet directly (tab and scenario from `feature.json`). At Gate 1, ask whether `sizing.current_figure` is still current. Never cite a superseded figure.
- Label every number you derive (for example, a per-point savings sensitivity) as `derived` in `facts.md` with its formula. Recompute it after any ruling that changes an input.
- Precedent rates come from `feature.json` `precedents`, stated plainly in the doc.

## 9. Ramp plan

- Gates, dates and bars come from `feature.json` `ramp`. When the launch brief disagrees, use the feature file and say so in the doc. *Example (Round 1): "one day later than the launch brief".*
- Report each gate's status from a source read this run. A gate on open tickets uses the epic query in section 5.
- An item under `open_challenges` stays visibly open in the doc ("under discussion") until Danny rules.
- Keep the rulings in `ramp.pilot_alongside` and `rulings[]`; restate them only as Danny worded them.

## 10. Comments on the doc

- Read every unresolved comment and reply on the doc (Drive `list_comments`) into `comments.md` at Step 2, and again at Step 5.
- Flag every comment that challenges a gate, number or claim. Danny rules at Gate 1.
- Never reply to, resolve or edit a comment.
