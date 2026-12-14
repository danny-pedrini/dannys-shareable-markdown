# Judge map (hints, confirm at preflight)

These paths come from the Dec 1 read behind `Quality-of-Care/Phase-3/Evals/CIS-Reviewer-Rubric.md` (its Sources table). They may have moved since. They are hints for where to look. They are never a source for a rule or a claim about current behavior.

At Step 1, confirm every row from `hdef/eval/overlays/overlay_config.yaml` and `hdef/spec.yaml` in `your-org/clinician-support` at the pinned SHA. Those two files say which overlay attaches to which base judge and which judges run. When they disagree with this table, they win. Record the confirmed paths in `preflight.md` and note every row that moved.

## In scope

The eight judges in the CIS composite, plus completeness, which we want to add.

| Judge | Run-folder slug | Base judge (`your-org/ai`, under `ai/hdef/judges/library/` unless noted) | Overlay (`your-org/clinician-support`, `hdef/eval/overlays/`) | Intent docs to read, if they exist |
|---|---|---|---|---|
| Tone | `tone` | `tone/` | `tone_overlay_provider_draft_voice_v1.md` | none known |
| Coherence (writing quality) | `coherence` | `coherence/` | `coherence_overlay_provider_draft_writing_quality_v1.md` | `Quality-of-Care/Phase-3/Evals/Writing-Quality-Eval-Definition.md`, `Quality-of-Care/Phase-3/Evals/Writing-Quality-Eval-Plan.md` |
| Direction | `direction` | `direction/` | `direction_overlay_provider_draft_no_invented_logistics_v1.md` | none known |
| Done in one | `done-in-one` | `done_in_one/` | `done_in_one_overlay_provider_draft_v1.md` | none known |
| Drives results | `drives-results` | `drives_results/` | `drives_results_overlay_provider_draft_v1.md` | none known |
| Doctor relationship | `doctor-relationship` | `doctor_relationship/` | `doctor_relationship_overlay_provider_draft_known_info_v1.md` | none known |
| Rx guideline adherence | `rx-guideline-adherence` | `bespoke/protocol_adherence/rx/` plus the shared `bespoke/protocol_adherence/` code | `rx_guideline_adherence_overlay_provider_draft_silence_v1.md` | none known |
| Groundedness | `groundedness` | `groundedness/` | `groundedness_overlay_provider_draft_v1.md` | none known |
| Completeness | `completeness` | Not confirmed. Find it at run time: `search_code` with `completeness repo:your-org/ai path:ai/hdef/judges`, then confirm against `overlay_config.yaml` | `completeness_overlay_provider_draft_zone1_v1.md` | none known |

For every judge, also read these two docs for intent, if they are still on disk: `Quality-of-Care/Phase-3/Evals/5D-Judge-Mapping-and-Gaps-AI-Drafted-Messages.md` and `Quality-of-Care/Phase-3/Evals/Provider-Draft-Eval-Nine-Judges-teammate.md`. They explain why each judge exists. They never outrank the code.

A base judge folder usually holds `prompts/v1.md`, `__init__.py`, `models.py`, `general.py` and `spec.py`. Read every file in the folder at the pinned SHA, not only the prompt, because field descriptions in `models.py` can reach the model too.

## Out of scope

Semantic coverage, clinical decision quality, text lint and question answered. If Danny picks one of them, say "<judge> is outside the CIS composite, so this skill doesn't calibrate it" and stop.

## Mapping to the PRD

The PRD live doc (`Quality-of-Care/Phase-3/Requirements/PRD-Phase-3-Message-Type-Requirements-and-Eval-Bar-Live-Doc.md`, Part 2) defines 24 dimensions in 4 buckets. They don't map one to one onto the judges. Map the chosen judge to its dimensions fresh on every run, at Step 4, from the saved code and the saved PRD. Never reuse a mapping from an earlier run or from the reviewer rubric. Danny approves the mapping at Gate 1.
