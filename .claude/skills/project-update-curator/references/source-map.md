# Source map

Where every input comes from, and the one place each number comes from. The curator reads only the sources listed here. `scripts/curator.py` parses both tables, so keep the column names and the backticks around source keys and cell IDs.

> **Source:** Seeded Dec 29, 2026 from Danny's Dec 18 pointers (memory note `weekly-project-updates-sources.md`), Danny's curator brief, and a Jira read of the QCARE workstreams on Dec 29. Rows marked Proposed are the curator's guesses and count as non-canonical until Danny changes them to Confirmed. Updated Dec 29 with Danny's rulings after the first run: two Slack channels and [teammate]'s model eval added, drafts time per task and cancellations moved to Nelson's post-fix report. [Director of Product]'s automated experiments DM was left out because it isn't any more authoritative than the GrowthBook reports it summarizes.

## Sources

Every row is tested in preflight (Gate 1). A Required source that is down stops the file write. Any other source that is down is skipped for the run, gets the unreadable placeholder in the digest, and keeps its watermark.

| Source key | What | Projects | Required | Connector order | How to read |
| --- | --- | --- | --- | --- | --- |
| `local:living-file` | `Project-Updates-Current.md` in the run folder | All | Yes | Read | Read the whole file. |
| `doc:1vGFcasrRjOMnpeBduD5Em1UrZfRa1RKSpHgoVWgcuME` | The Google Doc "Quality of Care: Project Updates" | All | Yes | google-workspace `get_doc_as_markdown` (comment_mode none), then claude.ai Drive `read_file_content` | Save the markdown to `runs/<run-id>/doc.md`, then run `doc-diff`. |
| `local:inbox` | `inbox.md` in the run folder | All | No | Read | Everything below the `---` line. |
| `slack:C0C9RGJPBFA` | #emr-summary-card-experiment | 1 | No | claude.ai Slack `slack_read_channel` | Messages and threads since the watermark. |
| `slack:C0C9NAB5HMX` | #care-galen-team | 1, 2, 4, 5 | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:C0C0JBY81NX` | #provider-pay-rebuild | 3 | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:C0B26HF3N1X` | #ai-patient-model | 5 | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:C0CJ489E4BH` | #emr-summary-card-expansion | 4 | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:C0BLQD12J0J` | #xfn-care-ai (cross-functional Galen announcements: ramps, launches) | 1, 2, 4, 5 | No | claude.ai Slack `slack_read_channel` | Same. Added Dec 29. |
| `slack:C091Q9QNWDA` | #ai-copilot-reccomendations (AI Eng, Evals, and ADS threads on drafts and recommendations) | 2, 5 | No | claude.ai Slack `slack_read_channel` | Same. Added Dec 29. |
| `slack:C0CK4KQ8R0B` | Labeling-support group | 2 | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:C0C407JVD1P` | CIS group DM | 2 | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:C0CTJPWFETG` | MBR-prep group DM | All | No | claude.ai Slack `slack_read_channel` | Same. |
| `slack:mentions` | Messages that mention Danny | All | No | claude.ai Slack `slack_search_public_and_private` | Search for mentions of Danny after the watermark date; keep only messages about the five projects. |
| `gmail:fathom` | Fathom meeting recaps | All | No | google-workspace `search_gmail_messages`, then claude.ai Gmail `search_threads` | `from:no-reply@fathom.video after:<watermark date>` |
| `gmail:eden-weekly` | Galen weekly status report from [Care PMO project manager] (Fridays) | 1, 2, 4, 5 | No | Same as above | `from:"[Care PMO project manager]" Galen after:<watermark date>` |
| `gmail:doc-comments` | Google Doc comment notifications | All | No | Same as above | `from:comments-noreply@docs.google.com after:<watermark date>`; keep comments on the docs in this map. |
| `drive:1zUkRQnykfUy4hpMraCbaONhbIdsQvS0cKkaJycEVVho` | MBR deck "Care Exp MBR Prep [ONGOING]" (Quality of Care scorecard near the top) | All | No | claude.ai Drive `get_file_metadata` then `read_file_content`; then google-workspace | Read only when `modifiedTime` is after the watermark. The read saves to a file; split on `-----` and grep. |
| `drive:ai-business-review` | Newest AI Business Review deck (12/17 is `14cZHQrptJ5oO7xT3J6jd54r7RaNnhFiycvlPva9F2Ec`; slide 8 is the roadmap, slides 9 to 12 the experiments) | All | No | claude.ai Drive `search_files` (`title contains 'AI Business Review'`), then google-workspace | Read only a deck modified after the watermark. |
| `sheet:1GZqrZuQ76pV2OUiubV5xVrhH747BiKHpcPdazYelAvY` | "Quality of Care: Program Tracker & SSOT" | All | No | google-workspace `read_sheet_values`, then claude.ai Drive | Tab "Finance Report for E-Team" (gid 1157532590), FY2027 column, rows 15 to 27 and Notes. Tab "Date Tracker" (gid 1273680484), rows 40 to 60. |
| `sheet:1C-0QT7hodklbsAvyMIiIjmt5-wotsrnUuC8fcp8iLDo` | "Provider Drafts - Metrics" | 2 | No | google-workspace `read_sheet_values`, then claude.ai Drive | Tab Summary, including A7. Record the date window if the sheet states one. |
| `doc:1xVuhLY8qGRbVxHzpb0ICP95vZtFxilFPG6Zn2V6VXr8` | AI-Drafted Messages launch brief (tab t.vx1d2hxzwqzu) | 2 | No | google-workspace `get_doc_as_markdown`, then claude.ai Drive | Read only when modified after the watermark. |
| `doc:1bc-KvGqw4JLOXne8OeP2cPlIXL1EhUBlKkbE_YOa5jE` | Judge pass rates | 2 | No | Same as above | Same. |
| `doc:1DSYm3UQUguSwH873hIrc84V_oIecPQ4RlgfNwz91GjE` | [teammate]'s "Provider-Draft Model A/B Evaluation: Sonnet 5.5 vs GPT-5.6 Luna" (CIS of the drafts themselves, not sent messages) | 2 | No | Same as above | Same. Added Dec 29. |
| `doc:12bOM_6UZzAd_sBh7pd0-D8k2euoMgmnDPSkD4CBUYjM` | [teammate]'s A/B evaluation, second tab (t.nql6c2h8ghe8): CIS of provider-sent messages, treatment vs control. Marked WIP when added | 2 | No | Same as above | Same. Added Dec 30 at Danny's word. Record the sample window and size the tab states. |
| `confluence:3071574019` | Summary Card PRD | 1 | No | atlassian-v2 `getConfluenceContent`, then atlassian-hh `getConfluencePage` | Version and last-modified first; read the body and comments only when modified after the watermark. |
| `confluence:3696164902` | Summary Card Expansion PRD | 4 | No | Same | Same. |
| `confluence:3715629064` | Summary Card Expansion acceptance criteria | 4 | No | Same | Same. |
| `confluence:3622731843` | AI-Recommended Next Actions PRD | 5 | No | Same | Same. |
| `confluence:3725164562` | AI-Recommended Next Actions acceptance criteria | 5 | No | Same | Same. |
| `confluence:3581280260` | Provider Pay PRD | 3 | No | Same | Same. |
| `confluence:3604480001` | Provider Pay analytics requirements | 3 | No | Same | Same. |
| `jira:qcare` | QCARE issues under the project workstreams (map below) | 1 to 5 | No | atlassian-v2 `searchJiraIssuesUsingJql`, then atlassian-hh | `project = QCARE AND updated >= "<watermark date>"`, fields summary, status, priority, labels, parent. Keep issues whose parent chain reaches a workstream below. |
| `growthbook:exp_19g6cmuyx6qky` | Summary Card experiment results | 1 | No | Chrome DevTools MCP | Open `https://app.growthbook.io/experiment/exp_19g6cmuyx6qky#results`, dismiss the "OK, got it" dialog, read `document.body.innerText`. Record the date range shown. Ignore the "Unhealthy: Multiple exposures" warning, per [teammate] (Danny, Dec 29); it doesn't make a read unclean. |
| `growthbook:exp_19g6dmx7ue7a1` | AI-Drafted Messages experiment results | 2 | No | Chrome DevTools MCP | Same, at `https://app.growthbook.io/experiment/exp_19g6dmx7ue7a1#results`. Context only: time per task and cancellations come from Nelson's post-fix report below (Danny, Dec 29), so don't log this page's lookback values for those cells. |
| `growthbook:rep_19g6dmxovy8gj` | [teammate]'s "Post 12/11 fix" report on the drafts experiment | 2 | No | Chrome DevTools MCP | Same, at `https://app.growthbook.io/report/rep_19g6dmxovy8gj`. |

### Jira workstreams

| Project | Workstream or epic | Status |
| --- | --- | --- |
| 1. Summary Card (Weight Loss) | None found in QCARE (QCARE-409 "Summary Card - Clinical Rules for Intake Flags" may belong here) | Proposed |
| 2. AI-Drafted Messages | QCARE-1 (epic QCARE-7 underneath) | Proposed |
| 3. Provider Pay | QCARE-3 | Proposed |
| 4. Summary Card Expansion | QCARE-420 (epics QCARE-417 SH front end, QCARE-418 Hair) | Proposed |
| 5. AI-Recommended Next Actions | QCARE-2 | Proposed |

## Canonical sources

One row per number cell. Only a Confirmed row is canonical. A new value from a canonical source, with no other source disagreeing, may become an edit. A new value from any other source becomes a "Needs your call" item. A cell with no row here can never be edited from a number; new evidence for it is a proposal.

| Target | Metric | Source key | Status | How to read |
| --- | --- | --- | --- | --- |
| `S1/metrics/time per task/current` | Summary Card time per task vs control | `growthbook:exp_19g6cmuyx6qky` | Confirmed | Time per task row, relative change, with the date range. |
| `S2/metrics/time per task/current` | Drafts time per task vs control | `growthbook:rep_19g6dmxovy8gj` | Confirmed | Nelson's post-fix report, time per task row, Dec 21 onward: the window since the pricing fix and the 75% draft show rate. Danny confirmed Dec 29 and closed C2. |
| `S2/metrics/draft acceptance rate (jaccard index > 0.95)/current` | Draft acceptance (Jaccard index > 0.95) | `sheet:1C-0QT7hodklbsAvyMIiIjmt5-wotsrnUuC8fcp8iLDo` | Confirmed | Summary tab. Flag F2 and conflict C3 are open, so this cell is flag-only for now. |
| `S2/metrics/message quality: clinical interaction score (cis), sent messages/current` | CIS on sent messages | `doc:12bOM_6UZzAd_sBh7pd0-D8k2euoMgmnDPSkD4CBUYjM` | Confirmed | [teammate]'s A/B evaluation, second tab: treatment and control CIS on sent messages, with the sample window. Danny confirmed Dec 30 and answered conflict C4. The tab is marked WIP, so re-read it each run. |
| `S2/metrics/safety/current` | Open P0 safety issues | `jira:qcare` | Proposed | `project = QCARE AND labels = safety AND statusCategory != Done`; count rows whose priority name starts with "P0". |
| `S2/metrics/cancellations, wl/current` | WL cancellations, day 0 and day 14 | `growthbook:rep_19g6dmxovy8gj` | Confirmed | Nelson's post-fix report, day 0 and day 14 cancel rows, Dec 21 onward. Danny confirmed Dec 29 and closed C5. |
| `S3/metrics/fy27 net savings/current` | Provider Pay FY27 net savings | `sheet:1GZqrZuQ76pV2OUiubV5xVrhH747BiKHpcPdazYelAvY` | Confirmed | Finance Report for E-Team, FY2027 column, Provider Pay row. |
| `S3/metrics/cost per clinician task/current` | Cost per clinician task | none | Needs Danny | Conflict C1 is open. |
| `S1/metrics/first 100 chart audit/current` | First 100 chart audit | none | Needs Danny | No source named yet. |
| `S1/metrics/clinical quality score (cqs) and refer rate/current` | CQS and refer rate | none | Needs Danny | No source named yet. |

Milestone dates are locked, so date evidence only feeds proposals. Read proposals from the SSOT "Date Tracker" tab and cross-check every deck date against Slack, because decks go stale within a day.
