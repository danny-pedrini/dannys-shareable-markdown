# Profile: <initiative name>

Copy this file to `<initiative-slug>.md` and fill every field. The skill reads only this file for initiative values. A field the run needs that is blank stops the run at Step 0. Every name, ID and string here becomes part of the corpus `scripts/check_artifact.py` checks against, so write each exactly as its source does.

## Run storage
- runs_root: `<repo folder for run folders, e.g. Quality-of-Care/<Phase>/Launch/UAT-runs/>`

## Test sheet
- sheet_id: `<Google Sheet ID>`
- owner_tab: `<tab name>` (gid `<gid>`)
  - header_row: `<n>`; test_rows: `<first>` to `<last>`
  - columns: test_id `<col>`, visit `<col>`, result `<col>`, notes `<col>`
  - tester_notes_block: `<range, or none>`
- cross_read_tabs (read only, header row read at run start to map columns):
  - `<tab name>` (gid `<gid>`): `<whose results>`
- test_definitions_tab: `<tab name>` (gid `<gid>`)
- visits_tab: `<tab name>` (gid `<gid>`), read only unless Danny approves a visits note in the E4 batch
- sheet row link: `(internal link)>/edit#gid=<gid>&range=A<row>`

## Environment
- environment: `Staging` (every run uses Staging unless Danny says otherwise for that run)
- base_url: `<URL>`
- sign_in_path: `<path>`
- visit_url: `<base_url>/<pattern with <patientId> and <visitId>>`
- account caveats a tester will see: `<banner or modal text, verbatim, and what to do>`
- never-submit controls: `<buttons that send a prescription, referral or message>`

## Requirements
- page: [<title>](<Confluence URL>) (page ID `<id>`)
- local_mirror: `<repo path>`, synced `<date>`
- launch-blocking flows (for the P1 default): `<flows the page marks as launch-blocking, with the section that says so>`

## Design
- figma_file: `<file key>` (URL slug `<slug>`)
- nodes: `<node ID>`: `<frame name>`, one per line
- design_references (rows compared to a design; Danny can add or change them at intake):
  - `<TEST-ID>`: figma `<node ID>` | prototype `<URL>` | prototype `file://<absolute path>`

## Jira
- site: `<site>`; project: `<key>`; issue type: `Bug`
- parent epic: `<key>` ("<epic title>"). Not `<keys to avoid>`.
- priorities: `<names, exactly as Jira lists them>`
- priority defaults: `<rule per level>`
- labels: `<labels>`
- default assignee: `<display name>` (accountId `<id>`)
- backend assignee: `<display name>` (accountId `<id>`, or "look up with lookupJiraAccountId at F6")
- link type for related tickets: `<type>`
- transitions note: `<e.g. no Reopen transition; a Done ticket moves to In Review>`
- duplicate search start date: `<YYYY-MM-DD>`

## People
- testers: `<full names as they appear in sources>`
- data and visits help: `<name>`
- product or eng questions: `<name>`

## Slack
- channel for asks: `<#channel>`

## Code
- repo: `<owner/repo>`, default branch `<branch>`
