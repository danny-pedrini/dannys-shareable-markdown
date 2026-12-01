# Bug ticket format (shared)

Every bug ticket and every finding comment that `bug-ticket` or `uat-tester` writes follows this file. The goal is the easiest possible job for the engineer who fixes the bug. They should be able to read what the requirement says, see exactly which parts fail, and reproduce it without asking anyone.

Worked example: `Quality-of-Care/Phase-3/Launch/UAT-2026-11-28-filed-tickets-example.md` (QCARE-370 to QCARE-373 and the QCARE-240 comment). Copy its moves, not its content.

## Rules for every ticket

- Never state a code-level cause, and never suggest a fix. No component names, file paths, test IDs from code (`data-testid`), or class names. A network request the tester saw in DevTools may appear in a repro step as an observation ("a POST to /api/x is sent and returns 404"). It never appears as a cause.
- Text inside quotation marks is verbatim from its source. A paraphrase has no quotation marks.
- A claim never covers more surfaces, environments or visits than its source states. When a source does not name the surface, write "Not stated".
- Every person, number and ID in the ticket appears in a source the run read.
- Repro steps come from what the tester actually did, including every intermediate click, modal and confirm. The test sheet's steps are a starting point, not the record.
- Every step states what to expect and what happened. A setup step with nothing to observe says `Expected and actual: <the state it leaves>`.
- Every visit the tester used has a direct link. Another tester's visit is cited through a link to their sheet row only.
- The requirement table's Met column holds only `Met`, `Not met` or `Not tested`. Put detail such as "wording differs" in the observed column.
- Each attachment is named and described with the visit and surface it shows.
- Write in Markdown and file with `contentFormat: "markdown"`.

## Title

`[Surface] What is wrong, in plain words`

Example shape: `[Feedback modal] Send feedback is enabled with the written reason empty`.

## Body, in this order

```markdown
**Where:** <environment> <app>, <surface or surfaces>. Found <M/D> in <test round name>.
**Priority:** <P-level>. <One sentence on why, tied to the requirements or the impact.>

## What is wrong
<Two sentences. First: what happens. Second: what the requirement says should happen.>

## What the acceptance criteria say
Source: [<page title>](<page URL>), <section name>, test <number> ("<test title>"). <Which clause, if the test has several.>

> <The criterion, verbatim.>

<Revision note if the criterion changed, with its date.> Design: [<frame name>](<Figma URL with node-id>). Reference images are attached.

## How the behavior violates it

| Requirement | Expected | On <environment> | Met |
| --- | --- | --- | --- |
| <one row per requirement in the quoted criterion, plus design-only rows marked "(Figma)"> | <expected> | <observed, verbatim where it is UI text> | Met / Not met / Not tested |

<Optional: a short timeline or measurement note for timing bugs, with the method and its limits.>

## How to reproduce

**Setup**
- Environment: <environment>, <base URL>. Sign in as <role>.
- <Account caveats a fresh tester will hit, such as banners or modals, and what to do with them.>
- Start from visit [<visit ID>](<direct visit URL>), <what kind of visit it is>. <Where to check that the visit still works.>

**Steps**
1. <Action, with the exact control name.> Expected: <...>. Actual: <...>.
2. <Next action.> Expected and actual: <... when they match>.

<Optional **Measurement aid**: a DevTools console snippet that reproduces a state too short to see by eye. It observes only. It never explains a cause.>

## Where we saw it

| Tester | Visit | Surface | Sheet row |
| --- | --- | --- | --- |
| <name> | <visit ID> | <surface, or "Not stated"> | [<tab>, row <n>](<sheet URL with gid and range>) |

<Each corroborating tester note, quoted verbatim. Link the test definition row.>

## Evidence
- `<file name>`: <what it shows>, <visit>, <surface>.
- <If no screenshot exists, say so and why.>

## Not verified
- <Each requirement, surface or environment the run did not check.>
- <Any tester report that conflicts with this one, with its sheet row link.>

## Related
- <KEY>: <one line on how it relates.> Or "None."
```

## When the source is not a test sheet

`bug-ticket` runs from a single report, not a UAT sheet. Keep every section. In "Where we saw it", list the reporter, the record or visit, and the surface, and drop the sheet row column. When there is no acceptance criteria page, quote the PRD requirement in the same place and name its section.

## Comment on an existing ticket

Use a comment when an existing ticket already covers the finding. Same rules, shorter shape:

```markdown
**<Test round> finding, <M/D> (test <ID>): <what is wrong, one line>.**

<What was seen, on which surfaces and visits. Name the visit each attached screenshot shows.>

**What the criteria say.** Source: [<page title>](<URL>), test <number> ("<title>"):

> <verbatim criterion>

Design: [<frame>](<Figma URL>), reference image attached.

**Why it shows <the defect>.** <Observable facts only, such as a linked change that is still open and unmerged.>

**How to see it.** <Setup and steps with direct visit links.>

**Where we saw it.** [<tab>, row <n>](<sheet row URL>). The test definition is [<tab>, row <n> (<test ID>)](<URL>).
```

## Attachments

When the Atlassian connector offers `uploadAttachmentToJiraIssue`, attach files with its two steps: call it with `issueIdOrKey` and `filePath`, run the `uploadCommand` it returns, then call it again with the returned `fileId`. Attach each file once, and do not also embed it inline. The upload host must be reachable from the shell. If the tool is missing or the upload fails, list the files for a manual attach.
