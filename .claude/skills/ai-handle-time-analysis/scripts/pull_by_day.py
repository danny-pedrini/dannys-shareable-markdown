#!/usr/bin/env python3
"""Pull rows by ID list, one query per day, with the local BigQuery client. Runs in Danny's terminal (it needs his
Google credentials; never run it in the Claude Code sandbox). Prints counts only, never row content.

  python3 pull_by_day.py --sql <template.sql> --ids <day_ids.csv> --out <run>/data/traces/<name> [--dry-run]
                         [--project <billing project>] [--allow-missing]

<template.sql> is a saved query from <run>/sql/. It must filter the partition column to one day with {day} and take
the ID list as the array parameter @ids, for example:
    SELECT trace_id, span_name, landed_at
    FROM `hims-prod-genai.otel_traces.traces_clinician_support_spans`
    WHERE DATE(landed_at) = '{day}' AND LOWER(REPLACE(trace_id, 'tr-', '')) IN UNNEST(@ids)
<day_ids.csv> has columns day (YYYY-MM-DD, the real landing day from the metadata pass) and id.
Each day's rows go to <out>/<day>.jsonl. <out>/pull_summary.csv records day, ids, rows and ids found, where
"ids found" counts IDs that appear in the first column of the result. Any day with fewer IDs found than asked
exits 1, unless --allow-missing is given and the reason goes in STATUS.md.
--dry-run prints the bytes each day's query would scan and writes nothing.
"""
import argparse
import csv
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sql", required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--project")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--allow-missing", action="store_true")
    a = ap.parse_args()
    try:
        from google.cloud import bigquery
    except ImportError:
        sys.exit("Install the client first: pip install google-cloud-bigquery")
    template = Path(a.sql).read_text()
    if "{day}" not in template or "@ids" not in template:
        sys.exit("The query must use {day} and @ids.")
    by_day = defaultdict(list)
    with open(a.ids, newline="") as fh:
        for r in csv.DictReader(fh):
            by_day[r["day"]].append(r["id"].strip().lower())
    client = bigquery.Client(project=a.project) if a.project else bigquery.Client()
    out = Path(a.out)
    if not a.dry_run:
        out.mkdir(parents=True, exist_ok=True)
    summary, short = [], 0
    for day in sorted(by_day):
        ids = sorted(set(by_day[day]))
        cfg = bigquery.QueryJobConfig(query_parameters=[bigquery.ArrayQueryParameter("ids", "STRING", ids)],
                                      dry_run=a.dry_run, use_query_cache=not a.dry_run)
        try:
            job = client.query(template.replace("{day}", day), job_config=cfg)
        except Exception as e:  # noqa: BLE001 - report any client error and stop
            sys.exit("Stopped on %s: %s" % (day, e))
        if a.dry_run:
            print("%s: %d ids, %.2f GB would be scanned" % (day, len(ids), (job.total_bytes_processed or 0) / 1e9))
            continue
        rows, found = 0, set()
        with open(out / ("%s.jsonl" % day), "w", encoding="utf-8") as fh:
            for row in job.result():
                d = dict(row.items())
                first = str(next(iter(d.values()), "")).lower().replace("tr-", "")
                if first in ids:
                    found.add(first)
                fh.write(json.dumps(d, default=lambda v: v.isoformat() if isinstance(v, (dt.date, dt.datetime)) else str(v)) + "\n")
                rows += 1
        summary.append(dict(day=day, ids=len(ids), rows=rows, ids_found=len(found)))
        short += len(found) < len(ids)
        print("%s: %d ids asked, %d found, %d rows" % (day, len(ids), len(found), rows))
    if a.dry_run:
        return
    with open(out / "pull_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["day", "ids", "rows", "ids_found"])
        w.writeheader()
        w.writerows(summary)
    if short and not a.allow_missing:
        sys.exit("%d days returned fewer IDs than asked. See pull_summary.csv." % short)
    print("done: %d days" % len(summary))


if __name__ == "__main__":
    main()
