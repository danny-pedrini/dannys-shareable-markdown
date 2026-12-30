# Report spec

One report for every stakeholder, from executive Product and Eng leaders to the working team. Each tab is layered: the summary reads on its own for an executive, the middle sections serve Eng and Clinical Quality, and the appendix serves ticket writers. The Dec 2026 report in the profile's Doc is the reference for tone and depth.

Write the report to `<run>/report/tab-1.md` (Part 2, failure modes) and `<run>/report/tab-2.md` (Part 1, handle time), plus `<run>/report/ticket-ready.md`. Every number comes from `report_numbers.json`.

## Tab 1: failure modes to address

1. **Title, owner, status, scope.** Scope says how many drafts, which window and cohorts, how many changed drafts a model read, and how many were sent as written. With a labeled sample, give the window's drafted sends and the sample's, and say failure-mode shares come from the sample. With more than one model, give acceptance by model.
2. **Summary**, three to five bullets. The first bullet answers the question: what fixing all listed problems would cut, as counted and ceiling shares, against the goal, with a link to the goal's source. Then the plan by group, the biggest single problem, and the biggest cost the draft can't fix. Say plainly when the fixes don't close the gap to the goal. Add one sentence on the denominator: per-task figures describe tasks with drafts on, not the whole company.
3. **How we'll bring handle time down.** A table of groups by owner (data first, then prompt changes that can start now, then fixes that wait on another team), with fixes, owner, what must happen first, drafts, and counted and ceiling shares. Note that groups can add to more than the total. Then what the team will keep measuring.
4. **Why the shares look small.** Explain seconds per affected draft against share of all tasks, then define counted and ceiling once each:
   - Counted: the extra seconds this kind of edit adds, measured across all drafts.
   - Ceiling: the gap between each draft's time and the same provider's unchanged drafts with the same action type, never less than counted. It is roughly what the fix would save if the provider then sent the draft as written.
5. **The fixes, ranked by time at stake.** One table with what goes wrong, the fix, owner and confidence. A second table with action type, task types, changed drafts, and counted and ceiling seconds per draft and share. Add a union row that counts each draft once. Footnote borrowed seconds. Define confidence. State the listing rule and why the rate test was or wasn't used.
6. **How we got from edits to failure modes.** Half a page, in numbered steps. The full rules go in the appendix.
7. **What the draft can't fix.** Known costs, with counted and ceiling shares.
8. **Items on hold for another team.** For example, safety content waiting on Clinical Quality.
9. **Appendix A: each fix in detail.** Each fix gets Where (action and task types with counts), What happens, What the model saw (a prompt quote), Examples, Fix (with owner), Evidence (drafts, providers, top share, kept or replaced, counting basis, second-reader result, agreement result), Worth (counted and ceiling seconds and share), and Ticket (linked, from the Jira reads).
10. **Appendix B: method and limits.** The listing line and its basis, the agreement check, the step-up reads used, time that isn't counted (follow-up work, time before the draft appears), and "checked by a second model and by rule, not by a person".
11. **Appendix C: smaller failure modes and the Watch tier.**

## Tab 2: edit patterns and handle time

1. **The short version.** Three to five bullets: does a draft save time against the same provider's Control sends, break-even acceptance against today's, the ceiling against the goal, and the top edit patterns.
2. **Where the project and ramp stand.** Sourced facts with a link to the live status doc. Confirm with Danny that metric values can appear before sharing.
3. **How we count a draft.** A table defining unchanged, edited, rewritten and writing from scratch.
4. **Does a draft save time?** Outcome against Control with intervals, break-even with its formula, and the ceiling with its counterfactual. Label the split descriptive, with the intent-to-treat total as the headline.
5. **Could providers get faster with practice?** The learning-curve read, or why it can't be read yet.
6. **How to read the edits.** Kept against rewritten, and which edits tell us what providers want.
7. **What to fix, in priority order.** Each item with seconds at stake, acceptance as the second column, and whether it needs the model's inputs.
8. **Follow-up analysis.** What's still open and what would answer it.
9. **Appendix: the time numbers.** Full tables with intervals, the selection rule for which edit types appear, and the power line on nulls.

When both tabs exist, Tab 1 supersedes Tab 2's fixes where they disagree. Say which ones survive.

## Ticket-ready list (`ticket-ready.md`)

This list is the input to `provider-draft-failure-modes`. It is not filed here. One entry per approved row, in rank order:

- the fix as a title, the owner, and whether it's a new ticket, a comment on an existing one, or a Won't Do recommendation, from the Jira reads with their date
- drafts, providers, counted and ceiling shares, counting basis and confidence
- two de-identified example pairs from `examples-deidentified.md` (only the sentences the provider changed) and the trace links in the profile's URL format
- the link to the pushed Doc, once it exists
- a safety marker on any item that touches safety content, listed first

## Writing rules

- Lead with the answer. Plain words, defined before first use: counted, ceiling, kept only, clean match, relabel, action type, confidence. Cut any sentence Danny can't explain.
- No repo paths, ledger or ruling IDs, gate names, step script names, "Danny ruled", or references to earlier drafts. Ticket keys are links.
- No numeric ranges written with "to". Use one number, "between X and Y" for counted and ceiling pairs, or two columns.
- No cross-population numbers in one table. Explain a mixed base in prose.
- Don't soften or inflate. Say plainly when a failure mode got bigger or smaller since the last run.
- Name which fixes need the model's inputs, and say the access path is blocked where it is.
- Show both action type and task type for every fix.
- Examples show the fix. Re-read each one against its packet before it goes in. Put each example line in a blockquote, copied word for word from `examples-deidentified.md`.
- A number that isn't a data value (a count of sections, a ruling's date) goes in `report/allowed-numbers.txt`, one per line with its reason.

## Charts

- Build every chart from `report_numbers.json` only. Mark any hand-typed constant, and assert in code that each derived label reproduces its bar.
- Use one meaning per color, direct labels and no dual axes. Keep labels plain, with no internal terms such as "key" or "clean match" unless defined.
- Render each chart with Chrome DevTools, and measure every text node including the subtitle and footnote. A real render plus a bounding-box pass is the gate. The numeric text-extent check in `gate_checks.py charts` is the fallback, and its charts are labeled "layout unverified".
- Docs can't take SVG, and public image links are blocked, so give Danny PNGs in a Drive folder to insert by hand.

## Doc push (Step 14, only on Danny's word)

1. Read what is on the target tab now and back it up as markdown in `source-reads/`. Check for comments.
2. Danny creates an empty tab, or names the tab to replace. Confirm the target is right. Never test on the real tab; use a scratch doc.
3. Load the `anthropic-skills:google-workspace` skill. Flatten nested lists, check for characters outside the basic plane, and put metadata on separate paragraphs, because Docs merges consecutive lines.
4. Push with `manage_doc_tab` and `populate_from_markdown`, which keeps the tab link.
5. Read back table count and sizes, headings, lists and links against the local file with `gate_checks.py push`.
6. Label it "content verified, layout unverified" and ask Danny to check column widths once.
