#!/usr/bin/env python3
"""Run the project-update-curator code evals (G1 to G13) against fixtures/.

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
    _, good = run("digest-lint", os.path.join(dg, "digest-good.md"), "--plan", dplan, "--preflight", allup,
                  "--top", "Summary Card (Weight Loss)")
    _, top = run("digest-lint", os.path.join(dg, "digest-wrong-top.md"), "--plan", dplan, "--preflight", allup,
                 "--top", "Summary Card (Weight Loss)")
    _, nolink = run("digest-lint", os.path.join(dg, "digest-no-link.md"), "--plan", dplan, "--preflight", allup,
                    "--top", "Summary Card (Weight Loss)")
    record("G12", "Digest line 1 names the most important change",
           good.get("result") == "PASS" and top.get("result") == "FAIL",
           f"good {good.get('reasons')}; wrong-top {top.get('result')}")
    record("G13", "Every What changed item carries a link",
           good.get("result") == "PASS" and nolink.get("result") == "FAIL"
           and any("no source link" in r for r in nolink.get("reasons", [])),
           f"no-link {nolink.get('reasons')}")

    shutil.rmtree(tmp, ignore_errors=True)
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
