# Profile: <feature name>

Copy this file to `<feature-slug>.md` and fill every field. The skill reads feature values only from here. A field an entry point needs that is blank stops the run at Gate 0. Write names, IDs and strings exactly as their source does. Mark any value nobody has checked `[Assumption: X (needs validation)]`.

## Run storage
- runs_root: `<repo folder>`. Each run's `data/` subfolder must be gitignored.

## Sources (read at Step 0, never copied)
- analysis plan: `<path, or none>`
- failure-mode definition: `<path>` (version `<v>`)
- catalog: `<path, or none (Step 8 runs)>`
- relabel prompt: `<path>` (the source of truth for what each key means)
- report Doc: `<Doc ID>`, tabs `<tab ID>` "<title>", `<tab ID>` "<title>"
- goal and its source link: `<goal>`, `<URL>`
- companion funnel: `<doc path>`, `<SQL path>`

## Current state (read at Step 1, before any default)
- state sources: `<status file>`, `<experiment platform pages>`, `<launch or ramp doc>`
- last read (`<date>`): `<headline effect with its window, ramp level, recent changes>`

## Models
- model split: `<experiment key and shares by date, or one model>`
- model per draft: `<where each draft records the model that wrote it>`

## Experiment
- key and table: `<experiment key>` in `<table>`
- randomization unit: `<patient | provider | task>`
- usable window: `<dates>`; unusable phases: `<list>`
- known bugs and fixes: `<list, with fix time and whether it is an estimate>`
- headline metric: `<column>` in `<table>`, filter `<filter>`
- CUPED setting: `<on | off>`, lookback `<ask Eng>`

## Data
- draft text source: `<query template for one send day, and the test that shows it matches unedited sends>`
- population query: `<drafted-send query>`, `<Control-send query>`
- clinician filter: `<SQL predicate>`
- draft events: `<event names>`; events to exclude: `<names>`
- timer: start `<event>`, stop `<column>`, join `<rule and match rate>`
- action type: `<table.column>`
- message type: `<rule>`; unknown-type threshold for model classification: `<n>%`
- drafted sends table: `<table>`, columns `<filled draft>`, `<sent text>`, `<draft id>`
- tables known unreadable: `<list with date>`

## Outcome rule
- similarity: `<method>`; accepted at `<x>` or more, edited from `<y>` to under `<x>`, replaced under `<y>`
- strip before comparing: `<regex list>`
- not a change: `<list>`
- slot drafts that can't be accepted: `<pattern>`

## Traces
- table: `<table>`; route: `<toolbox | connector | terminal_only>`
- partition column: `<col>`; ID prefix to strip: `<prefix>`
- JSON paths: draft `<path>`, task `<path>`, action `<path>`, feature scope `<path>`
- spans per trace: `<n>`; span that wins: `<name>`
- provider-stated reasons: `<table>` (supporting evidence only)
- reader context: `<prompt repo and path>`, `<protocol repo and path>`, `<guidelines source and copy date>`

## Sizing
- drafted sends in window: recompute each run
- labeled sample: `<drafted sends to read>`
- drafted sends per task: `<value>` (source `<funnel>`)
- handle time per task: `<seconds>` (source `<metric>`)
- draft-to-send cap: `<seconds>`
- placeholder rule keys: `<KEY>`: `<placeholder text>`, one per line

## Listing line and tiers
- rate floor (only if accepted drafts are labeled): `<x>%` low end, provider-removal test
- listing line: at least `<n>` drafts, at least `<n>` providers, top provider at most `<x>%`
- Watch tier: `<bounds>`
- habitual rewriters: `<rule>`, excluded from rewrite evidence

## Readers
- litellm reader: `<model string>` (check the gateway for a newer one)
- step-up reader: `<model string>`, second choice `<model string>`, with quirks
- agreement threshold: `<x>%`; sample size per key: `<n>`
- label-QA redo thresholds: stage 1 `<x>%`, stage 2 `<x>%`, none-fits `<x>%`

## Owners
- `<owner name>`: `<what they fix>`, one per line

## Rulings to carry into reader briefs
- `<ruling, date>`, one per line

## Verification questions (Step 2, on top of the method's list)
- `<question>`, one per line

## Jira (read only, for dedup at Step 11)
- site: `<site>`; parent epics: `<key>` (<what it covers>), one per line
- trace link format: `<URL with <id>>`

## Known costs to check first
- `<cost, last value and date>`
