# Quality of Care: Project Updates

> **Source:** Local mirror of Danny's Google Doc Quality of Care: Project Updates. The project-update-curator skill edits this file, and Danny pastes it into the Doc. Seeded Dec 29, 2026 from the Dec 18 mirror, which matched the Doc apart from export formatting.

## 1. Summary Card (Weight Loss) 🟢

**What it is:** A card at the top-center of the EMR that specifies the task type and summarizes intake flags and vitals. This enables providers to form an initial hypothesis on their treatment decision before they review the full chart, rather than treasure hunting the chart for basic details of the visit like they did prior to this feature. (v1.5 of the Summary Card, rolling out for Hair, Sexual Health (SH), and eventually Weight Loss (WL) in Q1, will be sufficiently comprehensive such that providers will no longer be required to review intake forms further down on the chart.)

**Docs:** PRD · Analytics requirements · Experiment reset proposal · [Experiment results](https://app.growthbook.io/experiment/exp_19g6cmuyx6qky#results) · AOP impact sizing

| **Milestones** | **Date** | **State** |
| --- | --- | --- |
| Rolled out to 50% of providers | Nov 16 | Done |
| Bug fix deployed (card flagged stale intake answers) and communicated to providers | Dec 14 | Done |
| Experiment reset with fresh randomization | Dec 17 | Done |
| Statistically significant read (upon return from holiday break) | Jan 4 | On track |
| Experiment readout | Jan 11 | Scheduled |
| Full rollout to all WL providers | **Jan 5** | On track |

| **Metric** | **Goal** | **Current** | **Drivers** |
| --- | --- | --- | --- |
| **Time per task** | **10% lower** than control | **No clean read** | An earlier 9% saving was thrown out because it…<br>- Overstated the effect because the treatment group was faster at baseline<br>- Understated the effect because a bug flagging stale intake answers was slowing providers down. |
| **First 100 chart audit** | Pass | **100%** of the first 100 charts passed | |
| Clinical Quality Score (CQS) and refer rate | - | Not yet read | |

---

## 2. AI-Drafted Messages 🟡

**What it is:** After a provider picks an action, AI pre-fills a chart-grounded draft of the patient message. The provider reviews, edits, and sends it. Nothing auto-sends.

**Docs:** Launch brief · [Experiment results](https://app.growthbook.io/experiment/exp_19g6dmx7ue7a1#results) · Other Provider Drafts Metrics · Failure modes impacting time per task · Message content & eval requirements · Voice and style guide · Few-shot examples · Analytics requirements · AOP impact sizing

| **Milestones** | **Date** | **State** |
| --- | --- | --- |
| Provider pilot (8 providers) | Oct 26 through Dec 4 | Done |
| Rolled out to 5% of WL patients | Nov 19 | Done |
| Rolled out to 20% of WL patients | Dec 14 | Done |
| Rolled out to 50% | Dec 22 (tentative) | Pending. Dependent on failure modes observed from recent switch to GPT Luna-6 model |
| Full rollout to all WL patients | Jan 20 | Pending. Lower confidence in this date, based on time needed to burn down failure modes and calibrate judges before getting a statistically significant read |

| **Metric** | **Goal** | **Current*** | **Drivers** |
| --- | --- | --- | --- |
| **Time per task** | **20% lower** than control | **-0.9%** | - Drafts reach providers on only 70% of tasks, up from 40% (still working through bugs)<br>- Highest impact to time per task failure modes here–price failure modes require an API on the Store side that is being built (ETA early-to-mid Jan) |
| **Draft acceptance rate** *(Jaccard index > 0.95)* | **65%** | **38%** | Most common edit patterns here |
| **Cancellations, WL** | Lower than control | Day 0: **-14.4%** (6.13% → 5.21%). Day 14: **-14.1%** (9.77% → 8.35%). | ADS confirming these early, promising results |
| **Message quality: Clinical Interaction Score (CIS), sent messages** | **90%** | **No read yet** | Further judge calibration in process to reduce high rates of false positives |
| **Safety** | No open P0 issues related to safety | **0** | |

*Results not yet statistically significant

---

## 3. Provider Pay 🟢

**What it is:** Providers are now paid for completed tasks per hour (not just for treatment decisions), with a CQS bonus, twice-monthly payouts, and daily efficiency calculations (instead of monthly)

**Docs:** PRD · Acceptance criteria · Analytics requirements

| **Milestones** | **Date** | **State** |
| --- | --- | --- |
| Activity dashboard live | Dec 1 | Done |
| First pay cycle closed, sent to Accounting | Dec 17 | Done |
| First deposits | Dec 20 through Dec 24 | Pending. After Accounting review |
| First actual cost read | January (December close) | Pending |

| **Metric** | **Goal** | **Current** | **Drivers** |
| --- | --- | --- | --- |
| **FY27 net savings** | **$0.87M** (net of the 4.4% CQS bonus) | **First actual read in January** | |
| **Cost per clinician task** | **-2.5%** | Modeled November cost was **4.3% lower** ($85K below $1.88M). Modeled, not actual | Pay now rewards tasks per hour, and a message is a fast task:<br>- First actions on new visits shifted from prescribing to messaging, from 28% to 36%, driven by about 50 providers<br>- Hair loss day-0 prescriptions fell 2 points (84.3% → 82.3%), and cost is flat so far<br>- We sent direct comms to the 39 highest-messaging providers on Dec 11. Their rate fell from 51% to 32% by Dec 15, with one provider still near 90%. The first read on day-7 prescriptions after the comms is due Dec 21 |
| **Guardrails:** CQS, provider retention, pay inquiries, Submit to Subscribe (S2S) conversion | No decline | Not yet read | Watch item: S2S conversion, if messaging rate doesn’t come down to baseline levels |

---

## 4. Summary Card Expansion (Sexual Health and Hair) 🟢

**What it is:** A richer version of the Summary Card for SH, Hair, and eventually WL. It surfaces the facts a decision rests on, flags safety mismatches, and enables providers to make a treatment decision without having to review intake forms.

**Docs:** PRD · Acceptance criteria · [SH prototype](https://emr-galen.netlify.app/phase-01/sexual-health/) · [Hair prototype](https://emr-galen.netlify.app/phase-01/hair-loss/) · AOP impact sizing

| **Milestones** | **Date** | **State** |
| --- | --- | --- |
| Engineering kickoff - SH and Hair | Dec 12 | Done |
| SH experiment launch | Jan 25 | On track |
| Hair experiment launch | Feb 1 | On track |

**Goal:** Reduce time per task by 10%

**Guardrails:** CQS, refer rate, skip rate, and first 100 chart audit

---

## 5. AI-Recommended Next Actions (Weight Loss) 🟢

**What it is:** A model recommends one next action, with drug, dose, and reasons, at the bottom of the Summary Card. The provider accepts or dismisses it, and it shows only when the model is confident enough.

**Docs:** PRD · Acceptance criteria · Feature brief · Model serving design · Early patient model coverage and agreement · AOP impact sizing

| **Milestones** | **Date** | **State** |
| --- | --- | --- |
| PRD and acceptance criteria shared with the team | Dec 16 | Done |
| Engineering kickoff | Jan 4 | Scheduled |
| WL experiment launch | Jan 25 | On track |

**Goal:** Reduce time per task by 30%

**Guardrails:** CQS, refer rate, skip rate, and first 100 chart audit
