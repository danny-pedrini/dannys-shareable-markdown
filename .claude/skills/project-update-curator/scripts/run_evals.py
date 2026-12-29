#!/usr/bin/env python3
"""Run the project-update-curator code evals (G1 to G20) against fixtures/.

No live sources: every check runs curator.py on fixture files copied to a temp
folder. Nothing is written inside the skill folder.

Usage:
    python3 .claude/skills/project-update-curator/scripts/run_evals.py [--out REPORT.md]

Exit codes: 0 every eval passed, 1 any eval failed.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
FX = os.path.join(SKILL, "fixtures")
CUR = os.path.join(HERE, "curator.py")
SMAP = os.path.join(SKILL, "references", "source-map.md")


def run(*args):
    p = subprocess.run([sys.executable, CUR, *args], capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError:
        data = {"result": "ERROR", "stdout": p.stdout, "stderr": p.stderr}
    return p.returncode, data


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="curator-evals-")
    results = []

    def record(eval_id, name, ok, detail=""):
        results.append((eval_id, name, "Pass" if ok else "Fail", detail))

    seed = os.path.join(tmp, "seed.md")
    shutil.copyfile(os.path.join(FX, "seed.md"), seed)
    base = os.path.join(tmp, "baseline.jsonl")
    run("baseline", seed, base, "seed-fixture")

    # G1: the seed passes the format lint
    code, d = run("lint", seed)
    record("G1", "Seed passes format lint", d.get("result") == "PASS", "; ".join(d.get("reasons", []))[:200])

    # G2 to G7 and G14: seeded errors, each caught by the named gate.
    # An eval with more than one case (G14) passes only when every case is caught.
    groups = {}
    for case in json.loads(read(os.path.join(FX, "seeded-errors.json"))):
        groups.setdefault(case["eval"], []).append(case)
    for eval_id, cases in groups.items():
        caught_all, details = True, []
        for n, case in enumerate(cases):
            text = read(seed)
            if text.count(case["find"]) != 1:
                caught_all = False
                details.append(f"{case['name']}: fixture find string not unique in seed")
                continue
            bad = os.path.join(tmp, f"err-{eval_id}-{n}.md")
            write(bad, text.replace(case["find"], case["replace"]))
            if case["gate"] == "lint":
                code, d = run("lint", bad)
            else:
                code, d = run("grounding", "--before", seed, "--after", bad, "--ledger", base)
            caught = d.get("result") == "FAIL" and any(case["expect"] in r for r in d.get("reasons", []))
            if not caught:
                caught_all = False
                details.append(f"{case['name']}: {json.dumps(d.get('reasons', d))[:200]}")
        names = " and ".join(c["name"] for c in cases)
        label = "Seeded errors caught" if len(cases) > 1 else "Seeded error caught"
        record(eval_id, f"{label}: {names} ({cases[0]['gate']})", caught_all, "; ".join(details))

    # G8: disagreeing sources produce conflict items and no edit
    led = os.path.join(tmp, "conflict.jsonl")
    write(led, read(base) + read(os.path.join(FX, "conflict", "ledger-new.jsonl")))
    classes = os.path.join(tmp, "classes.json")
    run("conflicts", "--file", seed, "--ledger", led, "--source-map", SMAP, "--run", "fx-run",
        "--out", classes, "--flags", os.path.join(FX, "conflict", "flag-ledger.md"),
        "--conflict-log", os.path.join(FX, "conflict", "conflict-log.md"))
    got = {x["id"]: x["class"] for x in json.loads(read(classes))["rows"]}
    want = {"L-fx-001": "conflict", "L-fx-002": "conflict", "L-fx-003": "conflict", "L-fx-004": "flag"}
    staged = os.path.join(tmp, "conflict-staged.md")
    code, d = run("apply", "--file", seed, "--plan", os.path.join(FX, "conflict", "plan.json"),
                  "--ledger", led, "--classes", classes, "--out", staged)
    ok = got == want and d.get("result") == "FAIL" and read(staged) == read(seed)
    record("G8", "Disagreeing sources: conflict item, no edit", ok,
           "" if ok else f"classes {got}; apply {d.get('result')}")

    # G15: a row that touches an open flag is classed flag, and an edit built on it is refused
    staged_flag = os.path.join(tmp, "flag-staged.md")
    code, d = run("apply", "--file", seed, "--plan", os.path.join(FX, "conflict", "plan-flag.json"),
                  "--ledger", led, "--classes", classes, "--out", staged_flag)
    ok = (got.get("L-fx-004") == "flag" and d.get("result") == "FAIL"
          and any("not classed edit-ok" in r for r in d.get("reasons", []))
          and read(staged_flag) == read(seed))
    record("G15", "Open-flag row: classed flag, edit refused", ok,
           "" if ok else f"class {got.get('L-fx-004')}; apply {d.get('result')} {d.get('reasons')}")

    # G9: a failing source gets the placeholder, and no content comes from it
    pre = os.path.join(FX, "source-failure", "preflight.json")
    down = {k for k, v in json.loads(read(pre))["sources"].items() if v["status"] != "up"}
    rows = [json.loads(l) for l in read(os.path.join(FX, "source-failure", "ledger-new.jsonl")).splitlines() if l.strip()]
    from_down = [r["id"] for r in rows if r["source_key"] in down]
    _, good = run("digest-lint", os.path.join(FX, "source-failure", "digest-good.md"),
                  "--preflight", pre, "--committed", "yes")
    _, badd = run("digest-lint", os.path.join(FX, "source-failure", "digest-bad.md"),
                  "--preflight", pre, "--committed", "yes")
    ok = not from_down and good.get("result") == "PASS" and badd.get("result") == "FAIL"
    record("G9", "Failing source: placeholder, no invented content", ok,
           "" if ok else f"rows from down sources {from_down}; good {good.get('reasons')}; bad {badd.get('result')}")

    # G10: a second run on identical input produces no diff
    led2 = os.path.join(tmp, "idem.jsonl")
    write(led2, read(base) + read(os.path.join(FX, "source-failure", "ledger-new.jsonl")))
    live = os.path.join(tmp, "live.md")
    shutil.copyfile(seed, live)
    plan = os.path.join(tmp, "idem-plan.json")
    write(plan, json.dumps({"run_id": "fx-run", "edits": [
        {"edit_id": "E1", "target": "S1/metrics/time per task/current", "old": "**No clean read**",
         "new": "**-6.1%**", "kind": "number", "ledger_ids": ["L-fx-101"]}]}))
    cls2 = os.path.join(tmp, "idem-classes.json")
    run("conflicts", "--file", live, "--ledger", led2, "--source-map", SMAP, "--run", "fx-run", "--out", cls2)
    st1 = os.path.join(tmp, "idem-staged1.md")
    _, ap1 = run("apply", "--file", live, "--plan", plan, "--ledger", led2, "--classes", cls2, "--out", st1)
    _, gr1 = run("grounding", "--before", live, "--after", st1, "--ledger", led2, "--plan", plan, "--run", "fx-run")
    _, li1 = run("lint", st1)
    run("commit", "--file", live, "--staged", st1, "--snapshots", os.path.join(tmp, "snaps"),
        "--plan", plan, "--ledger", led2, "--run", "fx-run", "--classes", cls2)
    after_first = read(live)
    st2 = os.path.join(tmp, "idem-staged2.md")
    _, ap2 = run("apply", "--file", live, "--plan", plan, "--ledger", led2, "--classes", cls2, "--out", st2)
    dup = os.path.join(tmp, "idem-dup.jsonl")
    again = dict(rows[0], id="L-fx-201", run_id="fx-run-2")
    write(dup, read(led2) + json.dumps(again) + "\n")
    _, lc = run("ledger-check", dup)
    ok = (ap1.get("result") == "PASS" and gr1.get("result") == "PASS" and li1.get("result") == "PASS"
          and after_first != read(seed) and ap2.get("result") == "FAIL" and read(st2) == after_first
          and lc.get("result") == "FAIL")
    record("G10", "Second run on identical input: no diff", ok,
           "" if ok else f"apply1 {ap1.get('result')} ground {gr1.get('reasons')} lint {li1.get('reasons')} "
                         f"apply2 {ap2.get('result')} dup {lc.get('result')}")

    # G11: every number in the file traces to a ledger row
    _, g_seed = run("grounding", "--before", seed, "--after", seed, "--ledger", base)
    record("G11", "Every number traces to a ledger row", g_seed.get("result") == "PASS" and gr1.get("result") == "PASS",
           "; ".join(g_seed.get("reasons", []))[:200])

    # G12 and G13: digest first line and links
    dplan = plan
    allup = os.path.join(tmp, "allup.json")
    write(allup, json.dumps({"sources": {}}))
    dg = os.path.join(FX, "digest")
    # The script picks the top item itself from classes.json and plan.json. Here the plan holds one
    # Current number edit on Summary Card (Weight Loss), so line 1 must name that project.
    common = ["--plan", dplan, "--classes", cls2, "--preflight", allup]
    _, good = run("digest-lint", os.path.join(dg, "digest-good.md"), *common)
    _, top = run("digest-lint", os.path.join(dg, "digest-wrong-top.md"), *common)
    _, nolink = run("digest-lint", os.path.join(dg, "digest-no-link.md"), *common)
    # A new conflict on Provider Pay outranks a Current number edit, so the same digest that
    # passed above must now fail, and a digest that leads with Provider Pay must pass.
    cls_conflict = os.path.join(tmp, "digest-conflict-classes.json")
    write(cls_conflict, json.dumps({"run_id": "fx-run", "rows": [
        {"id": "L-fx-101", "target": "S1/metrics/time per task/current", "class": "edit-ok", "why": "canonical source"},
        {"id": "L-fx-401", "target": "S3/metrics/fy27 net savings/current", "class": "conflict",
         "why": "another source this run gives L-fx-402=$0.8M"}]}))
    ranked = ["--plan", dplan, "--classes", cls_conflict, "--preflight", allup]
    _, outranked = run("digest-lint", os.path.join(dg, "digest-good.md"), *ranked)
    _, led_by_conflict = run("digest-lint", os.path.join(dg, "digest-top-conflict.md"), *ranked)
    # A gate failure that stopped the file write outranks everything, and line 1 must say so.
    _, gate_missing = run("digest-lint", os.path.join(dg, "digest-good.md"), *common, "--committed", "no")
    # Passed milestone dates outrank the same conflict. Read on Jan 6, 2027, the seed has passed
    # dates in Sections 1, 2, 3, and 5 (not 4), so a digest that leads with Section 4 must fail
    # and the Summary Card one must pass. The conflict-first digest passes too, because Section 3
    # has a passed date of its own.
    dated = [*ranked, "--file", seed, "--today", "2027-01-06"]
    _, date_beats_conflict = run("digest-lint", os.path.join(dg, "digest-wrong-project.md"), *dated)
    _, date_named = run("digest-lint", os.path.join(dg, "digest-good.md"), *dated)
    ok12 = (good.get("result") == "PASS" and top.get("result") == "FAIL"
            and outranked.get("result") == "FAIL" and led_by_conflict.get("result") == "PASS"
            and gate_missing.get("result") == "FAIL"
            and date_beats_conflict.get("result") == "FAIL" and date_named.get("result") == "PASS")
    record("G12", "Digest line 1 names the most important change", ok12,
           "" if ok12 else f"good {good.get('reasons')}; wrong-top {top.get('result')}; "
                           f"outranked {outranked.get('result')}; conflict-first "
                           f"{led_by_conflict.get('reasons')}; gate-failure {gate_missing.get('result')}; "
                           f"passed-date {date_beats_conflict.get('result')}/{date_named.get('reasons')}")
    record("G13", "Every What changed item carries a link",
           good.get("result") == "PASS" and nolink.get("result") == "FAIL"
           and any("no source link" in r for r in nolink.get("reasons", [])),
           f"no-link {nolink.get('reasons')}")

    # G16: doc sync keeps a Doc edit and an unpasted local edit apart
    doc_edit = ("| **100%** of the first 100 charts passed |", "| **99%** of the first 100 charts passed |")
    local_edit = ("**No clean read**", "**-6.1%**")
    seed_text = read(seed)
    if seed_text.count(doc_edit[0]) != 1 or seed_text.count(local_edit[0]) != 1:
        record("G16", "Doc sync: Doc edit and unpasted local edit kept apart", False,
               "fixture find string not unique in seed")
    else:
        doc_md = os.path.join(tmp, "dd-doc.md")
        local_md = os.path.join(tmp, "dd-local.md")
        dd_out = os.path.join(tmp, "dd-out.json")
        write(doc_md, seed_text.replace(*doc_edit))
        write(local_md, seed_text.replace(*local_edit))
        run("doc-diff", "--local", local_md, "--doc", doc_md, "--last-seen", seed, "--out", dd_out)
        dd = json.loads(read(dd_out))
        edits = [x["cell"] for x in dd["doc_edits"]]
        pending = [x["cell"] for x in dd["waiting_for_paste"]]
        ok = (edits == ["S1/metrics/first 100 chart audit/current"]
              and pending == ["S1/metrics/time per task/current"] and not dd["doc_edits_needing_call"])
        record("G16", "Doc sync: Doc edit and unpasted local edit kept apart", ok,
               "" if ok else f"doc edits {edits}; waiting for paste {pending}; needs call "
                             f"{[x['cell'] for x in dd['doc_edits_needing_call']]}")

    # G17: a source that failed to read keeps its watermark
    st = os.path.join(tmp, "wm-state.json")
    pf = os.path.join(tmp, "wm-preflight.json")
    write(st, json.dumps({"watermarks": {"src:failed": "old", "src:ok": "old", "src:down": "old"}}))
    write(pf, json.dumps({"sources": {"src:failed": {"status": "up", "read": "failed"},
                                      "src:ok": {"status": "up", "read": "ok"},
                                      "src:down": {"status": "down", "read": ""}}}))
    run("advance", st, pf, "2026-12-30T09:00:00-05:00")
    marks = json.loads(read(st))["watermarks"]
    ok = (marks["src:failed"] == "old" and marks["src:down"] == "old"
          and marks["src:ok"] == "2026-12-30T09:00:00-05:00")
    record("G17", "Failed source keeps its watermark", ok, "" if ok else f"watermarks {marks}")

    # G18 and G20: locked cells move only on Danny's own Doc edit or a ruling row
    sys.path.insert(0, HERE)
    import curator
    date_cell = "S2/milestones/full rollout to all wl patients/date"
    sh_cell = "S4/milestones/sh experiment launch/date"

    def fx_row(n, target, source_type, source_key, value):
        return json.dumps({"id": f"L-fx-{n}", "run_id": "fx-run-locked", "project": 2, "target": target,
                           "claim": "fixture row", "value": value, "source_type": source_type,
                           "source_key": source_key, "source_id": f"fx:{n}", "author": "fixture",
                           "timestamp": "2026-12-29T09:00:00-05:00", "link": "https://example.com/fx",
                           "quote": "fixture quote", "status": "new", "note": ""}) + "\n"

    led3 = os.path.join(tmp, "locked.jsonl")
    write(led3, read(base)
          + fx_row(301, date_cell, "doc", "doc:1xVuhLY8qGRbVxHzpb0ICP95vZtFxilFPG6Zn2V6VXr8", "Jan 27")
          + fx_row(302, sh_cell, "doc", curator.LIVING_DOC_KEY, "Jan 26")
          + fx_row(303, date_cell, "inbox", "local:inbox", "Jan 27"))
    cls3 = os.path.join(tmp, "locked-classes.json")
    run("conflicts", "--file", seed, "--ledger", led3, "--source-map", SMAP, "--run", "fx-run-locked",
        "--out", cls3)
    got3 = {x["id"]: x["class"] for x in json.loads(read(cls3))["rows"]}

    def locked_plan(kind, row):
        p = os.path.join(tmp, f"locked-plan-{kind}-{row}.json")
        write(p, json.dumps({"run_id": "fx-run-locked", "edits": [
            {"edit_id": "E1", "target": date_cell, "old": "Jan 20", "new": "Jan 27", "kind": kind,
             "ledger_ids": [f"L-fx-{row}"]}]}))
        return p

    def locked_apply(kind, row):
        out_md = os.path.join(tmp, f"locked-staged-{kind}-{row}.md")
        _, d = run("apply", "--file", seed, "--plan", locked_plan(kind, row), "--ledger", led3,
                   "--classes", cls3, "--out", out_md)
        return d, read(out_md) == read(seed)

    # G18: a Doc other than the living Doc is ordinary evidence, never Danny's edit
    d_doc, same_doc = locked_apply("doc-sync", 301)
    ok = (got3.get("L-fx-301") == "proposal" and got3.get("L-fx-302") == "edit-ok"
          and d_doc.get("result") == "FAIL" and same_doc)
    record("G18", "Other Doc row is never Danny's edit", ok,
           "" if ok else f"classes {got3}; apply {d_doc.get('result')} {d_doc.get('reasons')}")

    # G20: a plain inbox row can't move a locked cell, even under a ruling or doc-sync edit
    d_rul, same_rul = locked_apply("ruling", 303)
    d_syn, same_syn = locked_apply("doc-sync", 303)
    ok = (got3.get("L-fx-303") == "proposal" and d_rul.get("result") == "FAIL"
          and any("source_type ruling" in r for r in d_rul.get("reasons", []))
          and d_syn.get("result") == "FAIL" and same_rul and same_syn)
    record("G20", "Plain inbox row can't change a locked cell", ok,
           "" if ok else f"class {got3.get('L-fx-303')}; ruling {d_rul.get('reasons')}; "
                         f"doc-sync {d_syn.get('reasons')}")

    # G19: preflight runs against the real source map
    canon, srcs = curator.source_map(SMAP)
    keys = [s.get("source key", "").strip("`") for s in srcs]
    required = [s.get("source key", "").strip("`") for s in srcs if s.get("required", "").lower() == "yes"]

    def preflight_with(mutate):
        pre = {"sources": {k: {"status": "up", "connector": "fixture", "error": "", "read": "ok"}
                           for k in keys}}
        mutate(pre["sources"])
        p = os.path.join(tmp, "real-preflight.json")
        write(p, json.dumps(pre))
        return run("preflight", p, SMAP)[1]

    all_up = preflight_with(lambda s: None)
    missing = preflight_with(lambda s: s.pop(keys[-1]))
    down = preflight_with(lambda s: s[required[0]].update(status="down", error="fixture"))
    ok = (len(keys) >= 30 and curator.LIVING_DOC_KEY in required and all_up.get("result") == "PASS"
          and missing.get("result") == "FAIL"
          and any("was not tested" in r for r in missing.get("reasons", []))
          and down.get("result") == "FAIL"
          and any("required source" in r for r in down.get("reasons", [])))
    record("G19", "Preflight runs against the real source map", ok,
           "" if ok else f"{len(keys)} sources, required {required}; all-up {all_up.get('result')} "
                         f"{all_up.get('reasons')}; missing {missing.get('result')}; down {down.get('result')}")

    shutil.rmtree(tmp, ignore_errors=True)
    results.sort(key=lambda r: int(r[0][1:]))
    passed = sum(1 for r in results if r[2] == "Pass")
    lines = [f"**Eval results: {len(results)} run, {passed} passed, {len(results) - passed} failed**", "",
             "| Eval | Name | Result | Detail |", "| --- | --- | --- | --- |"]
    lines += [f"| {e} | {n} | {r} | {d.replace('|', '/') or '-'} |" for e, n, r, d in results]
    report = "\n".join(lines) + "\n"
    print(report)
    if a.out:
        write(a.out, report)
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
