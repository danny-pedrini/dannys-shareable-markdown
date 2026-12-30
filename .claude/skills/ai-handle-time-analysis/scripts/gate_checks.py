#!/usr/bin/env python3
"""Script checks for each gate of ai-handle-time-analysis. Each subcommand prints PASS or FAIL lines with the eval ID,
exits 1 on any FAIL, and prints counts only (never message text, names or IDs). Run from the repo root.

  gate_checks.py preflight <run> --profile <profile.md> --entry <setup|time|failure-modes|report>   Gate 0, E1
  gate_checks.py sql-saved <run>                                                                    Gate 1, E2 E21 E22
  gate_checks.py tables <run>                                                                       Gate 2, E3 E4 E23
  gate_checks.py time <run>                                                                         Gate 3, E5
  gate_checks.py labels <run>                                                                       Gate 4, E7 E14
  gate_checks.py coverage <run>                                                                     Gate 5
  gate_checks.py agreement <run>                                                                    Gate 7, E9
  gate_checks.py names <run>                                                                        Gate 6, E14
  gate_checks.py report <run> --tool-log <session.jsonl> [--tool-log ...]                          Gate 9, E12 E13 E14 E15 E17 E19
  gate_checks.py push <run> --local <tab.md> --readback <readback.md>                               Gate 10
  gate_checks.py charts <run>                                                                       Step 12 fallback

File contracts are in references/run-folder-layout.md, "Tables the scripts read" and "run-config.json keys".
"""
import argparse
import csv
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fit import OUTCOMES, fnum, in_sample, load_config  # noqa: E402

STATE_ITEMS = ("window", "headline_effect", "experiment_key", "models")
STATE_MAX_AGE_DAYS = 7
MAX_UNACCOUNTED = 0.01  # share of drafted sends that may be unmatched, or lack a recorded model

FAILS = []


def ok(eval_id, msg):
    print("PASS %s: %s" % (eval_id, msg))


def bad(eval_id, msg):
    FAILS.append(eval_id)
    print("FAIL %s: %s" % (eval_id, msg))


def done():
    print("%d failures" % len(FAILS))
    sys.exit(1 if FAILS else 0)


def rows_of(path):
    path = Path(path)
    if not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def need(path, eval_id):
    r = rows_of(path)
    if r is None:
        bad(eval_id, "missing %s" % path)
        done()
    return r


# ---------- Gate 0 ----------
REQUIRED = {
    "setup": ["runs_root", "analysis plan", "failure-mode definition", "state sources", "model per draft",
              "key and table", "randomization unit", "clinician filter", "timer", "headline metric"],
    "time": ["draft text source", "population query", "similarity", "strip before comparing", "action type",
             "message type", "drafted sends per task"],
    "failure-modes": ["table", "partition column", "JSON paths", "catalog", "relabel prompt", "listing line",
                      "litellm reader", "step-up reader", "agreement threshold", "parent epics", "draft-to-send cap",
                      "placeholder rule keys"],
    "report": ["report Doc", "goal and its source link", "handle time per task", "drafted sends per task", "trace link format"],
}
ORDER = ["setup", "time", "failure-modes", "report"]


def profile_fields(text):
    fields = {}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"-\s*([^:]+?):\s*(.*)$", line)
        if m:
            value = m.group(2).strip()
            if not value and i + 1 < len(lines) and re.match(r"\s+-\s+\S", lines[i + 1]):
                value = "(list)"  # the value is a nested list on the next lines
            fields.setdefault(m.group(1).strip().strip("`"), value)
    return fields


def cmd_preflight(a):
    run = Path(a.run)
    prof = Path(a.profile)
    if not prof.exists():
        bad("E1", "profile not found: %s" % prof)
        done()
    fields = profile_fields(prof.read_text(encoding="utf-8"))
    wanted = []
    for e in ORDER[ORDER.index(a.entry):]:
        wanted += REQUIRED[e]
    blank = [f for f in wanted if f not in fields or not fields[f] or re.search(r"\bTBD\b", fields[f])]
    if blank:
        bad("E1", "%d profile fields are blank or missing: %s" % (len(blank), "; ".join(blank)))
    else:
        ok("E1", "%d profile fields filled" % len(wanted))
    pf = run / "preflight.json"
    if not pf.exists():
        bad("E1", "no preflight.json")
    else:
        tests = json.loads(pf.read_text())
        if not isinstance(tests, list) or not tests:
            bad("E1", "preflight.json is empty")
        else:
            failed = [t.get("tool", "?") + " " + t.get("resource", "") for t in tests if not t.get("ok")]
            if failed:
                bad("E1", "%d read tests failed: %s" % (len(failed), "; ".join(failed)))
            else:
                ok("E1", "%d read tests passed" % len(tests))
    probe = run / "data" / "probe"
    r = subprocess.run(["git", "check-ignore", "-q", str(probe)], capture_output=True)
    if r.returncode != 0:
        bad("E1", "the run's data/ folder is not gitignored")
    else:
        ok("E1", "data/ is gitignored")
    done()


# ---------- Gate 1 ----------
def cmd_sql_saved(a):
    run = Path(a.run)
    ver = run / "verification.md"
    if not ver.exists():
        bad("E2", "no verification.md")
        done()
    text = ver.read_text(encoding="utf-8")
    blocks = re.split(r"(?m)^### (?=\d+\.)", text)[1:]
    if not blocks:
        bad("E2", "verification.md has no numbered '### n.' answers")
    missing = 0
    for b in blocks:
        num = b.split(".", 1)[0]
        refs = re.findall(r"sql/([\w.-]+\.sql)", b)
        if not refs:
            bad("E2", "answer %s cites no sql/<name>.sql" % num)
            missing += 1
            continue
        for f in refs:
            q, res = run / "sql" / f, run / "sql" / (f[:-4] + ".result")
            if not q.exists() or not q.read_text().strip():
                bad("E2", "answer %s cites a missing or empty sql/%s" % (num, f))
                missing += 1
            elif not res.exists() or not res.read_text().strip():
                bad("E2", "answer %s: sql/%s has no .result" % (num, f))
                missing += 1
    if blocks and not missing:
        ok("E2", "%d answers, each with a saved query and result" % len(blocks))
    if not (run / "plan.md").exists():
        bad("E2", "no plan.md")
    cfg = load_config(run)
    check_state(run, cfg)
    check_arms(run, cfg)
    done()


def check_state(run, cfg):
    """E21: every default about the feature's current state was read from a named source for this run."""
    try:
        run_day = date.fromisoformat(run.resolve().name[:10])
    except ValueError:
        run_day = date.today()
    rows = {r.get("item"): r for r in cfg.get("state_read", [])}
    problems = []
    for item in STATE_ITEMS:
        r = rows.get(item) or {}
        if not str(r.get("value", "")).strip() or not str(r.get("source", "")).strip():
            problems.append("%s has no value or source" % item)
            continue
        try:
            read_day = date.fromisoformat(str(r.get("date", "")))
        except ValueError:
            problems.append("%s has no read date" % item)
            continue
        age = (run_day - read_day).days
        if read_day > date.today():
            problems.append("%s has a read date in the future" % item)
        elif age > STATE_MAX_AGE_DAYS:
            problems.append("%s was read %d days before the run" % (item, age))
    if problems:
        bad("E21", "run-config.json state_read: %s" % "; ".join(problems))
    else:
        ok("E21", "%d current-state items read from a named source" % len(STATE_ITEMS))


def check_arms(run, cfg):
    """E22: the arm source has rows for both arms in the run window."""
    if cfg.get("no_control_arm"):
        ok("E22", "no Control arm, as recorded in run-config.json")
        return
    q, res = run / "sql/arm_window.sql", run / "sql/arm_window.result"
    if not q.exists() or not res.exists():
        bad("E22", "no sql/arm_window.sql and .result")
        return
    found = dict(re.findall(r"(?mi)^(control|treatment)\s+(\d[\d,]*)", res.read_text()))
    counts = {k.lower(): int(v.replace(",", "")) for k, v in found.items()}
    empty = [a for a in ("control", "treatment") if not counts.get(a)]
    if empty:
        bad("E22", "no rows in the run window for: %s" % ", ".join(empty))
    else:
        ok("E22", "both arms have rows in the run window")


# ---------- Gate 2 ----------
def first_int(text):
    m = re.search(r"-?\d[\d,]*", text)
    return int(m.group(0).replace(",", "")) if m else None


def cmd_tables(a):
    run = Path(a.run)
    cfg = load_config(run)
    tdir = run / "data/tables"
    tables = sorted(tdir.glob("*.csv")) if tdir.exists() else []
    if not tables:
        bad("E3", "no tables in data/tables/")
        done()
    script_made = {"fit_providers", "fm_members", "habitual_rewriters"}
    for t in tables:
        if t.stem in script_made:
            continue
        rows = rows_of(t)
        res = run / "sql" / ("%s_count.result" % t.stem)
        if not res.exists():
            bad("E3", "%s has no sql/%s_count.result" % (t.name, t.stem))
            continue
        want = first_int(res.read_text())
        if want != len(rows):
            bad("E3", "%s has %d rows; its count query says %s" % (t.name, len(rows), want))
        else:
            ok("E3", "%s row count %d matches its count query" % (t.name, len(rows)))
    at = rows_of(tdir / "analysis_table.csv")
    if at is None:
        bad("E3", "no analysis_table.csv")
        done()
    ids = [r["message_id"] for r in at]
    if len(ids) != len(set(ids)):
        bad("E3", "analysis_table.csv has %d duplicate message IDs" % (len(ids) - len(set(ids))))
    empty = sum(1 for r in at if not r.get("outcome"))
    if empty:
        bad("E3", "%d rows have no outcome" % empty)
    else:
        ok("E3", "IDs unique and every row has an outcome")
    check_drafted(run, at)
    pats = cfg.get("strip_patterns", [])
    cols = [c for c in ("draft_compared", "sent_compared") if at and c in at[0]]
    if not pats:
        bad("E4", "run-config.json has no strip_patterns")
    elif len(cols) < 2:
        bad("E4", "analysis_table.csv lacks draft_compared and sent_compared")
    else:
        hits = 0
        rx = [re.compile(p, re.S) for p in pats]
        for r in at:
            for c in cols:
                if any(x.search(r.get(c) or "") for x in rx):
                    hits += 1
        if hits:
            bad("E4", "%d compared texts still match a strip pattern" % hits)
        else:
            ok("E4", "no compared text matches any of %d strip patterns" % len(pats))
        th = cfg.get("thresholds", {"accepted": 0.95, "replaced": 0.3})
        wrong = 0
        for r in at:
            j = fnum(r.get("jaccard"))
            if j is None or r["outcome"] not in ("accepted", "edited", "replaced"):
                continue
            want = "accepted" if j >= th["accepted"] else ("replaced" if j < th["replaced"] else "edited")
            wrong += want != r["outcome"]
        if wrong:
            bad("E4", "%d outcomes disagree with their Jaccard and the thresholds" % wrong)
    check_sample(cfg, at)
    done()


def check_drafted(run, at):
    """E3: every drafted send is accounted for and names its model."""
    listed = set(OUTCOMES) | {"control", "no_draft"}
    other = sum(1 for r in at if r.get("outcome") and r["outcome"] not in listed)
    if other:
        bad("E3", "%d rows have an outcome outside accepted, edited, replaced, control and no_draft" % other)
    drafted = [r for r in at if r["outcome"] in OUTCOMES]
    if not drafted:
        return
    blank = sum(1 for r in drafted if not r.get("model"))
    unknown = sum(1 for r in drafted if r.get("model") == "unknown")
    if blank or unknown > MAX_UNACCOUNTED * len(drafted):
        bad("E3", "of %d drafted rows, %d have no model and %d say unknown" % (len(drafted), blank, unknown))
    else:
        ok("E3", "every drafted row names its model")
    res = run / "sql/draft_match.result"
    text = res.read_text() if res.exists() else ""
    found = {k.lower(): int(v.replace(",", "")) for k, v in re.findall(r"(?mi)^(asked|unmatched)\s+(\d[\d,]*)", text)}
    asked, unmatched = found.get("asked"), found.get("unmatched")
    if asked is None or unmatched is None:
        bad("E3", "no sql/draft_match.result with asked and unmatched lines")
    elif asked - unmatched != len(drafted):
        bad("E3", "%d asked less %d unmatched is not the %d drafted rows" % (asked, unmatched, len(drafted)))
    elif unmatched > MAX_UNACCOUNTED * asked:
        bad("E3", "%d of %d drafted sends are unmatched" % (unmatched, asked))
    else:
        ok("E3", "%d drafted sends asked, %d unmatched, all accounted for" % (asked, unmatched))


def check_sample(cfg, at):
    """E23: a labeled sample is drawn at the recorded rate, and every sampled draft has its text."""
    drafted = [r for r in at if r["outcome"] in OUTCOMES]
    sample, has_col = cfg.get("sample"), bool(at) and "in_sample" in at[0]
    if not sample and not has_col:
        ok("E23", "no sample; all %d drafted sends are labeled" % len(drafted))
        return
    if not (sample or {}).get("per_10000") or not has_col or not drafted:
        bad("E23", "a labeled sample needs run-config.json sample.per_10000, an in_sample column and drafted rows")
        return
    p, n = sample["per_10000"] / 10000.0, len(drafted)
    picked = [r for r in drafted if in_sample(r)]
    if abs(len(picked) / n - p) > 3 * (p * (1 - p) / n) ** 0.5 + 1.0 / n:
        bad("E23", "%d of %d drafted sends are in the sample; the recorded rate is %.4f" % (len(picked), n, p))
        return
    blank = sum(1 for r in picked if not r.get("draft_compared") or not r.get("sent_compared"))
    if blank:
        bad("E23", "%d sampled drafted sends lack compared text" % blank)
    else:
        ok("E23", "%d of %d drafted sends sampled, all with text" % (len(picked), n))


# ---------- Gate 3 ----------
def cmd_time(a):
    run = Path(a.run)
    eff = need(run / "time/outcome_effects.csv", "E5")
    off = [r for r in eff if r.get("comparison") != "same_provider_control"]
    if off:
        bad("E5", "%d outcome rows use another comparison" % len(off))
    else:
        ok("E5", "every outcome row compares with the same provider's Control sends")
    prov = need(run / "data/tables/fit_providers.csv", "E5")
    at = need(run / "data/tables/analysis_table.csv", "E5")
    roster = {r["provider_id"] for r in at if fnum(r.get("secs")) is not None}
    listed = {r["provider_id"] for r in prov}
    if roster != listed:
        bad("E5", "provider list differs from the roster by %d providers" % len(roster ^ listed))
    else:
        out = sum(1 for r in prov if r["outcome_included"] == "no")
        ok("E5", "%d providers in the roster, %d counted out and listed with a reason" % (len(roster), out))
    if any(r["outcome_included"] == "no" and not r["reason"] for r in prov):
        bad("E5", "an excluded provider has no reason")
    tr = json.loads((run / "time/time_results.json").read_text()) if (run / "time/time_results.json").exists() else None
    if tr is None:
        bad("E5", "no time_results.json")
        done()
    pt = tr["point"]
    defined = pt["A"] < 0 < pt["N"]
    if defined != (pt["breakeven"] is not None):
        bad("E5", "break-even is %s but A < 0 < N is %s" % ("set" if pt["breakeven"] is not None else "unset", defined))
    if tr["draws_kept"] < 0.95 * tr["draws_requested"]:
        bad("E5", "only %d of %d bootstrap draws kept" % (tr["draws_kept"], tr["draws_requested"]))
    else:
        ok("E5", "%d bootstrap draws kept, seed %s" % (tr["draws_kept"], tr["seed"]))
    tl = run / "time/task_level.json"
    if tl.exists():
        gap = json.loads(tl.read_text())["sum_check_max_abs"]
        (ok if gap <= 0.5 else bad)("E5", "task parts sum to handle time within %.2f s" % gap)
    done()


# ---------- Gate 4 ----------
def cmd_labels(a):
    run = Path(a.run)
    cfg = load_config(run)
    th = {"stage1": 0.15, "stage2": 0.10, "none_fits": 0.10, **cfg.get("label_qa", {})}
    qa = need(run / "time/label_qa.csv", "E7")
    rates = {}
    for r in qa:
        n = int(r["n_checked"])
        rates[r["stage"]] = (int(r["n_disagree"]) / n) if n else None
    asg = run / "data/jobs/assign/merged.jsonl"
    labs = {r["message_id"]: {t.strip() for t in r["edit_types"].split(";") if t.strip()}
            for r in need(run / "data/tables/edit_labels.csv", "E7")}
    if asg.exists():
        rows = [json.loads(l) for l in asg.read_text().splitlines() if l.strip()]
        none = dis = 0
        for r in rows:
            p = [k for k in r if k != "id"][0]
            t = r[p].get("type", "")
            if t == "NONE_FITS":
                none += 1
            elif t not in labs.get(r["id"], set()):
                dis += 1
        rates["none_fits"] = none / len(rows) if rows else None
        rates["stage3"] = dis / len(rows) if rows else None
    for stage in ("stage1", "stage2", "none_fits"):
        v = rates.get(stage)
        if v is None:
            bad("E7", "no %s rate" % stage)
        elif v > th[stage]:
            bad("E7", "%s rate %.3f is over %.2f" % (stage, v, th[stage]))
        else:
            ok("E7", "%s rate %.3f is at or under %.2f" % (stage, v, th[stage]))
    if "stage3" in rates and rates["stage3"] is not None:
        print("INFO stage3 disagreement %.3f (reported, no bar)" % rates["stage3"])
    leaks = 0
    for job in (run / "data/jobs").glob("*/audit.json"):
        audit = json.loads(job.read_text())
        leaks += sum(p.get("name_leak_flags", 0) for p in audit.get("passes", {}).values())
    (bad if leaks else ok)("E14", "%d possible name-leak flags in reader audits" % leaks)
    name_scan(run, [p for p in repo_files(run)], "E14")
    done()


# ---------- Gate 5 ----------
def cmd_coverage(a):
    run = Path(a.run)
    cfg = load_config(run)
    at = need(run / "data/tables/analysis_table.csv", "G5")
    drafted = {r["message_id"] for r in at if r["outcome"] in OUTCOMES and in_sample(r)}
    meta = need(run / "data/traces/metadata.csv", "G5")
    by = {r["message_id"]: r for r in meta}
    spans = int(cfg.get("spans_per_trace", 0))
    gaps = {r["message_id"]: r["reason"] for r in (rows_of(run / "fm/coverage-gaps.csv") or []) if r.get("reason")}
    covered = unexplained = 0
    for m in drafted:
        r = by.get(m)
        good = r is not None and (not spans or int(r.get("span_count") or 0) == spans) and r.get("draft_match") in ("1", "true", "yes")
        if good:
            covered += 1
        elif m not in gaps:
            unexplained += 1
    if unexplained:
        bad("G5", "%d drafted sends have no matching trace and no listed reason" % unexplained)
    else:
        ok("G5", "%d of %d drafted sends covered; %d gaps listed with a reason" % (covered, len(drafted), len(drafted) - covered))
    done()


# ---------- Gate 7 ----------
def cmd_agreement(a):
    run = Path(a.run)
    cfg = load_config(run)
    ag = {"threshold": 0.90, "sample": 10, **cfg.get("agreement", {})}
    counts = need(run / "fm/counts.csv", "E9")
    plan = {r["key"]: int(r["sample"]) for r in (rows_of(run / "fm/agreement_plan.csv") or [])}
    mpath = run / "data/jobs/agreement/merged.jsonl"
    verdicts = {}
    if mpath.exists():
        for l in mpath.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                p = [k for k in r if k != "id"][0]
                key = r["id"].split("::", 1)[1]
                verdicts.setdefault(key, []).append(r[p]["verdict"])
    out = []
    for r in counts:
        if r["above_line"] != "yes" or r["source"] != "relabel":
            continue
        v = verdicts.get(r["key"], [])
        need_n = min(ag["sample"], int(r["drafts"]))
        right = v.count("right")
        rate = right / len(v) if v else 0.0
        status = "pass" if (len(v) >= need_n and rate >= ag["threshold"]) else "held"
        out.append(dict(key=r["key"], sample_n=len(v), planned=plan.get(r["key"], ""), right=right,
                        borderline=v.count("borderline"), wrong=v.count("wrong"), agreement=round(rate, 4), status=status))
        if len(v) < need_n:
            bad("E9", "%s has %d of %d sampled verdicts; marked held" % (r["key"], len(v), need_n))
    with open(run / "fm/agreement.csv", "w", newline="", encoding="utf-8") as fh:
        cols = ["key", "sample_n", "planned", "right", "borderline", "wrong", "agreement", "status"]
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    held = [r["key"] for r in out if r["status"] == "held"]
    ok("E9", "%d keys above the line checked at %.0f%%; %d passed, %d held: %s"
       % (len(out), ag["threshold"] * 100, len(out) - len(held), len(held), ", ".join(held) or "none"))
    done()


# ---------- name scan, shared ----------
def repo_files(run):
    out = []
    for p in Path(run).rglob("*"):
        if p.is_file() and "data" not in p.relative_to(run).parts[:1] and p.suffix in (".md", ".csv", ".json", ".txt", ".sql", ".result"):
            out.append(p)
    return out


def name_scan(run, files, eval_id):
    names_file = Path(run) / "data/scrub/names.txt"
    names = []
    if names_file.exists():
        names = [n.strip() for n in names_file.read_text(encoding="utf-8").splitlines() if len(n.strip()) >= 3]
    pats = [re.compile(r"\b(?:Hi|Hello|Hey|Dear)\s+[A-Z][a-z]+\b"), re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
            re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")]
    rx_names = re.compile(r"\b(?:%s)\b" % "|".join(re.escape(n) for n in names)) if names else None
    hits = 0
    for f in files:
        t = f.read_text(encoding="utf-8", errors="ignore")
        hits += sum(len(p.findall(t)) for p in pats)
        if rx_names:
            hits += len(rx_names.findall(t))
    if not names_file.exists():
        bad(eval_id, "no data/scrub/names.txt from the scrub step, so the name list scan could not run")
    (bad if hits else ok)(eval_id, "name scan over %d files: %d hits" % (len(files), hits))


# ---------- Gate 9 ----------
NUM = re.compile(r"(?<![\w.])[-+\u2212]?\d[\d,]*(?:\.\d+)?%?")


def number_variants(v):
    out = set()
    for d in range(0, 4):
        s = ("%." + str(d) + "f") % v
        out.add(s)
        out.add(s.lstrip("-"))
        if abs(v) >= 1000:
            out.add(("{:,.%df}" % d).format(v).lstrip("-"))
    return out


def strip_allowed(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)  # link targets
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\b[A-Z][A-Z0-9]+-\d+\b", "", text)  # ticket keys
    text = re.sub(r"\b(?:19|20)\d{2}-\d{2}-\d{2}\b", "", text)
    text = re.sub(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}(?:, \d{4})?", "", text)
    text = re.sub(r"\b(?:19|20)\d{2}\b", "", text)
    text = re.sub(r"(?m)^#+ .*$", "", text)  # headings carry section numbers
    return text


def cmd_report(a):
    run = Path(a.run)
    rep = run / "report"
    files = [rep / f for f in ("tab-1.md", "tab-2.md", "ticket-ready.md")]
    missing = [f.name for f in files if not f.exists()]
    if missing:
        bad("E13", "missing %s" % ", ".join(missing))
        done()
    nums = json.loads((rep / "report_numbers.json").read_text())["numbers"]
    allowed = set()
    for v in nums.values():
        allowed |= number_variants(v["value"])
    al = rep / "allowed-numbers.txt"
    extra = set()
    if al.exists():
        for line in al.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                extra.add(line.split()[0])
    # E12: every seconds value in the numbers file has a basis; failure-mode seconds are counted, ceiling or kept_only
    nob = [k for k, v in nums.items() if v["unit"] == "seconds" and k.startswith("fm.") and v["basis"] not in ("counted", "ceiling", "kept_only")]
    (bad if nob else ok)("E12", "%d failure-mode seconds values without a counted or ceiling basis" % len(nob))
    unlabeled = 0
    for f in (rep / "tab-1.md", rep / "ticket-ready.md"):
        for line in f.read_text(encoding="utf-8").splitlines():
            if re.search(r"\d\s*(?:s\b|sec|seconds)", line) and not re.search(r"counted|ceiling|kept", line, re.I):
                unlabeled += 1
    (bad if unlabeled else ok)("E12", "%d lines in the failure-mode tab or ticket list show seconds with no counted or ceiling label" % unlabeled)
    # E13
    stray = 0
    for f in files:
        text = strip_allowed(f.read_text(encoding="utf-8"))
        text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(">"))  # example blocks
        for m in NUM.findall(text):
            s = m.replace("\u2212", "-").rstrip("%").lstrip("+")
            if s.lstrip("-") in allowed or s in allowed or m in extra or s in extra:
                continue
            stray += 1
    (bad if stray else ok)("E13", "%d numbers in the report are not in report_numbers.json or the allow list" % stray)
    # E14: name scan plus examples copied from the de-identified file
    name_scan(run, sorted(set(files) | set(repo_files(run))), "E14")
    ex = run / "examples-deidentified.md"
    exnorm = re.sub(r"\s+", " ", ex.read_text(encoding="utf-8")) if ex.exists() else ""
    off = 0
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith(">"):
                body = re.sub(r"\s+", " ", line.lstrip()[1:].strip())
                if body and body not in exnorm:
                    off += 1
    (bad if off else ok)("E14", "%d example lines not copied from examples-deidentified.md" % off)
    # E15: the ranked table matches the approved list, and no recount is pending
    appr = [r for r in (rows_of(run / "fm/ranking-approved.csv") or []) if r.get("include", "yes") == "yes"]
    labels = [r["report_label"].lower() for r in appr]
    tab = (rep / "tab-1.md").read_text(encoding="utf-8")
    m = re.search(r"(?im)^#+ .*ranked.*$", tab)
    trows = []
    if m:
        after = tab[m.end():].splitlines()
        started = False
        for l in after:
            if l.strip().startswith("|"):
                started = True
                trows.append(l)
            elif started:
                break
    data = [l.lower() for l in trows[2:]]
    if not appr:
        bad("E15", "no approved rows in fm/ranking-approved.csv")
    elif len(data) != len(labels) or any(lab not in row for lab, row in zip(labels, data)):
        bad("E15", "the ranked table has %d rows; the approved list has %d, or the order differs" % (len(data), len(labels)))
    else:
        ok("E15", "ranked table matches the %d approved rows in order" % len(labels))
    st = (run / "STATUS.md").read_text(encoding="utf-8") if (run / "STATUS.md").exists() else ""
    if re.search(r"(?i)recount (?:pending|open)|pending recount", st):
        bad("E15", "STATUS.md shows a pending recount")
    # E17
    hits = 0
    for f in files:
        t = re.sub(r"\]\([^)]*\)", "]", f.read_text(encoding="utf-8"))
        hits += len(re.findall(r"[\w/-]+\.md\b|\b[LR]-\d{2,3}\b|\bGate \d+\b|\bstep\d+\w*\.py\b|\b\w+\.py\b", t))
        raw = f.read_text(encoding="utf-8")
        unlinked = [k for k in re.findall(r"(?<![\[/\w])([A-Z][A-Z0-9]+-\d+)\b", raw)
                    if not re.search(r"\[%s\]\(" % re.escape(k), raw)]
        hits += len(unlinked)
    (bad if hits else ok)("E17", "%d repo paths, ledger or gate IDs, script names or unlinked ticket keys" % hits)
    # E19
    logs = a.tool_log or []
    if not logs or not all(Path(p).exists() for p in logs):
        bad("E19", "a session tool log is missing (give --tool-log once per entry-point session)")
    else:
        writes = 0
        for p in logs:
            t = Path(p).read_text(encoding="utf-8", errors="ignore")
            writes += len(re.findall(r'"name"\s*:\s*"[^"]*(?:createJiraIssue|editJiraIssue|addCommentToJiraIssue|addOrEditJiraIssueComment|'
                                     r'transitionJiraIssue|createIssueLink|addWorklogToJiraIssue|executeWrite|executeDestructive)"', t))
        (bad if writes else ok)("E19", "%d Jira write calls in %d session logs" % (writes, len(logs)))
    done()


# ---------- Gate 6 ----------
def cmd_names(a):
    run = Path(a.run)
    leaks = 0
    for job in (run / "data/jobs").glob("*/audit.json"):
        audit = json.loads(job.read_text())
        leaks += sum(p.get("name_leak_flags", 0) for p in audit.get("passes", {}).values())
    (bad if leaks else ok)("E14", "%d possible name-leak flags in reader audits" % leaks)
    name_scan(run, repo_files(run), "E14")
    done()


# ---------- Gate 10 ----------
def shape(text):
    lines = text.splitlines()
    heads = [re.sub(r"\s+", " ", l.lstrip("#").strip()).lower() for l in lines if re.match(r"#{1,6} ", l)]
    tables, cur = [], 0
    for l in lines + [""]:
        if l.strip().startswith("|"):
            cur += 1
        elif cur:
            tables.append(cur - 1 if cur > 1 else cur)  # minus the separator row
            cur = 0
    links = len(re.findall(r"\]\(https?://", text))
    return heads, tables, links


def cmd_push(a):
    loc, rb = Path(a.local), Path(a.readback)
    if not loc.exists() or not rb.exists():
        bad("G10", "missing local file or readback")
        done()
    h1, t1, l1 = shape(loc.read_text(encoding="utf-8"))
    h2, t2, l2 = shape(rb.read_text(encoding="utf-8"))
    (ok if h1 == h2 else bad)("G10", "headings: %d local, %d read back" % (len(h1), len(h2)))
    (ok if t1 == t2 else bad)("G10", "tables and rows: local %s, read back %s" % (t1, t2))
    (ok if l1 == l2 else bad)("G10", "links: %d local, %d read back" % (l1, l2))
    done()


# ---------- charts fallback ----------
def cmd_charts(a):
    run = Path(a.run)
    svgs = sorted((run / "report/charts").glob("*.svg"))
    if not svgs:
        bad("CH", "no SVG charts in report/charts/")
        done()
    for s in svgs:
        root = ET.parse(s).getroot()
        W = fnum(str(root.get("width", "0")).replace("px", "")) or fnum((root.get("viewBox") or "0 0 0 0").split()[2]) or 0
        over = 0
        for el in root.iter():
            if not el.tag.endswith("text"):
                continue
            txt = "".join(el.itertext()).strip()
            x = fnum(el.get("x")) or 0.0
            size = fnum(str(el.get("font-size", "12")).replace("px", "")) or 12.0
            w = len(txt) * size * 0.6
            anchor = el.get("text-anchor", "start")
            left = x - (w if anchor == "end" else w / 2 if anchor == "middle" else 0)
            if left < 0 or left + w > W:
                over += 1
        (bad if over else ok)("CH", "%s: %d text boxes estimated outside the chart (layout unverified)" % (s.name, over))
    done()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["preflight", "sql-saved", "tables", "time", "labels", "coverage", "names", "agreement", "report", "push", "charts"])
    ap.add_argument("run", nargs="?")
    ap.add_argument("--profile")
    ap.add_argument("--entry", choices=ORDER, default="setup")
    ap.add_argument("--tool-log", action="append")
    ap.add_argument("--local")
    ap.add_argument("--readback")
    a = ap.parse_args()
    if a.cmd != "push" and not a.run:
        sys.exit("Give the run folder.")
    if a.cmd == "preflight" and not a.profile:
        sys.exit("preflight needs --profile")
    {"preflight": cmd_preflight, "sql-saved": cmd_sql_saved, "tables": cmd_tables, "time": cmd_time, "labels": cmd_labels,
     "coverage": cmd_coverage, "names": cmd_names, "agreement": cmd_agreement, "report": cmd_report, "push": cmd_push, "charts": cmd_charts}[a.cmd](a)


if __name__ == "__main__":
    main()
