#!/usr/bin/env python3
"""Deterministic writing checks for Danny's workspace.

Runs the hard verification searches in forbidden-writing-patterns.md and the
plain-word and filler bans in AGENTS.md. Every FAIL must be fixed before
delivery. A WARN is a judgment call: read the line and rewrite it only if it
really is the pattern.

Usage:
    python3 tools/check_writing.py draft.md [more.md ...]
    pbpaste | python3 tools/check_writing.py
    python3 tools/check_writing.py --fail-only draft.md
    python3 tools/check_writing.py --skip-quotes notes-with-quoted-sources.md

Exit codes: 0 = no FAIL, 1 = at least one FAIL, 2 = usage error.

Only prose is checked. Code blocks, inline code, YAML frontmatter, HTML
comments, link targets, bare URLs, and "**Source:**" lines are skipped.
ISO dates (2026-11-30) are not numeric ranges. A range or vague quantity is
exempt when it sits inside an [Assumption: ...] or [estimate range] tag, or
the tag follows it in the same sentence. Rows #5 and #7 only warn, because
they need a read to confirm, and #8b only warns on loose counts ("a few
different scenarios") as opposed to vague durations ("a few days").

When forbidden-writing-patterns.md gains a row that can be searched, add it here.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

LONG_SENTENCE_WORDS = 50
MAX_PARAGRAPH_SENTENCES = 6
FRAGMENT_MAX_WORDS = 3
UNIFORM_RUN = 4
UNIFORM_SPREAD_WORDS = 4
TAG_REACH_CHARS = 60


def phrase(*options: str, case_sensitive: bool = False) -> re.Pattern:
    body = "|".join(r"\s+".join(re.escape(w) for w in o.split()) for o in options)
    return re.compile(rf"\b(?:{body})(?!\w)", 0 if case_sensitive else re.I)


TAG = re.compile(r"\[(?:Assumption:|estimate range)[^\]]*\]", re.I)
RANGE = re.compile(r"\b\d+(?:\s+to\s+|\s*[-–]\s*)\d+\b")
TIME_UNIT = r"(?:minutes?|mins?|hours?|hrs?|days?|weeks?|months?|quarters?|sprints?|years?)"
VAGUE_DURATION = re.compile(rf"\b(?:several|a\s+few)\s+(?:\w+\s+){{0,2}}{TIME_UNIT}\b|\bsome\s+time\b", re.I)
VAGUE_COUNT = re.compile(rf"\b(?:several|a\s+few)\b(?!\s+(?:\w+\s+){{0,2}}{TIME_UNIT}\b)", re.I)
DATE_SPAN = re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b")

PLAIN_WORDS = {
    r"utili[sz](?:e|es|ed|ing|ation)": "use",
    r"leverag(?:e|es|ed|ing)": "use",
    r"facilitat(?:e|es|ed|ing|ion)": "help, run, or lead",
    r"in\s+order\s+to": "to",
    r"prior\s+to": "before",
    r"subsequently": "later, or then",
    r"delv(?:e|es|ed|ing)": "dig into, or look at",
    r"landscapes?": "name the specific thing",
    r"ecosystems?": "name the specific thing",
}
PLAIN_WORD_RE = re.compile(r"\b(?:" + "|".join(PLAIN_WORDS) + r")\b", re.I)

TEXT_RULES = [
    ("FAIL", "em dash (#0)", re.compile("—"),
     "Use a period, colon, comma, or parentheses.", False),
    ("FAIL", "\"That's not X. That's Y.\" (#1)", phrase("That's not", case_sensitive=True),
     "Say the second half only.", False),
    ("FAIL", "self-applause (#4)",
     phrase("And that matters", "That's the part everyone misses", "Which is exactly the point"),
     "Delete it.", False),
    ("FAIL", "numeric range (#8)", RANGE,
     "Use one number, or tag it [Assumption: X (needs validation)] or [estimate range].", True),
    ("FAIL", "vague duration (#8b)", VAGUE_DURATION,
     "Use one number, or tag it [Assumption: X (needs validation)].", True),
    ("WARN", "loose count (#8b)", VAGUE_COUNT,
     "Fine if the exact number doesn't matter; otherwise use one number.", True),
    ("FAIL", "filler (AGENTS.md)",
     phrase("It's worth noting", "It's important to", "Needless to say",
            "At this point in time", "moving forward", "going forward"),
     "Delete it and start with the point.", False),
]

OPENERS = re.compile(r"^(?:here's\s+the\s+thing|let\s+me\s+be\s+clear|the\s+truth\s+is|to\s+be\s+clear|i'll\s+be\s+honest)\b", re.I)
RECAP = phrase("In short", "At the end of the day", "To summarize", "In conclusion", "Bottom line:")
LESS_A = re.compile(r"\bless\s+an?\b", re.I)
MORE_A = re.compile(r"\bmore\s+an?\b", re.I)
ANALOGY = re.compile(r"\bit's\s+the\b.*\bof\b", re.I)
TRIPLET = re.compile(r"^[\W_]*[\w-]+, [\w-]+,? (?:and |or )?[\w-]+[.!]?[\W_]*$")

ABBREVIATIONS = re.compile(
    r"\b(?:e\.g\.|i\.e\.|etc\.|vs\.|approx\.|Dr\.|Mr\.|Mrs\.|Ms\.|a\.m\.|p\.m\.|U\.S\.)(?=\s*[a-z,;:)])",
    re.I,
)
SENTENCE_BREAK = re.compile(r"[.!?]+[\"”')\]*_]*\s+(?=[\"“(\[*_]*[A-Z0-9])")
SENTENCE_END = re.compile(r"[.!?]\s")
WORD = re.compile(r"[A-Za-z0-9][\w'%$.-]*")

LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADING = re.compile(r"^\s*#{1,6}\s")
TABLE_ROW = re.compile(r"^\s*\|")
RULE_LINE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
QUOTE = re.compile(r"^\s*>\s?")
SOURCE_LINE = re.compile(r"^\s*>?\s*\*\*Source:?\*\*")


@dataclass
class Finding:
    level: str
    line: int
    rule: str
    excerpt: str
    fix: str


@dataclass
class Unit:
    kind: str
    lines: list
    text: str = ""
    starts: list = None


def blank(match: re.Match) -> str:
    return " " * len(match.group(0))


def has_closing_frontmatter(raw_lines: list) -> bool:
    return bool(raw_lines) and raw_lines[0].strip() == "---" and any(
        line.strip() == "---" for line in raw_lines[1:]
    )


def clean(raw_lines: list, skip_quotes: bool = False) -> list:
    """Blank out everything that is not prose, keeping line and column positions."""
    out = []
    in_fence = in_comment = False
    in_frontmatter = has_closing_frontmatter(raw_lines)
    for i, line in enumerate(raw_lines):
        line = line.replace("’", "'").replace("‘", "'")
        stripped = line.strip()
        if in_frontmatter:
            out.append("")
            if i > 0 and stripped == "---":
                in_frontmatter = False
            continue
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            out.append("")
            continue
        if in_fence:
            out.append("")
            continue
        if in_comment:
            if "-->" in line:
                in_comment = False
                end = line.index("-->") + 3
                line = " " * end + line[end:]
            else:
                out.append("")
                continue
        line = re.sub(r"<!--.*?-->", blank, line)
        if "<!--" in line:
            line = line[: line.index("<!--")]
            in_comment = True
        if SOURCE_LINE.match(line) or (skip_quotes and QUOTE.match(line)):
            out.append("")
            continue
        line = re.sub(r"`[^`]*`", blank, line)
        line = re.sub(r"\]\([^)]*\)", lambda m: "]" + " " * (len(m.group(0)) - 1), line)
        line = re.sub(r"<https?://[^>]*>|https?://\S+", blank, line)
        out.append(line)
    return out


def build_units(lines: list) -> list:
    units, current = [], None

    def close():
        nonlocal current
        if current:
            units.append(current)
        current = None

    for n, line in enumerate(lines, start=1):
        body = QUOTE.sub("", line, count=1)
        if not body.strip() or RULE_LINE.match(body):
            close()
            continue
        if HEADING.match(body) or TABLE_ROW.match(body):
            close()
            units.append(Unit("heading" if HEADING.match(body) else "table", [(n, body)]))
            continue
        if LIST_ITEM.match(body):
            close()
            current = Unit("list", [(n, LIST_ITEM.sub("", body, count=1))])
            continue
        if current is None:
            current = Unit("prose", [])
        current.lines.append((n, body))
    close()

    for unit in units:
        parts, starts, offset = [], [], 0
        for n, text in unit.lines:
            text = text.replace("**", "  ")
            starts.append((offset, n))
            parts.append(text)
            offset += len(text) + 1
        unit.text = " ".join(parts)
        unit.starts = starts
    return units


def line_at(unit: Unit, offset: int) -> int:
    line = unit.starts[0][1]
    for start, n in unit.starts:
        if start <= offset:
            line = n
    return line


def split_sentences(text: str) -> list:
    protected = ABBREVIATIONS.sub(lambda m: m.group(0).replace(".", "\x00"), text)
    out, start = [], 0
    for m in list(SENTENCE_BREAK.finditer(protected)) + [None]:
        end = m.end() if m else len(text)
        chunk = text[start:end]
        if chunk.strip():
            out.append((start + len(chunk) - len(chunk.lstrip()), chunk.strip()))
        start = end
    return out


def snippet(text: str, start: int = 0, end: int = None, width: int = 40) -> str:
    end = start if end is None else end
    left = max(0, start - width)
    right = min(len(text), end + width)
    piece = " ".join(text[left:right].split())
    return ("…" if left else "") + piece + ("…" if right < len(text) else "")


def word_count(sentence: str) -> int:
    return len(WORD.findall(sentence))


def is_tagged(text: str, start: int, end: int) -> bool:
    for tag in TAG.finditer(text):
        if tag.start() <= start and end <= tag.end():
            return True
        between = text[end:tag.start()]
        if 0 <= tag.start() - end <= TAG_REACH_CHARS and not SENTENCE_END.search(between):
            return True
    return False


def check_text_rules(unit: Unit) -> list:
    findings, text = [], unit.text
    dates = [m.span() for m in DATE_SPAN.finditer(text)]
    for level, rule, pattern, fix, exempt_when_tagged in TEXT_RULES:
        for m in pattern.finditer(text):
            if pattern is RANGE and any(s < m.end() and m.start() < e for s, e in dates):
                continue
            if exempt_when_tagged and is_tagged(text, m.start(), m.end()):
                continue
            findings.append(Finding(level, line_at(unit, m.start()), rule,
                                    snippet(text, m.start(), m.end()), fix))
    for m in PLAIN_WORD_RE.finditer(text):
        word = " ".join(m.group(0).split())
        swap = next(v for k, v in PLAIN_WORDS.items() if re.fullmatch(k, word, re.I))
        findings.append(Finding("FAIL", line_at(unit, m.start()), f"plain words: \"{word}\" (AGENTS.md)",
                                snippet(text, m.start(), m.end()), f"Use: {swap}."))
    return findings


def check_sentences(unit: Unit, sentences: list) -> list:
    findings = []
    for offset, sentence in sentences:
        n = line_at(unit, offset)
        if OPENERS.match(sentence.lstrip("*_\"“(> ")):
            findings.append(Finding("FAIL", n, "throat-clearing opener (#6)",
                                    snippet(sentence), "Start one sentence later."))
        if LESS_A.search(sentence) and MORE_A.search(sentence):
            findings.append(Finding("FAIL", n, "\"less a X, more a Y\" metaphor (#3)",
                                    snippet(sentence, 0, len(sentence)), "Say what to do instead."))
        if ANALOGY.search(sentence):
            findings.append(Finding("WARN", n, "possible \"It's the X of Y\" analogy (#5)",
                                    snippet(sentence, 0, len(sentence)), "If it's an analogy, explain directly."))
    return findings


def check_prose_shape(unit: Unit, sentences: list) -> list:
    findings = []
    lengths = [word_count(s) for _, s in sentences]

    for (offset, sentence), length in zip(sentences, lengths):
        n = line_at(unit, offset)
        if length > LONG_SENTENCE_WORDS:
            findings.append(Finding("WARN", n, f"long sentence ({length} words)", snippet(sentence, width=70),
                                    "Split it unless splitting hurts clarity."))
        if TRIPLET.match(sentence):
            findings.append(Finding("WARN", n, "exactly-three list as the whole point (#7)",
                                    sentence, "Use however many items fit."))

    if len(sentences) > MAX_PARAGRAPH_SENTENCES:
        findings.append(Finding("WARN", unit.lines[0][0],
                                f"paragraph has {len(sentences)} sentences (max {MAX_PARAGRAPH_SENTENCES})",
                                snippet(unit.text, width=70), "Cut a point or split the paragraph."))

    for i in range(len(sentences) - 1):
        a, b = sentences[i][1], sentences[i + 1][1]
        if (lengths[i] <= FRAGMENT_MAX_WORDS and lengths[i + 1] <= FRAGMENT_MAX_WORDS
                and not a.endswith((":", "?")) and not b.endswith((":", "?"))):
            findings.append(Finding("WARN", line_at(unit, sentences[i][0]), "back-to-back fragments (#2)",
                                    f"{a} {b}",
                                    "Fine if either has a verb or it's intentional punch; otherwise merge."))

    for i in range(len(lengths) - UNIFORM_RUN + 1):
        window = lengths[i:i + UNIFORM_RUN]
        if max(window) - min(window) <= UNIFORM_SPREAD_WORDS:
            findings.append(Finding("WARN", line_at(unit, sentences[i][0]),
                                    f"uniform rhythm ({UNIFORM_RUN} sentences of {min(window)} to {max(window)} words)",
                                    snippet(sentences[i][1], width=60),
                                    "Vary sentence length: put a short one after a long one."))
            break
    return findings


def closing_units(units: list) -> list:
    """The final paragraph or the final three bullets, plus the heading directly above them."""
    content = [u for u in units if u.kind in {"prose", "list", "heading"}]
    tail, i = [], len(content) - 1
    while i >= 0 and content[i].kind == "heading":
        tail.append(content[i])
        i -= 1
    if i >= 0 and content[i].kind == "prose":
        tail.append(content[i])
        i -= 1
    else:
        taken = 0
        while i >= 0 and content[i].kind == "list":
            if taken < 3:
                tail.append(content[i])
                taken += 1
            i -= 1
    if i >= 0 and content[i].kind == "heading":
        tail.append(content[i])
    return tail


def check_recap(units: list) -> list:
    findings = []
    for unit in closing_units(units):
        for m in RECAP.finditer(unit.text):
            findings.append(Finding("FAIL", line_at(unit, m.start()), "ending recap (#9)",
                                    snippet(unit.text, m.start(), m.end()), "Stop on the strongest line."))
    return findings


def check_text(text: str, skip_quotes: bool = False) -> list:
    units = build_units(clean(text.splitlines(), skip_quotes))
    findings = check_recap(units)
    for unit in units:
        sentences = split_sentences(unit.text)
        findings += check_text_rules(unit) + check_sentences(unit, sentences)
        if unit.kind in {"prose", "list"}:
            findings += check_prose_shape(unit, sentences)
    unique = {(f.level, f.line, f.rule, f.excerpt): f for f in findings}
    return sorted(unique.values(), key=lambda f: (f.line, f.level != "FAIL", f.rule))


def report(label: str, findings: list, fail_only: bool) -> int:
    fails = sum(f.level == "FAIL" for f in findings)
    print(label)
    for f in findings:
        if fail_only and f.level != "FAIL":
            continue
        print(f"  {f.level}  line {f.line}  {f.rule}")
        print(f"        \"{f.excerpt}\"")
        print(f"        Fix: {f.fix}")
    print(f"  {'FAIL' if fails else 'PASS'}: {fails} FAIL, {len(findings) - fails} WARN\n")
    return fails


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a draft against Danny's writing rules.")
    parser.add_argument("files", nargs="*", help="Markdown or text files. Reads stdin when omitted or '-'.")
    parser.add_argument("--fail-only", action="store_true", help="Hide WARN findings.")
    parser.add_argument("--skip-quotes", action="store_true",
                        help="Skip blockquote lines. Use when blockquotes hold quoted sources, not your draft.")
    args = parser.parse_args()

    total_fails = 0
    for target in args.files or ["-"]:
        try:
            if target == "-":
                label, text = "<stdin>", sys.stdin.read()
            else:
                label, text = target, Path(target).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as err:
            print(f"check_writing: cannot read {target}: {err}", file=sys.stderr)
            return 2
        total_fails += report(label, check_text(text, args.skip_quotes), args.fail_only)
    return 1 if total_fails else 0


if __name__ == "__main__":
    sys.exit(main())
