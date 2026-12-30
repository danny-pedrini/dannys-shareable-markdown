#!/usr/bin/env python3
"""Completeness audit and merge for reader jobs (references/reader-jobs.md). Prints counts only, never text or IDs.

  python3 reader_job.py audit <job-folder> --pass p1 [--pass p2]
  python3 reader_job.py merge <job-folder> --pass p1 [--pass p2]
  python3 reader_job.py audit --sources <run>/fm/counts.csv

audit    For each pass: every ID in ids.txt has exactly one output row, no output ID is unknown, no row is a failed read,
         every quote or citation appears in its input record, and no row flags possible_name_leak. Reads out_<pass>/
         labels.jsonl (LiteLLM path: the last line per ID wins, as the runner appends retries) or out_<pass>/batch_*.jsonl
         (Claude Code path: a duplicate ID is an error). Writes <job>/audit.json. Exits 1 on any gap.
merge    Runs only after a clean audit that is newer than every output file. Writes <job>/merged.jsonl with one row per
         input ID: {"id": ..., "<pass>": <reader row>, ...}. Stops at the first missing ID and never creates a row for an
         input with no reader output.
--sources Checks that every count row feeding sizing has source "relabel" or "rule" (eval E8).
"""
import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path


def norm(s):
    s = s.lower().replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = re.sub(r"[\"']", "", s)
    return re.sub(r"\s+", " ", s).strip()


def records(job):
    recs = {}
    for path in sorted((job / "inputs").glob("batch_*.md")):
        for chunk in re.split(r"(?m)^(?=## ID )", path.read_text(encoding="utf-8")):
            m = re.match(r"## ID (\S+) ", chunk)
            if m:
                recs[m.group(1)] = norm(chunk)
    return recs


def read_pass(job, p):
    """Return (rows by id, duplicate count, bad line count, newest mtime)."""
    d = job / ("out_%s" % p)
    if not d.is_dir():
        return None, 0, 0, 0.0
    rows, dup, bad, newest = {}, 0, 0, 0.0
    single = d / "labels.jsonl"
    files = [single] if single.exists() else sorted(d.glob("batch_*.jsonl"))
    for f in files:
        newest = max(newest, f.stat().st_mtime)
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                o = json.loads(line)
                i = o["id"]
            except (json.JSONDecodeError, KeyError, TypeError):
                bad += 1
                continue
            if i in rows and not single.exists():
                dup += 1
            rows[i] = o
    return rows, dup, bad, newest


def quotes(o):
    out = []
    for k in ("quote", "citation"):
        if isinstance(o.get(k), str):
            out.append(o[k])
    for c in o.get("changes", []) if isinstance(o.get("changes"), list) else []:
        if isinstance(c, dict):
            for k in ("quote", "citation"):
                if isinstance(c.get(k), str):
                    out.append(c[k])
    return [q for q in out if q.strip()]


def leak(o):
    if o.get("possible_name_leak") is True:
        return True
    return any(isinstance(c, dict) and c.get("possible_name_leak") is True for c in (o.get("changes") or []))


def cmd_audit(job, passes):
    ids = [l.strip() for l in (job / "ids.txt").read_text().splitlines() if l.strip()]
    recs = records(job)
    known = set(ids)
    report = {"job": str(job), "time": time.time(), "inputs": len(ids), "inputs_without_record": len(known - set(recs)),
              "passes": {}, "ok": True, "newest_output": 0.0}
    if report["inputs_without_record"]:
        report["ok"] = False
    for p in passes:
        rows, dup, bad, newest = read_pass(job, p)
        if rows is None:
            report["passes"][p] = {"ok": False, "error": "no out_%s folder" % p}
            report["ok"] = False
            continue
        report["newest_output"] = max(report["newest_output"], newest)
        failed = sum(1 for i in known if i in rows and rows[i].get("_failed"))
        missing = sum(1 for i in known if i not in rows)
        unknown = sum(1 for i in rows if i not in known)
        qmiss = 0
        qtotal = 0
        for i, o in rows.items():
            rec = recs.get(i, "")
            for q in quotes(o):
                for seg in re.split(r"\.\.\.|\u2026", q):
                    seg = norm(seg)
                    if len(seg) < 3:
                        continue
                    qtotal += 1
                    if seg not in rec:
                        qmiss += 1
        leaks = sum(1 for o in rows.values() if leak(o))
        ok = not (missing or failed or unknown or dup or bad or qmiss or leaks)
        report["passes"][p] = dict(outputs=len(rows), missing=missing, failed=failed, unknown=unknown, duplicates=dup,
                                   bad_lines=bad, quotes_checked=qtotal, quote_misses=qmiss, name_leak_flags=leaks, ok=ok)
        report["ok"] = report["ok"] and ok
    (job / "audit.json").write_text(json.dumps(report, indent=1))
    print("audit %s: %d inputs" % ("clean" if report["ok"] else "FAILED", len(ids)))
    for p, r in report["passes"].items():
        print("  %s: %s" % (p, ", ".join("%s %s" % (k, v) for k, v in r.items())))
    if report["inputs_without_record"]:
        print("  %d IDs in ids.txt have no input record" % report["inputs_without_record"])
    sys.exit(0 if report["ok"] else 1)


def cmd_merge(job, passes):
    ap = job / "audit.json"
    if not ap.exists():
        sys.exit("Stopped. No audit.json. Run the audit first.")
    audit = json.loads(ap.read_text())
    if not audit.get("ok") or any(p not in audit.get("passes", {}) for p in passes):
        sys.exit("Stopped. The audit is not clean for every pass named.")
    data = {}
    for p in passes:
        rows, _, _, newest = read_pass(job, p)
        if rows is None or newest > audit["time"]:
            sys.exit("Stopped. Output for pass %s changed after the audit. Rerun the audit." % p)
        data[p] = rows
    ids = [l.strip() for l in (job / "ids.txt").read_text().splitlines() if l.strip()]
    out = []
    for n, i in enumerate(ids, 1):
        row = {"id": i}
        for p in passes:
            o = data[p].get(i)
            if o is None or o.get("_failed"):
                sys.exit("Stopped at the first missing ID (input %d of %d, pass %s). Nothing was written." % (n, len(ids), p))
            row[p] = o
        out.append(row)
    with open(job / "merged.jsonl", "w", encoding="utf-8") as fh:
        for row in out:
            fh.write(json.dumps(row) + "\n")
    print("merged %d inputs across %d passes" % (len(out), len(passes)))


def cmd_sources(path):
    path = Path(path)
    if not path.exists():
        sys.exit("Stopped. Missing %s" % path)
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or "source" not in rows[0]:
        sys.exit("FAIL E8: %s has no source column or no rows" % path)
    bad = [r.get("key", "?") for r in rows if r["source"] not in ("relabel", "rule")]
    if bad:
        print("FAIL E8: %d count rows have a source other than relabel or rule: %s" % (len(bad), ", ".join(bad)))
        sys.exit(1)
    print("PASS E8: all %d count rows come from relabel or rule" % len(rows))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["audit", "merge"])
    ap.add_argument("job", nargs="?")
    ap.add_argument("--pass", dest="passes", action="append", default=[])
    ap.add_argument("--sources")
    a = ap.parse_args()
    if a.sources:
        cmd_sources(a.sources)
        return
    if not a.job or not a.passes:
        sys.exit("Give a job folder and at least one --pass.")
    job = Path(a.job)
    if not (job / "ids.txt").exists():
        sys.exit("Stopped. %s has no ids.txt" % job)
    (cmd_audit if a.cmd == "audit" else cmd_merge)(job, a.passes)


if __name__ == "__main__":
    main()
