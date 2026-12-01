#!/opt/homebrew/bin/python3
"""Context-pull report for Claude Code transcripts.

Measures what enters context, not dollars: how long parent sessions run,
how much subagents re-read the same file, and how much Jira data comes back
without a field filter. Read-only. Transcripts are
~/.claude/projects/<workspace>/*.jsonl plus subagents/*.jsonl, which Claude
Code deletes after cleanupPeriodDays (30 by default). Run this before that
window closes and save the result with --write.

Usage:
  python3 context-pull-report.py --since 2026-11-01            # print
  python3 context-pull-report.py --since 2026-11-01 --write NAME  # also save context-baseline-NAME.json
"""
import argparse
import collections
import glob
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path.home() / ".claude/projects/-Users-dpedrini-Projects-dannys-pm-workspace-care"
HERE = Path(__file__).resolve().parent
TZ = ZoneInfo("America/New_York")
BUCKETS = [(0, 100e3, "<100k"), (100e3, 200e3, "100-200k"), (200e3, 300e3, "200-300k"),
           (300e3, 500e3, "300-500k"), (500e3, 1e12, ">500k")]
JIRA_TOOLS = ("getJiraIssue",)


def ctx_of(usage):
    return (usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
            + usage.get("cache_read_input_tokens", 0))


def transcripts(since_ts):
    for path in glob.glob(str(ROOT / "**/*.jsonl"), recursive=True):
        if os.path.getmtime(path) >= since_ts:
            yield path, "/subagents/" in path


def context_buckets(since_ts):
    out = {}
    seen = set()
    for want_sub in (False, True):
        tokens, reqs, peaks, firsts = collections.Counter(), collections.Counter(), [], []
        above = {c: 0 for c in (200e3, 250e3, 300e3)}
        for path, is_sub in transcripts(since_ts):
            if is_sub != want_sub:
                continue
            peak, first = 0, None
            for line in open(path, "rb"):
                if b'"usage"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("type") != "assistant":
                    continue
                msg = rec.get("message") or {}
                rid = rec.get("requestId") or msg.get("id")
                if rid in seen:
                    continue
                seen.add(rid)
                ctx = ctx_of(msg.get("usage") or {})
                if first is None:
                    first = ctx
                peak = max(peak, ctx)
                for lo, hi, name in BUCKETS:
                    if lo <= ctx < hi:
                        tokens[name] += ctx
                        reqs[name] += 1
                for cap in above:
                    above[cap] += max(0, ctx - cap)
            if peak:
                peaks.append(peak)
                firsts.append(first)
        total = sum(tokens.values()) or 1
        peaks.sort()
        firsts.sort()
        out["subagent" if want_sub else "parent"] = {
            "transcripts": len(peaks),
            "requests": sum(reqs.values()),
            "context_tokens_processed_millions": round(total / 1e6),
            "share_by_context_bucket": {n: round(tokens[n] / total, 3) for _, _, n in BUCKETS},
            "share_above_cap": {f"{int(c/1e3)}k": round(v / total, 3) for c, v in above.items()},
            "peak_median": peaks[len(peaks) // 2] if peaks else None,
            "peak_p90": peaks[int(len(peaks) * 0.9)] if peaks else None,
            "transcripts_peaking_over_200k": sum(1 for p in peaks if p > 200e3),
            "first_call_median": firsts[len(firsts) // 2] if firsts else None,
        }
    return out


def tool_pulls(since_ts):
    uses, last_version = {}, {}
    read_total = read_repeat = read_n = read_repeat_n = 0
    read_sub_repeat = 0
    jira = collections.defaultdict(lambda: [0, 0])
    jira_keys = collections.Counter()
    for path, is_sub in transcripts(since_ts):
        session = os.path.relpath(path, ROOT).split("/")[0]
        versions, seen_reads = collections.Counter(), {}
        for line in open(path, "rb"):
            if b"tool_use" not in line and b"tool_result" not in line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            content = (rec.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    name, inp = block["name"], block.get("input") or {}
                    if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                        versions[inp.get("file_path", "")] += 1
                    uses[block["id"]] = (name, inp, is_sub, session)
                elif block.get("type") == "tool_result":
                    meta = uses.get(block.get("tool_use_id"))
                    if not meta:
                        continue
                    name, inp, sub, sess = meta
                    size = len(json.dumps(block.get("content"))) if block.get("content") is not None else 0
                    if name == "Read":
                        fp = inp.get("file_path", "")
                        key = (fp, inp.get("offset"), inp.get("limit"))
                        read_total += size
                        read_n += 1
                        if key in seen_reads and seen_reads[key] == versions[fp]:
                            read_repeat += size
                            read_repeat_n += 1
                            read_sub_repeat += size if sub else 0
                        seen_reads[key] = versions[fp]
                    elif name.startswith("mcp__") and name.endswith(JIRA_TOOLS):
                        filtered = bool(inp.get("fields") or inp.get("responseFields"))
                        jira["filtered" if filtered else "unfiltered"][0] += 1
                        jira["filtered" if filtered else "unfiltered"][1] += size
                        jira_keys[(sess, inp.get("issueIdOrKey"))] += 1
    jira_calls = sum(v[0] for v in jira.values()) or 1
    return {
        "read_result_mb": round(read_total / 1e6),
        "read_calls": read_n,
        "identical_reread_share_of_bytes": round(read_repeat / (read_total or 1), 3),
        "identical_reread_share_of_calls": round(read_repeat_n / (read_n or 1), 3),
        "identical_reread_share_in_subagents": round(read_sub_repeat / (read_repeat or 1), 3),
        "jira_get_calls": jira_calls,
        "jira_unfiltered_share": round(jira["unfiltered"][0] / jira_calls, 3),
        "jira_unfiltered_avg_kb": round(jira["unfiltered"][1] / (jira["unfiltered"][0] or 1) / 1024, 1),
        "jira_filtered_avg_kb": round(jira["filtered"][1] / (jira["filtered"][0] or 1) / 1024, 1),
        "jira_refetch_share": round(sum(v - 1 for v in jira_keys.values() if v > 1) / jira_calls, 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-01", help="YYYY-MM-DD, local time")
    ap.add_argument("--write", metavar="NAME", help="save context-baseline-NAME.json next to this script")
    args = ap.parse_args()
    since_ts = datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=TZ).timestamp()
    report = {"since": args.since, "context": context_buckets(since_ts), "pulls": tool_pulls(since_ts)}
    print(json.dumps(report, indent=2))
    if args.write:
        path = HERE / f"context-baseline-{args.write}.json"
        path.write_text(json.dumps(report, indent=2) + "\n")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
