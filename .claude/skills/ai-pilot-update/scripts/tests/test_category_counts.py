"""Tests for category_counts.py: the live Week 3 round, the Week 1 ticket counts, and synthetic rounds.

Run from anywhere:  python3 -I <skill>/scripts/tests/test_category_counts.py

1. Week 3 regression. The live Provider-Pilot-Week-3 folder, read-only. Expected ticket rows per
   category come from the round's cluster analysis section 2; counted drafts and providers from its
   row-map.md (Counted yes) through the rubric's credit table. This test fails if someone edits
   the round's outputs.
2. Week 1 tickets. Round 1 as a --filed-round with fixtures/round1-tickets.json (the filing
   ledger's priorities and labels plus Danny's two ticket rulings). Every key is from pilot-1 and
   open, so the published 32 open tickets come back.
3. Synthetic rounds for each rule: carried earlier-round drafts stay out, a secondary category
   doesn't count, a `rows` override moves rows, and every bad input exits 2.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
WEEK3 = os.path.join(REPO, "Quality-of-Care/Phase-3/Discovery/Provider-Pilot-Week-3")
ROUND1 = os.path.join(REPO, "Quality-of-Care/Phase-3/Discovery/Provider-Pilot-Feedback")
SCRIPT = os.path.join(SKILL, "scripts/category_counts.py")

EXPECT_WEEK3 = {
    # category: (ticket rows, filed rows, counted drafts, providers, evidence drafts)
    "Clinical safety: core": (6, 2, 14, 3, 20),
    "Clinical safety: edge case": (6, 5, 14, 3, 29),
    "Writing quality": (2, 1, 2, 2, 4),
    "Templated repetition": (1, 0, 3, 2, 47),
    "Conversation handling": (4, 1, 8, 3, 23),
    "Factual fidelity": (3, 1, 7, 2, 16),
    "Operational routing": (1, 1, 2, 1, 4),
}
EXPECT_WEEK3_ROUND = {"drafts": 363, "counted_drafts": 97, "ticket_rows": 23, "input_only_drafts": 18,
                      "held": {"one_offs": 38, "watch_list": None}}
# Report drafts minus in-round evidence drafts: the 5 Week 2 drafts the report carries.
EXPECT_WEEK3_CARRIED = {"QCARE-363": 2, "QCARE-362": 1, "QCARE-364": 1, "QCARE-366": 1}
EXPECT_TICKETS = {"counted": 32, "by_priority": {"P0": 1, "P1": 14, "P2": 17}, "safety": 11, "efficiency": 21}


def run(tmp, rounds=(), filed=(), tickets=None):
    out_json = os.path.join(tmp, "cc.json")
    args = [sys.executable, "-I", SCRIPT, "--out", os.path.join(tmp, "cc.md"), "--json", out_json]
    for r in rounds:
        args += ["--round", r]
    for r in filed:
        args += ["--filed-round", r]
    if tickets is not None:
        path = os.path.join(tmp, "tickets.json")
        json.dump(tickets, open(path, "w"))
        args += ["--tickets", path]
    p = subprocess.run(args, capture_output=True, text=True)
    return p.returncode, (json.load(open(out_json)) if p.returncode == 0 else None), p.stderr + p.stdout


def week1_tickets():
    t = json.load(open(os.path.join(HERE, "fixtures/round1-tickets.json")))
    for v in t.values():
        v.update({"status_category": "To Do", "rounds": ["pilot-1"], "outside_round": False})
    return t


ROWMAP_HEADER = ("| Row | Trace | Reviewer | Provenance | Classification | Destination | Source | Evidence basis | Counted |\n"
                 "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
FM_HEADER = ("| Failure mode | Behavior | Band | Filing call |\n| --- | --- | --- | --- |\n")
CATS = ["Clinical safety: core", "Clinical safety: edge case", "Writing quality", "Templated repetition",
        "Conversation handling", "Factual fidelity", "Operational routing"]


def synthetic(path, rows=None, fms=None, cat=None, existing=None, report_3a=None, section2=None, drop=(),
              ledger_keys=("QCARE-1", "QCARE-2")):
    """A v3.x round: two filed tickets (QCARE-1 core, QCARE-2 edge case with Writing quality secondary)
    and one existing ticket QCARE-9 on FM-03. QCARE-2's report row carries one earlier-round draft."""
    os.mkdir(path)
    rows = rows or [
        "TA-001 | tr-aaaaaaaaaa | provider_1 | provider-edit | x | FM-01 | edits | provider-edit+note | yes",
        "TA-002 | tr-bbbbbbbbbb | provider_2 | reviewer | x | FM-01 | thumbs-downs | reviewer-stated | yes",
        "TA-003 | tr-cccccccccc | unresolved | provider-edit | x | FM-01 | edits | provider-edit | no",
        "TA-004 | tr-dddddddddd | provider_1 | provider-edit | x | FM-02 | edits | provider-edit+note | yes",
        "TA-005 | tr-eeeeeeeeee | provider_3 | provider-edit | x | FM-03 | edits | provider-edit+note | yes",
        "TA-006 | tr-ffffffffff | provider_3 | provider-edit | x | input-issue | edits | provider-edit | no",
    ]
    fms = fms or ["FM-01 | a Filed: QCARE-1 (2026-11-28) | recurring | file: 2 drafts",
                  "FM-02 | b Filed: QCARE-2 (2026-11-28) | one-off | file: severe",
                  "FM-03 | c | recurring | comment: QCARE-9",
                  "FM-04 | d | one-off | hold: seen once, efficiency"]
    cat = cat or {"QCARE-1": ("Clinical safety: core", "", "rx_guideline_adherence, completeness"),
                  "QCARE-2": ("Clinical safety: edge case", "Writing quality", "completeness"),
                  "QCARE-9": ("Factual fidelity", "", "groundedness")}
    existing = existing if existing is not None else [dict(key="QCARE-9", unit="QCARE-9", fms="FM-03", title="t", status="s")]
    report_3a = report_3a or [
        "[QCARE-1](https://x/browse/QCARE-1) | a | filed | P1 | Clinical safety: core |  | rx_guideline_adherence, completeness | 3 | 3 | e | edits 1, thumbs-downs 1",
        "[QCARE-2](https://x/browse/QCARE-2) | b | filed | P2 | Clinical safety: edge case | Writing quality | completeness | 2 | 1 | e | edits 1",
        "[QCARE-9](https://x/browse/QCARE-9) | c | existing | existing ticket | Factual fidelity |  | groundedness | 1 | 1 | e | edits 1",
    ]
    section2 = section2 or {"Clinical safety: core": (1, 1), "Clinical safety: edge case": (1, 1), "Factual fidelity": (0, 1)}
    files = {
        "round.json": json.dumps({"slug": "wk", "round": "Week X", "batches": [], "report": {"file": "report.md"},
                                  "generation": {"bound_utc": "2026-11-19T20:00:00Z"}}),
        "row-map.md": "# Row map\n\n" + ROWMAP_HEADER + "".join(f"| {r} |\n" for r in rows),
        "failure-modes.md": "# FMs\n\n" + FM_HEADER + "".join(f"| {f} |\n" for f in fms),
        "filing-ledger.md": ("# Filing ledger\n\n| Draft | Key | Title |\n| --- | --- | --- |\n"
                             + "".join(f"| T-{i} | {k} | t |\n" for i, k in enumerate(ledger_keys, 1))
                             + "\n## Amendments\n\n| Date | Key |\n| --- | --- |\n| 2026-11-29 | QCARE-77 |\n"),
        "report_defs.py": f"CATEGORIES = {CATS!r}\nCAT = {cat!r}\nEXISTING = {existing!r}\n",
        "report.md": ("# Report\n\n## 2. Distribution by category\n\n| Category | Filed tickets (2) | Share | With existing-ticket rows (3) | Share |\n"
                      "| --- | --- | --- | --- | --- |\n"
                      + "".join(f"| {c} | {section2.get(c, (0, 0))[0]} | x | {section2.get(c, (0, 0))[1]} | x |\n" for c in CATS)
                      + "\n## 3. Failure modes\n\n### 3a. Summary (all 3 rows)\n\n"
                      "| Ticket | Failure mode | Status | Priority | Category | Secondary | Judge that should catch it | Drafts | Reviewers | Evidence | Counted drafts by source |\n"
                      "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
                      + "".join(f"| {r} |\n" for r in report_3a) + "\n### 3b. Detail\n"),
    }
    for name, text in files.items():
        if name not in drop:
            open(os.path.join(path, name), "w").write(text)
    return path


def cat_of(got, name):
    return next(c for c in got["rounds"][0]["categories"] if c["name"] == name)


def main():
    fails = []

    with tempfile.TemporaryDirectory() as tmp:
        code, got, err = run(tmp, rounds=(WEEK3,))
        if code != 0:
            fails.append(f"Week 3: exited {code}: {err}")
        else:
            ro = got["rounds"][0]
            for k, v in EXPECT_WEEK3_ROUND.items():
                if ro[k] != v:
                    fails.append(f"Week 3 round {k}: got {ro[k]}, want {v}")
            for name, want in EXPECT_WEEK3.items():
                c = cat_of(got, name)
                have = (c["ticket_rows"], c["filed_rows"], c["counted_drafts"], c["providers"], c["evidence_drafts"])
                if have != want:
                    fails.append(f"Week 3 {name}: got {have}, want {want}")
            carried = {u["unit"]: u["report_drafts"] - u["evidence_drafts"] for u in ro["units"]
                       if u["report_drafts"] != u["evidence_drafts"]}
            if carried != EXPECT_WEEK3_CARRIED:
                fails.append(f"Week 3 carried earlier-round drafts: got {carried}, want {EXPECT_WEEK3_CARRIED}")
            if ro["ledger_only"] != ["QCARE-361"]:  # the Product Discovery task, filed from a decision item
                fails.append(f"Week 3 ledger-only keys: got {ro['ledger_only']}, want ['QCARE-361']")

    with tempfile.TemporaryDirectory() as tmp:
        code, got, err = run(tmp, filed=(ROUND1,), tickets=week1_tickets())
        if code != 0:
            fails.append(f"Week 1 tickets: exited {code}: {err}")
        else:
            t = got["tickets"]
            have = {"counted": t["counted"], "by_priority": t["by_priority"], "safety": t["by_category"]["safety"],
                    "efficiency": t["by_category"]["efficiency"]}
            if have != EXPECT_TICKETS or got["rounds"]:
                fails.append(f"Week 1 tickets: got {have} and rounds {got['rounds']}, want {EXPECT_TICKETS} and no rounds")

    with tempfile.TemporaryDirectory() as tmp:
        tk = week1_tickets()
        p1 = next(k for k, v in sorted(tk.items()) if v["priority"].startswith("P1") and v.get("counted", True))
        tk[p1]["status_category"] = "Done"
        tk["QCARE-900"] = {"priority": "P2 - Minor", "labels": ["efficiency"], "status_category": "To Do",
                           "counted": True, "rounds": [], "outside_round": True}
        tk["QCARE-901"] = {"priority": "P0 - Blocker", "labels": ["safety"], "status_category": "In Progress",
                           "counted": True, "rounds": [], "outside_round": False}
        code, got, err = run(tmp, filed=(ROUND1,), tickets=tk)
        t = got["tickets"] if got else {}
        want = {"counted": 32, "P1": 13, "P0": 1, "outside_round": 1, "closed": [p1]}
        have = {"counted": t.get("counted"), "P1": t.get("by_priority", {}).get("P1"), "P0": t.get("by_priority", {}).get("P0"),
                "outside_round": t.get("outside_round"), "closed": t.get("closed")}
        if code != 0 or have != want:
            fails.append(f"open-only scope: want {want}, got exit {code} {have} {err if code else ''}")

    with tempfile.TemporaryDirectory() as tmp:
        code, got, err = run(tmp)
        if code != 0 or got["rounds"] or got["tickets"] is not None:
            fails.append(f"no round: want exit 0 and empty output, got {code}: {err}")

    # Synthetic rounds
    with tempfile.TemporaryDirectory() as tmp:
        r = synthetic(os.path.join(tmp, "r"))
        tk = {k: {"priority": p, "labels": [], "status_category": s, "rounds": rs, "outside_round": False}
              for k, p, s, rs in (("QCARE-1", "P1 - Feature Blocker", "To Do", ["wk"]), ("QCARE-2", "P2", "Done", ["wk"]),
                                  ("QCARE-9", "P2", "In Progress", ["older"]))}
        code, got, err = run(tmp, rounds=(r,), tickets=tk)
        if code != 0:
            fails.append(f"synthetic: exited {code}: {err}")
        else:
            core, edge, wq, ff = (cat_of(got, n) for n in ("Clinical safety: core", "Clinical safety: edge case",
                                                            "Writing quality", "Factual fidelity"))
            if (core["counted_drafts"], core["providers"], core["evidence_drafts"], core["by_source"]) != (2, 2, 3, {"edits": 1, "thumbs-downs": 1}):
                fails.append(f"synthetic core: {core}")
            if (wq["ticket_rows"], wq["counted_drafts"], wq["secondary_rows"]) != (0, 0, 1):
                fails.append(f"secondary category counted: {wq}")
            unit2 = next(u for u in got["rounds"][0]["units"] if u["unit"] == "QCARE-2")
            if (unit2["report_drafts"], unit2["evidence_drafts"]) != (2, 1):
                fails.append(f"carried earlier-round draft: {unit2}")
            if (core["tickets_counted"], core["tickets_by_priority"], edge["tickets_counted"], ff["tickets_counted"]) != (1, {"P1": 1}, 0, 1):
                fails.append(f"category tickets: core {core.get('tickets_counted')}, edge {edge.get('tickets_counted')}, ff {ff.get('tickets_counted')}")
            if got["tickets"]["counted"] != 2:  # QCARE-1 and the older round's QCARE-9 are open; QCARE-2 is Done
                fails.append(f"doc-wide tickets: want 2, got {got['tickets']['counted']}")
            if got["rounds"][0]["held"] != {"one_offs": 1, "watch_list": None} or got["rounds"][0]["input_only_drafts"] != 1:
                fails.append(f"held one-offs or input-only: {got['rounds'][0]['held']}, {got['rounds'][0]['input_only_drafts']}")

    with tempfile.TemporaryDirectory() as tmp:
        r = synthetic(os.path.join(tmp, "r"),
                      existing=[dict(key="QCARE-9", unit="QCARE-9", fms="FM-03", title="t", status="s"),
                                dict(key="QCARE-8", unit="QCARE-8", fms="FM-01", rows="TA-002", title="t", status="s")],
                      cat={"QCARE-1": ("Clinical safety: core", "", "rx_guideline_adherence, completeness"),
                           "QCARE-2": ("Clinical safety: edge case", "Writing quality", "completeness"),
                           "QCARE-9": ("Factual fidelity", "", "groundedness"),
                           "QCARE-8": ("Conversation handling", "", "question_answered")},
                      report_3a=["QCARE-1 | a | filed | P1 | Clinical safety: core |  | rx_guideline_adherence, completeness | 2 | 2 | e | edits 1",
                                 "QCARE-2 | b | filed | P2 | Clinical safety: edge case | Writing quality | completeness | 2 | 1 | e | edits 1",
                                 "QCARE-9 | c | existing | existing ticket | Factual fidelity |  | groundedness | 1 | 1 | e | edits 1",
                                 "QCARE-8 | d | existing | existing ticket | Conversation handling |  | question_answered | 1 | 1 | e | thumbs-downs 1"],
                      section2={"Clinical safety: core": (1, 1), "Clinical safety: edge case": (1, 1), "Factual fidelity": (0, 1),
                                "Conversation handling": (0, 1)})
        code, got, err = run(tmp, rounds=(r,))
        if code != 0:
            fails.append(f"rows override: exited {code}: {err}")
        elif (cat_of(got, "Clinical safety: core")["counted_drafts"], cat_of(got, "Conversation handling")["counted_drafts"]) != (1, 1):
            fails.append("rows override: TA-002 should move from QCARE-1 to QCARE-8")

    bad = [
        ("unit missing from CAT", dict(cat={"QCARE-1": ("Clinical safety: core", "", "x"), "QCARE-9": ("Factual fidelity", "", "groundedness")}),
         "disagree"),
        ("3a counted drafts mismatch", dict(report_3a=[
            "QCARE-1 | a | filed | P1 | Clinical safety: core |  | rx_guideline_adherence, completeness | 3 | 3 | e | edits 2",
            "QCARE-2 | b | filed | P2 | Clinical safety: edge case | Writing quality | completeness | 2 | 1 | e | edits 1",
            "QCARE-9 | c | existing | existing ticket | Factual fidelity |  | groundedness | 1 | 1 | e | edits 1"]), "counted drafts by source"),
        ("3a category mismatch", dict(report_3a=[
            "QCARE-1 | a | filed | P1 | Writing quality |  | rx_guideline_adherence, completeness | 3 | 3 | e | edits 1, thumbs-downs 1",
            "QCARE-2 | b | filed | P2 | Clinical safety: edge case | Writing quality | completeness | 2 | 1 | e | edits 1",
            "QCARE-9 | c | existing | existing ticket | Factual fidelity |  | groundedness | 1 | 1 | e | edits 1"]), "section 3a Category"),
        ("section 2 mismatch", dict(section2={"Clinical safety: core": (1, 2), "Clinical safety: edge case": (1, 1), "Factual fidelity": (0, 1)}),
         "section 2"),
        ("no report_defs.py", dict(drop=("report_defs.py",)), "provider-draft-failure-modes"),
        ("no report", dict(drop=("report.md",)), "provider-draft-failure-modes"),
        ("Filed key not in the ledger", dict(ledger_keys=("QCARE-1",)), "filing-ledger.md doesn't list them"),
        ("no filing ledger", dict(drop=("filing-ledger.md",)), "missing filing-ledger.md"),
        ("unknown category", dict(cat={"QCARE-1": ("Pricing", "", "x"), "QCARE-2": ("Clinical safety: edge case", "Writing quality", "completeness"),
                                       "QCARE-9": ("Factual fidelity", "", "groundedness")}), "not in CATEGORIES"),
    ]
    for label, kw, want in bad:
        with tempfile.TemporaryDirectory() as tmp:
            r = synthetic(os.path.join(tmp, "r"), **kw)
            code, _, err = run(tmp, rounds=(r,))
            if code != 2 or want not in err:
                fails.append(f"{label}: want exit 2 with {want!r}, got {code}: {err}")

    with tempfile.TemporaryDirectory() as tmp:
        r = synthetic(os.path.join(tmp, "r"), ledger_keys=("QCARE-1", "QCARE-2", "QCARE-5"))
        code, got, err = run(tmp, rounds=(r,))
        if code != 0 or got["rounds"][0]["ledger_only"] != ["QCARE-5"] or got["rounds"][0]["ticket_rows"] != 3:
            fails.append(f"ledger-only key: want listed and not a ticket row, got exit {code}: {err or got['rounds'][0]['ledger_only']}")

    with tempfile.TemporaryDirectory() as tmp:
        r = synthetic(os.path.join(tmp, "r"))
        rep = open(os.path.join(r, "report.md")).read().replace("| Clinical safety: core | 1 | x | 1 | x |\n", "")
        open(os.path.join(r, "report.md"), "w").write(rep)
        code, _, err = run(tmp, rounds=(r,))
        if code != 2 or "has ticket rows but no row in section 2" not in err:
            fails.append(f"category missing from section 2: want exit 2, got {code}: {err}")

    with tempfile.TemporaryDirectory() as tmp:
        r = synthetic(os.path.join(tmp, "r"))
        rm = open(os.path.join(r, "row-map.md")).read().replace(" | Counted |", " |").replace(" | --- |\n", " |\n", 1)
        open(os.path.join(r, "row-map.md"), "w").write(rm)
        code, _, err = run(tmp, rounds=(r,))
        if code != 2 or "no Counted column" not in err:
            fails.append(f"row map with no Counted column: want exit 2, got {code}: {err}")

    with tempfile.TemporaryDirectory() as tmp:
        r = synthetic(os.path.join(tmp, "r"))
        code, _, err = run(tmp, rounds=(r,), tickets={"QCARE-1": {"priority": "P1", "status_category": "To Do", "rounds": ["wk"], "outside_round": False}})
        if code != 2 or "no live Jira read" not in err:
            fails.append(f"ticket row key missing from tickets.json: want exit 2, got {code}: {err}")
        tk = week1_tickets()
        tk[sorted(tk)[0]]["status_category"] = "Blocked"
        code, _, err = run(tmp, filed=(ROUND1,), tickets=tk)
        if code != 2 or "status_category must be one of" not in err:
            fails.append(f"status as category: want exit 2, got {code}: {err}")
        tk = week1_tickets()
        tk[sorted(tk)[0]]["rounds"] = []
        code, _, err = run(tmp, filed=(ROUND1,), tickets=tk)
        if code != 2 or "rounds list doesn't name it" not in err:
            fails.append(f"filed key not naming its round: want exit 2, got {code}: {err}")
        code, _, err = run(tmp, filed=(ROUND1,))
        if code != 2 or "--filed-round needs --tickets" not in err:
            fails.append(f"--filed-round without --tickets: want exit 2, got {code}: {err}")

    for f in fails:
        print("FAIL:", f)
    print("PASS" if not fails else f"{len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
