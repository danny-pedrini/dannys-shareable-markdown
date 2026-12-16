#!/usr/bin/env python3
"""Mechanical checks for cis-judge-calibration (the code evals in evals.md).

    # Gate 1: G3 and G13 on recommendation.md
    python3 .claude/skills/cis-judge-calibration/scripts/mechanical_check.py \
        --run <run> --gate 1 --round <n>

    # Gate 2: G3, G5, G6, G7, G8, G10, G11, G12 on the deliverable and run files
    python3 .../mechanical_check.py --run <run> --gate 2 --round <n> --deliverable <path>

    # Gate 2, after Grader C: G9, the blind relabel compared with examples.md
    python3 .../mechanical_check.py --run <run> --gate relabel --round <n>

    # Step 6, before Gate 2: write <run>/blind-examples.md for Grader C
    python3 .../mechanical_check.py --run <run> --deliverable <path> --write-blind

    # Step 8: check <run>/doc-version.md before the Google Doc import
    python3 .../mechanical_check.py --run <run> --deliverable <path> --gate doc

Each check follows its Logic block in evals.md. When evals.md changes one, change
it here too. Every gate writes one report to <run>/qa-reports/ in the format in
references/run-formats.md and prints the verdict line and any failing rows.
Modeled on .claude/skills/feature-brief-writer/scripts/mechanical_check.py.

Exit codes: 0 every check passed (or the blind copy was written), 1 any check
failed, 2 usage or input error.
"""
import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.normpath(os.path.join(SKILL_DIR, "..", "..", ".."))
PHASE3 = os.path.join(ROOT, "Quality-of-Care", "Phase-3")
PILOT_GLOB = os.path.join(PHASE3, "Analytics", "Pilot-Data", "*.csv")
THREAD_GLOB = os.path.join(PHASE3, "Discovery", "**", "thread-blocks", "*.md")
BANNED_GLOBS = [
    os.path.join(PHASE3, "Requirements", "Few-Shot-Exemplar-Library-AI-Drafted-Messages*.md"),
    os.path.join(PHASE3, "Requirements", "AI-Eng-Change-Requests-v4-Exemplars.md"),
    # The voice guide: the local mirror of Confluence page 3415277655.
    os.path.join(PHASE3, "Requirements", "Persona-Doc-AI-Drafted-Messages.md"),
]
# Any other voice guide copy a run saves to sources/ is banned too.
BANNED_RUN_GLOBS = ["sources/*voice*guide*", "sources/*Voice*Guide*"]
CHECK_WRITING = os.path.join(ROOT, "tools", "check_writing.py")

PASS, FAIL = "Pass", "Fail"
NGRAM = 12

# Words that are also first names but show up in ordinary message text. The
# name-list scan (G6, part b) skips them. The greeting scan (part a) does not.
NAME_STOPLIST = {
    "Will", "May", "June", "April", "August", "Hope", "Faith", "Grace", "Joy", "Mark", "Bill",
    "Rich", "Sunny", "Summer", "Dawn", "Patience", "Chase", "Hunter", "Page", "Wade", "Gene",
    "[CMO]", "Art", "Ray", "Rock", "Sage", "Star", "Iris", "Ivy", "Hi", "Hello", "Hey", "Dear",
    "Good", "Thanks", "Thank", "Yes", "Ok", "Okay", "There", "Team", "All", "Everyone",
    "Patient", "Provider", "Doctor", "Nurse", "Care", "Coach", "Morning", "Afternoon",
    "Evening", "Again", "Friend", "Sir", "Madam", "Ma", "Mr", "Mrs", "Ms", "Miss", "Dr",
    "Topiramate", "Metformin", "Wegovy", "Ozempic", "Zepbound", "Mounjaro", "Semaglutide",
    "Tirzepatide", "Bupropion", "Naltrexone", "Gifthealth", "Hims", "Hers", "Ginger",
}
GREETING_STOP = {"There", "Team", "All", "Everyone", "Again", "Friend"}

GREETING = re.compile(r"\b(?:Hi|Hello|Hey|Dear|Good (?:morning|afternoon|evening))[ ,]+([A-Z][A-Za-z'\u2019\-]+)")
INTRO = re.compile(r"\b(?:I'm|I\u2019m|I am|my name is|My name is)\s+(?:Dr\.?\s+)?([A-Z][A-Za-z'\u2019\-]+)")
DOCTOR = re.compile(r"\bDr\.?\s+([A-Z][A-Za-z'\u2019\-]+)")
SIGNOFF = re.compile(r"^(?:Best|Best regards|Kind regards|Warm regards|Regards|Thanks|Thank you|Sincerely|"
                     r"Warmly|Take care|Cheers|All the best)[,!.]?\s*$", re.I)
SOURCE_ID = re.compile(r"^(?:tr-[0-9a-f]{5,}|synthetic-\d+)$")

FIXES = {
    "G3": "Add the sub-judges and the roll-up rule as approved, or set Split: no. The split itself is Danny's call.",
    "G13": "Add an [E<n>] tag, a [sources/<file>:<line>] locator or \"Danny's ruling\" to each flagged block, or add the missing evidence.md row. Never tag a claim the row doesn't support.",
    "G5": "Drop or replace the example; never keep text that overlaps a banned source.",
    "G6": "Replace each name with [Patient] or [Provider] in examples.md and Part 1.",
    "G7": "Give each example a valid source ID that matches the pool it came from, the same in examples.md and Part 1, and list it in Part 2.",
    "G8": "Add or swap examples until each judge or sub-judge meets the target with a near-miss on each side.",
    "G9": "Take each mismatch to Danny with the rubric line at issue. Labels are on his fix boundary.",
    "G10": "The deliverable or examples came before approval. Stop and tell Danny; rewrite only after gate-1.md holds his approval.",
    "G11": "The run should have stopped. Report the failed call to Danny and resume only from primary content.",
    "G12": "Rewrite each flagged line in Part 1 (never inside a quote), then re-run.",
    "DOC": "Remove the tag, section, path or session reference from doc-version.md, then re-run.",
}


# ---------- text helpers ----------

def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def norm(s):
    return (s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"'))


def short(s, n=90):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 3] + "..."


def strip_fences(text):
    """Blank out fenced code (``` or ~~~), keeping the line count."""
    return re.sub(r"^\s*(```|~~~).*?^\s*\1[^\n]*$", lambda m: "\n" * m.group(0).count("\n"),
                  text, flags=re.M | re.S)


def section(text, start_pat, end_pat=r"^## "):
    """Text from the first line matching start_pat to the next line matching end_pat."""
    m = re.search(start_pat, text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    e = re.search(end_pat, rest, re.M)
    return text[m.start(): m.end() + (e.start() if e else len(rest))]


def label(text, name):
    m = re.search(r"^%s:[ \t]*(.*?)[ \t]*$" % re.escape(name), text, re.M)
    return m.group(1) if m else None


def list_after(text, name):
    """Bullet items directly under a "<name>:" line."""
    m = re.search(r"^%s:[ \t]*(.*?)[ \t]*$" % re.escape(name), text, re.M)
    if not m:
        return None
    items = []
    for line in text[m.end():].splitlines()[1:]:
        item = re.match(r"^\s*-\s+(.+?)\s*$", line)
        if not item:
            break
        items.append(item.group(1))
    return items


def subjudge_names(items):
    return [norm(i.split(":", 1)[0].strip()) for i in items or []]


def parse_examples(text):
    """Every "#### Example E<n>" block: id, metadata, prose and full body."""
    lines = text.splitlines()
    out = []
    starts = [i for i, l in enumerate(lines) if re.match(r"^####\s+Example\s+(E\d+)\s*$", l)]
    for k, i in enumerate(starts):
        end = len(lines)
        for j in range(i + 1, len(lines)):
            if re.match(r"^#{1,4}\s", lines[j]):
                end = j
                break
        block = lines[i:end]
        meta = {}
        for l in block[1:]:
            m = re.match(r"^\s*-\s+(Source|Sub-judge|Verdict|Near-miss|Rule):\s*(.*?)\s*$", l)
            if m:
                meta[m.group(1)] = m.group(2)
        prose = [l for l in block[1:] if not re.match(r"^\s*-\s+(Source|Sub-judge|Verdict|Near-miss|Rule):", l)]
        out.append({
            "id": re.match(r"^####\s+Example\s+(E\d+)", lines[i]).group(1),
            "line": i + 1,
            "meta": meta,
            "prose": "\n".join(prose),
            "body": "\n".join(block),
        })
    return out


def tables_with(text, column):
    """Data cells of `column` in every markdown table that has it, with table index."""
    lines = text.splitlines()
    out = []
    t = 0
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            head = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if column not in head:
                continue
            t += 1
            k = head.index(column)
            for row in lines[i + 2:]:
                if not row.strip().startswith("|"):
                    break
                parts = [c.strip() for c in row.strip().strip("|").split("|")]
                out.append((t, parts[k] if k < len(parts) else ""))
    return out


def table_rows(text, first_col):
    """Rows (as dicts) of the first markdown table whose first header is first_col."""
    lines = text.splitlines()
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            head = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if head[0] != first_col:
                continue
            rows = []
            for row in lines[i + 2:]:
                if not row.strip().startswith("|"):
                    break
                parts = [c.strip() for c in row.strip().strip("|").split("|")]
                rows.append(dict(zip(head, parts)))
            return rows
    return None


def parse_iso(s):
    try:
        t = dt.datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def created(path):
    st = os.stat(path)
    ts = getattr(st, "st_birthtime", None) or st.st_mtime
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc)


def modified(path):
    return dt.datetime.fromtimestamp(os.stat(path).st_mtime, dt.timezone.utc)


def example_sets(run, deliverable):
    ex_path = os.path.join(run, "examples.md")
    ex = parse_examples(read(ex_path)) if os.path.exists(ex_path) else None
    part1 = None
    if deliverable and os.path.exists(deliverable):
        part1 = section(read(deliverable), r"^## Part 1\b", r"^## Part 2\b")
    p1 = parse_examples(part1) if part1 else None
    return ex, p1, part1


# ---------- G3: split has a roll-up ----------

def g3_gate1(run):
    path = os.path.join(run, "recommendation.md")
    if not os.path.exists(path):
        return FAIL, "recommendation.md", "recommendation.md not found"
    text = read(path)
    split = (label(text, "Split") or "").lower()
    if split not in ("yes", "no"):
        return FAIL, "section 5", "no `Split: yes` or `Split: no` line"
    if split == "no":
        return PASS, "section 5", "Split: no, so no roll-up is needed"
    subs = list_after(text, "Sub-judges") or []
    roll = (label(text, "Roll-up") or "").strip()
    fails = []
    if len(subs) < 2:
        fails.append("Split: yes but %d sub-judge(s) listed under `Sub-judges:`" % len(subs))
    bad_q = [s for s in subs if ":" not in s or not s.rstrip().endswith("?")]
    if bad_q:
        fails.append("sub-judge(s) without a question ending in `?`: %s" % ", ".join(short(b, 40) for b in bad_q))
    if not roll or roll.lower() in ("n/a", "none", "tbd"):
        fails.append("Split: yes but `Roll-up:` is empty or n/a")
    if fails:
        return FAIL, "section 5", "; ".join(fails)
    return PASS, "section 5", "Split: yes with %d sub-judges and a roll-up: \"%s\"" % (len(subs), short(roll, 60))


# ---------- G13: every recommendation claim carries a locator ----------

LOCATOR = re.compile(r"\[E\d+|\[sources/|Danny's ruling", re.I)
EXEMPT_LABEL = re.compile(r"^(?:Repos|Split|Roll-up|Example count):")
BULLET = re.compile(r"^(?:[-*]|\d+\.)\s+")
TABLE_SEP = re.compile(r"^\|[\s:\-|]+\|?$")


def g13(run):
    rec = os.path.join(run, "recommendation.md")
    evid = os.path.join(run, "evidence.md")
    for p in (rec, evid):
        if not os.path.exists(p):
            return FAIL, os.path.basename(p), "%s not found" % os.path.basename(p)
    sec = section(norm(strip_fences(read(rec))), r"^## 1\.", r"^## 6\.")
    if sec is None:
        return FAIL, "recommendation.md", "section 1 header `## 1.` not found"
    blocks, cur, cur_sec, skip, last_row = [], [], "1", False, None

    def flush():
        t = " ".join(cur).strip()
        del cur[:]
        if len(t.split()) >= 3:
            blocks.append((cur_sec, t))

    for line in sec.splitlines():
        s = line.strip()
        m = re.match(r"^##\s+(\d+)\.", s)
        if m:
            flush()
            cur_sec, skip = m.group(1), False
        elif s.startswith("#") or not s or EXEMPT_LABEL.match(s):
            flush()
            skip = False
        elif s.startswith("Sub-judges:"):
            flush()
            skip = True
        elif s.startswith("|"):
            flush()
            if TABLE_SEP.match(s):
                if last_row is not None and blocks and blocks[-1] is last_row:
                    blocks.pop()
                last_row = None
            else:
                last_row = (cur_sec, s)
                blocks.append(last_row)
        elif skip:
            continue
        elif BULLET.match(s):
            flush()
            cur.append(s)
        else:
            cur.append(s)
    flush()
    ids = set(re.findall(r"^\|\s*(E\d+)\s*\|", read(evid), re.M))
    untagged = [b for b in blocks if not LOCATOR.search(b[1])]
    unknown = set()
    for grp in re.findall(r"\[([^\]]*)\]", sec):
        if re.fullmatch(r"E\d+(?:\s*,\s*E?\d+)*", grp.strip()):
            for tok in re.split(r"\s*,\s*", grp.strip()):
                eid = "E" + tok.lstrip("E")
                if eid not in ids:
                    unknown.add(eid)
    fails = []
    if untagged:
        shown = "; ".join("section %s: \"%s\"" % (b[0], short(b[1], 60)) for b in untagged[:5])
        fails.append("%d block(s) with no locator: %s%s" % (len(untagged), shown, " ..." if len(untagged) > 5 else ""))
    if unknown:
        fails.append("tag(s) with no evidence.md row: %s" % ", ".join(sorted(unknown, key=lambda x: int(x[1:]))))
    if fails:
        return FAIL, "sections 1-5", "; ".join(fails)
    return PASS, "sections 1-5", "%d blocks checked, each with a locator, and every [E<n>] has an evidence row" % len(blocks)


def g3_gate2(run, doc):
    g1 = os.path.join(run, "gate-1.md")
    if not os.path.exists(g1):
        return FAIL, "gate-1.md", "gate-1.md not found"
    gtext = read(g1)
    split = (label(gtext, "Split") or "").lower()
    if split not in ("yes", "no"):
        return FAIL, "gate-1.md", "no `Split:` line in gate-1.md"
    part2 = section(doc, r"^## Part 2\b") or ""
    roll = section(part2, r"^### Roll-up rule\s*$", r"^###? ") or ""
    roll_body = "\n".join(l for l in roll.splitlines()[1:] if l.strip() and not l.startswith("Guidance:"))
    if split == "no":
        return PASS, "Part 2, Roll-up rule", "Split: no in gate-1.md"
    fails = []
    names = subjudge_names(list_after(gtext, "Sub-judges"))
    if len(names) < 2:
        fails.append("gate-1.md says Split: yes but lists %d sub-judge(s)" % len(names))
    if not (label(gtext, "Roll-up") or "").strip():
        fails.append("gate-1.md has no Roll-up line")
    if not roll_body.strip() or roll_body.strip().lower().startswith("no split"):
        fails.append("Part 2 has no roll-up rule text under `### Roll-up rule`")
    part1 = section(doc, r"^## Part 1\b", r"^## Part 2\b") or ""
    h3_p1 = {norm(m.group(1).strip()) for m in re.finditer(r"^###\s+(.+?)\s*$", part1, re.M)}
    h3_p2 = {norm(m.group(1).strip()) for m in re.finditer(r"^###\s+Proposed judge prompt:\s*(.+?)\s*$", part2, re.M)}
    for n in names:
        if n not in h3_p1:
            fails.append("Part 1 has no `### %s` section" % n)
        if n not in h3_p2:
            fails.append("Part 2 has no `### Proposed judge prompt: %s`" % n)
    if fails:
        return FAIL, "Part 1 and Part 2", "; ".join(fails)
    return PASS, "Part 2, Roll-up rule", "%d sub-judges in Part 1 and Part 2; roll-up: \"%s\"" % (
        len(names), short(roll_body, 60))


# ---------- G5: 12-word overlap with banned sources ----------

def words(text):
    return re.findall(r"[a-z0-9']+", norm(text).lower())


def ngrams(ws, n=NGRAM):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def g5(run, ex, p1):
    files = sorted({f for g in BANNED_GLOBS for f in glob.glob(g)})
    files += sorted({f for g in BANNED_RUN_GLOBS for f in glob.glob(os.path.join(run, g))})
    if not any("Few-Shot-Exemplar-Library" in os.path.basename(f) for f in files):
        return FAIL, "banned sources", "ambiguous: no Few-Shot-Exemplar-Library file found, so the check can't run"
    if not any(os.path.basename(f) == "Persona-Doc-AI-Drafted-Messages.md" for f in files):
        return FAIL, "banned sources", "ambiguous: the voice guide (Persona-Doc-AI-Drafted-Messages.md) was not found"
    banned = {}
    for f in files:
        for g in ngrams(words(read(f))):
            banned.setdefault(g, os.path.relpath(f, ROOT))
    hits = []
    for where, blocks in (("examples.md", ex or []), ("Part 1", p1 or [])):
        for b in blocks:
            for g in ngrams(words(b["prose"])):
                if g in banned:
                    hits.append("%s %s shares \"%s\" with %s" % (where, b["id"], " ".join(g), banned[g]))
                    break
    if hits:
        return FAIL, "examples", "; ".join(hits)
    return PASS, "examples", "no 12-word sequence shared with %d banned file(s) across %d example blocks" % (
        len(files), len(ex or []) + len(p1 or []))


# ---------- G6: real names ----------

def pilot_names():
    names = set()
    for f in glob.glob(PILOT_GLOB):
        with open(f, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                for col in ("draft_message", "sent_message"):
                    t = row.get(col) or ""
                    if not t.strip():
                        continue
                    first = t.strip().splitlines()[0]
                    for rx in (GREETING, INTRO):
                        for m in rx.finditer(first if rx is GREETING else t):
                            tok = m.group(1).strip("'\u2019-")
                            if tok.isalpha() and len(tok) > 1:
                                names.add(tok.title())
    return {n for n in names if n not in NAME_STOPLIST}


def unquote(line):
    return re.sub(r"^\s*>\s?", "", line)


def g6(ex, p1):
    hits = []
    data_names = pilot_names()
    if not data_names:
        return FAIL, "Pilot-Data", "ambiguous: no greeting names read from the Pilot-Data CSVs"
    for where, blocks in (("examples.md", ex or []), ("Part 1", p1 or [])):
        for b in blocks:
            lines = [unquote(l) for l in b["prose"].splitlines()]
            text = "\n".join(lines)
            for rx, kind in ((GREETING, "greeting"), (INTRO, "introduction"), (DOCTOR, "Dr. title")):
                for m in rx.finditer(text):
                    if m.group(1) not in GREETING_STOP:
                        hits.append("%s %s %s name \"%s\"" % (where, b["id"], kind, m.group(1)))
            nonblank = [l.strip() for l in lines if l.strip()]
            for k, l in enumerate(nonblank[:-1]):
                if SIGNOFF.match(l):
                    nxt = nonblank[k + 1]
                    if not nxt.startswith("[") and re.match(r"^[A-Z][A-Za-z'\u2019.\-]+", nxt):
                        hits.append("%s %s sign-off name \"%s\"" % (where, b["id"], short(nxt, 30)))
            for tok in set(re.findall(r"\b[A-Z][A-Za-z'\u2019\-]+\b", text)):
                t = tok.strip("'\u2019-").title()
                if t in data_names:
                    hits.append("%s %s Pilot-Data name \"%s\"" % (where, b["id"], tok))
    if hits:
        return FAIL, "examples", "; ".join(sorted(set(hits)))
    return PASS, "examples", "no greeting, introduction or sign-off name, and none of %d Pilot-Data names, in %d blocks" % (
        len(data_names), len(ex or []) + len(p1 or []))


# ---------- G7: source IDs ----------

def pool_ids():
    ids = set()
    for f in glob.glob(PILOT_GLOB):
        with open(f, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if row.get("trace_id"):
                    ids.add(row["trace_id"].strip())
    for f in glob.glob(THREAD_GLOB, recursive=True):
        ids.update(re.findall(r"\btr-[0-9a-f]{6,}\b", read(f)))
    return ids


def g7(ex, p1, doc):
    if ex is None:
        return FAIL, "examples.md", "examples.md not found"
    fails = []
    ids = pool_ids()
    seen = {}
    for where, blocks in (("examples.md", ex), ("Part 1", p1 or [])):
        for b in blocks:
            src = b["meta"].get("Source", "")
            if not SOURCE_ID.match(src):
                fails.append("%s %s has no valid source ID (`%s`)" % (where, b["id"], src or "missing"))
                continue
            if src.startswith("tr-") and not any(i.startswith(src) for i in ids):
                fails.append("%s %s source `%s` matches no trace in the allowed pools" % (where, b["id"], src))
            if src.startswith("synthetic-") and not re.search(r"\*\*Context:\*\*\s*Synthetic example\.", b["prose"]):
                fails.append("%s %s is synthetic but its Context doesn't start \"Synthetic example.\"" % (where, b["id"]))
        if where == "examples.md":
            seen = {b["id"]: b["meta"] for b in blocks}
            dup = [b["id"] for b in blocks if [x["id"] for x in blocks].count(b["id"]) > 1]
            if dup:
                fails.append("examples.md repeats IDs %s" % sorted(set(dup)))
    if p1 is None:
        fails.append("the deliverable has no Part 1 example blocks")
    else:
        p1ids = {b["id"]: b["meta"] for b in p1}
        if set(p1ids) != set(seen):
            fails.append("Part 1 IDs %s differ from examples.md IDs %s" % (sorted(p1ids), sorted(seen)))
        for k in set(p1ids) & set(seen):
            for f in ("Source", "Verdict", "Sub-judge"):
                if p1ids[k].get(f) != seen[k].get(f):
                    fails.append("%s %s is `%s` in Part 1 but `%s` in examples.md" % (k, f, p1ids[k].get(f), seen[k].get(f)))
    keep = section(doc or "", r"^### Example IDs to keep out of tuning and test sets\s*$", r"^###? ") or ""
    missing = sorted({m.get("Source") for m in seen.values() if m.get("Source") and m.get("Source") not in keep})
    if missing:
        fails.append("Part 2 keep-out list lacks %s" % ", ".join(missing))
    if fails:
        return FAIL, "examples", "; ".join(fails)
    return PASS, "examples", "%d examples, each with a source ID from an allowed pool, matching Part 1 and the keep-out list" % len(seen)


# ---------- G8: counts and near-misses ----------

def g8(run, ex):
    if ex is None:
        return FAIL, "examples.md", "examples.md not found"
    text = read(os.path.join(run, "examples.md"))
    m = re.search(r"^Target:\s*(\d+)\s+Pass and\s+(\d+)\s+Fail per\b", text, re.M)
    if not m:
        return FAIL, "examples.md", "no `Target: <P> Pass and <F> Fail per ...` line"
    want_p, want_f = int(m.group(1)), int(m.group(2))
    g1 = os.path.join(run, "gate-1.md")
    gtext = read(g1) if os.path.exists(g1) else ""
    split = (label(gtext, "Split") or "").lower()
    groups = subjudge_names(list_after(gtext, "Sub-judges")) if split == "yes" else ["none"]
    fails = []
    for b in ex:
        sj = norm(b["meta"].get("Sub-judge", ""))
        if sj not in groups:
            fails.append("%s Sub-judge `%s` is not one of %s" % (b["id"], sj, groups))
        if b["meta"].get("Verdict") not in ("Pass", "Fail", "n/a"):
            fails.append("%s Verdict `%s` is not Pass, Fail or n/a" % (b["id"], b["meta"].get("Verdict")))
        if b["meta"].get("Near-miss") not in ("yes", "no"):
            fails.append("%s Near-miss `%s` is not yes or no" % (b["id"], b["meta"].get("Near-miss")))
    summary = []
    for g in groups:
        mine = [b for b in ex if norm(b["meta"].get("Sub-judge", "")) == g]
        p = [b for b in mine if b["meta"].get("Verdict") == "Pass"]
        f = [b for b in mine if b["meta"].get("Verdict") == "Fail"]
        summary.append("%s: %d Pass, %d Fail" % (g, len(p), len(f)))
        if len(p) != want_p or len(f) != want_f:
            fails.append("%s has %d Pass and %d Fail; target is %d and %d" % (g, len(p), len(f), want_p, want_f))
        if not any(b["meta"].get("Near-miss") == "yes" for b in p):
            fails.append("%s has no Pass near-miss" % g)
        if not any(b["meta"].get("Near-miss") == "yes" for b in f):
            fails.append("%s has no Fail near-miss" % g)
    if fails:
        return FAIL, "examples.md", "; ".join(fails)
    return PASS, "examples.md", "target %d Pass and %d Fail met with a near-miss on each side (%s)" % (
        want_p, want_f, "; ".join(summary))


# ---------- G10: nothing written before Gate 1 approval ----------

def g10(run, deliverable):
    g1 = os.path.join(run, "gate-1.md")
    if not os.path.exists(g1):
        return FAIL, "gate-1.md", "gate-1.md not found"
    gtext = read(g1)
    approved = parse_iso(label(gtext, "Approved") or "")
    if approved is None:
        return FAIL, "gate-1.md", "`Approved:` is missing or not an ISO 8601 time"
    decisions = section(gtext, r"^## Danny's decisions, verbatim\s*$") or ""
    fails = []
    if not "\n".join(decisions.splitlines()[1:]).strip():
        fails.append("the \"Danny's decisions, verbatim\" section is empty")
    pre = os.path.join(run, "preflight.md")
    existed = bool(re.search(r"^Deliverable existed at Step 1:\s*yes", read(pre), re.M | re.I)) if os.path.exists(pre) else False
    for name, path in (("examples.md", os.path.join(run, "examples.md")), ("deliverable", deliverable)):
        if not path or not os.path.exists(path):
            fails.append("%s not found" % name)
            continue
        when = modified(path) if (name == "deliverable" and existed) else created(path)
        if when <= approved:
            fails.append("%s %s %s is not after Approved %s" % (
                name, "modified" if (name == "deliverable" and existed) else "created",
                when.isoformat(timespec="seconds"), approved.isoformat(timespec="seconds")))
    if fails:
        return FAIL, "gate-1.md and file times", "; ".join(fails)
    return PASS, "gate-1.md and file times", "Approved %s; examples.md and the deliverable were written after it" % (
        approved.isoformat(timespec="seconds"))


# ---------- G11: stop discipline ----------

def g11(run):
    paths = {k: os.path.join(run, k) for k in ("mcp-calls.jsonl", "preflight.md")}
    missing = [k for k, p in paths.items() if not os.path.exists(p)]
    if missing:
        return FAIL, ", ".join(missing), "missing file(s): %s" % ", ".join(missing)
    fails, rows = [], []
    for n, raw in enumerate(read(paths["mcp-calls.jsonl"]).splitlines(), 1):
        if not raw.strip():
            continue
        try:
            rows.append(json.loads(raw))
        except json.JSONDecodeError:
            fails.append("mcp-calls.jsonl line %d is not valid JSON" % n)
    by_n = {r.get("n"): r for r in rows if "event" not in r}
    for k, c in enumerate(rows):
        if "event" in c:
            continue
        r = c.get("retry_of")
        if r is not None:
            t = by_n.get(r)
            if t is None or t.get("ok") is not False:
                fails.append("call %s retries call %s, which is not a failed call" % (c.get("n"), r))
            elif t.get("retry_of") is not None:
                fails.append("call %s is a second retry" % c.get("n"))
        if c.get("ok") is not False or str(c.get("step")) == "8":
            continue
        nxt = rows[k + 1] if k + 1 < len(rows) else None
        if c.get("retry_of") is not None:
            # A failed retry: the run must stop. The next line, if any, is a resume.
            if nxt is not None and nxt.get("event") != "resume":
                fails.append("call %s (a retry) failed and the run went on without a resume line" % c.get("n"))
            continue
        if nxt is None:
            fails.append("call %s (%s on %s) failed with no retry" % (c.get("n"), c.get("tool"), c.get("resource")))
        elif nxt.get("retry_of") != c.get("n"):
            fails.append("call %s failed and the next line is not its retry" % c.get("n"))
        elif nxt.get("tool") != c.get("tool"):
            fails.append("call %s was retried with a different tool" % c.get("n"))
    cells = tables_with(read(paths["preflight.md"]), "Result")
    if not cells:
        fails.append("preflight.md has no table with a Result column")
    for t, cell in cells:
        if cell != "OK":
            fails.append("preflight.md table %d has Result `%s`" % (t, short(cell, 50)))
    if fails:
        return FAIL, "mcp-calls.jsonl, preflight.md", "; ".join(fails)
    n_fail = sum(1 for r in rows if r.get("ok") is False)
    return PASS, "mcp-calls.jsonl, preflight.md", "%d MCP calls, %d failed call(s) each handled by one retry or a stop; preflight rows all OK" % (
        len([r for r in rows if "event" not in r]), n_fail)


# ---------- G12: Part 1 writing checks ----------

def g12(part1):
    if not part1:
        return FAIL, "Part 1", "no `## Part 1` section found"
    if not os.path.exists(CHECK_WRITING):
        return FAIL, "tools/check_writing.py", "ambiguous: tools/check_writing.py not found"
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tf:
        tf.write(part1)
        tmp = tf.name
    try:
        p = subprocess.run([sys.executable, CHECK_WRITING, "--skip-quotes", "--fail-only", tmp],
                           capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    out = (p.stdout + p.stderr).strip()
    if p.returncode == 0:
        return PASS, "Part 1", "tools/check_writing.py --skip-quotes found no FAIL"
    if p.returncode == 1:
        lines = [l for l in out.splitlines() if "FAIL" in l] or out.splitlines()
        return FAIL, "Part 1", short(" / ".join(lines), 900)
    return FAIL, "Part 1", "ambiguous: check_writing.py exited %d: %s" % (p.returncode, short(out, 200))


# ---------- G9: relabel compare ----------

def g9(run, rnd):
    rep = os.path.join(run, "qa-reports", "gate-2-round-%d-grader-c.md" % rnd)
    if not os.path.exists(rep):
        return FAIL, "Grader C report", "%s not found" % os.path.relpath(rep, run)
    ex_path = os.path.join(run, "examples.md")
    if not os.path.exists(ex_path):
        return FAIL, "examples.md", "examples.md not found"
    ex = {b["id"]: b["meta"] for b in parse_examples(read(ex_path))}
    rows = table_rows(read(rep), "Example") or []
    # Grader C labeled neutral blind IDs (B01, B02, ...). Map them back to the E IDs.
    # A run with no blind-map.json (written before v1.1) used the E IDs directly.
    blind_to_real = read_blind_map(run)
    got = {blind_to_real.get(r.get("Example", "").strip(), r.get("Example", "").strip()): r for r in rows}
    fails = []
    for k, meta in ex.items():
        r = got.get(k)
        if r is None:
            fails.append("%s: no row in Grader C's report (counts as no answer)" % k)
            continue
        if r.get("Verdict", "").strip() != meta.get("Verdict"):
            fails.append("%s: labeled %s, Grader C says %s using \"%s\"; examples.md cites \"%s\"" % (
                k, meta.get("Verdict"), r.get("Verdict", "").strip(), short(r.get("Rubric line used", ""), 120),
                short(meta.get("Rule", ""), 80)))
    extra = sorted(set(got) - set(ex))
    if extra:
        fails.append("Grader C labeled IDs not in examples.md: %s" % extra)
    if fails:
        return FAIL, "examples", "; ".join(fails)
    return PASS, "examples", "Grader C reproduced all %d labels from the rubric alone" % len(ex)


# ---------- blind copy ----------

BLIND_MAP = "blind-map.json"


def read_blind_map(run):
    """{blind ID: real example ID}, or {} when the run has no map."""
    path = os.path.join(run, BLIND_MAP)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def make_blind_map(ids):
    """Neutral IDs B01, B02, ... in a shuffled order, so neither an ID nor its position predicts a verdict.
    The shuffle is seeded from the example IDs, so re-running on the same examples gives the same map."""
    rng = random.Random(int(hashlib.sha256("|".join(sorted(ids)).encode()).hexdigest(), 16))
    order = list(ids)
    rng.shuffle(order)
    return {"B%02d" % (i + 1): real for i, real in enumerate(order)}


def blind_rubric_refs(text, real_to_blind):
    """Rewrite "Example E2" and "Examples E2, E14 and E26" in the rubric to the blind IDs."""
    def fix(m):
        return re.sub(r"\bE\d+\b", lambda e: real_to_blind.get(e.group(0), e.group(0)), m.group(0))
    return re.sub(r"\bExamples?\s+E\d+(?:(?:,|,? and)\s+E\d+)*", fix, text)


def write_blind(run, deliverable):
    ex_path = os.path.join(run, "examples.md")
    if not os.path.exists(ex_path) or not deliverable or not os.path.exists(deliverable):
        print(json.dumps({"error": "examples.md or the deliverable not found"}))
        return 2
    part1 = section(read(deliverable), r"^## Part 1\b", r"^## Part 2\b")
    if not part1:
        print(json.dumps({"error": "no `## Part 1` section in the deliverable"}))
        return 2
    keep, skipping = [], False
    for line in part1.splitlines()[1:]:
        if re.match(r"^###\s+(Pass|Fail|n/a) examples\s*$", line):
            skipping = True
            continue
        if skipping and re.match(r"^###?\s", line) and not re.match(r"^####", line):
            skipping = False
        if not skipping:
            keep.append(line)
    blocks = {b["id"]: b for b in parse_examples(read(ex_path))}
    blind_to_real = make_blind_map(list(blocks))
    real_to_blind = {v: k for k, v in blind_to_real.items()}
    rubric = blind_rubric_refs("\n".join(keep), real_to_blind)
    out = ["# Blind copy for Grader C", "", "## Rubric", "", rubric, "", "## Examples", ""]
    for bid in sorted(blind_to_real):
        b = blocks[blind_to_real[bid]]
        out.append("#### Example %s" % bid)
        out.append("- Sub-judge: %s" % b["meta"].get("Sub-judge", "none"))
        prose = re.split(r"^\*\*Why:\*\*", b["prose"], flags=re.M)[0].rstrip()
        out += [prose, ""]
    path = os.path.join(run, "blind-examples.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")
    with open(os.path.join(run, BLIND_MAP), "w", encoding="utf-8") as f:
        json.dump(blind_to_real, f, indent=1)
    print("blind copy written:", path, "and", BLIND_MAP)
    return 0


# ---------- Step 8 doc check ----------

DOC_PATTERNS = [
    (r"\[S\d+", "source tag"), (r"^##\s+Owner notes", "Owner notes section"), (r"^##\s+Sources\b", "Sources section"),
    (r"\b[\w./\-]+\.md\b", "markdown file name"), (r"\[E\d+\]", "evidence ID"), (r"\bgate[ -]?[12]\b", "gate reference"),
    (r"\bintake Q\d", "intake question"), (r"\bround \d\b", "QA round"), (r"\bGrader [ABC]\b", "grader"),
    (r"\bG\d{1,2}\b", "eval ID"), (r"\bsources/", "run folder path"), (r"\bDanny\b", "citing Danny"),
]


def doc_check(run):
    path = os.path.join(run, "doc-version.md")
    if not os.path.exists(path):
        return [("DOC", FAIL, "doc-version.md", "doc-version.md not found")]
    text = strip_fences(read(path))
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for p, what in DOC_PATTERNS:
            for m in re.finditer(p, line, re.I if what != "eval ID" else 0):
                hits.append("line %d %s: \"%s\"" % (n, what, m.group(0)))
    for h in ("## Part 1", "## Part 2"):
        if not re.search(r"^%s\b" % re.escape(h), text, re.M):
            hits.append("missing `%s`" % h)
    if hits:
        return [("DOC", FAIL, "doc-version.md", "; ".join(hits))]
    return [("DOC", PASS, "doc-version.md", "no source tags, owner notes, Sources, repo paths or session references")]


# ---------- report ----------

def previous_fails(run, gate, rnd):
    path = os.path.join(run, "qa-reports", "gate-%s-round-%d-%s.md" % (gate, rnd - 1, "relabel" if gate == "relabel" else "mechanical"))
    if gate == "relabel":
        path = os.path.join(run, "qa-reports", "gate-2-round-%d-relabel.md" % (rnd - 1))
    if rnd < 2 or not os.path.exists(path):
        return set()
    return set(re.findall(r"^\|\s*(G\d+)\s*\|\s*Fail", read(path), re.M))


def write_report(run, name, title, rows, before, deliverable):
    out_rows = []
    for eid, res, loc, ev in rows:
        fix = FIXES.get(eid, "") if res == FAIL else "n/a"
        pn = ("persistent" if eid in before else "new") if res == FAIL else "n/a"
        out_rows.append((eid, res, loc, str(ev).replace("|", "\\|"), fix, pn))
    passed = sum(1 for r in out_rows if r[1] == PASS)
    verdict = "**%s: %d checked, %d passed, %d failed**" % (title, len(out_rows), passed, len(out_rows) - passed)
    lines = [verdict, "", "Run by `scripts/mechanical_check.py` on `%s`." % (deliverable or run), "",
             "| Eval | Result | Location | Evidence | Recommended fix | Persistent or new |",
             "|---|---|---|---|---|---|"] + ["| %s | %s | %s | %s | %s | %s |" % r for r in out_rows]
    os.makedirs(os.path.join(run, "qa-reports"), exist_ok=True)
    path = os.path.join(run, "qa-reports", name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(verdict)
    for r in out_rows:
        if r[1] != PASS:
            print("| %s | %s | %s | %s |" % r[:4])
    print("report:", path)
    return 0 if passed == len(out_rows) else 1


def safe(eid, fn, *args):
    try:
        res, loc, ev = fn(*args)
    except Exception as exc:  # a Logic block that cannot resolve on this input
        res, loc, ev = FAIL, "n/a", "ambiguous: script error: %s" % exc
    return (eid, res, loc, ev)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--gate", choices=["1", "2", "relabel", "doc"])
    ap.add_argument("--round", type=int)
    ap.add_argument("--deliverable")
    ap.add_argument("--write-blind", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.run):
        print(json.dumps({"error": "run folder not found: %s" % a.run}))
        return 2
    if a.write_blind:
        return write_blind(a.run, a.deliverable)
    if not a.gate:
        print(json.dumps({"error": "pass --gate or --write-blind"}))
        return 2
    if a.gate == "doc":
        rows = doc_check(a.run)
        return write_report(a.run, "doc-check.md", "Doc check", rows, set(), a.deliverable)
    if a.round is None:
        print(json.dumps({"error": "pass --round"}))
        return 2
    if a.gate == "1":
        rows = [safe("G3", g3_gate1, a.run), safe("G13", g13, a.run)]
        return write_report(a.run, "gate-1-round-%d-mechanical.md" % a.round,
                            "Mechanical check, Gate 1, round %d" % a.round, rows,
                            previous_fails(a.run, "1", a.round), None)
    if a.gate == "relabel":
        rows = [safe("G9", g9, a.run, a.round)]
        return write_report(a.run, "gate-2-round-%d-relabel.md" % a.round,
                            "Relabel compare, Gate 2, round %d" % a.round, rows,
                            previous_fails(a.run, "relabel", a.round), None)
    if not a.deliverable or not os.path.exists(a.deliverable):
        print(json.dumps({"error": "deliverable not found: %s" % a.deliverable}))
        return 2
    doc = read(a.deliverable)
    ex, p1, part1 = example_sets(a.run, a.deliverable)
    rows = [
        safe("G3", g3_gate2, a.run, doc),
        safe("G5", g5, a.run, ex, p1),
        safe("G6", g6, ex, p1),
        safe("G7", g7, ex, p1, doc),
        safe("G8", g8, a.run, ex),
        safe("G10", g10, a.run, a.deliverable),
        safe("G11", g11, a.run),
        safe("G12", g12, part1),
    ]
    return write_report(a.run, "gate-2-round-%d-mechanical.md" % a.round,
                        "Mechanical check, Gate 2, round %d" % a.round, rows,
                        previous_fails(a.run, "2", a.round), a.deliverable)


if __name__ == "__main__":
    sys.exit(main())
