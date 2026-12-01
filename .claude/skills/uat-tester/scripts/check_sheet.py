#!/usr/bin/env python3
"""Sheet checks for uat-tester: owned-cell writes, read-back, Blocked promotion, and counts.

The orchestrator runs this after every sheet write and before every count it states. Its result is
the verdict on these checks.

Input files (formats in references/run-formats.md):
  run.json           owned ranges, header row, test rows, result and test-ID columns
  sheet/before.tsv   or any earlier read, saved exactly as read_sheet_values returned it
  sheet/write-N.json {"range": "<Tab>!H6:J40", "mode": "replace"|"append", "values": [...]}
  sheet/after-N.tsv  the read-back, from column A
  context.md         "## Rulings" lines: "- <TEST-ID>: Pass (Danny, <date>): ..."

Subcommands:
  write   W0 the before read holds the header row and every row in the write range
          W1 range on the run's tab and inside an owned range of the same mode
          W2 every written cell reads back exactly (whitespace trimmed)
          W3 append mode: the before text is a prefix of the after text
          W4 every other cell in the after read equals the before read
          W5 no test row went from Blocked to Pass without a ruling
  counts  C1 every test row has Pass, Fail or Blocked
          C2 every owner-tab count claim in the named files equals the count. A claim is a line
             with "Counts:" or a line that states all three of Pass, Fail and Blocked. Other
             counts (another tester's tab, a subset) are graded by the grader under FM7.
  evidence W6 every result in the payload equals the "Result:" line in evidence/<TEST-ID>.md,
             unless a ruling in context.md gives that result

Usage (from the workspace root):
  python3 .claude/skills/uat-tester/scripts/check_sheet.py write --run <run> --before <tsv> \
      --write <json> --after <tsv> --out <report.md>
  python3 .claude/skills/uat-tester/scripts/check_sheet.py counts --run <run> --after <tsv> \
      [--write <payload.json>] --out <report.md> [<file> ...]
  python3 .claude/skills/uat-tester/scripts/check_sheet.py evidence --run <run> --before <tsv> \
      --write <payload.json> --out <report.md>

  With --write, the payload is laid over the read first, so counts can be checked before the
  write (E4). Without it, counts check the read-back.

Exit codes: 0 no FAIL, 1 any FAIL, 2 usage or input error.
"""

import argparse
import json
import os
import re
import sys

ROW_RE = re.compile(r'^(\d+)\t(.*)$')
A1_RE = re.compile(r"^(?:'?(.+?)'?!)?([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$")
RESULTS = ('Pass', 'Fail', 'Blocked')
CLAIM_RE = re.compile(r'\b(\d+)\s+(Pass|Fail|Blocked)\b')


def col_idx(c):
    n = 0
    for ch in c:
        n = n * 26 + ord(ch) - 64
    return n - 1


def unescape(c):
    return c.replace('\\n', '\n').replace('\\t', '\t').replace('\\r', '\r').replace('\\\\', '\\')


def read_tsv(path):
    rows = {}
    text = open(path, encoding='utf-8').read()
    body = text.split('\n', 1)[1] if text.startswith('Read ') else text
    if body.lstrip().startswith('{'):
        try:
            text = json.loads(body).get('result', text)
        except ValueError:
            pass
    for line in text.split('\n'):
        m = ROW_RE.match(line)
        if m:
            rows[int(m.group(1))] = [unescape(c) for c in m.group(2).split('\t')]
    if not rows:
        raise ValueError(f'no sheet rows parsed in {path}')
    return rows


def cell(rows, r, c):
    row = rows.get(r, [])
    return row[c].strip() if c < len(row) else ''


def parse_range(a1):
    m = A1_RE.match(a1.strip())
    if not m:
        raise ValueError(f'bad A1 range: {a1}')
    tab, c1, r1, c2, r2 = m.groups()
    c2, r2 = c2 or c1, r2 or r1
    return tab, col_idx(c1), int(r1), col_idx(c2), int(r2)


def rulings(run):
    path = os.path.join(run, 'context.md')
    if not os.path.isfile(path):
        return {}
    out = {}
    for m in re.finditer(r'^- ([A-Za-z0-9.\-]+): (Pass|Fail|Blocked) \(Danny', open(path).read(), re.M):
        out[m.group(1)] = m.group(2)
    return out


def write_cmd(a, cfg):
    before, after = read_tsv(a.before), read_tsv(a.after)
    w = json.load(open(a.write))
    tab, c1, r1, c2, r2 = parse_range(w['range'])
    mode = w.get('mode', 'replace')
    res = []
    inside = False
    if tab and tab.strip("'") == cfg.get('tab'):
        for o in cfg.get('owned', []):
            _, oc1, or1, oc2, or2 = parse_range(o['range'])
            if o.get('mode', 'replace') == mode and oc1 <= c1 and c2 <= oc2 and or1 <= r1 and r2 <= or2:
                inside = True
    res.append(('W1', inside, f"{w['range']} ({mode}) {'inside' if inside else 'NOT inside'} an owned range on tab {cfg.get('tab')!r}"))
    need = {cfg.get('header_row')} | set(range(r1, r2 + 1))
    need.discard(None)
    missing0 = sorted(r for r in need if r not in before)
    res.append(('W0', not missing0, f'before read lacks rows {missing0}' if missing0
                else f'before read covers the header row and rows {r1} to {r2}'))
    bad2, bad3 = [], []
    written = set()
    for i, vals in enumerate(w['values']):
        for j, v in enumerate(vals):
            r, c = r1 + i, c1 + j
            written.add((r, c))
            got = cell(after, r, c)
            if got != str(v).strip():
                bad2.append(f'row {r} col {c + 1}: wrote {str(v)[:60]!r}, read {got[:60]!r}')
            if mode == 'append':
                old = cell(before, r, c)
                if old and not got.startswith(old):
                    bad3.append(f'row {r} col {c + 1}: old text is not a prefix of the new text')
    res.append(('W2', not bad2, '; '.join(bad2) or f'{len(written)} cells read back exactly'))
    if mode == 'append':
        res.append(('W3', not bad3, '; '.join(bad3) or 'old text kept as prefix in every cell'))
    bad4 = []
    width = min(max(len(v) for v in before.values()), max(len(v) for v in after.values()))
    for r in sorted(set(before) & set(after)):
        for c in range(width):
            if (r, c) in written:
                continue
            if cell(before, r, c) != cell(after, r, c):
                bad4.append(f'row {r} col {c + 1} changed')
    res.append(('W4', not bad4, '; '.join(bad4[:20]) or 'no unowned cell changed'))
    rc = col_idx(cfg['columns']['result'])
    tc = col_idx(cfg['columns']['test_id'])
    t1, t2 = cfg['test_rows']
    rul = rulings(a.run)
    bad5 = []
    for r in range(t1, t2 + 1):
        if cell(before, r, rc) == 'Blocked' and cell(after, r, rc) == 'Pass':
            tid = cell(after, r, tc)
            if rul.get(tid) != 'Pass':
                bad5.append(f'row {r} ({tid}) Blocked to Pass with no ruling in context.md')
    res.append(('W5', not bad5, '; '.join(bad5) or 'no Blocked row promoted without a ruling'))
    return res


def evidence_cmd(a, cfg):
    """W6: each result in the payload equals the Result: line of its evidence file, unless a ruling sets it."""
    before = read_tsv(a.before)
    w = json.load(open(a.write))
    _, c1, r1, c2, _ = parse_range(w['range'])
    rc = col_idx(cfg['columns']['result'])
    tc = col_idx(cfg['columns']['test_id'])
    if not c1 <= rc <= c2:
        return [('W6', True, 'payload has no result column; nothing to compare')]
    rul = rulings(a.run)
    bad, n = [], 0
    for i, vals in enumerate(w['values']):
        r = r1 + i
        if rc - c1 >= len(vals):
            continue
        written = str(vals[rc - c1]).strip()
        tid = cell(before, r, tc)
        if not tid or written not in RESULTS:
            continue
        n += 1
        if rul.get(tid) == written:
            continue
        path = os.path.join(a.run, 'evidence', f'{tid}.md')
        if not os.path.isfile(path):
            bad.append(f'row {r} ({tid}): no evidence file')
            continue
        m = re.search(r'Result:\s*(Pass|Fail|Blocked)', open(path, encoding='utf-8').read())
        if not m:
            bad.append(f'row {r} ({tid}): evidence file has no Result: line')
        elif m.group(1) != written:
            bad.append(f'row {r} ({tid}): payload says {written}, evidence says {m.group(1)}, no ruling')
    return [('W6', not bad, '; '.join(bad) or f'{n} results match their evidence files or a ruling')]


def counts_cmd(a, cfg):
    after = read_tsv(a.after)
    if a.write:
        w = json.load(open(a.write))
        _, c1, r1, _, _ = parse_range(w['range'])
        for i, vals in enumerate(w['values']):
            row = after.setdefault(r1 + i, [])
            for j, v in enumerate(vals):
                while len(row) <= c1 + j:
                    row.append('')
                row[c1 + j] = str(v)
    rc = col_idx(cfg['columns']['result'])
    t1, t2 = cfg['test_rows']
    tally = {k: 0 for k in RESULTS}
    empty = []
    for r in range(t1, t2 + 1):
        v = cell(after, r, rc)
        if v in tally:
            tally[v] += 1
        else:
            empty.append(f'row {r}: {v!r}')
    res = [('C1', not empty, '; '.join(empty) or 'every test row has a result')]
    bad = []
    for f in a.files:
        text = open(f, encoding='utf-8').read()
        for ln, line in enumerate(text.split('\n'), 1):
            claims = CLAIM_RE.findall(line)
            kinds = {k for _, k in claims}
            if not ('Counts:' in line or kinds == set(RESULTS)):
                continue
            for n, k in claims:
                if int(n) != tally[k]:
                    bad.append(f'{f} line {ln}: says {n} {k}, sheet has {tally[k]}')
    res.append(('C2', not bad, '; '.join(bad) or 'every stated count matches'))
    res.append(('INFO', True, ', '.join(f'{tally[k]} {k}' for k in RESULTS)))
    return res


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    w = sub.add_parser('write')
    for k in ('--run', '--before', '--write', '--after', '--out'):
        w.add_argument(k, required=True)
    c = sub.add_parser('counts')
    for k in ('--run', '--after', '--out'):
        c.add_argument(k, required=True)
    c.add_argument('--write', help='payload to overlay on --after, for counts before the write')
    c.add_argument('files', nargs='*')
    e = sub.add_parser('evidence')
    for k in ('--run', '--before', '--write', '--out'):
        e.add_argument(k, required=True)
    a = ap.parse_args()
    try:
        cfg = json.load(open(os.path.join(a.run, 'run.json')))
        res = {'write': write_cmd, 'counts': counts_cmd, 'evidence': evidence_cmd}[a.cmd](a, cfg)
    except (OSError, ValueError, KeyError) as e:
        print(f'input error: {e}')
        return 2
    lines = [f'# check_sheet.py {a.cmd} report', '']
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
