# Profile: Galen Phase 3, AI-drafted provider messages (EMR)

Values come from the 11/28 UAT run (execute session `3c7b9b10-26ac-4f70-8a0f-5a535514fea2`: its sheet reads and writes, sign-in page and QA report; file session `b7451845-cade-4bca-85da-37cbe6841d1e`: its Jira writes), the filed tickets QCARE-370 to QCARE-373, Danny's 11/28 rulings recorded in the `emr-uat-bug-filing-conventions` memory (labels, assignees, priority defaults, link type, transitions), and his 11/30 answers in `design-notes.md`. Step 1 re-reads every live source, so a value that has changed stops the run at preflight.

## Run storage
- runs_root: `Quality-of-Care/Phase-3/Launch/UAT-runs/`

## Test sheet
- sheet_id: `1PHcv8vl92xGnIjksBS2QsK2Y775eDGgkHqnMkQdHhtA` ("Galen Phase 3 UAT: AI-Drafted Messages (Provider Test Cases)")
- owner_tab: `Danny` (gid `1592230973`)
  - header_row: `5`; test_rows: `6` to `40`
  - columns: test_id `A`, visit `H`, result `I`, notes `J`
  - tester_notes_block: `A42:B47`
- cross_read_tabs (read only, header row read at run start to map columns):
  - `CQA (Brendyn, Tiffany, [Clinical Quality co-lead])` (gid `885808142`): results from Brendyn The, Tiffany Fearon and [Clinical Quality co-lead] (the sheet gives no surname; do not add one). Header is row 1 and has a Tester column, so its columns differ from the owner tab.
  - `[Care PMO project manager] - CQA fails` (gid `1660479971`): [Care PMO project manager]'s copy of the failed rows
  - `Summary of Issues` (gid `2065394331`): [Care PMO project manager]'s summary
- test_definitions_tab: `Test Cases` (gid `259517088`)
- visits_tab: `Staging Visits` (gid `312744897`), read only unless Danny approves a visits note in the E4 batch
- sheet row link: `(internal link)>&range=A<row>`

## Environment
- environment: `Staging` (every run uses Staging unless Danny says otherwise for that run)
- base_url: `https://emr-dev.staging.emr.himshers.com`
- sign_in_path: `/login`
- visit_url: `https://emr-dev.staging.emr.himshers.com/patients/<patientId>?visitId=<visitId>`
- account caveats a tester will see:
  - Banner "Prescribing unavailable — Outside Your Qualifications". It does not block the AI-draft tests.
  - Modal "Dosespot Identity Proofing Required" after a page load. Close it with its close control. Never complete it.
- never-submit controls: the Prescribe drawer's send or submit, the Refer drawer's send or submit, and the compose bar's send

## Requirements
- page: Acceptance Criteria: AI-Drafted Messages (EMR Functionality) (page ID `3447291919`)
- local_mirror: `Quality-of-Care/Phase-3/Requirements/Acceptance-Criteria-AI-Drafted-Messages-EMR-Functionality.md`, synced 10/14
- launch-blocking flows (for the P1 default): the full feedback loop (tests 20, 20a, 21, 21a), per gap-analysis item 12 on the criteria page

## Design
- figma_file: `Qz2RbX5Eg9bLRjMEnycUGN` (URL slug `EMR--Based-on-Sprout-`)
- nodes:
  - `3251:178005`: Phase 1 & Phase 3 (section; too large for get_metadata, use get_screenshot)
  - `4996:168214`: Feedback Module
  - `4996:156358`: feedback modal, empty
  - `4996:165453`: feedback modal, dropdown open
  - `3772:76453`: Card/AI/Draft
  - `3772:114472`: composer with Restore AI Draft
  - `3772:75518`: Prescribe drawer opened from the page
- design_references (from the nodes the 11/28 tickets cite; every other row has none until Danny adds one at intake):
  - `FBK-21.1`: figma `4996:168214`, figma `4996:165453`
  - `FBK-21.3`: figma `4996:156358`
  - `CMP-11.1`: figma `3772:114472`
  - `CMP-12`: figma `3772:76453`
  - `REV-01.1`: figma `3772:75518`

## Jira
- site: `yourcompany.atlassian.net`; project: `QCARE`; issue type: `Bug`
- parent epic: `QCARE-89` ("EMR - AI Drafted Messages Bugs"). Not `QCARE-7`, which holds eval and model issues from provider labeling.
- priorities: `P0 - Unbreak NOW`, `P1 - Feature Blocker`, `P2 - Non-Blocker`, `P3 - Everything Else`, `Needs Prioritization`
- priority defaults: a bug in a launch-blocking flow is `P1 - Feature Blocker`; a label or copy mismatch where behavior is correct is `P2 - Non-Blocker`; a cosmetic state under 200 ms is `P3 - Everything Else`. Danny decides every priority.
- labels: `ai-draft-messages`, `uat`
- default assignee: `[frontend engineer]` (accountId `639bc126f134138b5a518f60`)
- backend assignee: `Malhar Bakulchandra Desai` (look up with lookupJiraAccountId at F6), only when the evidence shows a backend defect
- link type for related tickets: `Relates`
- transitions note: QCARE has no Reopen transition. A Done ticket moves to In Review, In Progress, Backlog or Selected for development.
- duplicate search start date: `2026-09-01`

## People
- testers: Danny Pedrini, Tiffany Fearon, Brendyn The, [Clinical Quality co-lead] (no surname in any UAT source), [Care PMO project manager]
- data and visits help: Reshman Rahman
- product or eng questions: [frontend engineer]

## Slack
- channel for asks: `#xfn-care-ai`

## Code
- repo: `your-org/emr-clients`, default branch `main`
