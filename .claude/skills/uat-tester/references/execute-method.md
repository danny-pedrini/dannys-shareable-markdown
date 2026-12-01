# Execute method

How to run one sheet row in the browser and record it so a ticket can be written from the record alone.

## Session

- Open the profile's sign-in URL with `new_page`. Danny signs in by hand. Never type credentials.
- Before each row, run `evaluate_script` with `() => location.pathname`. If it is the profile's sign-in path, the session expired: stop and ask Danny to sign in.
- If every DevTools call fails with "The browser is already running for ... chrome-devtools-mcp/chrome-profile", a stale Chrome holds the lock. Read the PID from `readlink ~/.cache/chrome-devtools-mcp/chrome-profile/SingletonLock` (format `host-PID`) and confirm with `ps -p <PID> -o command=` that it uses that profile. Tell Danny the PID and wait. Kill it only after he says so, and never a Chrome that does not use the MCP profile.
- Close any identity-proofing or third-party prescribing prompt with its close control. Never complete it.

## Doing the steps

- Prefer the DevTools `click` and `fill` tools on snapshot elements. When a scripted click or a value set by script is the only way, say so in the action line. A value set by script is not keystrokes, and the note says so.
- Log each action the moment it happens, with the control's on-screen name, in `evidence/<test-id>.md`. Include every modal, confirm and intermediate button, even when the sheet's steps leave it out.
- Never press a control that submits a prescription, a referral or a patient message. When a row needs one, the row is Blocked unless Danny has approved that submit for that row in `context.md`.
- When a row needs data the visits tab does not offer (a visit type, a second provider, a patient message), mark it Blocked and record what is needed. You may try a variant that tests part of the behavior. Its result goes in the note, and the row stays Blocked.
- When a row changes visit data (a date of birth, a plan), record the before and after values in the evidence file and propose a visits-tab note in the E5 batch.
- For a submit, read `list_network_requests` and record the request and its status in the evidence file.

## Short states

When a state may last less than a screenshot can catch (a loading lock, a flash of empty content), sample it.

```js
async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const snap = () => ({ /* the fields the Pass If names: value length, disabled, aria-busy, visible text */ });
  const samples = [{ t: -1, ...snap() }];
  /* trigger: the click the step names */
  const t0 = performance.now();
  for (let i = 0; i < 100; i++) { await sleep(16); samples.push({ t: Math.round(performance.now() - t0), ...snap() }); }
  return samples.filter((s, i) => i === 0 || JSON.stringify({ ...s, t: 0 }) !== JSON.stringify({ ...samples[i - 1], t: 0 }));
}
```

Record the changed samples. Say that the first sample's time is the earliest the state could have been seen, so a duration is a lower bound. Repeat on a second visit and on a second open in the same page load, and record each.

## Screenshots

- Staging: `take_screenshot` with `filePath` set to `<run>/screenshots/<TEST-ID>-<visit>-<surface>-<n>.png`. Add a row to `screenshots/index.md` at once.
- Figma reference: `get_screenshot` on the node, then `curl -f -L -o <run>/screenshots/ref-<TEST-ID>-figma-<node with : as ->.png "<image_url>"`. Index it with Source `Figma <file>/<node>`.
- Prototype reference: `new_page` on the prototype URL, or on `file://<absolute path>` for a local HTML file. Navigate to the screen and state the row needs, logging each step in the row's evidence file under "Reference". Then `take_screenshot` to `<run>/screenshots/ref-<TEST-ID>-proto-<n>.png` and index it with Source `Prototype <URL or path>`. A local prototype that needs a dev server is opened at the URL Danny gives. The skill never starts a server or installs packages.
- Match the Staging capture to the reference: same screen, same state, same viewport width. Set the viewport with `resize_page` before both captures and record it in the evidence file.
- A screenshot shows one visit and one surface. Never caption it with another.

## Comparing to the design reference

List every element and string the Pass If names and every element and string the reference shows on that surface. For each, record what Staging shows, verbatim, and whether it matches. A string that differs only in case or punctuation is still a difference; record it. When the Pass If and the reference disagree with each other, record both and bring it to Danny. Do not choose. The visual grader looks at both images itself, so record what you see, not a summary.

## Requirements as context

The Pass If is the test. When it is silent or ambiguous on a point, read the matching test on the saved requirements page, use it to decide, and add one line to the note: `Pass If silent on <point>; used requirements test <n>.` A conflict between the Pass If and the requirements goes to Danny.

## The sheet note

One note per row, in the notes column. It says how the result was reached.

- **Pass:** `<What was observed> on <visit> (<surface or surfaces>), by <method>. <Anything not tested.>`
- **Fail:** `<What was observed> on <visit> (<surface>), by <method>. Expected <the Pass If or requirement, quoted only if verbatim>. <Anything not tested.>`
- **Blocked:** `Blocked: <what could not run and what it needs>. <Partial: what a variant showed, on which visit and surface.>`
- **Pass taken from another tester (Danny's ruling only):** `Marked Pass per Danny's ruling: <tester> passed it on <visit>. Not rerun here.`

Rules for notes: name every surface the observation covered and no other; name the method when it was a script; keep a question in a note only while it is still open; and never write a count that `check_sheet.py counts` did not produce.
