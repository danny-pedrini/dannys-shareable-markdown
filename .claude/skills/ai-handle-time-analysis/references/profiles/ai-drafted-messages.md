# Profile: AI-drafted messages (Galen Phase 3)

The first profile, built from the Nov 30 to Dec 14, 2026 analysis. Values marked "Dec run" are the last measured values. Recompute them each run, and use them only to check that a rerun of the same window reproduces them. Ledger IDs in brackets point to `Quality-of-Care/Phase-3/Analytics/skill-build/LEDGER.md`.

## Run storage
- runs_root: `Quality-of-Care/Phase-3/Analytics/runs/`. `.gitignore` covers `Quality-of-Care/Phase-3/Analytics/runs/*/data/`.

## Sources (read at Step 0, never copied)
- analysis plan: `Quality-of-Care/Phase-3/Analytics/AI-Drafts-Message-Time-Failure-Mode-Analysis-Plan.md` (Dec run record, including the 25 verification results)
- failure-mode definition: `Quality-of-Care/Phase-3/Evals/Failure-Mode-Definition.md` (v0.4). It still names the 10% rate floor. Where it disagrees with the listing line below, this profile wins until the definition gets its versioned update.
- catalog: `Quality-of-Care/Phase-3/Analytics/relabel-v2/catalog.md` (75 entries)
- relabel prompt: `Quality-of-Care/Phase-3/Analytics/relabel-v2/PROMPT-system.md`. This is the source of truth; regenerate the catalog from it and diff before each run. Method record: `relabel-v2/METHOD.md`.
- report Doc: `1Ye27Kdgp1ZbcinYFVfXduTcsArSyhhRm73qHNSl-Y-s`, tabs `t.i4anansr534w` "Failure Modes to Address" and `t.0` "Edit Patterns > AHT"
- goal and its source link: a 20% handle-time cut, not the 30% in the experiment's hypothesis text [L-320]. Source: ADS sizing, Scenario 2
- companion funnel: `Quality-of-Care/Phase-3/Analytics/AI-Drafts-Draft-Exposure-Funnel.md`, `Quality-of-Care/Phase-3/Analytics/draft-exposure-funnel-universe.sql`

## Experiment
- key and table: `enable_pregenerated_ai_draft_messages` in `clubroom-prod.datamarts.experiments_buckets` (unnest `experiments`). The experiment was reset in early December 2026, so confirm the key, gate and assignment attribute at Step 1. [L-135]
- randomization unit: patient. That gives a same-provider Control arm for ramp providers. Pilot providers have drafts on for every patient, so pilot is analyzed separately. [L-007, L-140]
- known bugs and fixes: before Nov 24, 2026, the frontend logged Control patients only through Prescribe or Refer, and `experiments_buckets` stored the clinician, not the patient. Arms come from the exposure log for patients first logged at or after Nov 23 21:00 UTC. That fix time is an estimate (the hour the Control share jumped, plus 10 minutes). [L-147, L-011]
- unusable phases: phase 0 (biased by the logging bug). [L-013]
- contamination: about 97% of pilot providers' patients have no arm, and a few Control patients got drafts shown. Drop them and count contamination by cohort. [L-012]
- headline metric: `assignment_user_handle_time_seconds` in `clubroom-prod.bi.emr_task_pdt`, filter `assignment_user_id = task_completed_user_id`. It is wall-clock time. The table has several rows per task, so dedup to one row per task. A rebuild matched the relative effect but not the levels. [L-148, L-155, L-187]
- CUPED: on gives +0.8% (cite that figure), off gives about +10%. Ask Eng for the lookback and covariate before quoting any CUPED delta. [L-041, L-324]

## Data
- clinician filter: join `user_id` to `clubroom-prod.datamarts.emr_clinicians`, with `is_clinician = 1 AND is_care_coach = 0 AND is_cx = 0`. The flags are INT64. [L-138]
- draft events: `ai_draft_message:*` (clinician only). `message_draft:*` events are Care Coach Drafts, so the pre-launch baseline needs no draft adjustment. [L-139]
- timer: start `visit:show_message_ui`, stop the message's server `created_at`. The start event has no `visit_id` or `patient_id`, so join in two hops: each show to the next send in the same session, then that send to the message on `emr_user_id` and `visit_id` within -5 and +60 seconds (99.9% match). The gate is a match rate above 80% plus a 20-row hand check. [L-004, L-141]
- prescribe-drawer sends fire no `visit:send_message` and have no start, so seconds comparisons cover compose-bar sends only. Say so in the report. [L-153, L-156]
- action type: `task_completed_action_code` in `clubroom-prod.datamarts.emr_task`. `completed_action_code` in `emr_message_details` is filled on only 0.3% of sends. [L-142]
- clinician AI drafts: `draft_action_type` in `clubroom-prod.bi.base_store_messages`. `is_message_draft` flags Care Coach drafts only. [L-145]
- message type: `topic_mapping_chosen` via `message_id_response_message`. 77% of drafted sends link and 66% get a topic. Classify text with a model only if unknown passes 50%. [L-146]
- baseline: aggregate in BigQuery (726,368 sends in the Dec run). [L-152]
- readable on Dec 3, 2026: `bi.base_store_messages`, `bi.emr_task_message_drafts`. Blocked: the recommendation table, `base.base_messaging_message`, `raw_pg.store_messages`. [L-144, L-181]
- snippet inserts are logged, pasted saved text is not, so detect reused text from the text itself. [L-164]
- older labeled rounds (Pilot-Data CSVs, Oct 26 to Nov 19) have no clinician, message ID or arm and can't be joined. [L-150]

## Outcome rule
- similarity: word-set Jaccard on whitespace tokens of `filled_draft` against `sent_text`. Accepted at 0.95 or more, edited from 0.3 to under 0.95, replaced under 0.3. The `input_type` flag is unreliable. [L-015, L-044]
- strip before comparing: the system-appended block from the header "DETAILS ON YOUR TREATMENT" to the end; the `{{provider_intro}}` token; `[PROVIDER TO INSERT ...]` placeholders. `filled_draft` still carries the price placeholders. [L-157, L-190]
- not a change: greeting and sign-off, provider name or credentials, formatting. [L-241]
- slot drafts: `[PROVIDER TO INSERT ...]` (17% of drafts in the Dec run, most for a new price). Model "changed" with and without them. [L-191]
- Dec run: 2,621 drafted sends, 1,292 changed, acceptance 50.7% after stripping the treatment block.

## Traces
- table: `hims-prod-genai.otel_traces.traces_clinician_support_spans`. Route: `toolbox`. The local Toolbox BigQuery server read it as Danny on Dec 30, 2026 (14,288,436 rows; the view sits over `traces_clinician_support_spans_flattened`). The claude.ai connector is still denied, so never try it here. Large ID-list pulls still go through `scripts/pull_by_day.py` in Danny's terminal. [L-162, L-179]
- partition column: `landed_at`. Start a day or more before the first send. ID prefix to strip: `tr-`, then lowercase. [L-159, L-161, L-169]
- JSON paths: draft `response_content` at `$.message_response`; task `request_messages` at `$.request.snapshot.task_details.task_id`; action at `$.request.provider_action.action_type`; WL scope `treatment_type = "WEIGHT_MANAGEMENT"` at `$.request.snapshot.visits[0]`. Two span names carry drafts, and the generate span wins. [L-166, L-182]
- spans per trace: 4 provider-message spans. `inference_run_id` is null, and the model column is empty, so don't plan by generating model. [L-172, L-174]
- seven system-prompt versions were live in the Dec window. Give the reader the prompt once per version. [L-173]
- provider-stated reasons: `hims-prod-genai.hdef_eval.hdef_eval_response_labels` (101 drafts in the Dec run). Supporting evidence only; never counts toward a rate. [L-178]
- reader context: the trace's own system prompt; protocol text from `your-org/clinician-support` at the commit live for each draft; WL clinical guidelines from Docebo (newest copy before the window, confirm the date with Danny) only for dose and treatment-decision patterns. [L-211, L-214, L-215]
- packets hold the last 7 thread entries, with long messages cut near 400 characters. Danny accepted this as long as trace IDs are present. [L-185]
- pharmacy-flag tasks: the model sees only the task type, patient ID and name, so why the task fired never reaches it. Owner: EMR or CDS data. [L-176]

## Sizing
- drafted sends in window: recompute each run (Dec run: 2,621)
- drafted sends per task: 0.419 drafted sends per treatment task, against 0.613 compose-bar sends. The funnel shows 40.4% of treatment tasks ending in a drafted send, and the gap to 0.419 is unexplained. Quote both with what each counts. [L-036, L-186]
- handle time per task: 127.8 seconds in the Dec run (the experiment platform's 2.13 minutes). Name its source in the report. [L-108, L-327]
- draft-to-send cap: 600 seconds. [L-108]
- placeholder rule keys:
  - `PRICE_MISSING`: `[PROVIDER TO INSERT NEW PRICE]`
  - `INTERACTION_NO_SOURCE`: `[PROVIDER TO INSERT INTERACTION ANSWER]`
- reconcile check: the price row reproduces 339 drafts and 0.83% on the Dec window. [L-123]

## Listing line and tiers
- rate floor (only if accepted drafts are labeled): 10% at the low end of a 95% Jeffreys interval, recomputed without the top provider. [L-069, L-113]
- listing line: at least 10 drafts (0.8% of changed drafts), at least 5 providers, top provider at most 40%. Recheck the provider minimum if the sample is much smaller. [L-121]
- Watch tier: low end at least 5% and at least 3 providers (Danny's bounds, Dec 3). [L-086]
- habitual rewriters: providers with 80% or more of drafts rewritten, using corrected outcomes (11 in the Dec run). They are excluded from rewrite evidence. [L-077, L-078]

## Readers
- litellm reader: `vertex-deepseek-v4-1-flash` (check the gateway for a newer DeepSeek). If a granted model is missing, check which key is in use. [L-266]
- step-up reader: Opus 5.5 through LiteLLM. Confirm the exact string with `run_reader.py --check --list`. Second choice: `openai.gpt-6-sol`, with `LITELLM_TEMPERATURE=none`, plus `LITELLM_TOKEN_PARAM=max_completion_tokens` if an HTTP 400 names it. [L-269]
- agreement threshold: `[Assumption: 90% (needs validation)]`, from 27 of 30 confirmed on Dec 4; sample size per key: `[Assumption: 10 (needs validation)]`
- label-QA redo thresholds: stage 1 over 15%, stage 2 over 10%, none-fits over 10%. These are uncalibrated; ask Danny to confirm them at Step 1. [L-198]

## Owners
- EMR or CDS data: data the model never gets (price, the provider's decision, why a task fired)
- AI Eng prompt: prompt rules and behaviors
- Clinical Quality: safety content, guideline questions, protocol sources
- Care Ops: content Care Ops owns; never a Care Ops process item

## Rulings to carry into reader briefs
- Price: a scheduled step up at a check-in already has price consent. A repeat step or decrease doesn't change the price. A drug change, an unscheduled increase or a multi-step jump can, and then needs consent. If the model has the price, it writes no placeholder. The check-in review queue stands in for "scheduled" and is unvalidated. (Dec 3) [L-098, L-101, L-177]
- Eligibility rests on the highest historical BMI. Restate a numeric ruling with an example before applying it. (Dec 3) [L-111]
- Don't count drafts that name a medicine the chart lists an allergy to. (Dec 3) [L-112]
- Top dose belongs to a plan, not a drug. At the top dose the draft names the plan's highest dose and the options that apply to this patient. Mounjaro and the tirzepatide 15 mg next step are open questions for Clinical Quality. (Dec 4) [L-126]
- CR-RP1.8: exemplars win over AI Eng rules unless the rule encodes a safety requirement. It covers patients switching from another GLP-1 only. The combine and double-up warnings stay held for Clinical Quality. (Dec 3) [L-074]
- A dose or medication the provider chose is an input issue. "What is this medication for" is a prompt fix. (Dec 3) [L-103]

## Jira (read only, for dedup at Step 11)
- site: `yourcompany.atlassian.net`
- parent epics: `QCARE-7` (draft content), `QCARE-89` (draft exposure). QCARE has no components. [L-395]
- trace link format: `https://hims-data-platform-production-workspace.cloud.databricks.com/ml/experiments/2902589027514194/traces?selectedEvaluationId=tr-<32 hex>`. Don't wrap linked IDs in backticks. [L-369]
- Dec run tickets to reconcile against: QCARE-392 to QCARE-396, comments on QCARE-363, 324, 323, 299. [L-377]

## Known costs to check first
- Provider decision missing: 98 drafts, 0.36% of handle time counted, 0.95% ceiling (Dec run, relabel). It is the largest cost the draft can't fix. [L-127]
