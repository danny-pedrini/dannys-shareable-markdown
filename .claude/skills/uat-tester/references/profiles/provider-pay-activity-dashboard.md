# Profile: Provider Pay activity dashboard (EMR, December pay model)

Values come from the sheet's About and Test Providers tabs (read 12/1), the acceptance criteria page, Danny's 12/1 intake answers (in `context.md` of the run), and the #acp-provider-pay-rebuild threads read 12/1. Step 1 re-reads every live source, so a value that has changed stops the run at preflight. The sheet has no "visit" concept. In this profile the skill's `visit` column is the Test Provider ID column, and a "visit" in the skill's files means a provider ID.

## Run storage
- runs_root: `Quality-of-Care/Provider-Pay/UAT-runs/`

## Test sheet
- sheet_id: `1Dsfxf6oVLAvp7t4n59PIBRrN0lRjKzgrpQNEC9d6xLE` ("Provider Pay Activity Dashboard UAT: Care Ops Test Cases")
- owner_tab: `Danny` (gid `1785900720`)
  - header_row: `1`; test_rows: `2` to `20`
  - columns: test_id `A`, tester `H`, visit (Test Provider ID) `I`, result `J`, notes `K`
  - tester_notes_block: none
- cross_read_tabs (read only, header row read at run start to map columns):
  - `Test Cases` (gid `103068645`): the master list of the same 19 rows
  - `Summary of Issues` (gid `1458147930`)
- test_definitions_tab: `Test Cases` (gid `103068645`)
- visits_tab: `Test Providers` (gid `784867730`), read only. It lists the provider each scenario needs. Its ID column is empty at run start.
- other tabs: `About` (gid `331820915`), read only
- sheet row link: `(internal link)>`
- result values the sheet allows: To Be Tested, Pass, Fail, Blocked, Cannot Test. The skill writes Pass, Fail and Blocked only (Danny, 12/1: default).

## Environment
- environment: `Production` (Danny, 12/1: "Testing in prod"; [Care PMO project manager] in #acp-provider-pay-rebuild, 12/1: "Prod"). The sheet's About tab says Staging; the channel decision supersedes it.
- base_url: `https://emr.forhims.com/`
- sign_in_path: `/login` (default; confirmed at preflight)
- provider_pages: Admin Tools > Provider Pay, search by name or ID (admin view); the EMR dashboard (provider view)
- pay-period picker: `providerPayDebug.enable()` in the console on the admin page shows a "New pay model starts" picker; `providerPayDebug.disable()` turns it off. It only changes Danny's own browser. Danny approved running both through DevTools (12/1).
- test provider: Christine Marshall (Danny, 12/1: "Do Christine Marshall"). No other provider's pay page is opened unless Danny names the provider.
- production limits:
  - Real providers' pay counts are visible. Read only. Write the provider ID into column I and no other detail about the provider into the sheet.
  - DEF-02 completes real tasks on real patients. It is Blocked in production (Danny, 12/1: "That's fine").
  - Never complete a task, prescribe, refer or send a patient message.
- account caveats a tester will see: identity-proofing prompts, if any, are closed with their close control and never completed.
- never-submit controls: any control that completes a task, sends a prescription or referral, or sends a patient message

## Requirements
- page: Acceptance Criteria: Provider Pay EMR Changes for the December Pay Model (page ID `3581607938`)
- local_mirror: `Quality-of-Care/Provider-Pay/Provider-Pay-EMR-December-Acceptance-Criteria.md`. The live page still says "visit" (test 2a) and "labeled as pay" (test 2); the sheet says "task" and "activity dashboard" and wins.
- PRD: `(internal link)`
- precedence: the channel decisions in #acp-provider-pay-rebuild supersede the AC and the mocks (Danny, 12/1). The sheet's Pass If is the test. Where they differ, the row goes to Danny in the E5 batch.
- channel decisions read 12/1 (threads in C0C0JBY81NX):
  - "task", not "visit" ([Clinical Ops lead], 11/25, thread 1795619512.024819)
  - definitions open as a popover under the info icon ([product designer], 11/25, same thread)
  - "TMNT non-controlled" becomes "Testosterone (non-controlled)" (thread 1796064901.201449; Danny's 12/1 reply names QCARE-379 for it)
  - the payable-time text should not mention shifts (thread 1796064608.508159; Danny's 12/1 reply names QCARE-378 for it)
  - prod testing, and Danny added to the feature flag (thread 1795619512.024819)
- launch-blocking flows (for the P1 default): not stated on the page; Danny decides every priority

## Design
- figma_file: `C1sbRBXwBFO2eCx4Kk5RB1` (URL slug `Sprout--Components`)
- nodes:
  - `3150:2969`: Widget/Pay (the mocks the AC and About tab link; Danny, 12/1: also linked from the PRD)
  - `3159:693`: Definition open variant ([product designer]'s 11/25 popover fix)
- design_references (Danny, 12/1: default; others listed at preflight for his confirmation):
  - `REF-03`: figma `3150:2969`
- prototype: `https://emr-provider-pay.netlify.app/` needs a password that Danny has not supplied. The run does not open it.

## Jira
Needed by the file entry point only. Blank fields are filled from Danny's answers at file Step 0.
- site: `yourcompany.atlassian.net`; project: `QCARE`; issue type: `Bug`
- parent epic: `QCARE-239` (the AC's Epic field). Confirm before filing.
- existing tickets seen in the channel: `QCARE-378` (payable-time text mentions shifts), `QCARE-379` (rename TMNT non-controlled). Danny told the run to ignore QCARE-379 for now.
- priorities: read from Jira at F1
- labels: blank
- default assignee: blank
- link type for related tickets: blank
- duplicate search start date: `2026-11-24`

## People
- testers (About tab): [Care PMO project manager], Bryn Anderson, [Lead, Program Success]'s team, anyone [Program Success lead] assigns. This tab is Danny Pedrini's.
- product or eng questions: [teammate] (backend), [ML engineer] (frontend), [product designer] (design)
- DPE: Khalid Rizwan, [Workforce Management lead]

## Slack
- channel for asks: `#acp-provider-pay-rebuild` (C0C0JBY81NX). Drafts only; Danny sends.

## Code
- repo: `your-org/emr-clients`, default branch `main`
