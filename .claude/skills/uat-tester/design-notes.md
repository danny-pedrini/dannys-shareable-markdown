# Design notes: uat-tester

Built 2026-11-30 with agent-architect (Full Process) from the 11/28 Galen Phase 3 UAT sessions: execute `3c7b9b10-26ac-4f70-8a0f-5a535514fea2` and file `b7451845-cade-4bca-85da-37cbe6841d1e`, and the build prompt `Quality-of-Care/Phase-3/Launch/PROMPT-Build-UAT-QA-Skill-2026-11-28.md`.

## Danny's answers to the confirmation batch (2026-11-30, verbatim)

1. Runtime: "Default" (built in VS Code with Claude Code connector names; first live run in Claude Code).
2. Name: "uat-tester".
3. Ticket format: "Switch bug-ticket itself to the new format". The format now lives in `.claude/skills/bug-ticket/references/ticket-format.md`, and both skills read it.
4. Handoff: "Default" (execute writes `findings.md`; file reads it).
5. Screenshots: "I think default? It would be nice to have easy access to screenshots in my repo here if Eng asks for them". Screenshots stay on disk in each run folder and are git-ignored.
6. Sheet-write graduation: "Default".
7. Subagent budget: "Default" (separate sessions per entry point).
8. Evals split: "Default".
9. Production check: "All UAT intended to be done in staging only unless told otherwise." No production flag. The environment comes from the profile and can change only at intake.
10. Sign-in: "Default".
11. Profile: "Default. Might need you to explain this one to me better."

## Decisions made in the build

| Decision | Why |
|---|---|
| One skill, two entry points, one run folder | Danny ran them as two sessions; the hook's 8-spawn cap needs that split anyway |
| Failure modes in `references/qa-rubric.md`, graded every run; `evals.md` holds only adopted evals | Danny asked for general rules that drive evals, and for evals recorded only on his approval |
| Exemptions only in the rubric | The 10/15 blind-exemption failure |
| `check_artifact.py` corpus = saved sources, evidence, context, profile, ticket format | Makes "every name, number and ID appears in a source the run read" checkable by script |
| `check_sheet.py` W5 reads Rulings in `context.md` | Danny ruled some Blocked rows Pass on 11/28; only his ruling may do that |
| Evidence log per row | Repro steps must come from what the run did, with every click |
| Tickets drop the "Production. Only Staging was checked." line | Answer 9: Staging is the intended environment, and the **Where:** line names it |
| Shared `verify_observability.py` from agent-architect, not a copy | One script to maintain |
| [Clinical Quality co-lead] has no surname in the profile | No UAT source gives one; a surname from the stakeholder directory would be an inference |
| The Met column uses Met, Not met and Not tested, not the 11/28 Yes, No and Wording differs | The build prompt's section 3 names those three values. A wording difference is Not met, with the difference in the On Staging cell |
| Design-phase evals advisor ran 2026-11-30 | Its specification fixes S1 to S4 and S6 to S11 went into the scripts, rubric and briefs. S5 (the 11/28 example breaks the step and link rules) is a known gap in the example, not the rules. Its 31 eval proposals wait for Danny in `observability/evals-advisor/2026-11-30-mode1.md` |
