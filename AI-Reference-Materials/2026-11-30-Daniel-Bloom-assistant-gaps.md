# What Daniel Bloom does with his AI assistant that I don't

> **Source:** [How I AI podcast with Claire Vo, guest Daniel Bloom](https://www.youtube.com/watch?v=p2qmX6TM0kw). Full transcript pulled from the video page on 2026-11-30 and used as the basis for this summary.

**The short version:** I've already built the hard part of a system like Daniel Bloom's: deep per-topic context, a hierarchical AGENTS.md, per-skill telemetry, and real scheduled jobs. What I'm missing is the set of forward-looking, self-improving loops that turn a knowledge base into a daily operating system. The four to build, in order, are a morning brief, proactive context capture, a weekly prep, and a self-improvement meta-task.

**Why this doc exists:** it's a pickup point for AI learning later. It captures the gaps worth closing and the order to close them, so I can start building when I have time instead of re-watching the video.

## The video

Daniel is a PM at a company he calls Mio. He walks through the Claude co-work system he uses to run around three-quarters of his time at the computer.

## What Daniel does that I don't

**1. A daily morning brief that fuses everything.** His runs live each morning. It reads the prior day's meeting transcripts from Granola, gives a one-liner plus any action item per meeting, then scans recent Slack and email for anything that needs attention. My only scheduled daily job just summarizes Substack posts from two authors. Nothing pulls my calendar, Slack, Gmail, and meeting transcripts into a single rundown of my day and what I owe people. This is the highest-value thing to build, and I already have the Gmail, Calendar, and Slack connections plus a meeting-transcription skill to feed it.

**2. A weekly prep that looks forward.** His Sunday task reviews the week ahead, recommends what to focus on, and asks how he wants to prep for each upcoming meeting. My weekly-context-refresh and galen-weekly-update skills both look backward: they audit drift and report what changed. Neither one sets next week's priorities or preps me for what's coming.

**3. Proactive context-gap detection.** This is the move Claire Vo singled out as the smartest thing in the episode. His brief flags terms, files, or milestones it doesn't recognize, such as "what's a settlement cap?", and offers to save the answer to his context files. I do a version of this by hand in My-Care-Questions.md. Flipping it so the assistant flags unknown terms on its own and saves them would compound fast in a domain as jargon-heavy as Care and the EMR.

**4. A draft-diff learning loop.** He has Claude compare the drafts it wrote against what he actually sent, then learn the gap, so the assistant's voice moves toward his over time. My danny-voice-exemplar.md even says its work-register exemplars section is empty and waiting for hand-curated examples. Automating the diff between draft and sent message would fill that file on its own and keep chipping away at the AI slop my own writing checklist fights.

**5. A skill-suggestion loop.** His self-improvement task watches for things he does repeatedly and proposes turning them into skills. That is how many of his skills were born. I have agent-architect to build a skill on request, but nothing that notices the repetitive work and suggests it.

**6. A scheduled system-level self-improvement meta-task.** This is the part he and Claire agreed could have been the whole episode. One weekly task that does the draft-diff, suggests new skills, surfaces the top frictions from the week, and critically vets the AI tips he collected before adopting any. My curriculum-sweep captures and files AI-learning links but never asks whether a tip is worth adopting into my setup. His "improve" skill is a critical auditor that makes that call. That vet-before-adopt step is missing everywhere in my workspace.

## Where my setup is already ahead

I should say this so I don't over-correct. I have per-skill observability, with an append-only invocation log, run traces, and edit-rate telemetry, that is more structured than his freeform friction notes. My context tree is also cleaner: a nested AGENTS.md per Galen phase. He'd probably want the telemetry.

One caveat before copying him wholesale: he runs on Notion plus Claude co-work, and I run on a markdown repo plus Cursor. The patterns transfer cleanly, but his "Notion as read-only source of truth" is just his version of my repo. I should keep the repo as the source of truth and not add Notion.

## What to build, in order

1. **Morning brief.** Highest daily payoff, and it uses connections I already have.
2. **Proactive context-gap capture.** Turn My-Care-Questions.md into a behavior the assistant runs on its own. Compounds fastest in a jargon-heavy domain.
3. **Weekly prep.** Forward-looking priorities plus meeting prep.
4. **Self-improvement meta-task.** Draft-diff, skill suggestions, friction review, and tip-vetting. This is the flywheel that maintains everything above.

## Workspace files to reference when I build

- `AI-Best-Practices/Anthropic-Automation-Layer-PM-Setup-Guide.md` (already describes a pre-meeting brief routine I haven't built)
- `.claude/skills/weekly-context-refresh`, `.claude/skills/galen-weekly-update`, `.claude/skills/curriculum-sweep`
- `danny-voice-exemplar.md` and `My-Care-Questions.md`
- `AI-Reference-Materials/AI-Learning-Curriculum.md`
