#!/usr/bin/env python3
"""Mechanical checks on a uat-tester artifact: quotes, IDs, numbers, names, writing, ticket content.

The orchestrator runs this before each grader and records its output unchanged. Its result is the
verdict on the checks below. The grader still reads the artifact and confirms that each match is
the right source.

Corpus: every file under <run>/sources/, <run>/evidence/ and <run>/source-reads/, plus
<run>/context.md, <run>/screenshots/index.md, the profile named in <run>/run.json, and
.claude/skills/bug-ticket/references/ticket-format.md.

Checks:
  A1 quotes   every "double-quoted" or curly-quoted string of 3+ characters appears in the corpus
  A2 ids      Jira keys, Figma node IDs, long numeric IDs and mixed-case alphanumeric IDs (visit and
              patient IDs), including those inside URLs, appear in the corpus
  A3 numbers  every other standalone number appears in the corpus
  A4 names    every run of two or more Capitalized words appears in the corpus
  A5 writing  tools/check_writing.py on the artifact with quoted strings, URLs and code masked
  A6 ticket   (--ticket) no data-testid, no source file paths, no cause or fix phrasing, outside code
  A7 quotes   every > blockquote line, emphasis removed, appears in the corpus
  A8 images   every .png the artifact names is listed in <run>/screenshots/index.md
  A9 pairs    (--visual) every row in run.json design_refs has an app image (Source starts with
              Staging or with run.json "environment", for example Production) and a reference
              image (Source Figma or Prototype) in <run>/screenshots/index.md, and both files exist
  A10 shape   (--ticket) in each ticket and comment body: a Source line with the requirements page
              link, the test number and a quoted title; for tickets, a requirement table whose
              Met column holds only Met, Not met or Not tested, and a Steps list whose every step
              has an expected and an actual result; every visit the run used (evidence Visit:
              lines) that the body names has a visitId= link; every sheet row cited is a link
              to range=A<row>

Code blocks are skipped by A1 to A6. The text inside a ```markdown fence is checked as prose,
because drafts.md holds tickets in those fences. JSON files (sheet payloads) are checked on their
string values.

Usage (from the workspace root):
  python3 .claude/skills/uat-tester/scripts/check_artifact.py --run <run> --out <report.md> \
      [--ticket] <artifact> [<artifact> ...]

Exit codes: 0 no FAIL, 1 any FAIL, 2 usage or input error.
"""

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

QUOTE_RE = re.compile(r'"([^"\n]{3,}?)"|\u201c([^\u201d\n]{3,}?)\u201d')
URL_RE = re.compile(r'https?://[^\s)>\]]+')
JIRA_RE = re.compile(r'\b[A-Z][A-Z0-9]+-\d+\b')
NODE_RE = re.compile(r'\b\d{2,6}[:-]\d{2,7}\b')
LONGNUM_RE = re.compile(r'\b\d{6,}\b')
MIXED_RE = re.compile(r'\b(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[A-Z])[A-Za-z0-9]{8,14}\b')
NUM_RE = re.compile(r'(?<![\w.:/-])\d+(?:\.\d+)?(?![\w:/-])')
NAME_RE = re.compile(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b')
DATE_RE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b')
LIST_NUM_RE = re.compile(r'^\s*\d+[.)]\s', re.M)
FENCE_RE = re.compile(r'^\s*(```|~~~).*?^\s*\1', re.M | re.S)
RUN = '.'
STOPWORDS = {'The', 'A', 'An', 'This', 'That', 'These', 'On', 'In', 'At', 'For', 'Only', 'And',
             'But', 'Or', 'Then', 'When', 'If', 'With', 'From', 'To', 'Of', 'By', 'As'}
TICKET_BANS = [
    (re.compile(r'data-testid', re.I), 'code test ID'),
    (re.compile(r'\b[\w./-]+\.(?:tsx?|jsx?|py|java|kt|go|rb|cs)\b'), 'source file path'),
    (re.compile(r'\broot cause\b', re.I), 'cause statement'),
    (re.compile(r'\b(?:the fix is|to fix this|should be fixed by|suggested fix|proposed fix)\b', re.I), 'fix suggestion'),
    (re.compile(r'\bcaused by\b', re.I), 'cause statement'),
]


def norm(s):
    s = s.replace('\u201c', '"').replace('\u201d', '"').replace('\u2018', "'").replace('\u2019', "'")
    s = s.replace('\\n', ' ').replace('\\t', ' ')
    return re.sub(r'\s+', ' ', s)


def read_text(path):
    with open(path, encoding='utf-8', errors='replace') as fh:
        raw = fh.read()
    if path.endswith('.json'):
        try:
            data = json.loads(raw)
        except ValueError:
            return raw
        out = []

        def walk(o):
            if isinstance(o, str):
                out.append(o)
            elif isinstance(o, list):
                for x in o:
                    walk(x)
            elif isinstance(o, dict):
                for k, v in o.items():
                    if k not in ('range', 'mode'):
                        walk(v)
        walk(data)
        return '\n\n'.join(out)
    return raw


def corpus(run):
    paths = []
    for sub in ('sources', 'evidence', 'source-reads'):
        paths += glob.glob(os.path.join(run, sub, '**', '*'), recursive=True)
    paths += [os.path.join(run, 'context.md'), os.path.join(run, 'screenshots', 'index.md'),
              '.claude/skills/bug-ticket/references/ticket-format.md']
    rj = os.path.join(run, 'run.json')
    if os.path.isfile(rj):
        prof = json.load(open(rj)).get('profile')
        if prof:
            paths.append(prof)
    text, used = [], []
    for p in paths:
        if os.path.isfile(p) and not p.endswith('.png'):
            text.append(read_text(p))
            used.append(p)
    return norm('\n'.join(text)), used


def strip_fences(t):
    """Drop code blocks, but keep the text of ```markdown fences (drafts.md holds tickets in them).

    Inside a markdown fence, a fence line with an info string opens an inner code block and the
    next bare fence closes it; the bare fence after that closes the markdown fence.
    """
    out, stack = [], []
    for line in t.split('\n'):
        m = re.match(r'^\s*(```|~~~)\s*([\w-]*)\s*$', line)
        if m:
            info = m.group(2).lower()
            if not stack:
                stack.append('md' if info in ('markdown', 'md') else 'code')
            elif stack[-1] == 'md' and info:
                stack.append('code')
            else:
                stack.pop()
            out.append('')
            continue
        out.append('' if stack and stack[-1] == 'code' else line)
    return '\n'.join(out)


def line_of(text, needle):
    i = text.find(needle)
    return text.count('\n', 0, i) + 1 if i >= 0 else 0


def check_file(path, corp, ticket):
    raw = read_text(path)
    body = strip_fences(raw)
    fails, warns = [], []
    # A1 quotes
    for m in QUOTE_RE.finditer(body):
        q = m.group(1) or m.group(2)
        if norm(q).strip() not in corp:
            fails.append(('A1', line_of(raw, q), f'quote not found verbatim in any source: "{q[:90]}"'))
    # A2 ids (URLs included)
    ids = set(JIRA_RE.findall(body)) | set(LONGNUM_RE.findall(body)) | set(MIXED_RE.findall(body))
    for n in NODE_RE.findall(body):
        ids.add(n)
    for i in sorted(ids):
        alts = {i, i.replace('-', ':'), i.replace(':', '-')} if NODE_RE.fullmatch(i) else {i}
        if not any(a in corp for a in alts):
            fails.append(('A2', line_of(raw, i), f'ID not in any source: {i}'))
    # A3 numbers, outside URLs, IDs, dates and list markers
    scrub = URL_RE.sub(' ', body)
    scrub = DATE_RE.sub(lambda m: ' ' if m.group(0) in corp else m.group(0), scrub)
    scrub = LIST_NUM_RE.sub(' ', scrub)
    for pat in (JIRA_RE, NODE_RE, LONGNUM_RE, MIXED_RE):
        scrub = pat.sub(' ', scrub)
    for n in sorted(set(NUM_RE.findall(scrub)), key=lambda x: float(x)):
        if not re.search(r'(?<!\d)' + re.escape(n) + r'(?!\d)', corp):
            fails.append(('A3', line_of(raw, n), f'number not in any source: {n}'))
    # A4 names and proper phrases. A sentence-initial word is dropped only when it is a stopword or
    # an ordinary word (its lowercase form appears in the corpus), so a name at the start of a table
    # cell or bullet is still checked. What is left must be two or more capitalized words.
    nb = URL_RE.sub(' ', body)
    names = set()
    for m in NAME_RE.finditer(nb):
        words = m.group(0).split()
        before = nb[max(0, m.start() - 8):m.start()]
        at_start = m.start() == 0 or re.search(r'(\n\s*([-*]|\d+[.)]|\|)?\s*|[.!?:|]\s+|\*\*)$', before)
        if at_start and (words[0] in STOPWORDS or re.search(r'\b' + words[0].lower() + r'\b', corp)):
            words = words[1:]
        while words and words[0] in STOPWORDS:
            words = words[1:]
        if len(words) >= 2:
            names.add(' '.join(words))
    for nm in sorted(names):
        if nm not in corp:
            fails.append(('A4', line_of(raw, nm), f'capitalized name or phrase not in any source: {nm}'))
    # A7 blockquotes: each > line, markdown emphasis removed, appears in the corpus
    for bq in re.findall(r'^\s*>\s?(.*)$', body, re.M):
        plain = norm(re.sub(r'\*\*|__|\*|_', '', bq)).strip()
        if len(plain) >= 12 and plain not in re.sub(r'\*\*|__|\*|_', '', corp):
            fails.append(('A7', line_of(raw, bq), f'blockquote not verbatim in any source: "{plain[:90]}"'))
    # A8 screenshots: every .png the artifact names is indexed in screenshots/index.md
    index_path = os.path.join(RUN, 'screenshots', 'index.md')
    index = open(index_path).read() if os.path.isfile(index_path) else ''
    for png in sorted(set(re.findall(r'[\w.-]+\.png\b', body))):
        if png not in index:
            fails.append(('A8', line_of(raw, png), f'screenshot not in screenshots/index.md: {png}'))
    # A5 writing checks with quotes, URLs and inline code masked
    masked = QUOTE_RE.sub('"QUOTED"', URL_RE.sub('URL', strip_fences(raw)))
    masked = NODE_RE.sub('NODE', masked)
    with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False) as tf:
        tf.write(masked)
        tmp = tf.name
    try:
        res = subprocess.run([sys.executable, 'tools/check_writing.py', '--fail-only', '--skip-quotes', tmp],
                             capture_output=True, text=True)
        for l in res.stdout.splitlines():
            if re.match(r'^FAIL\s+line\s+\d+', l.strip()):
                fails.append(('A5', 0, l.strip()))
        if res.returncode == 2:
            fails.append(('A5', 0, 'tools/check_writing.py usage error: ' + res.stderr.strip()[:200]))
    finally:
        os.unlink(tmp)
    # A6 ticket content, outside code blocks (a fenced measurement snippet only observes)
    if ticket:
        for pat, what in TICKET_BANS:
            for m in pat.finditer(URL_RE.sub(' ', body)):
                fails.append(('A6', line_of(raw, m.group(0)), f'{what}: {m.group(0)}'))
        fails += check_structure(raw)
    return fails, warns


MET_VALUES = {'Met', 'Not met', 'Not tested'}
SOURCE_RE = re.compile(r'Source:\s*\[^\]+\]\((?P<url>[^)\s]+)\),[^\n]*?\btest (?P<n>\d+[a-z]?)\b[^\n]*?\(\s*"[^"]+"\s*\)')
LINK_RE = re.compile(r'\[([^\]]*)\]\(([^)\s]+)\)')


def md_bodies(raw):
    """Each top-level ```markdown fence as (start line, text with inner code removed, type).

    The type comes from the "| Type | ticket |" row of the fields table in the same "## " section
    (drafts.md); it is None when the section has none. No fence at all: the whole file, type None.
    """
    bodies, stack, cur, start, sec_type = [], [], None, 0, None
    for n, line in enumerate(raw.split('\n'), 1):
        m = re.match(r'^\s*(```|~~~)\s*([\w-]*)\s*$', line)
        if m:
            info = m.group(2).lower()
            if not stack:
                stack.append('md' if info in ('markdown', 'md') else 'code')
                if stack[-1] == 'md':
                    cur, start = [], n + 1
            elif stack[-1] == 'md' and info:
                stack.append('code')
            else:
                if stack.pop() == 'md' and not stack:
                    bodies.append((start, '\n'.join(cur), sec_type))
                    cur = None
            continue
        if not stack:
            if line.startswith('## '):
                sec_type = None
            tm = re.match(r'^\|\s*Type\s*\|\s*(ticket|comment)\s*\|', line, re.I)
            if tm:
                sec_type = tm.group(1).lower()
        elif stack == ['md'] and cur is not None:
            cur.append(line)
    return bodies or [(1, strip_fences(raw), None)]


def run_visits():
    ids = set()
    for p in glob.glob(os.path.join(RUN, 'evidence', '*.md')):
        for line in open(p, encoding='utf-8'):
            if line.startswith('Visit:'):
                ids |= set(re.findall(r'visitId=([A-Za-z0-9]+)', line))
                ids |= set(MIXED_RE.findall(URL_RE.sub(' ', line)))
                break
    return ids


def page_id():
    rj = os.path.join(RUN, 'run.json')
    prof = json.load(open(rj)).get('profile') if os.path.isfile(rj) else None
    if prof and os.path.isfile(prof):
        m = re.search(r'page ID `(\d+)`', open(prof, encoding='utf-8').read())
        return m.group(1) if m else None
    return None


def check_structure(raw):
    """A10: one ticket-structure eval. Lists every missing piece in every ticket and comment body."""
    fails, pid, visits = [], page_id(), run_visits()
    for start, text, kind in md_bodies(raw):
        def at(needle, start=start, text=text):
            i = text.find(needle)
            return start + (text.count('\n', 0, i) if i >= 0 else 0)
        if kind is None:
            kind = 'ticket' if '## How to reproduce' in text else ('comment' if 'criteria say' in text else None)
        if kind is None:
            continue
        is_ticket = kind == 'ticket'
        label = kind
        # (a) criterion cited with test number, quoted title and page link
        m = SOURCE_RE.search(text)
        if not m:
            fails.append(('A10', at('criteria say'), f'{label}: no Source line with page link, test number and quoted title'))
        elif pid and pid not in m.group('url'):
            fails.append(('A10', at('Source:'), f'{label}: Source link is not the requirements page {pid}'))
        if is_ticket:
            # (b) requirement table with a Met value on every row (the contiguous block under its header)
            lines = text.split('\n')
            head = next((i for i, l in enumerate(lines) if l.strip().startswith('|')
                         and l.strip().strip('|').split('|')[-1].strip() == 'Met'), None)
            if head is None:
                fails.append(('A10', at('## How the behavior'), 'ticket: no requirement table with a Met column'))
            else:
                for l in lines[head + 1:]:
                    s = l.strip()
                    if not s.startswith('|'):
                        break
                    if re.match(r'^\|[\s:|-]+\|?$', s):
                        continue
                    last = s.strip('|').split('|')[-1].strip()
                    if last not in MET_VALUES:
                        fails.append(('A10', at(l), f'ticket: Met value {last!r} is not Met, Not met or Not tested'))
            # (c) every step has an expected and an actual result
            steps = text.split('**Steps**', 1)[1] if '**Steps**' in text else ''
            steps = re.split(r'\n## |\n\*\*Measurement aid', steps)[0]
            if not steps.strip():
                fails.append(('A10', at('## How'), 'ticket: no **Steps** list'))
            for l in re.findall(r'^\d+\.\s.*$', steps, re.M):
                low = l.lower()
                if 'expected and actual' not in low and not ('expected' in low and 'actual' in low):
                    fails.append(('A10', at(l), f'ticket: step has no expected and actual result: {l[:70]}'))
        # (d) every visit the run used that the body names has a direct link
        for v in sorted(visits):
            if v in text and f'visitId={v}' not in text:
                fails.append(('A10', at(v), f'{label}: run visit {v} has no direct link'))
        # (e) every sheet row cited has a link to that row
        for lt, url in LINK_RE.findall(text):
            rm = re.search(r'\brows? (\d+)', lt)
            if rm and f'range=A{rm.group(1)}' not in url:
                fails.append(('A10', at(lt), f'{label}: link text {lt!r} does not point at range=A{rm.group(1)}'))
        for rm in re.finditer(r'\b(rows?) (\d+)\b', LINK_RE.sub(' ', text)):
            fails.append(('A10', at(rm.group(0)), f'{label}: sheet {rm.group(0)} cited without a link'))
    return fails


def check_pairs(run):
    meta = json.load(open(os.path.join(run, 'run.json')))
    refs = meta.get('design_refs') or {}
    # The app capture's Source starts with the run's environment (run.json "environment",
    # "Staging" when absent), so a Production run is not forced to label captures "Staging".
    env = (meta.get('environment') or 'Staging').strip() or 'Staging'
    idx_path = os.path.join(run, 'screenshots', 'index.md')
    rows = []
    if os.path.isfile(idx_path):
        for line in open(idx_path, encoding='utf-8'):
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if len(cells) >= 6 and cells[0].endswith('.png'):
                rows.append(cells)
    fails = []
    for test in refs:
        mine = [r for r in rows if test in [t.strip() for t in r[1].split(',')]]
        staging = [r for r in mine if r[5].startswith(('Staging', env))]
        ref = [r for r in mine if r[5].startswith(('Figma', 'Prototype'))]
        if not staging:
            fails.append(f'{test}: no {env} image in the index')
        if not ref:
            fails.append(f'{test}: no Figma or Prototype reference image in the index')
        for r in staging + ref:
            if not os.path.isfile(os.path.join(run, 'screenshots', r[0])):
                fails.append(f'{test}: indexed file missing on disk: {r[0]}')
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ticket', action='store_true')
    ap.add_argument('--visual', action='store_true')
    ap.add_argument('files', nargs='+')
    a = ap.parse_args()
    if not os.path.isdir(a.run):
        print(f'run folder not found: {a.run}')
        return 2
    corp, used = corpus(a.run)
    global RUN
    RUN = a.run
    run_files = [p for p in used if any(os.sep + s + os.sep in p for s in ('sources', 'evidence', 'source-reads'))]
    if not run_files:
        print('empty corpus: no saved sources, evidence or source reads in the run folder')
        return 2
    lines = ['# check_artifact.py report', '', f'Run: {a.run}', f'Corpus files: {len(used)}', '']
    total = 0
    for f in a.files:
        if not os.path.isfile(f):
            print(f'artifact not found: {f}')
            return 2
        fails, _ = check_file(f, corp, a.ticket)
        total += len(fails)
        lines.append(f'## {f}: {"PASS" if not fails else f"FAIL ({len(fails)})"}')
        for cid, ln, msg in fails:
            lines.append(f'- {cid} line {ln}: {msg}')
        lines.append('')
    if a.visual:
        vf = check_pairs(a.run)
        total += len(vf)
        lines.append(f'## A9 design reference pairs: {"PASS" if not vf else f"FAIL ({len(vf)})"}')
        lines += [f'- A9: {m}' for m in vf]
        lines.append('')
    lines.append('RESULT: ' + ('PASS' if total == 0 else f'FAIL ({total})'))
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    open(a.out, 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
