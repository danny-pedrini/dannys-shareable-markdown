# Method: Part 2, failure modes from traces, sized in seconds

Steps 7 through 11. The profile supplies the trace table, its JSON paths, the catalog, the definition file, the listing line and owners. Ledger IDs in brackets are for whoever maintains the skill, never for the report.

## Definitions the report and scripts share

- **Failure mode.** What the provider had to fix, with an owner who can fix it. Input issues are failure modes with an owner (EMR or CDS data, AI Eng prompt, Care Ops, Clinical Quality), not exclusions. [L-064]
- **Known cost, not a failure mode.** A provider's own decision made after the draft, or one never recorded where the model could read it. A decision recorded before the draft (in action details, an order or a chart note) is a failure mode owned by EMR or CDS data. Never regenerate the draft after the provider decides; report that as a project limit. [L-072, L-102]
- **Input issue.** A dose or medication the provider chose, or chart data the model never saw. Prompt coverage never excuses a failure mode: a draft driven by an unclear prompt line is `rule_unclear`, which is a failure mode. A prompt line providers consistently remove is fixed in the prompt. [L-103, L-104]
- **Safety content.** Its removal counts only with Clinical Quality sign-off. Edits against a ruling or the voice guide go to Danny. When the definition file and a report disagree, the definition wins. Evals never veto a failure mode; an edit that contradicts a judge is a reason to check the judge. [L-074, L-105, L-065]
- **Counted seconds per draft.** Take the average, over the edit types the draft carries, of each type's seconds from the Step 6 regression. Unchanged drafts count as zero, and draft-to-send time is capped at the profile's cap (Dec default 600 seconds). Count each draft once, at its largest seconds. [L-108, L-123]
- **Ceiling seconds per draft.** Take the larger of the counted seconds and the gap between the draft's time and the mean of the same provider's accepted drafts with the same action. If that reference has fewer than 2 drafts, use the provider's accepted drafts of any action, then all accepted drafts of that action. Clip at zero. The ceiling is never below the counted figure. [L-107]
- **Share of handle time.** Multiply drafts by seconds per draft, divide by the drafted sends the drafts were counted from (the labeled sample's, when there is one), multiply by drafted sends per task, then divide by handle time per task. The last three values are the `sizing` keys in `run-config.json`. [L-123]
- **Kept-only share.** The same share, counting only drafts the provider kept and edited. Confidence is Medium where replaced drafts carry most of the evidence. [L-122]

`scripts/size_and_rank.py` carries these formulas, and `references/report-spec.md` defines counted and ceiling in one plain sentence each.

## Coverage (Step 7)

1. Test trace access with one filtered one-trace read in the route the profile names, and record the resolved table name. [L-168, L-179]
2. Every trace query filters the partition column to one day, takes an exact ID list and drops the large JSON columns unless needed. Run a dry run first, then a metadata-only pass. Estimate bytes with a 2-ID query. [L-169, L-171]
3. Batch IDs by their real landing day from the metadata pass, and start the window before the first send, since drafts are generated at task creation. [L-161, L-170]
4. Strip the profile's ID prefix and lowercase before joining. Check smoke-test IDs against the source file before calling "no rows" a coverage failure. [L-159, L-061]
5. Coverage, packets and relabel use the labeled sample. Counts by model come from the table, not from a reader.
6. Assert the profile's span count per trace and a draft-text match before packets. `gate_checks.py coverage` passes at 100% coverage, or with every gap listed and explained. [L-172]
7. A de-identified sample can document structure but never replaces a blocked production read. [L-081]

## Discovery (Step 8)

Runs only when the profile has no catalog or Danny asked for a refresh.

1. **Choose patterns from the time model.** Re-rank from scratch, never from the last readout's list. Use the full formula: coefficient times drafts, plus the change cost times sole-edit drafts. Danny sets reader scope at Gate 1 and may widen it. [L-052, L-062, L-301]
2. **Measure packets before readers launch.** Measure 3 packets. If one reader's file would pass about 500,000 tokens, split it into parts of 10 packets. Never truncate a packet to fit; ask Danny instead. [L-063]
3. **Packet contents.** Each packet holds the draft, the sent text, the patient message at minimum, the trace's system prompt version and the protocol text at the live commit. It adds guidelines only for dose and treatment decisions, plus the provider's stated reason where one exists. Window sizes are flagged when a call depends on a cut field. Add 10 accepted-comparison packets per removal or addition pattern. [L-209, L-211, L-214, L-224, L-225]
4. **Reader output.** One cause per change, a citation of at most 40 words, `thumbs_down_used`, `content_theme` and `cause_theme`, and the flags `possible_name_leak` and `depends_on_unseen_protocol`. A cause theme needs a script to confirm the model's real input lacked the fact. [L-226, L-219, L-218]
5. **Write before counting.** Write each candidate's situation and change signature to a dated `fm/situations.md` before any count, defined from what the model saw and wrote. Never narrow a situation after seeing a rate. Widen it before the first read if its own sampled members fall outside it. [L-070, L-083, L-097]
6. **Blind QA.** Each QA agent forms its own call on a packet before seeing the reader's. Report the disagreement taxonomy (input against draft, gap against preference, which source governs, cannot tell), and adopt only changes a source settles. [L-228]
7. **Specificity.** The merge flags any pattern whose distinct explanation text is below a threshold, because a reader can repeat one generic sentence. [L-212]
8. **Cluster into candidates.** Changes that share one fix become one candidate, with situation, expected behavior and owner. Every candidate needs a count path or a reader read, and the coverage table says which. Danny approves the catalog at Gate 6. [L-096]

## Relabel (Step 9)

1. **Every changed draft in the labeled sample, strongest reader first.** Relabel all of them against the catalog. Picking drafts by a cheap model's flags loses recall, and a random sample doesn't pick. [L-118, L-236]
2. **The prompt is the source of truth for a key's meaning.** Regenerate the catalog from the prompt and diff them before each run. [L-240]
3. **Reader prompt rules.** List every substantive change. Tag each with a catalog key, `NEW:<tag>`, `PREFERENCE:<tag>` (same tag for the same kind of change) or `NONE`, with fit yes or partial and a quote. Before using a key, check that the situation is true now, the draft did not already do it, and the change adds what the entry asks for. Use one key per change. Weigh precision over recall. [L-230, L-231, L-232]
4. **Placeholders by rule.** A placeholder failure mode counts when the placeholder is in the draft and not in the sent text. Tag it "by construction" and rank it on seconds. Model recall on these rows is a model-quality check only. [L-124, L-114]
5. **Read the top PREFERENCE tags** with the stronger model or by hand before accepting that they are style. Style labels hid a real failure in Dec. [L-233]
6. **Signatures stay discovery.** Any text-signature count needs a blind precision read on its hits before it means anything, and it never feeds sizing. [L-115, L-229]

## Agreement (Step 10)

1. For every key above the listing line, draw the profile's sample size of yes labels by script (default 10). Draw from all yes labels, not a calibration set. [L-237]
2. A second reader, which differs from the first, judges each sampled label as right, borderline or wrong. On the LiteLLM path the second reader is a Sonnet `aht-worker`. On the Claude Code path it is a fresh `aht-worker` that did not label the key. [L-247]
3. `gate_checks.py agreement` computes agreement per key against the profile's threshold (default 90%, unvalidated). A key below the threshold is marked `held`. Danny then picks one of three options: send it to the step-up reader, list it as found but not counted, or veto the check. Stepped-up labels go through this step again.
4. This check measures agreement. It never tunes the prompt: tuning against fewer than about 40 borderline cases moves errors around. [L-235]
5. Read false yeses in full and check provider concentration and identical canned replies before counting. [L-238, L-239]
6. Say in the report's limits that the check was a second model, not a person, unless Danny ran the spot-check.

## Sizing (Step 11)

1. **Listing line.** Use the rate floor (the low end of a 95% Jeffreys interval at or above the profile's floor, recomputed without the top provider) only when `accepted_drafts_labeled` is true. Otherwise list a failure mode at the profile's minimum drafts, minimum providers and maximum top-provider share. Express the line as shares so it scales, and say in the method section that the cut has no statistical basis. Danny's exceptions go in `exceptions.md` with his words and the date. [L-113, L-121, L-069]
2. **Watch tier.** Near misses at the profile's Watch bounds are not failure modes and get no ticket. They are recounted next round, and Danny can override the bounds. [L-086, L-080]
3. **Scope tag, never a demotion.** A change providers make at the same rate outside the situation keeps its place and gets a tag: "this situation" or "everywhere" at 2 times. [L-087]
4. **By-ruling items** need isolated-edit evidence or a read before they reach a leadership list. Show the share of seconds that rests on unread rewrites. [L-090]
5. **Columns.** Ticket, fix, owner, action type, task type, drafts, providers, top-provider share, counted, kept-only, ceiling, counting basis (rule, relabel, read), confidence, and whether work can start. Rank by counted share of handle time, and break ties with the second-reader find rate. Give the row sum and the union (each draft once at its largest seconds). [L-134, L-117, L-340, L-343]
6. **Upper bound first.** State the most the whole list could explain before arguing about any threshold. [L-079]
7. **Dedup reads.** For each listed row, read its candidate tickets in full with comments, and run a JQL search under each profile parent epic. Save the reads to `source-reads/` with the read time. Label any ticket status with its source and date. [L-372, L-368]
8. **Include-or-exclude challenge.** Before Gate 8, name which top items to exclude and which near misses to include, with reasons. Drop candidates the data disproves, and don't walk the reader through them. A pattern with no clear signal goes on the list as a Won't Do recommendation, not a quiet drop. [L-346, L-362, L-384]
9. **No ranking while a recount is pending.** After any rule change, say in the first sentence whether it changes what counts and by how much. [L-347, L-085]
10. **Behavior by provider.** Before recommending a `send_message` fix, check whether the behavior is a per-provider habit or a per-message one. [L-128]
11. **Classify, don't assume.** Never call a reason value benign or a defect before Eng says so. [L-129]
