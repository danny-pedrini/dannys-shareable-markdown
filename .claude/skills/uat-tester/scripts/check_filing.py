#!/usr/bin/env python3
"""Filing checks for uat-tester: approval order, filed fields, and ticket keys on the sheet.

The orchestrator runs this at F8 (and `keys` at F7) and records its output unchanged. Its result is
the verdict on these checks. The filing grader (grader-briefs.md section 4) still reads every
ticket back itself.

Input files (formats in references/run-formats.md):
  context.md                     "### Decision batch, <ISO time>" heading over Danny's answers
  drafts.md                      one "## <draft name>" section per draft, each with a
                                 "| Field | Value |" table (Type, Key, Tests, Summary, Parent,
                                 Priority, Labels, Assignee, Links, Status move, Attachments)
  filing-log.md                  "| Draft | Type | Key | Created | Key written | Read back |"
  sources/jira-<KEY>-readback.md line 1 "Read ...", then the getJiraIssue JSON (view full)
  sheet/after-<n>.tsv            the read-back after the key write-back
  run.json                       columns.test_id, columns.notes

Subcommands:
  order  F1 the decision batch is on record, and every Created and Key written time in
            filing-log.md is later than it
  match  F2 each read-back matches its draft's fields table: summary, parent, priority, labels,
            assignee, every listed link, the status move, and every listed attachment, with no
            attachment name twice. Comment drafts check only links, status and attachments.
  keys   F3 each key is in the notes cell of every row whose test ID its draft lists, and in no
            other test row's notes cell

Usage (from the workspace root):
  python3 .claude/skills/uat-tester/scripts/check_filing.py order --run <run> --out <report.md>
  python3 .claude/skills/uat-tester/scripts/check_filing.py match --run <run> --out <report.md>
  python3 .claude/skills/uat-tester/scripts/check_filing.py keys --run <run> --after <tsv> \
      --out <report.md>

Exit codes: 0 no FAIL, 1 any FAIL, 2 usage or input error.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_sheet import cell, col_idx, read_tsv  # noqa: E402

ISO_RE = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?')


def parse_ts(s):
    m = ISO_RE.search(s or '')
    if not m:
        return None
    t = m.group(0).replace('Z', '+00:00')
    t = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', t)
    d = dt.datetime.fromisoformat(t)
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def table_rows(text):
    rows = []
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('|') and not re.match(r'^\|\s*-', s):
            rows.append([c.strip().strip('`') for c in s.strip('|').split('|')])
    return rows


def drafts(run):
    text = open(os.path.join(run, 'drafts.md'), encoding='utf-8').read()
    out = {}
    for sec in re.split(r'^## ', text, flags=re.M)[1:]:
        name, body = sec.split('\n', 1)
        fields = {}
        for r in table_rows(body.split('```', 1)[0]):
            if len(r) >= 2 and r[0] != 'Field':
                fields[r[0].lower()] = r[1]
        if fields:
            out[name.strip()] = fields
    return out


def filing_log(run):
    rows = table_rows(open(os.path.join(run, 'filing-log.md'), encoding='utf-8').read())
    if not rows:
        raise ValueError('filing-log.md has no table')
    head = [h.lower() for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:]]


def split_list(s):
    if not s or s.lower() in ('none', 'n/a', '-'):
        return []
    return [x.strip() for x in s.split(',') if x.strip()]


def find_issue(o, key):
    if isinstance(o, dict):
        if o.get('key') == key and isinstance(o.get('fields'), dict):
            return o
        for v in o.values():
            f = find_issue(v, key)
            if f:
                return f
    elif isinstance(o, list):
        for v in o:
            f = find_issue(v, key)
            if f:
                return f
    return None


def order_cmd(a):
    ctx = open(os.path.join(a.run, 'context.md'), encoding='utf-8').read()
    m = re.search(r'^###\s*Decision batch,\s*(.+)$', ctx, re.M)
    batch = parse_ts(m.group(1)) if m else None
    if not batch:
        return [('F1', False, 'no "### Decision batch, <ISO time>" heading in context.md')]
    bad = []
    for row in filing_log(a.run):
        for col in ('created', 'key written'):
            v = row.get(col, '')
            if not v or v.lower() in ('n/a', '-', 'none'):
                continue
            t = parse_ts(v)
            if not t:
                bad.append(f"{row.get('draft')}: {col} {v!r} is not an ISO time")
            elif t <= batch:
                bad.append(f"{row.get('draft')}: {col} {v} is not after the decision batch {batch.isoformat()}")
    return [('F1', not bad, '; '.join(bad) or f'every write is after the decision batch ({batch.isoformat()})')]


def match_cmd(a):
    ds = drafts(a.run)
    bad, n = [], 0
    for row in filing_log(a.run):
        name, key = row.get('draft', ''), row.get('key', '')
        d = ds.get(name)
        if d is None:
            bad.append(f'{name}: no fields table in drafts.md')
            continue
        path = os.path.join(a.run, 'sources', f'jira-{key}-readback.md')
        if not os.path.isfile(path):
            bad.append(f'{name} ({key}): no read-back at sources/jira-{key}-readback.md')
            continue
        raw = open(path, encoding='utf-8').read()
        body = raw.split('\n', 1)[1] if raw.startswith('Read ') else raw
        try:
            issue = find_issue(json.loads(body), key)
        except ValueError:
            issue = None
        if not issue:
            bad.append(f'{name} ({key}): read-back is not JSON holding issue {key}')
            continue
        f = issue['fields']
        n += 1
        got = {
            'summary': f.get('summary') or '',
            'parent': (f.get('parent') or {}).get('key', ''),
            'priority': (f.get('priority') or {}).get('name', ''),
            'labels': sorted(f.get('labels') or []),
            'assignee': (f.get('assignee') or {}).get('displayName', ''),
            'status': (f.get('status') or {}).get('name', ''),
        }
        atts = [x.get('filename', '') for x in (f.get('attachment') or [])]
        links = set()
        for l in f.get('issuelinks') or []:
            for side in ('inwardIssue', 'outwardIssue'):
                if side in l:
                    links.add(l[side].get('key'))
        if d.get('type', 'ticket').lower() == 'ticket':
            for fld in ('summary', 'parent', 'priority', 'assignee'):
                if d.get(fld, '') != got[fld]:
                    bad.append(f'{name} ({key}): {fld} is {got[fld]!r}, approved {d.get(fld, "")!r}')
            if sorted(split_list(d.get('labels', ''))) != got['labels']:
                bad.append(f'{name} ({key}): labels are {got["labels"]}, approved {split_list(d.get("labels", ""))}')
        for k in split_list(d.get('links', '')):
            if k not in links:
                bad.append(f'{name} ({key}): no link to {k}')
        move = d.get('status move', '')
        if move and move.lower() not in ('none', 'n/a', '-') and got['status'] != move:
            bad.append(f'{name} ({key}): status is {got["status"]!r}, approved move to {move!r}')
        for att in split_list(d.get('attachments', '')):
            c = atts.count(att)
            if c == 0:
                bad.append(f'{name} ({key}): attachment {att} missing')
            elif c > 1:
                bad.append(f'{name} ({key}): attachment {att} attached {c} times')
    return [('F2', not bad, '; '.join(bad) or f'{n} read-backs match their approved fields')]


def keys_cmd(a):
    cfg = json.load(open(os.path.join(a.run, 'run.json')))
    after = read_tsv(a.after)
    tc, nc = col_idx(cfg['columns']['test_id']), col_idx(cfg['columns']['notes'])
    t1, t2 = cfg['test_rows']
    by_test = {cell(after, r, tc): r for r in range(t1, t2 + 1) if cell(after, r, tc)}
    ds = drafts(a.run)
    bad, n = [], 0
    for row in filing_log(a.run):
        name, key = row.get('draft', ''), row.get('key', '')
        tests = split_list((ds.get(name) or {}).get('tests', ''))
        if not tests:
            bad.append(f'{name}: drafts.md lists no Tests')
            continue
        for t in tests:
            r = by_test.get(t)
            if r is None:
                bad.append(f'{name} ({key}): test {t} not on the tab')
            elif not re.search(r'\b' + re.escape(key) + r'\b', cell(after, r, nc)):
                bad.append(f'{name} ({key}): key not in the notes of row {r} ({t})')
            else:
                n += 1
        for t, r in by_test.items():
            if t not in tests and re.search(r'\b' + re.escape(key) + r'\b', cell(after, r, nc)):
                listed = [nm for nm, d in ds.items() if t in split_list(d.get('tests', ''))
                          and any(x.get('key') == key for x in filing_log(a.run) if x.get('draft') == nm)]
                if not listed:
                    bad.append(f'{key} is in the notes of row {r} ({t}), which no draft for it lists')
    return [('F3', not bad, '; '.join(bad) or f'{n} keys sit on their matching rows')]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('order', 'match', 'keys'):
        p = sub.add_parser(name)
        p.add_argument('--run', required=True)
        p.add_argument('--out', required=True)
        if name == 'keys':
            p.add_argument('--after', required=True)
    a = ap.parse_args()
    try:
        res = {'order': order_cmd, 'match': match_cmd, 'keys': keys_cmd}[a.cmd](a)
    except (OSError, ValueError, KeyError) as e:
        print(f'input error: {e}')
        return 2
    lines = [f'# check_filing.py {a.cmd} report', '']
    for cid, ok, msg in res:
        lines.append(f"- {cid} {'PASS' if ok else 'FAIL'}: {msg}")
    failed = [r for r in res if not r[1]]
    lines += ['', 'RESULT: ' + ('PASS' if not failed else f'FAIL ({len(failed)})')]
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    open(a.out, 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
