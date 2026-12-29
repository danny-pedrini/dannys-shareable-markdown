#!/usr/bin/env python3
"""Deterministic gates and edits for the project-update-curator skill.

The model reads sources and drafts. This script decides what may enter the
living file. Every gate prints one JSON object with "gate", "result" (PASS or
FAIL), and "reasons", and exits 0 on PASS, 1 on FAIL, 2 on a usage error.

Subcommands:
  parse FILE                         Print the cell map as JSON.
  lint FILE                          Gate 4: format lint.
  preflight PREFLIGHT SOURCE_MAP     Gate 1: every source tested; required sources up.
  ledger-check LEDGER                Gate 2a: every row complete and unique.
  conflicts ...                      Gate 3: classify this run's ledger rows.
  apply ...                          Stage plan edits into a copy; refuse locked cells.
  grounding ...                      Gate 2b: every changed cell traces to a ledger row,
                                     and every number in the file traces to one.
  changed-lines BEFORE AFTER OUT     Write the lines that differ, for check_writing.py.
  doc-diff ...                       Three-way compare of the Google Doc, its last-seen
                                     copy, and the local file.
  commit ...                         Snapshot the living file, copy the staged file over
                                     it, mark ledger rows applied.
  void LEDGER RUN_ID                 Mark this run's new rows void after a failed gate.
  advance STATE PREFLIGHT RUN_START  Move watermarks for sources that read cleanly.
  digest-lint ...                    Digest structure, links, placeholders, and a first line that
                                     names the project of the top-ranked item (computed from
                                     classes.json, plan.json, and the living file).
  log ...                            Append one JSONL event (and a failures.md line).
  verify-trace TRACE LOG RUN_ID      Check the readable trace matches the JSONL log.
  baseline FILE LEDGER RUN_ID        Write one baseline ledger row per cell (seed only).
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys

SECTION_RE = re.compile(r"^## (\d)\. (.+?) (🟢|🟡|🔴)\s*$")
EMOJIS = {"🟢", "🟡", "🔴"}
EXPECTED_TITLES = [
    "Summary Card (Weight Loss)",
    "AI-Drafted Messages",
    "Provider Pay",
    "Summary Card Expansion (Sexual Health and Hair)",
    "AI-Recommended Next Actions (Weight Loss)",
]
STATE_WORDS = ("Done", "On track", "Scheduled", "Pending")
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
FULL_MONTHS = ("January|February|March|April|May|June|July|August|September|"
               "October|November|December")
MON_D = rf"(?:{MONTHS}) \d{{1,2}}"
DATE_CELL_RE = re.compile(
    rf"^(?:{MON_D}(?: through {MON_D})?|(?:{FULL_MONTHS})(?: \([^)]+\))?)(?: \(tentative\))?$")
ABBREVIATIONS = {
    "WL": "Weight Loss",
    "SH": "Sexual Health",
    "CQS": "Clinical Quality Score",
    "CIS": "Clinical Interaction Score",
    "S2S": "Submit to Subscribe",
}
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
URL_RE = re.compile(r"https?://\S+")
NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
CURRENT_MAX_WORDS = 20
EDITABLE = {"metrics/current", "metrics/drivers", "milestones/state", "docs"}
NO_QA_KINDS = {"doc-sync", "docs-link"}
LEDGER_FIELDS = ["id", "run_id", "project", "target", "claim", "value", "source_type",
                 "source_key", "source_id", "author", "timestamp", "link", "quote", "status"]
LEDGER_STATUSES = {"baseline", "new", "applied", "proposal", "conflict", "flag",
                   "corroborates", "dropped", "void"}
UNREADABLE = "[Source unreadable: paste, export, or fix MCP access]"
LIVING_DOC_KEY = "doc:1vGFcasrRjOMnpeBduD5Em1UrZfRa1RKSpHgoVWgcuME"  # only this Doc's edits are Danny's text
# Edit kinds that may change a locked cell: Danny's own Doc edit, or his ruling in chat.
LOCK_OK_KINDS = {"doc-sync", "ruling"}


# ---------------------------------------------------------------- helpers

def out(obj, code=None):
    print(json.dumps(obj, indent=2, ensure_ascii=False))
    if code is None:
        code = 0 if obj.get("result", "PASS") == "PASS" else 1
    return code


def read_lines(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().split("\n")


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def read_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise SystemExit(f"{path}:{n}: bad JSON: {exc}")
    return rows


def write_jsonl(path, rows):
    write_text(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def strip_md(text):
    text = LINK_RE.sub(lambda m: m.group(1), text)
    text = text.replace("<br>- ", " ").replace("<br>", " ")
    text = text.replace("**", "").replace("*", "")
    return re.sub(r"\s+", " ", text).strip()


def norm_label(text):
    return strip_md(text).lower()


def numbers(text):
    """Number tokens in visible text: link targets and bare URLs are removed first."""
    text = LINK_RE.sub(lambda m: m.group(1), text)
    text = URL_RE.sub(" ", text)
    return {n.replace(",", "") for n in NUM_RE.findall(text)}


def cell_spans(line):
    """Return (start, end) spans for each cell between pipes in a table row."""
    pipes = [i for i, ch in enumerate(line) if ch == "|"]
    return [(pipes[i] + 1, pipes[i + 1]) for i in range(len(pipes) - 1)]


def is_sep_row(line):
    return bool(re.match(r"^\|(\s*:?-{3,}:?\s*\|)+\s*$", line))


# ---------------------------------------------------------------- parser

def parse(lines):
    """Parse the living file into sections and a cell map.

    Cell IDs: S<n>/title, S<n>/what, S<n>/docs, S<n>/goal, S<n>/guardrails,
    S<n>/footnote, S<n>/milestones/<label>/<date|state>, S<n>/milestones/<label>/label,
    S<n>/metrics/<label>/<goal|current|drivers|label>.
    """
    cells, sections, tables, errors = {}, [], [], []
    current = None
    i = 0
    while i < len(lines):
        line = lines[i]
        m = SECTION_RE.match(line)
        if m:
            current = {"n": int(m.group(1)), "title": m.group(2), "emoji": m.group(3),
                       "line": i, "has": set()}
            sections.append(current)
            sid = f"S{current['n']}"
            cells[f"{sid}/title"] = {"line": i, "kind": "title", "text": line}
            i += 1
            continue
        if current is None:
            i += 1
            continue
        sid = f"S{current['n']}"
        for key, prefix in (("what", "**What it is:**"), ("docs", "**Docs:**"),
                            ("goal", "**Goal:**"), ("guardrails", "**Guardrails:**")):
            if line.startswith(prefix):
                cells[f"{sid}/{key}"] = {"line": i, "kind": key, "text": line}
                current["has"].add(key)
        if re.match(r"^\*[^*\s]", line):
            cells[f"{sid}/footnote"] = {"line": i, "kind": "footnote", "text": line}
        if line.startswith("|"):
            start = i
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(i)
                i += 1
            header = [strip_md(lines[start][a:b]) for a, b in cell_spans(lines[start])]
            hlow = [h.lower() for h in header]
            if hlow and hlow[0].startswith("milestone"):
                tname, cols = "milestones", ["label", "date", "state"]
            elif hlow and hlow[0].startswith("metric"):
                tname, cols = "metrics", ["label", "goal", "current", "drivers"]
            else:
                tname, cols = "other", []
                errors.append(f"line {start + 1}: table with unknown header {header}")
            current["has"].add(tname)
            tables.append({"section": current["n"], "name": tname, "start": start,
                           "rows": block, "header": header, "cols": cols})
            for ln in block[2:]:
                spans = cell_spans(lines[ln])
                texts = [lines[ln][a:b].strip() for a, b in spans]
                if not texts:
                    continue
                label = norm_label(texts[0])
                for idx, col in enumerate(cols):
                    if idx < len(spans):
                        cid = f"{sid}/{tname}/{label}/{col}"
                        cells[cid] = {"line": ln, "kind": f"{tname}/{col}", "col": idx,
                                      "text": texts[idx]}
            continue
        i += 1
    return {"cells": cells, "sections": sections, "tables": tables, "errors": errors}


def editable(cell):
    return cell["kind"] in EDITABLE


# ---------------------------------------------------------------- Gate 4: format lint

def lint_lines(lines):
    reasons = []
    p = parse(lines)
    reasons += p["errors"]
    secs = p["sections"]
    if [s["n"] for s in secs] != [1, 2, 3, 4, 5]:
        reasons.append(f"sections must be 1 to 5 in order, found {[s['n'] for s in secs]}")
    for s in secs:
        if s["n"] <= len(EXPECTED_TITLES) and s["title"] != EXPECTED_TITLES[s["n"] - 1]:
            reasons.append(f"section {s['n']}: title '{s['title']}' should be "
                           f"'{EXPECTED_TITLES[s['n'] - 1]}'")
        for abbr in ABBREVIATIONS:
            if re.search(rf"\b{abbr}\b", s["title"]):
                reasons.append(f"section {s['n']}: title uses the short form {abbr}")
        for need in ("what", "docs", "milestones"):
            if need not in s["has"]:
                reasons.append(f"section {s['n']}: missing {need}")
        has_table = "metrics" in s["has"]
        has_lines = "goal" in s["has"] and "guardrails" in s["has"]
        if has_table == has_lines:
            reasons.append(f"section {s['n']}: needs a metric table or Goal and Guardrails "
                           f"lines, not both or neither")

    # tables: shape, headers, cells
    for t in p["tables"]:
        hdr_line = lines[t["start"]]
        width = len(cell_spans(hdr_line))
        if len(t["rows"]) < 3:
            reasons.append(f"line {t['start'] + 1}: table has no body rows")
        if len(t["rows"]) < 2 or not is_sep_row(lines[t["rows"][1]]):
            reasons.append(f"line {t['start'] + 2}: table separator row missing or malformed")
        for ln in t["rows"]:
            row = lines[ln]
            if not row.rstrip().endswith("|"):
                reasons.append(f"line {ln + 1}: table row does not end with a pipe")
            if len(cell_spans(row)) != width:
                reasons.append(f"line {ln + 1}: {len(cell_spans(row))} cells, header has {width}")
        want = {"milestones": ["Milestones", "Date", "State"],
                "metrics": ["Metric", "Goal", "Current", "Drivers"]}.get(t["name"])
        if want:
            got = [h.rstrip("*").strip() for h in t["header"]]
            if got != want:
                reasons.append(f"line {t['start'] + 1}: header {t['header']} should be {want}")
        after = t["rows"][-1] + 1
        if after < len(lines) and lines[after].strip() and not lines[after].startswith("*"):
            reasons.append(f"line {after + 1}: text directly under a table (blank line missing)")

    for cid, c in p["cells"].items():
        text = c["text"]
        if c["kind"] == "milestones/date":
            plain = strip_md(text)
            if not DATE_CELL_RE.match(plain):
                reasons.append(f"line {c['line'] + 1}: date cell '{plain}' is not 'Mon D'")
            if re.search(r"\bwas\b|proposed", plain, re.I):
                reasons.append(f"line {c['line'] + 1}: date cell says 'was' or 'proposed'")
        if c["kind"] == "milestones/state":
            plain = strip_md(text)
            ok = any(plain == w or plain.startswith(w + ". ") for w in STATE_WORDS)
            if not ok:
                reasons.append(f"line {c['line'] + 1}: State '{plain[:40]}' must start with "
                               f"one of {list(STATE_WORDS)}")
        if c["kind"] == "metrics/current":
            if "<br>" in text:
                reasons.append(f"line {c['line'] + 1}: Current cell holds bullets; move them "
                               f"to Drivers")
            if len(strip_md(text).split()) > CURRENT_MAX_WORDS:
                reasons.append(f"line {c['line'] + 1}: Current cell over {CURRENT_MAX_WORDS} words")
        if c["kind"] == "docs":
            rest = LINK_RE.sub("", text[len("**Docs:**"):])
            if rest.replace("·", "").strip():
                reasons.append(f"line {c['line'] + 1}: Docs line has text other than links "
                               f"and ' · ' separators: '{rest.strip()[:40]}'")
            if re.search(r"\)\S*·|·\S*\[", text):
                reasons.append(f"line {c['line'] + 1}: Docs separator needs spaces: ' · '")

    # whole-file text rules (skip the source blockquote, the H1, and fenced code)
    body = [(n, l) for n, l in enumerate(lines) if not l.startswith(">") and not l.startswith("# ")]
    visible = [(n, URL_RE.sub(" ", LINK_RE.sub(lambda m: m.group(1), l))) for n, l in body]
    for n, v in visible:
        if re.search(r"\bAHT\b", v) or re.search(r"handle time", v, re.I):
            reasons.append(f"line {n + 1}: says AHT or handle time; say 'time per task'")
        if re.search(r"growthbook", v, re.I):
            reasons.append(f"line {n + 1}: GrowthBook label in visible text; say "
                           f"'Experiment results'")
        if re.search(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", v):
            reasons.append(f"line {n + 1}: numeric date; write 'Mon D'")
        if re.search(rf"\b(?:{FULL_MONTHS}) \d{{1,2}}\b", v):
            reasons.append(f"line {n + 1}: full month name with a day; write 'Mon D'")
        if re.search(r"Analytics Requirements|Dashboard [Rr]equirements\]", l_of(lines, n)):
            reasons.append(f"line {n + 1}: link label must be 'Analytics requirements'")
        for m in re.finditer(r"\*\*(.+?)\*\*", v):
            if m.group(1) != m.group(1).strip():
                reasons.append(f"line {n + 1}: bold marker with a stray space: '{m.group(0)}'")
        for m in re.finditer(r"(?<![*\w])\*(?!\*)([^*\n]+?)(?<!\*)\*(?![*\w])", v):
            if m.group(1) != m.group(1).strip():
                reasons.append(f"line {n + 1}: italic marker with a stray space: '{m.group(0)}'")
    # link labels with fixed names
    for n, l in body:
        for m in LINK_RE.finditer(l):
            label = m.group(1)
            if "growthbook" in label.lower():
                reasons.append(f"line {n + 1}: link label '{label}'; say 'Experiment results'")

    # abbreviation order: first use must be the spelled-out form with the short form after it
    text_lines = [(n, v) for n, v in visible if not SECTION_RE.match(lines[n])]
    for abbr, full in ABBREVIATIONS.items():
        first = None
        for n, v in text_lines:
            m = re.search(rf"\b{abbr}\b", v)
            if m:
                first = (n, v, m.start())
                break
        if first is None:
            continue
        n, v, pos = first
        intro = re.search(rf"{re.escape(full)}\s*\({abbr}\)", strip_md(v), re.I)
        if not intro:
            reasons.append(f"line {n + 1}: first use of {abbr} needs '{full} ({abbr})'")
        else:
            plain = strip_md(v)
            first_plain = re.search(rf"\b{abbr}\b", plain)
            if first_plain and first_plain.start() < intro.start():
                reasons.append(f"line {n + 1}: {abbr} is used before '{full} ({abbr})'")
    return reasons


def l_of(lines, n):
    return lines[n]


def cmd_lint(a):
    reasons = lint_lines(read_lines(a.file))
    return out({"gate": "4-format-lint", "file": a.file,
                "result": "FAIL" if reasons else "PASS", "reasons": reasons})


def cmd_parse(a):
    p = parse(read_lines(a.file))
    return out({"cells": p["cells"], "errors": p["errors"]}, 0)


# ---------------------------------------------------------------- source map

def read_md_table(path, heading):
    """Rows of the first markdown table under '## <heading>' as dicts."""
    lines = read_lines(path)
    rows, header, inside = [], None, False
    for line in lines:
        if line.startswith("## "):
            inside = line[3:].strip().lower().startswith(heading.lower())
            header = None
            continue
        if not inside or not line.startswith("|"):
            continue
        cells = [line[a:b].strip() for a, b in cell_spans(line)]
        if header is None:
            header = [c.strip("*").strip().lower() for c in cells]
            continue
        if is_sep_row(line):
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def source_map(path):
    metrics = read_md_table(path, "Canonical sources")
    # Only backticked keys are sources; this skips the Jira workstreams sub-table
    # that sits under the same "## Sources" heading.
    sources = [r for r in read_md_table(path, "Sources")
               if r.get("source key", "").startswith("`")]
    canon = {}
    for r in metrics:
        tgt = r.get("target", "").strip("`")
        if tgt:
            canon[tgt] = {"source_key": r.get("source key", "").strip("`"),
                          "status": r.get("status", "")}
    return canon, sources


# ---------------------------------------------------------------- Gate 1: preflight

def cmd_preflight(a):
    with open(a.preflight, encoding="utf-8") as fh:
        pre = json.load(fh)
    _, sources = source_map(a.source_map)
    reasons = []
    keys = [s.get("source key", "").strip("`") for s in sources]
    for k in keys:
        if k not in pre.get("sources", {}):
            reasons.append(f"source {k} was not tested in preflight")
    for s in sources:
        k = s.get("source key", "").strip("`")
        rec = pre.get("sources", {}).get(k, {})
        if s.get("required", "").lower() == "yes" and rec.get("status") != "up":
            reasons.append(f"required source {k} is {rec.get('status', 'untested')}: "
                           f"{rec.get('error', '')}")
    down = [k for k, v in pre.get("sources", {}).items() if v.get("status") != "up"]
    return out({"gate": "1-source-preflight", "result": "FAIL" if reasons else "PASS",
                "reasons": reasons, "up": len(pre.get("sources", {})) - len(down),
                "down": down})


# ---------------------------------------------------------------- Gate 2a: ledger

def parse_ts(s):
    try:
        dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return True
    except (ValueError, AttributeError):
        return False


def cmd_ledger_check(a):
    rows = read_jsonl(a.ledger)
    reasons, ids, pairs = [], set(), {}
    for n, r in enumerate(rows, 1):
        missing = [f for f in LEDGER_FIELDS if f not in r or r[f] in ("", None)]
        if r.get("status") == "baseline":
            missing = [f for f in missing if f not in ("author", "quote", "source_id", "value")]
        if missing:
            reasons.append(f"row {n} ({r.get('id')}): missing {missing}")
        if r.get("id") in ids:
            reasons.append(f"row {n}: duplicate id {r.get('id')}")
        ids.add(r.get("id"))
        if r.get("status") not in LEDGER_STATUSES:
            reasons.append(f"row {n} ({r.get('id')}): bad status {r.get('status')}")
        if r.get("timestamp") and not parse_ts(r["timestamp"]):
            reasons.append(f"row {n} ({r.get('id')}): timestamp '{r['timestamp']}' is not ISO")
        link = r.get("link", "")
        if r.get("status") != "baseline" and r.get("source_type") not in ("inbox", "ruling") \
                and not str(link).startswith("http"):
            reasons.append(f"row {n} ({r.get('id')}): link '{link}' is not a URL")
        if r.get("status") not in ("baseline", "void", "dropped"):
            pair = (r.get("source_id"), r.get("target"))
            if pair in pairs:
                reasons.append(f"row {n} ({r.get('id')}): same source_id and target as "
                               f"{pairs[pair]}")
            pairs[pair] = r.get("id")
    return out({"gate": "2a-evidence-ledger", "result": "FAIL" if reasons else "PASS",
                "reasons": reasons, "rows": len(rows)})


# ---------------------------------------------------------------- Gate 3: conflicts

def first_value(text):
    nums = re.findall(r"[-+]?\$?\d[\d,]*(?:\.\d+)?[%MK]?", strip_md(str(text)))
    return nums[0].replace(",", "") if nums else strip_md(str(text)).lower()


def open_items(path, id_prefix):
    """Open rows of a flag ledger or conflict log: {target: [ids]}."""
    items = {}
    if not path or not os.path.exists(path):
        return items
    for r in read_md_table(path, "Open"):
        if not r.get("id", "").startswith(id_prefix):
            continue
        for tgt in re.findall(r"`([^`]+)`", r.get("cells", "")):
            items.setdefault(tgt, []).append(r["id"])
    return items


def cmd_conflicts(a):
    rows = read_jsonl(a.ledger)
    canon, _ = source_map(a.source_map)
    cells = parse(read_lines(a.file))["cells"]
    flags = open_items(a.flags, "F")
    known = open_items(a.conflict_log, "C")
    new = [r for r in rows if r.get("run_id") == a.run and r.get("status") == "new"]
    by_target = {}
    for r in new:
        by_target.setdefault(r["target"], []).append(r)
    result, reasons = [], []
    for r in new:
        tgt = r["target"]
        cell = cells.get(tgt)
        c = canon.get(tgt)
        is_canon = bool(c and c["status"].lower() == "confirmed"
                        and c["source_key"] == r.get("source_key"))
        val = first_value(r.get("value", ""))
        others = [o for o in by_target[tgt] if o["id"] != r["id"]
                  and first_value(o.get("value", "")) != val]
        if r.get("source_type") == "doc" and r.get("source_key") == LIVING_DOC_KEY:
            cls, why = "edit-ok", "your edit in the Doc"
        elif r.get("source_type") == "ruling" and cell is not None:
            cls, why = "edit-ok", "your ruling in chat"
        elif cell is None and not tgt.endswith("/new-row"):
            cls, why = "dropped", f"target {tgt} is not a cell in the file"
        elif tgt in flags:
            cls, why = "flag", f"touches open flag {', '.join(flags[tgt])}"
        elif tgt.endswith("/new-row") or (cell and not editable(cell)):
            cls, why = "proposal", "locked cell: status, date, goal, row, or hand-written text"
        elif others:
            cls, why = "conflict", "another source this run gives " + \
                ", ".join(f"{o['id']}={o.get('value')}" for o in others)
        elif tgt in known:
            cls, why = "conflict", f"open conflict {', '.join(known[tgt])} (re-raised)"
        elif cell["kind"] == "metrics/current" and not is_canon:
            file_val = first_value(cell["text"])
            if file_val == val:
                cls, why = "corroborates", "matches the file; not the canonical source"
            else:
                cls, why = "conflict", (f"not the canonical source ({c['source_key'] if c else 'none mapped'}"
                                        f"{', ' + c['status'] if c else ''}); file says {file_val}")
        else:
            cls, why = "edit-ok", "canonical source" if is_canon else "editable cell"
        result.append({"id": r["id"], "target": tgt, "class": cls, "why": why})
    unclassified = [r["id"] for r in new if r["id"] not in {x["id"] for x in result}]
    if unclassified:
        reasons.append(f"unclassified rows: {unclassified}")
    write_text(a.out, json.dumps({"run_id": a.run, "rows": result}, indent=2,
                                 ensure_ascii=False))
    counts = {}
    for x in result:
        counts[x["class"]] = counts.get(x["class"], 0) + 1
    return out({"gate": "3-conflict-check", "result": "FAIL" if reasons else "PASS",
                "reasons": reasons, "counts": counts, "out": a.out})


# ---------------------------------------------------------------- apply

def replace_cell(lines, cell, new):
    ln = cell["line"]
    if "col" not in cell:
        lines[ln] = new
        return
    a, b = cell_spans(lines[ln])[cell["col"]]
    lines[ln] = lines[ln][:a] + " " + new + " " + lines[ln][b:]


def cmd_apply(a):
    lines = read_lines(a.file)
    cells = parse(lines)["cells"]
    with open(a.plan, encoding="utf-8") as fh:
        plan = json.load(fh)
    ledger = {r["id"]: r for r in read_jsonl(a.ledger)}
    if not os.path.exists(a.classes):
        return out({"step": "apply", "result": "FAIL",
                    "reasons": [f"classes file {a.classes} not found; run conflicts first"]})
    with open(a.classes, encoding="utf-8") as fh:
        classes = {x["id"]: x["class"] for x in json.load(fh)["rows"]}
    applied_pairs = {(r.get("source_id"), r.get("target")) for r in ledger.values()
                     if r.get("status") == "applied"}
    reasons, done = [], []
    for e in plan.get("edits", []):
        eid, tgt = e.get("edit_id"), e.get("target")
        cell = cells.get(tgt)
        if cell is None:
            reasons.append(f"{eid}: target {tgt} not found")
            continue
        if cell["text"] != e.get("old"):
            reasons.append(f"{eid}: cell text changed since the plan was written")
            continue
        kind = e.get("kind")
        if kind not in LOCK_OK_KINDS and not editable(cell):
            reasons.append(f"{eid}: {tgt} is locked ({cell['kind']}); propose it instead")
            continue
        if kind == "docs-link" and not e["new"].startswith(e["old"]):
            reasons.append(f"{eid}: a Docs edit may only append a link")
            continue
        if cell["kind"] == "milestones/state":
            plain = strip_md(e["new"])
            if not any(plain == w or plain.startswith(w + ". ") for w in STATE_WORDS):
                reasons.append(f"{eid}: State must start with a state word")
                continue
        ids = e.get("ledger_ids") or []
        if not ids:
            reasons.append(f"{eid}: no ledger rows")
            continue
        bad = [i for i in ids if i not in ledger or ledger[i].get("target") != tgt]
        if bad:
            reasons.append(f"{eid}: ledger rows {bad} missing or for another target")
            continue
        if kind == "ruling" and not any(ledger[i].get("source_type") == "ruling" for i in ids):
            reasons.append(f"{eid}: a ruling edit needs a ledger row with source_type ruling")
            continue
        not_ok = [i for i in ids if classes.get(i) != "edit-ok"]
        if not_ok:
            reasons.append(f"{eid}: ledger rows {not_ok} are not classed edit-ok by Gate 3")
            continue
        reused = [i for i in ids if (ledger[i].get("source_id"), tgt) in applied_pairs]
        if reused:
            reasons.append(f"{eid}: evidence {reused} was already applied in an earlier run")
            continue
        replace_cell(lines, cell, e["new"])
        cells = parse(lines)["cells"]
        done.append(eid)
    write_text(a.out, "\n".join(lines))
    return out({"step": "apply", "result": "FAIL" if reasons else "PASS", "reasons": reasons,
                "applied": done, "out": a.out})


# ---------------------------------------------------------------- Gate 2b: grounding

def cmd_grounding(a):
    before = parse(read_lines(a.before))["cells"]
    after = parse(read_lines(a.after))["cells"]
    ledger = read_jsonl(a.ledger)
    plan_edits = []
    if a.plan and os.path.exists(a.plan):
        with open(a.plan, encoding="utf-8") as fh:
            plan_edits = json.load(fh).get("edits", [])
    planned = {e["target"]: e for e in plan_edits}
    reasons = []
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    for cid in added + removed:
        e = planned.get(cid)
        if not (e and e.get("kind") == "doc-sync"):
            reasons.append(f"cell {cid} was {'added' if cid in added else 'removed'} with no "
                           f"doc-sync edit; rows and sections are locked")
    live = [r for r in ledger if r.get("status") in ("baseline", "applied")
            or (r.get("run_id") == a.run and r.get("status") == "new")]
    by_target = {}
    for r in live:
        by_target.setdefault(r["target"], []).append(r)
    for cid, c in after.items():
        old = before.get(cid)
        changed = old is None or old["text"] != c["text"]
        e = planned.get(cid)
        if changed:
            if not e:
                reasons.append(f"cell {cid} changed with no plan edit and no ledger row")
            else:
                if not editable(c) and e.get("kind") not in LOCK_OK_KINDS:
                    reasons.append(f"cell {cid} is locked and changed without a doc-sync "
                                   f"or ruling edit")
                ids = set(e.get("ledger_ids") or [])
                if not [r for r in by_target.get(cid, []) if r["id"] in ids]:
                    reasons.append(f"cell {cid} changed but its ledger rows are missing")
        rows = by_target.get(cid, [])
        allowed = set()
        for r in rows:
            for f in ("value", "claim", "quote"):
                allowed |= numbers(str(r.get(f, "")))
        if changed and old is not None:
            allowed |= numbers(old["text"])
        missing = sorted(numbers(c["text"]) - allowed)
        if missing:
            reasons.append(f"cell {cid}: numbers {missing} trace to no ledger row")
    return out({"gate": "2b-grounding", "result": "FAIL" if reasons else "PASS",
                "reasons": reasons, "cells": len(after)})


def cmd_changed_lines(a):
    before = read_lines(a.before)
    after = read_lines(a.after)
    bset = set(before)
    changed = [l for l in after if l not in bset and l.strip()]
    # check_writing reads prose, so table rows become their non-label cells
    prose = []
    for l in changed:
        if l.startswith("|"):
            cells = [l[s:e].strip() for s, e in cell_spans(l)]
            prose += [c.replace("<br>- ", "\n- ").replace("<br>", "\n") for c in cells[1:] if c]
        else:
            prose.append(l)
    write_text(a.out, "\n\n".join(prose) + "\n")
    return out({"step": "changed-lines", "result": "PASS", "lines": len(changed),
                "out": a.out}, 0)


# ---------------------------------------------------------------- doc-diff

def fix_bold_spaces(text):
    """Google Docs exports '**Docs: **' with the space inside the bold markers."""
    return re.sub(r"\*\*(\S[^*]*?)\s+\*\*", r"**\1** ", text)


def norm_doc_text(text):
    text = strip_md(fix_bold_spaces(text)).replace("–", "-")
    return re.sub(r"^- ", "", text)


def cmd_doc_diff(a):
    local = parse(read_lines(a.local))["cells"]
    doc = parse([fix_bold_spaces(l) for l in read_lines(a.doc)])["cells"]
    seen = parse([fix_bold_spaces(l) for l in read_lines(a.last_seen)])["cells"] \
        if a.last_seen and os.path.exists(a.last_seen) else None
    edits, pending, unclear = [], [], []
    for cid in sorted(set(local) | set(doc)):
        lt = norm_doc_text(local[cid]["text"]) if cid in local else None
        dtx = norm_doc_text(doc[cid]["text"]) if cid in doc else None
        st = norm_doc_text(seen[cid]["text"]) if seen and cid in seen else None
        if lt == dtx:
            continue
        if seen is not None and dtx == st:
            pending.append({"cell": cid, "local": lt, "doc": dtx})
            continue
        item = {"cell": cid, "local": lt, "doc": dtx,
                "doc_raw": fix_bold_spaces(doc[cid]["text"]) if cid in doc else None}
        if cid in local and "<br>" in local[cid]["text"]:
            unclear.append(item)
        elif cid not in local or cid not in doc:
            unclear.append(item)
        else:
            edits.append(item)
    write_text(a.out, json.dumps({"doc_edits": edits, "doc_edits_needing_call": unclear,
                                  "waiting_for_paste": pending}, indent=2, ensure_ascii=False))
    return out({"step": "doc-diff", "result": "PASS", "doc_edits": len(edits),
                "needs_call": len(unclear), "waiting_for_paste": len(pending),
                "out": a.out}, 0)


# ---------------------------------------------------------------- commit, void, advance

def cmd_commit(a):
    snap = None
    same = not os.path.exists(a.staged) or \
        open(a.staged, encoding="utf-8").read() == open(a.file, encoding="utf-8").read()
    if not same:
        stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
        os.makedirs(a.snapshots, exist_ok=True)
        snap = os.path.join(a.snapshots, f"{stamp}-{a.run}.md")
        shutil.copyfile(a.file, snap)
        shutil.copyfile(a.staged, a.file)
    plan = {"edits": []}
    if os.path.exists(a.plan):
        with open(a.plan, encoding="utf-8") as fh:
            plan = json.load(fh)
    applied_ids = {i for e in plan.get("edits", []) for i in e.get("ledger_ids", [])}
    rows = read_jsonl(a.ledger)
    classes = {}
    if a.classes and os.path.exists(a.classes):
        with open(a.classes, encoding="utf-8") as fh:
            classes = {x["id"]: x["class"] for x in json.load(fh)["rows"]}
    for r in rows:
        if r.get("run_id") == a.run and r.get("status") == "new":
            r["status"] = "applied" if r["id"] in applied_ids else classes.get(r["id"], "dropped")
            if r["status"] == "edit-ok":
                r["status"] = "dropped"
    write_jsonl(a.ledger, rows)
    return out({"step": "commit", "result": "PASS", "snapshot": snap,
                "applied_rows": len(applied_ids)}, 0)


def cmd_void(a):
    rows = read_jsonl(a.ledger)
    n = 0
    for r in rows:
        if r.get("run_id") == a.run_id and r.get("status") == "new":
            r["status"] = "void"
            n += 1
    write_jsonl(a.ledger, rows)
    return out({"step": "void", "result": "PASS", "voided": n}, 0)


def cmd_advance(a):
    with open(a.state, encoding="utf-8") as fh:
        state = json.load(fh)
    with open(a.preflight, encoding="utf-8") as fh:
        pre = json.load(fh)
    moved, held = [], []
    for k, v in pre.get("sources", {}).items():
        if v.get("status") == "up" and v.get("read") == "ok":
            state.setdefault("watermarks", {})[k] = a.run_start
            moved.append(k)
        else:
            held.append(k)
    state["last_run"] = {"run_start": a.run_start, "moved": moved, "held": held}
    write_text(a.state, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    return out({"step": "advance", "result": "PASS", "moved": moved, "held": held}, 0)


# ---------------------------------------------------------------- digest lint

def section_body(lines, title):
    body, inside = [], False
    for l in lines:
        if l.startswith("## "):
            inside = l[3:].strip().lower() == title.lower()
            continue
        if inside:
            body.append(l)
    return body


# Line 1 of the digest must name the project of the top-ranked item. These are the words that
# count as naming each project (regular expressions, matched without regard to case). Keep the
# lists short: a project not named here fails line 1 even when the digest is right, so add the
# wording Danny actually uses.
PROJECT_NAMES = {
    1: [r"summary card(?! expansion)"],
    2: [r"ai[- ]drafted messages?", r"\bdrafts?\b", r"\bdrafted\b"],
    3: [r"provider pay"],
    4: [r"summary card expansion", r"sexual health", r"\bhair\b"],
    5: [r"ai-recommended next actions?", r"\brecommend\w*"],
}
# With a gate failure on top there is no project; line 1 must say what stopped the run.
GATE_FAILURE_WORDS = (r"gate|\bqa\b|stopped|self-test|eval|preflight|unreadable|could not|"
                      r"did not run|no file")
# The ranking in SKILL.md Step 9, most important first.
RANK_LABELS = ["a gate failure that stopped the file write", "a status proposal",
               "a date proposal or a passed date", "a goal or row proposal", "a new conflict",
               "a Current number edit", "a State edit", "a Drivers edit or flag re-raise",
               "a Docs link or doc-sync edit"]


def project_of(target):
    m = re.match(r"S(\d)/", target or "")
    return int(m.group(1)) if m else None


def parse_milestone_date(text, today):
    """The last 'Mon D' in a date cell, in the year that puts it nearest to today, or None."""
    found = re.findall(rf"({MONTHS}) (\d{{1,2}})", text)
    if not found:
        return None
    mon, day = found[-1]
    month = MONTHS.split("|").index(mon) + 1
    best = None
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            d = dt.date(year, month, int(day))
        except ValueError:
            return None
        if best is None or abs((d - today).days) < abs((best - today).days):
            best = d
    return best


def passed_dates(file_path, plan_edits, today):
    """Milestones whose date has passed while the State is On track, Scheduled, or Pending, and
    that this run's plan doesn't move to Done. Returns the project numbers."""
    cells = parse(read_lines(file_path))["cells"]
    done = {e["target"] for e in plan_edits
            if e.get("target", "").endswith("/state") and strip_md(e.get("new", "")).startswith("Done")}
    projects = []
    for cid, c in cells.items():
        if not cid.endswith("/date") or "/milestones/" not in cid:
            continue
        state_id = cid[:-len("/date")] + "/state"
        state = cells.get(state_id)
        if state is None or state_id in done:
            continue
        plain = strip_md(state["text"])
        if not re.match(r"(On track|Scheduled|Pending)\b", plain):
            continue
        when = parse_milestone_date(c["text"], today)
        if when is not None and when < today:
            projects.append(project_of(cid))
    return projects


def top_ranked(classes_rows, plan_edits, committed, passed_projects):
    """The most important item of the run, by the Step 9 ranking, or None when nothing is
    worth a line. Returns (rank, label, set of project numbers)."""
    if committed == "no":
        return 0, RANK_LABELS[0], set()
    items = []
    for row in classes_rows:
        cls, tgt = row.get("class"), row.get("target", "")
        if cls == "proposal":
            rank = 1 if tgt.endswith("/title") else 2 if tgt.endswith("/date") else 3
        elif cls == "conflict":
            rank = 7 if str(row.get("why", "")).startswith("open conflict") else 4
        elif cls == "flag":
            rank = 7
        else:
            continue
        items.append((rank, project_of(tgt)))
    for e in plan_edits:
        tgt = e.get("target", "")
        if e.get("kind") in ("doc-sync", "docs-link") or tgt.endswith("/docs"):
            rank = 8
        elif tgt.endswith("/current"):
            rank = 5
        elif tgt.endswith("/state"):
            rank = 6
        else:
            rank = 7
        items.append((rank, project_of(tgt)))
    items += [(2, p) for p in passed_projects]
    if not items:
        return None
    best = min(r for r, _ in items)
    return best, RANK_LABELS[best], {p for r, p in items if r == best and p}


def cmd_digest_lint(a):
    lines = read_lines(a.digest)
    reasons = []
    first = lines[0].strip() if lines else ""
    if not first or first.startswith("#"):
        reasons.append("line 1 must be a sentence naming the most important change")
    heads = [l[3:].strip() for l in lines if l.startswith("## ")]
    want = ["What changed", "Needs your call", "Source failures"]
    if heads != want:
        reasons.append(f"sections must be {want} in order, found {heads}")
    plan = {"edits": []}
    if a.plan and os.path.exists(a.plan):
        with open(a.plan, encoding="utf-8") as fh:
            plan = json.load(fh)
    changed = [l for l in section_body(lines, "What changed") if l.startswith("- ")]
    edits = plan.get("edits", []) if a.committed == "yes" else []
    if edits and len(changed) < len(edits):
        reasons.append(f"What changed lists {len(changed)} items for {len(edits)} edits")
    classes_rows = []
    if a.classes and os.path.exists(a.classes):
        with open(a.classes, encoding="utf-8") as fh:
            classes_rows = json.load(fh).get("rows", [])
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    passed = []
    if a.file and os.path.exists(a.file) and a.committed == "yes":
        passed = passed_dates(a.file, plan.get("edits", []), today)
    top = top_ranked(classes_rows, edits, a.committed, passed)
    if top is None:
        if first and not re.search(r"nothing changed|no change", first, re.I) \
                and a.committed == "yes":
            reasons.append("no edits and no new items this run, so line 1 must say nothing changed")
    elif top[0] == 0:
        if not re.search(GATE_FAILURE_WORDS, first, re.I):
            reasons.append("a gate failure stopped the file write, so line 1 must say which gate "
                           "or source stopped the run")
    elif first:
        names = [rx for p in sorted(top[2]) for rx in PROJECT_NAMES.get(p, [])]
        if names and not any(re.search(rx, first, re.I) for rx in names):
            projects = ", ".join(str(p) for p in sorted(top[2]))
            reasons.append(f"line 1 must name the project of the top item ({top[1]}, "
                           f"project {projects}); allowed names: {'; '.join(names)}")
    for l in changed:
        if not re.search(r"\]\(https?://", l):
            reasons.append(f"What changed item has no source link: '{l[:60]}'")
        if not re.search(rf"\b(?:{MONTHS}) \d{{1,2}}\b", l):
            reasons.append(f"What changed item has no source date: '{l[:60]}'")
    for e in edits:
        if not any(e["edit_id"] in l for l in changed):
            reasons.append(f"edit {e['edit_id']} is missing from What changed")
    if a.preflight and os.path.exists(a.preflight):
        with open(a.preflight, encoding="utf-8") as fh:
            pre = json.load(fh)
        fails = "\n".join(section_body(lines, "Source failures"))
        for k, v in pre.get("sources", {}).items():
            if v.get("status") != "up" or v.get("read") == "failed":
                if k not in fails or UNREADABLE not in fails:
                    reasons.append(f"source {k} failed but Source failures lacks it or the "
                                   f"placeholder")
    return out({"gate": "digest-check", "result": "FAIL" if reasons else "PASS",
                "reasons": reasons, "top": top[1] if top else None})


# ---------------------------------------------------------------- logging

def cmd_log(a):
    event = {"run_id": a.run, "ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
             "step": a.step, "source": a.source, "outcome": a.outcome,
             "counts": json.loads(a.counts) if a.counts else {},
             "gate_result": a.gate_result, "error": a.error}
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    with open(a.log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    if a.outcome in ("fail", "unreadable") or a.gate_result == "FAIL":
        fpath = os.path.join(os.path.dirname(os.path.abspath(a.log)), "failures.md")
        new = not os.path.exists(fpath)
        with open(fpath, "a", encoding="utf-8") as fh:
            if new:
                fh.write("# Curator failures\n\nOne line per gate failure or unreadable "
                         "source.\n\n")
            what = a.source or a.step
            fh.write(f"- {event['ts'][:10]} `{a.run}` {what}: "
                     f"{a.gate_result or a.outcome}. {a.error or ''}".rstrip() + "\n")
    return out({"step": "log", "result": "PASS"}, 0)


def cmd_verify_trace(a):
    trace = "\n".join(read_lines(a.trace))
    events = [e for e in read_jsonl(a.log) if e.get("run_id") == a.run_id]
    reasons = []
    if not events:
        reasons.append(f"no log events for run {a.run_id}")
    for e in events:
        if e.get("step") == "trace-check":
            continue
        if e.get("gate_result"):
            m = re.search(r"\d[ab]?", e["step"])
            label = f"Gate {m.group(0)}" if m else e["step"]
            line = next((l for l in trace.split("\n") if label in l), None)
            if not line:
                reasons.append(f"trace has no line for {label}")
            elif e["gate_result"] not in line:
                reasons.append(f"trace line for {label} does not say {e['gate_result']}")
        if e.get("step") == "collect" and e.get("source") and e["source"] not in trace:
            reasons.append(f"trace does not mention source {e['source']}")
        if e.get("step") == "edit" and e.get("counts", {}).get("edit_id"):
            eid = e["counts"]["edit_id"]
            if eid not in trace:
                reasons.append(f"trace does not list edit {eid}")
            for lid in e["counts"].get("ledger_ids", []):
                if lid not in trace:
                    reasons.append(f"trace does not cite ledger row {lid} for {eid}")
    if not re.search(r"(?im)^.*cost.*token", trace):
        reasons.append("trace has no cost line (tokens and subagents)")
    return out({"gate": "trace-check", "result": "FAIL" if reasons else "PASS",
                "reasons": reasons, "events": len(events)})


def cmd_baseline(a):
    cells = parse(read_lines(a.file))["cells"]
    rows = read_jsonl(a.ledger)
    have = {r["target"] for r in rows if r.get("status") == "baseline"}
    n = 0
    for cid, c in cells.items():
        if cid in have:
            continue
        n += 1
        rows.append({"id": f"B-{n:03d}", "run_id": a.run_id, "project": int(cid[1]),
                     "target": cid, "claim": "Approved text in the Doc as of the seed",
                     "value": strip_md(c["text"]), "source_type": "baseline",
                     "source_key": "doc:1vGFcasrRjOMnpeBduD5Em1UrZfRa1RKSpHgoVWgcuME",
                     "source_id": f"baseline:{cid}", "author": "Danny Pedrini",
                     "timestamp": a.timestamp, "quote": c["text"],
                     "link": "(internal link)"
                             "1vGFcasrRjOMnpeBduD5Em1UrZfRa1RKSpHgoVWgcuME/edit",
                     "status": "baseline"})
    write_jsonl(a.ledger, rows)
    return out({"step": "baseline", "result": "PASS", "rows_added": n}, 0)


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse"); p.add_argument("file"); p.set_defaults(fn=cmd_parse)
    p = sub.add_parser("lint"); p.add_argument("file"); p.set_defaults(fn=cmd_lint)
    p = sub.add_parser("preflight"); p.add_argument("preflight"); p.add_argument("source_map")
    p.set_defaults(fn=cmd_preflight)
    p = sub.add_parser("ledger-check"); p.add_argument("ledger"); p.set_defaults(fn=cmd_ledger_check)
    p = sub.add_parser("conflicts")
    for f in ("--file", "--ledger", "--source-map", "--run", "--out"):
        p.add_argument(f, required=True)
    p.add_argument("--flags"); p.add_argument("--conflict-log")
    p.set_defaults(fn=cmd_conflicts)
    p = sub.add_parser("apply")
    for f in ("--file", "--plan", "--ledger", "--out"):
        p.add_argument(f, required=True)
    p.add_argument("--classes", required=True); p.set_defaults(fn=cmd_apply)
    p = sub.add_parser("grounding")
    for f in ("--before", "--after", "--ledger"):
        p.add_argument(f, required=True)
    p.add_argument("--plan"); p.add_argument("--run", default="")
    p.set_defaults(fn=cmd_grounding)
    p = sub.add_parser("changed-lines"); p.add_argument("before"); p.add_argument("after")
    p.add_argument("out"); p.set_defaults(fn=cmd_changed_lines)
    p = sub.add_parser("doc-diff")
    for f in ("--local", "--doc", "--out"):
        p.add_argument(f, required=True)
    p.add_argument("--last-seen"); p.set_defaults(fn=cmd_doc_diff)
    p = sub.add_parser("commit")
    for f in ("--file", "--staged", "--snapshots", "--plan", "--ledger", "--run"):
        p.add_argument(f, required=True)
    p.add_argument("--classes"); p.set_defaults(fn=cmd_commit)
    p = sub.add_parser("void"); p.add_argument("ledger"); p.add_argument("run_id")
    p.set_defaults(fn=cmd_void)
    p = sub.add_parser("advance"); p.add_argument("state"); p.add_argument("preflight")
    p.add_argument("run_start"); p.set_defaults(fn=cmd_advance)
    p = sub.add_parser("digest-lint"); p.add_argument("digest")
    p.add_argument("--plan"); p.add_argument("--preflight"); p.add_argument("--classes")
    p.add_argument("--file"); p.add_argument("--today")
    p.add_argument("--committed", choices=["yes", "no"], default="yes")
    p.set_defaults(fn=cmd_digest_lint)
    p = sub.add_parser("log")
    for f in ("--log", "--run", "--step"):
        p.add_argument(f, required=True)
    for f in ("--source", "--outcome", "--counts", "--gate-result", "--error"):
        p.add_argument(f, default="")
    p.set_defaults(fn=cmd_log)
    p = sub.add_parser("verify-trace"); p.add_argument("trace"); p.add_argument("log")
    p.add_argument("run_id"); p.set_defaults(fn=cmd_verify_trace)
    p = sub.add_parser("baseline"); p.add_argument("file"); p.add_argument("ledger")
    p.add_argument("run_id"); p.add_argument("--timestamp", default="2026-12-18T16:14:00-08:00")
    p.set_defaults(fn=cmd_baseline)
    a = ap.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
