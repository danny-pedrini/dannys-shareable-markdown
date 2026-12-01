"""Category rollup for one update: each new round's cluster-analysis categories, counted from that round's files only.

Run from the update folder:
    python3 -I <skill>/scripts/category_counts.py --round <round dir> [--round <round dir> ...] \
        [--tickets tickets.json] [--filed-round <round dir> ...] \
        [--out category-counts.md] [--json category-counts.json]

--round names every new round. Each must be a provider-draft-failure-modes v2.0+ round that reached
Step 5: round.json, row-map.md with a Counted column, failure-modes.md, report_defs.py and the
cluster analysis at round.json report.file. --filed-round names every other filed round in
feature.json rounds[]; only its "Filed:" keys are read, to check them against tickets.json.
With no --round (no new round since the prior update) it writes an empty rounds list.

Each round counts its own sample (references/data-methods.md section 1). Rounds are never pooled,
and a draft from an earlier round never counts, because it has no row in this round's row-map.md.

Ticket rows (the report's units, provider-draft-failure-modes round-folder-layout.md section 3):
  filed unit     a key in a failure-modes.md table row's "Filed: <key>"; its rows are the row-map.md
                 rows whose Destination is that failure mode, minus rows an EXISTING item claims
  existing unit  a report_defs.EXISTING item; its rows are its `rows` override, or every row-map.md
                 row whose Destination is one of its `fms`
Every unit must be a report_defs.CAT key and every CAT key a unit. The report also folds failure
modes into tickets through the ticket plan and cluster_defs.CONSOLIDATE, which this script does not
model. Instead it checks each unit against the report: section 3a's Category, Secondary, Judge and
"Counted drafts by source" cells, and section 2's per-category row counts. Any difference exits 2.

Per category (primary category only; a secondary is counted in `secondary_rows` and nothing else):
  ticket_rows        units with this primary category (filed_rows, existing_rows split)
  counted_drafts     distinct tr- traces with Counted yes on the category's rows
  by_source          counted drafts per source kind; a draft two sources back counts under each
  audit_only         tr- traces with an audit row (source audit) and no counted row
  providers          distinct providers credited through counted rows, by the rubric's table
                     (provider-draft-failure-modes counting.py credited; every unresolved handle is one)
  evidence_drafts    every in-round tr- trace with a row in the category, counted or not (not for
                     the table; a lesson may cite it, labeled as not counted)
  interviewee_floor  distinct people on session rows (Trace not tr-)
  tickets            distinct keys of the category's units; with --tickets, tickets_counted (open and
                     counted) and tickets_by_priority. Existing tickets a round commented on count here
                     even when they are outside the doc-wide count.
  judges             the report's judge string per unit (a hypothesis; Step 3 confirms or corrects it)
A draft can sit in two categories; it counts under each.

Per round: drafts (distinct tr- traces in row-map.md), counted_drafts, failure_modes, no_draft_fms,
input_only_drafts, and held one-offs (failure-modes.md table rows with Band one-off and a Filing call
starting "hold"), plus watch_list rows when the round wrote one (null otherwise).

Ticket scope (feature.json rulings, 2026-11-05): ticket counts are open tickets only (status
category not Done). Doc-wide counts cover every key in tickets.json with a round or filed outside a
round. Keys from the ramp-gate query alone are never counted. Jira files Blocked under In Progress,
so a blocked ticket is open. Done tickets are listed as closed for the grader.

Filed keys come from two files, and the script compares them for every --round and --filed-round:
the "Filed:" keys in failure-modes.md and the Key column of filing-ledger.md's first table (the
Amendments section is skipped). A Filed key missing from the ledger exits 2. A ledger key in no
"Filed:" cell (for example a Product Discovery task filed from a decision item) is not a ticket row;
it is listed as `ledger_only` and still checked against tickets.json.

Exit codes: 0 OK; 2 bad input (a missing file, a row map with no Counted column, units and CAT
disagreeing, a report cell that differs from the count, a category not in CATEGORIES, a Filed key
missing from filing-ledger.md, a filed key missing from tickets.json or not naming its round, a
malformed tickets.json, --filed-round without --tickets).
"""
import argparse
import glob
import json
import os
import re
import runpy
import sys

ROW = re.compile(r"^\| ([A-Z]{2}-\d{3}) \|")
FM_ROW = re.compile(r"^\| (FM-\d+) \|")
KEY = re.compile(r"\b([A-Z][A-Z0-9]+-\d+)\b")
LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
STATUS_CATEGORIES = ("To Do", "In Progress", "Done")
NON_PERSON = ("audit", "eval", "scan")
FAILURE_MODE_SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                    "provider-draft-failure-modes", "scripts")
NO_REPORT = ("{d}: missing {f}. This skill reports a round from its cluster analysis; run "
             "provider-draft-failure-modes Step 5 for the round first (this skill never builds it)")


def die(msg, code=2):
    print(f"category_counts.py: {msg}", file=sys.stderr)
    sys.exit(code)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def plain(s):
    """Cell text with links unwrapped and bold, italic and code marks removed. Underscores inside a
    word (judge names such as rx_guideline_adherence) stay."""
    s = LINK.sub(lambda m: m.group(1), s)
    s = re.sub(r"\*\*|`|(?<!\w)_|_(?!\w)|(?<!\w)\*|\*(?!\w)", "", s)
    return s.strip()


def tr(t):
    return t.startswith("tr-")


def counting():
    """provider-draft-failure-modes' counting.py and round_config.py, the one copy of the rubric's credit table."""
    if not os.path.exists(os.path.join(FAILURE_MODE_SCRIPTS, "counting.py")):
        die(f"missing {FAILURE_MODE_SCRIPTS}/counting.py (needed to credit providers)")
    sys.dont_write_bytecode = True  # that skill's scripts/__pycache__ is tracked; never rewrite it from here
    if FAILURE_MODE_SCRIPTS not in sys.path:
        sys.path.insert(0, FAILURE_MODE_SCRIPTS)
    import counting as K
    import round_config as RC
    return K, RC


def read_filed(d):
    """(failure modes in table order, failure mode -> filed keys) from failure-modes.md table rows."""
    fms, filed = [], {}
    for line in open(os.path.join(d, "failure-modes.md")):
        m = FM_ROW.match(line)
        if m and m.group(1) not in filed:
            fms.append(m.group(1))
            keys = []
            for seg in re.findall(r"Filed: ([^|]*)", line):
                keys += KEY.findall(re.split(r"\(", seg)[0])
            filed[m.group(1)] = sorted(set(keys))
    return fms, filed


def read_held(d):
    header, one_offs = None, 0
    for line in open(os.path.join(d, "failure-modes.md")):
        if line.startswith("| Failure mode |"):
            header = [h.lower() for h in cells(line)]
        elif header and FM_ROW.match(line) and "band" in header and "filing call" in header:
            c = cells(line)
            one_offs += c[header.index("band")] == "one-off" and c[header.index("filing call")].lower().startswith("hold")
        elif header and not line.startswith("|"):
            header = None
    p = os.path.join(d, "watch-list.md")
    watch = None
    if os.path.exists(p):
        watch = sum(1 for l in open(p) if l.startswith("| ") and not l.startswith(("| Item |", "| ---")))
    return {"one_offs": one_offs, "watch_list": watch}


def read_ledger(d, filed):
    """Keys in filing-ledger.md's first table, compared with failure-modes.md's Filed keys.
    Returns the ledger keys no Filed cell names."""
    p = os.path.join(d, "filing-ledger.md")
    if not os.path.exists(p):
        die(f"{d}: missing filing-ledger.md (a provider-draft-failure-modes output; this skill never rebuilds it)")
    keys, header = set(), None
    for line in open(p):
        if line.startswith("## "):
            break
        if not line.startswith("|") or re.match(r"^\|\s*:?-{3}", line):
            continue
        c = cells(line)
        if header is None:
            header = [h.lower() for h in c]
            if "key" not in header:
                die(f"{d}/filing-ledger.md: its first table has no Key column")
            continue
        keys |= set(KEY.findall(c[header.index("key")]))
    fm_keys = {k for ks in filed.values() for k in ks}
    missing = sorted(fm_keys - keys)
    if missing:
        die(f"{d}: failure-modes.md files {', '.join(missing)}, but filing-ledger.md doesn't list them")
    return sorted(keys - fm_keys)


def read_filed_round(d):
    for f in ("round.json", "failure-modes.md"):
        if not os.path.exists(os.path.join(d, f)):
            die(f"{d}: missing {f} (a provider-draft-failure-modes output; this skill never rebuilds it)")
    _, filed = read_filed(d)
    ledger_only = read_ledger(d, filed)
    return (json.load(open(os.path.join(d, "round.json")))["slug"],
            sorted({k for ks in filed.values() for k in ks} | set(ledger_only)))


def report_tables(text, heading_re):
    """Rows (as header->cell dicts) of the first table under the first heading matching heading_re."""
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if re.match(heading_re, l)), None)
    if start is None:
        return None
    level = len(lines[start]) - len(lines[start].lstrip("#"))
    for i in range(start + 1, len(lines)):
        m = re.match(r"^(#+) ", lines[i])
        if m and len(m.group(1)) <= level:
            return None
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|\s*:?-{3}", lines[i + 1]):
            header = [plain(h) for h in cells(lines[i])]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                c = cells(lines[j])
                rows.append({h: (c[k] if k < len(c) else "") for k, h in enumerate(header)})
                j += 1
            return header, rows
    return None


def parse_by_source(s):
    s = plain(s)
    if not s or s.lower() == "none":
        return {}
    out = {}
    for part in s.split(","):
        m = re.match(r"\s*(.+?)\s+(\d+)\s*$", part)
        if not m:
            return None
        out[m.group(1)] = int(m.group(2))
    return out


def read_round(d):
    for f in ("round.json", "row-map.md", "failure-modes.md"):
        if not os.path.exists(os.path.join(d, f)):
            die(f"{d}: missing {f} (a provider-draft-failure-modes output; this skill never rebuilds it)")
    meta = json.load(open(os.path.join(d, "round.json")))
    if not os.path.exists(os.path.join(d, "report_defs.py")):
        die(NO_REPORT.format(d=d, f="report_defs.py"))
    report_file = (meta.get("report") or {}).get("file")
    if not report_file or not os.path.exists(os.path.join(d, report_file)):
        die(NO_REPORT.format(d=d, f=f"the cluster analysis (round.json report.file {report_file!r})"))
    defs = runpy.run_path(os.path.join(d, "report_defs.py"))  # runpy writes no bytecode
    for name in ("CATEGORIES", "CAT", "EXISTING"):
        if name not in defs:
            die(f"{d}/report_defs.py has no {name}")

    rows, header = [], None
    for line in open(os.path.join(d, "row-map.md")):
        if line.startswith("| Row |"):
            header = [h.lower() for h in cells(line)]
        elif ROW.match(line):
            if not header or "counted" not in header:
                die(f"{d}/row-map.md has no Counted column; only a provider-draft-failure-modes v2.0+ round can be a --round")
            c = cells(line)
            rows.append({"row": c[0], "trace": c[1], "reviewer": c[2], "dest": c[header.index("destination")],
                         "source": c[header.index("source")] if "source" in header else "",
                         "basis": c[header.index("evidence basis")] if "evidence basis" in header else "",
                         "counted": c[header.index("counted")] == "yes"})
    if not rows:
        die(f"{d}/row-map.md has no rows")
    fms, filed = read_filed(d)
    ledger_only = read_ledger(d, filed)
    credit_rows(d, meta, rows)
    return {"dir": d, "slug": meta["slug"], "name": meta.get("round", meta["slug"]), "meta": meta, "rows": rows,
            "fms": fms, "filed": filed, "ledger_only": ledger_only, "held": read_held(d), "defs": defs,
            "report": open(os.path.join(d, report_file)).read(), "report_file": report_file}


def credit_rows(d, meta, rows):
    """Each counted row's credited providers, by the rubric's table (priority-rubric.md section 2).
    The row map shortens traces, so the maps are keyed by the same prefix."""
    K, RC = counting()
    cwd = os.getcwd()
    os.chdir(d)
    try:
        raters, export_provider = K.trace_raters("ratings.md"), K.export_providers(RC.batch_codes(meta))
    finally:
        os.chdir(cwd)
    short = lambda m: {t[:13]: v for t, v in m.items()}  # noqa: E731
    raters, export_provider = short(raters), short(export_provider)
    for x in rows:
        row = {"trace id": x["trace"], "reviewer": x["reviewer"], "evidence basis": x["basis"]}
        x["credited"] = K.credited(row, raters, export_provider) if x["counted"] and tr(x["trace"]) else set()


def build_units(r):
    """unit id -> {key, filed, fms, rows}: the report's ticket rows, from failure-modes.md and report_defs."""
    defs, by_dest = r["defs"], {}
    for x in r["rows"]:
        by_dest.setdefault(x["dest"], []).append(x)
    claimed = {}
    for item in defs["EXISTING"]:
        override = (item.get("rows") or "").split()
        for f in re.split(r"[\s,]+", item["fms"].strip()):
            if override:
                claimed.setdefault(f, set()).update(override)
    units = {}
    for f in r["fms"]:
        for k in r["filed"][f]:
            u = units.setdefault(k, {"key": k, "filed": True, "fms": [], "rows": []})
            u["fms"].append(f)
            u["rows"] += [x for x in by_dest.get(f, []) if x["row"] not in claimed.get(f, set())]
    by_id = {x["row"]: x for x in r["rows"]}
    for item in defs["EXISTING"]:
        fms = [f for f in re.split(r"[\s,]+", item["fms"].strip()) if f]
        if item.get("rows"):
            missing = [i for i in item["rows"].split() if i not in by_id]
            if missing:
                die(f"{r['dir']}/report_defs.py EXISTING {item['unit']} claims rows not in row-map.md: {', '.join(missing)}")
            rs = [by_id[i] for i in item["rows"].split()]
        else:
            rs = [x for f in fms for x in by_dest.get(f, [])]
        if item["unit"] in units:
            die(f"{r['dir']}: EXISTING unit {item['unit']} is also a filed key")
        units[item["unit"]] = {"key": item["key"], "filed": False, "fms": fms, "rows": rs}
    cat = defs["CAT"]
    if set(units) != set(cat):
        die(f"{r['dir']}: ticket rows and report_defs.CAT disagree: only in failure-modes.md or EXISTING: "
            f"{sorted(set(units) - set(cat)) or '-'}; only in CAT: {sorted(set(cat) - set(units)) or '-'}")
    for uid, u in units.items():
        primary, secondary, judge = cat[uid]
        if primary not in defs["CATEGORIES"] or (secondary and secondary not in defs["CATEGORIES"]):
            die(f"{r['dir']}: report_defs.CAT {uid} names a category not in CATEGORIES: {primary!r}, {secondary!r}")
        u.update(primary=primary, secondary=secondary, judge=judge)
        trs = [x for x in u["rows"] if tr(x["trace"])]
        u["counted"] = {x["trace"] for x in trs if x["counted"]}
        u["evidence"] = {x["trace"] for x in trs}
        src = {}
        for x in trs:
            if x["counted"]:
                src.setdefault(x["source"] or "unknown", set()).add(x["trace"])
        u["by_source"] = {k: len(v) for k, v in sorted(src.items())}
    return units


def check_report(r, units):
    """Compare every unit with report section 3a and every category with section 2. Returns {uid: report Drafts}."""
    problems, report_drafts = [], {}
    got = report_tables(r["report"], r"^#{2,4} 3a\.")
    if got is None:
        die(f"{r['dir']}/{r['report_file']}: no table under a '3a.' heading")
    header, rows = got
    need = ["Ticket", "Category", "Secondary", "Judge that should catch it", "Drafts", "Counted drafts by source"]
    missing = [h for h in need if h not in header]
    if missing:
        die(f"{r['dir']}/{r['report_file']} section 3a has no column {', '.join(missing)}")
    seen = set()
    for row in rows:
        name = plain(row["Ticket"])
        uid = name if name in units else None
        if uid is None:
            keys = [u for u, v in units.items() if v["key"] in name]
            uid = keys[0] if len(keys) == 1 else None
        if uid is None:
            problems.append(f"section 3a row {name!r} matches no ticket row")
            continue
        seen.add(uid)
        u = units[uid]
        for col, want in (("Category", u["primary"]), ("Secondary", u["secondary"]), ("Judge that should catch it", u["judge"])):
            if plain(row[col]) != want:
                problems.append(f"{uid}: section 3a {col} {plain(row[col])!r}, report_defs.CAT has {want!r}")
        bs = parse_by_source(row["Counted drafts by source"])
        if bs != u["by_source"]:
            problems.append(f"{uid}: section 3a counted drafts by source {plain(row['Counted drafts by source'])!r}, "
                            f"row-map.md gives {u['by_source'] or 'none'} (a merge this script does not model?)")
        m = re.search(r"\d+", plain(row["Drafts"]))
        report_drafts[uid] = int(m.group(0)) if m else None
    for uid in sorted(set(units) - seen):
        problems.append(f"{uid}: no row in section 3a")
    got = report_tables(r["report"], r"^#{2,3} 2\.")
    if got is None:
        die(f"{r['dir']}/{r['report_file']}: no table under a '2.' heading")
    header, rows = got
    filed_col = next((h for h in header if h.startswith("Filed tickets")), None)
    all_col = next((h for h in header if h.startswith("With existing")), None)
    if not filed_col or not all_col:
        die(f"{r['dir']}/{r['report_file']} section 2 has no 'Filed tickets' or 'With existing-ticket rows' column")
    shown = set()
    for row in rows:
        c = plain(row[header[0]])
        if c not in r["defs"]["CATEGORIES"]:
            continue
        shown.add(c)
        n_all = sum(1 for u in units.values() if u["primary"] == c)
        n_filed = sum(1 for u in units.values() if u["primary"] == c and u["filed"])
        for col, want in ((all_col, n_all), (filed_col, n_filed)):
            m = re.search(r"\d+", plain(row[col]))
            if not m or int(m.group(0)) != want:
                problems.append(f"{c}: section 2 {col} {plain(row[col])!r}, ticket rows give {want}")
    for c in sorted({u["primary"] for u in units.values()} - shown):
        problems.append(f"{c}: has ticket rows but no row in section 2")
    if problems:
        die(f"{r['dir']}/{r['report_file']} disagrees with the round files:\n  " + "\n  ".join(problems))
    return report_drafts


def check_tickets(tickets, rounds, filed_rounds, unit_keys):
    missing = sorted(k for k in unit_keys if k not in tickets)
    if missing:
        die(f"tickets.json has no live Jira read for: {', '.join(missing)}")
    for field in ("status_category", "rounds", "outside_round"):
        lacking = sorted(k for k, v in tickets.items() if field not in v)
        if lacking:
            die(f"tickets.json has no {field} for: {', '.join(lacking)} (references/ledger-formats.md section 3)")
    not_list = sorted(k for k, v in tickets.items() if not isinstance(v["rounds"], list))
    if not_list:
        die(f"tickets.json rounds must be a list, empty when no round filed the key: {', '.join(not_list)}")
    bad = sorted(f"{k} ({v['category']!r})" for k, v in tickets.items() if v.get("category") not in (None, "safety", "efficiency", "neither"))
    if bad:
        die(f"tickets.json category must be safety, efficiency, neither or null: {', '.join(bad)}")
    no_priority = sorted(k for k, v in tickets.items() if not isinstance(v.get("priority"), str) or not v["priority"].strip())
    if no_priority:
        die(f"tickets.json has no priority for: {', '.join(no_priority)} (re-read each from Jira)")
    bad = sorted(f"{k} ({v['status_category']!r})" for k, v in tickets.items() if v["status_category"] not in STATUS_CATEGORIES)
    if bad:
        die(f"tickets.json status_category must be one of {', '.join(STATUS_CATEGORIES)} (Jira's status category, not the status): {', '.join(bad)}")
    ledgers = [(r["slug"], sorted({k for ks in r["filed"].values() for k in ks} | set(r["ledger_only"]))) for r in rounds]
    ledgers += [read_filed_round(d) for d in filed_rounds]
    for slug, keys in ledgers:
        for k in keys:
            if k not in tickets:
                die(f"tickets.json has no live Jira read for {k}, filed by {slug}")
            if slug not in tickets[k]["rounds"]:
                die(f"tickets.json {k} is filed by {slug} but its rounds list doesn't name it")


def split(tickets, keys):
    counted = [k for k in keys if tickets[k].get("counted", True) and tickets[k]["status_category"] != "Done"]
    pri = {}
    for k in counted:
        p = tickets[k]["priority"].split(" ")[0]
        pri[p] = pri.get(p, 0) + 1
    return counted, pri


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", action="append", default=[])
    ap.add_argument("--filed-round", action="append", default=[])
    ap.add_argument("--tickets")
    ap.add_argument("--out", default="category-counts.md")
    ap.add_argument("--json", default="category-counts.json")
    a = ap.parse_args()
    if a.filed_round and not a.tickets:
        die("--filed-round needs --tickets: it checks older rounds' filed keys against the live Jira read")

    rounds = [read_round(d) for d in a.round]
    slugs = [r["slug"] for r in rounds]
    if len(set(slugs)) != len(slugs):
        die(f"a round is passed twice: {', '.join(slugs)}")
    tickets = json.load(open(a.tickets)) if a.tickets else None

    out = {"rounds": []}
    all_unit_keys = set()
    for r in rounds:
        units = build_units(r)
        report_drafts = check_report(r, units)
        traces = {x["trace"] for x in r["rows"] if tr(x["trace"])}
        has_fm = {x["trace"] for x in r["rows"] if x["dest"].startswith("FM-") and tr(x["trace"])}
        has_input = {x["trace"] for x in r["rows"] if x["dest"] == "input-issue" and tr(x["trace"])}
        per_fm = {f: {x["trace"] for x in r["rows"] if x["dest"] == f and tr(x["trace"])} for f in r["fms"]}
        ro = {"slug": r["slug"], "name": r["name"], "report_file": r["report_file"],
              "report_url": (r["meta"].get("report") or {}).get("google_doc_url"),
              "generation_bound_utc": (r["meta"].get("generation") or {}).get("bound_utc"),
              "drafts": len(traces), "counted_drafts": len({x["trace"] for x in r["rows"] if x["counted"] and tr(x["trace"])}),
              "failure_modes": len(r["fms"]), "no_draft_fms": sum(1 for f in per_fm if not per_fm[f]),
              "input_only_drafts": len(has_input - has_fm), "held": r["held"], "ticket_rows": len(units),
              "ledger_only": r["ledger_only"], "units": [], "categories": []}
        for uid, u in units.items():
            all_unit_keys.add(u["key"])
            ro["units"].append({"unit": uid, "key": u["key"], "filed": u["filed"], "category": u["primary"],
                                "secondary": u["secondary"], "judge": u["judge"], "fms": u["fms"],
                                "counted_drafts": len(u["counted"]), "by_source": u["by_source"],
                                "evidence_drafts": len(u["evidence"]), "report_drafts": report_drafts.get(uid)})
        for c in r["defs"]["CATEGORIES"]:
            us = [u for u in units.values() if u["primary"] == c]
            rs = [x for u in us for x in u["rows"]]
            counted = {x["trace"] for x in rs if x["counted"] and tr(x["trace"])}
            src = {}
            for x in rs:
                if x["counted"] and tr(x["trace"]):
                    src.setdefault(x["source"] or "unknown", set()).add(x["trace"])
            audit = {x["trace"] for x in rs if tr(x["trace"]) and x["source"] == "audit"}
            ro["categories"].append({
                "name": c, "ticket_rows": len(us), "filed_rows": sum(1 for u in us if u["filed"]),
                "existing_rows": sum(1 for u in us if not u["filed"]),
                "secondary_rows": sum(1 for u in units.values() if u["secondary"] == c),
                "counted_drafts": len(counted), "by_source": {k: len(v) for k, v in sorted(src.items())},
                "audit_only": len(audit - counted),
                "providers": len({p for x in rs if x["counted"] and tr(x["trace"]) for p in x["credited"]}),
                "evidence_drafts": len({x["trace"] for x in rs if tr(x["trace"])}),
                "interviewee_floor": len({x["reviewer"] for x in rs if not tr(x["trace"]) and x["reviewer"] not in NON_PERSON}),
                "tickets": sorted({u["key"] for u in us}),
                "judges": [u["judge"] for u in us]})
        out["rounds"].append(ro)

    ticket_summary = None
    if tickets is not None:
        check_tickets(tickets, rounds, a.filed_round, all_unit_keys)
        scope = sorted(k for k, v in tickets.items() if v.get("rounds") or v.get("outside_round"))
        counted, pri = split(tickets, scope)
        cats = {"safety": 0, "efficiency": 0, "neither": 0}
        for k in counted:
            labels = tickets[k].get("labels", [])
            cats[tickets[k].get("category") or ("safety" if "safety" in labels else "efficiency" if "efficiency" in labels else "neither")] += 1
        by_round = {}
        for k in scope:
            if tickets[k].get("counted", True):
                for s in tickets[k].get("rounds", []):
                    by_round[s] = by_round.get(s, 0) + 1
        ticket_summary = {"counted": len(counted), "by_priority": pri, "by_category": cats, "filed_by_round": by_round,
                          "outside_round": sum(1 for k in counted if tickets[k].get("outside_round")),
                          "closed": [k for k in scope if tickets[k].get("counted", True) and tickets[k]["status_category"] == "Done"],
                          "not_counted": {k: tickets[k].get("reason", "") for k in scope if not tickets[k].get("counted", True)}}
        for ro in out["rounds"]:
            for c in ro["categories"]:
                ck, p = split(tickets, c["tickets"])
                c["tickets_counted"], c["tickets_by_priority"] = len(ck), p
    out["tickets"] = ticket_summary

    src_s = lambda d: ", ".join(f"{k} {v}" for k, v in sorted(d.items())) or "-"  # noqa: E731
    pri_s = lambda p: ", ".join(f"{v} {k}" for k, v in sorted(p.items())) or "-"  # noqa: E731
    lines = ["# Category counts", "", "Generated by `category_counts.py` from round outputs. Do not edit by hand; rerun instead.", ""]
    if not out["rounds"]:
        lines += ["No new round: no category counts.", ""]
    for ro in out["rounds"]:
        held = ro["held"]
        lines += [f"## {ro['name']} ({ro['slug']})", "",
                  f"Drafts: {ro['drafts']}. Counted drafts: {ro['counted_drafts']}. Failure modes: {ro['failure_modes']} "
                  f"({ro['no_draft_fms']} with no draft). Held one-offs: {held['one_offs']}"
                  + (f" (watch-list rows {held['watch_list']})" if held["watch_list"] is not None else "")
                  + f". Input-only drafts: {ro['input_only_drafts']}. Ticket rows: {ro['ticket_rows']}. "
                  f"Generation bound: {ro['generation_bound_utc'] or 'none'}. "
                  f"Filed but not a ticket row: {', '.join(ro['ledger_only']) or 'none'}.", "",
                  "| Category | Ticket rows (filed, existing) | Secondary on | Counted drafts | By source | Audit-only | Providers "
                  "| Evidence drafts (not counted) | Interviewee floor | Open tickets | By priority |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for c in ro["categories"]:
            tc = c.get("tickets_counted", "(no tickets.json)")
            lines.append(f"| {c['name']} | {c['ticket_rows']} ({c['filed_rows']}, {c['existing_rows']}) | {c['secondary_rows']} "
                         f"| {c['counted_drafts']} | {src_s(c['by_source'])} | {c['audit_only']} | {c['providers']} "
                         f"| {c['evidence_drafts']} | {c['interviewee_floor']} | {tc} | {pri_s(c.get('tickets_by_priority', {}))} |")
        lines += ["", "### Ticket rows (Report drafts includes uncounted and earlier-round drafts; Gate 1 shows the gap)", "",
                  "| Unit | Category | Secondary | Judge (report, a hypothesis) | Counted drafts | Report drafts | In-round evidence drafts |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for u in ro["units"]:
            lines.append(f"| {u['unit']} | {u['category']} | {u['secondary'] or '-'} | {u['judge']} | {u['counted_drafts']} "
                         f"| {u['report_drafts']} | {u['evidence_drafts']} |")
        lines.append("")
    if ticket_summary:
        t = ticket_summary
        lines += ["## Tickets (live Jira, from tickets.json)", "",
                  f"Open and counted, every filed round plus outside a round: {t['counted']}. By priority: {pri_s(t['by_priority'])}. "
                  f"Safety: {t['by_category']['safety']}. Efficiency: {t['by_category']['efficiency']}. Neither label: {t['by_category']['neither']}. "
                  f"Open outside a round: {t['outside_round']}. "
                  f"Filed by round (counted, any status): {', '.join(f'{k} {v}' for k, v in sorted(t['filed_by_round'].items())) or 'none'}."]
        if t["closed"]:
            lines.append(f"- Closed, not counted: {', '.join(t['closed'])}")
        for k, why in t["not_counted"].items():
            lines.append(f"- Not counted: {k} ({why or 'no reason recorded'})")
    open(a.out, "w").write("\n".join(lines) + "\n")
    json.dump(out, open(a.json, "w"), indent=1)
    print(f"wrote {a.out} and {a.json}: {len(rounds)} round(s), "
          f"{sum(r['ticket_rows'] for r in out['rounds'])} ticket rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
