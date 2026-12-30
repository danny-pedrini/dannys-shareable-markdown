#!/usr/bin/env python3
"""Failure-mode counts, sizing, ranking and the report numbers file. Standard library only. Prints counts only.

  python3 size_and_rank.py <run> --count          # Step 9: fm/counts.csv and data/tables/fm_members.csv
  python3 size_and_rank.py <run> --sample         # Step 10: the agreement job in data/jobs/agreement/
  python3 size_and_rank.py <run> --stepup <KEY>   # Step 10: a step-up relabel job for one held key
  python3 size_and_rank.py <run>                  # Step 11: fm/ranking.csv and fm/ranking_union.csv
  python3 size_and_rank.py <run> --check          # Gate 8: evals E10 and E12
  python3 size_and_rank.py <run> --numbers        # Step 12: report/report_numbers.json

Definitions (references/method-failure-modes.md, "Definitions the report and scripts share"):
  member        a draft with the key at fit "yes" in the count pass (or by rule), that the provider kept and edited, or
                replaced when the catalog marks the key rewrite_ok and the provider is not a habitual rewriter
  counted secs  per draft, the average over its edit types of each type's seconds from the all-drafts edit-type fit,
                clipped at zero; unchanged drafts count zero
  ceiling secs  per draft, the larger of counted and the gap between its capped draft-to-send time and the mean of the same
                provider's accepted drafts with the same action (then the provider's accepted drafts, then the action's,
                each needing at least 2 drafts), clipped at zero
  share         seconds / drafted sends in window * drafted sends per task / handle seconds per task * 100
  union         each draft counted once, at its largest counted and its largest ceiling seconds
Counted and ceiling are never added together. Column names always carry their basis.
File contracts are in references/run-folder-layout.md, "Tables the scripts read".
"""
import argparse
import collections
import json
import random
import re
import shutil
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fit import OUTCOMES, fnum, in_sample, jeffreys_low, load_config, read_csv, write_csv  # noqa: E402

LINE = {"min_drafts": 10, "min_providers": 5, "max_top_share": 0.40}
RATE = {"floor": 0.10, "level": 0.95}
WATCH = {"low": 0.05, "min_providers": 3}
AGREE = {"threshold": 0.90, "sample": 10}


def cfg_of(run):
    c = load_config(run)
    c.setdefault("count_pass", "p1")
    c.setdefault("cross_pass", "p2")
    c.setdefault("rule_keys", {})
    c.setdefault("accepted_drafts_labeled", False)
    c["listing_line"] = {**LINE, **c.get("listing_line", {})}
    c["rate_floor"] = {**RATE, **c.get("rate_floor", {})}
    c["watch"] = {**WATCH, **c.get("watch", {})}
    c["agreement"] = {**AGREE, **c.get("agreement", {})}
    c.setdefault("step_up", {})
    return c


def catalog(run):
    rows = read_csv(run / "fm/catalog.csv", ["key", "report_label", "owner", "kind", "rewrite_ok"])
    bad = [r["key"] for r in rows if r["kind"] not in ("model", "input_issue", "known_cost")]
    if bad:
        sys.exit("Stopped. catalog.csv kind must be model, input_issue or known_cost: %s" % ", ".join(bad))
    return {r["key"]: r for r in rows}


def analysis(run):
    rows = read_csv(run / "data/tables/analysis_table.csv", ["message_id", "provider_id", "outcome", "secs", "action", "task_type"])
    return {r["message_id"]: r for r in rows if in_sample(r)}


def scope_numbers(run, put):
    """Window and sample sizes, plus outcomes and failure-mode counts by the model that wrote the draft."""
    src = "data/tables/analysis_table.csv"
    rows = read_csv(run / src, ["message_id", "outcome"])
    drafted = [r for r in rows if r["outcome"] in OUTCOMES]
    put("scope.drafted_sends_window", len(drafted), "count", "count", src)
    put("scope.drafted_sends_labeled_frame", sum(1 for r in drafted if in_sample(r)), "count", "count", src)
    model_of = {r["message_id"]: r["model"].replace(".", "_") for r in drafted if r.get("model")}
    if not model_of:
        return
    for r in drafted:
        r["_m"] = model_of.get(r["message_id"])
    for m in sorted(set(model_of.values())):
        mine = [r for r in drafted if r["_m"] == m]
        put("scope.model.%s.drafted_sends" % m, len(mine), "count", "count", src)
        for o in OUTCOMES:
            put("scope.model.%s.%s_sends" % (m, o), sum(1 for r in mine if r["outcome"] == o), "count", "count", src)
        put("scope.model.%s.labeled_frame" % m, sum(1 for r in mine if in_sample(r)), "count", "count", src)
    members = run / "data/tables/fm_members.csv"
    if not members.exists():
        return
    by_key = collections.Counter((r["key"], model_of.get(r["message_id"])) for r in read_csv(members, ["message_id", "key"]))
    for (key, m), n in sorted(by_key.items(), key=str):
        if m:
            put("fm.%s.model.%s.drafts" % (key, m), n, "count", "count", "data/tables/fm_members.csv")


def merged(path):
    if not path.exists():
        sys.exit("Stopped. Missing %s. Run the audit and merge first." % path)
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def labels_by_key(rows, p):
    yes, part = collections.defaultdict(set), collections.defaultdict(set)
    other = collections.Counter()
    for r in rows:
        if p not in r:
            sys.exit("Stopped. merged.jsonl has no pass %s for an input. Merge that pass first." % p)
        for c in r[p].get("changes", []):
            k = c.get("key", "")
            if k in ("NONE", "PREFERENCE") or k.startswith(("NEW:", "PREFERENCE:")):
                other[k] += 1
                continue
            (yes if c.get("fit") == "yes" else part)[k].add(r["id"])
    return yes, part, other


def habitual(run):
    p = run / "data/tables/habitual_rewriters.csv"
    return {r["provider_id"] for r in read_csv(p, ["provider_id"])} if p.exists() else set()


def exceptions(run):
    """Lines like: - KEY | 2026-12-04 | list | "Danny's words". Action is list or veto."""
    out = {}
    p = run / "exceptions.md"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*-\s*([A-Z0-9_]+)\s*\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(list|veto)\s*\|\s*(.+\S)", line)
            if m:
                out.setdefault(m.group(1), {})[m.group(3)] = dict(date=m.group(2), words=m.group(4))
    return out


def share(secs, c):
    s = c["sizing"]
    return secs / float(s["drafted_sends"]) * float(s["drafted_sends_per_task"]) / float(s["handle_secs_per_task"]) * 100


# ---------- Step 9: counts ----------
def cmd_count(run, c):
    cat = catalog(run)
    tab = analysis(run)
    hab = habitual(run)
    relabel = merged(run / "data/jobs/relabel/merged.jsonl")
    yes, part, other = labels_by_key(relabel, c["count_pass"])
    cross = labels_by_key(relabel, c["cross_pass"])[0] if all(c["cross_pass"] in r for r in relabel) else None
    for key, spec in c["step_up"].items():
        folder, p = spec.split(":")
        su = merged(run / "data/jobs" / folder / "merged.jsonl")
        y2, p2, _ = labels_by_key(su, p)
        yes[key], part[key] = y2.get(key, set()), p2.get(key, set())
    for key, ph in c["rule_keys"].items():
        hits = set()
        for m, r in tab.items():
            if r["outcome"] in ("edited", "replaced") and ph in r.get("filled_draft", "") and ph not in r.get("sent_text", ""):
                hits.add(m)
        if not any("filled_draft" in r for r in tab.values()):
            sys.exit("Stopped. Rule keys need filled_draft and sent_text in analysis_table.csv.")
        yes[key], part[key] = hits, set()
    unknown = sorted(k for k in yes if k not in cat)
    if unknown:
        sys.exit("Stopped. %d keys with labels are missing from fm/catalog.csv: %s" % (len(unknown), ", ".join(unknown)))
    sit = {}
    if c["accepted_drafts_labeled"]:
        for r in read_csv(run / "fm/situations.csv", ["key", "situation_drafts", "top_provider_situation_drafts"]):
            sit[r["key"]] = r
    rows, members = [], []
    L, W = c["listing_line"], c["watch"]
    for key in sorted(cat):
        meta = cat[key]
        src = "rule" if key in c["rule_keys"] else "relabel"
        mem = []
        for m in yes.get(key, set()):
            r = tab.get(m)
            if r is None:
                sys.exit("Stopped. A labeled draft is missing from analysis_table.csv.")
            if r["outcome"] == "edited" or (r["outcome"] == "replaced" and meta["rewrite_ok"] == "yes" and r["provider_id"] not in hab):
                mem.append(m)
        prov = collections.Counter(tab[m]["provider_id"] for m in mem)
        top = max(prov.values()) if prov else 0
        n = len(mem)
        top_share = top / n if n else 0.0
        kept = sum(1 for m in mem if tab[m]["outcome"] == "edited")
        agree = ""
        if cross is not None and src == "relabel" and yes.get(key):
            agree = round(len(yes[key] & cross.get(key, set())) / len(yes[key]), 4)
        low = ""
        if c["accepted_drafts_labeled"]:
            s = sit.get(key)
            if s is None:
                sys.exit("Stopped. The rate floor needs a situations.csv row for %s." % key)
            sn, tn = int(s["situation_drafts"]), int(s["top_provider_situation_drafts"])
            low = round(min(jeffreys_low(n, sn, c["rate_floor"]["level"]),
                            jeffreys_low(n - top, sn - tn, c["rate_floor"]["level"])), 4)
            above = low >= c["rate_floor"]["floor"]
            watch = (not above) and low >= W["low"] and len(prov) >= W["min_providers"]
        else:
            above = n >= L["min_drafts"] and len(prov) >= L["min_providers"] and top_share <= L["max_top_share"]
            watch = (not above) and len(prov) >= W["min_providers"]
        rows.append(dict(key=key, source=src, report_label=meta["report_label"], owner=meta["owner"], kind=meta["kind"],
                         drafts=n, yes_all=len(yes.get(key, set())), partial=len(part.get(key, set())), providers=len(prov),
                         top_provider_share=round(top_share, 4), kept=kept, replaced=n - kept, cross_pass_agree=agree,
                         jeffreys_low=low, above_line="yes" if above else "no", watch="yes" if watch else "no"))
        for m in mem:
            members.append(dict(message_id=m, key=key, source=src, outcome=tab[m]["outcome"], provider_id=tab[m]["provider_id"]))
    write_csv(run / "fm/counts.csv", rows)
    write_csv(run / "data/tables/fm_members.csv", members, ["message_id", "key", "source", "outcome", "provider_id"])
    write_csv(run / "fm/other_tags.csv", [dict(tag=k, changes=v) for k, v in other.most_common()], ["tag", "changes"])
    print("counts: %d keys, %d above the line, %d on Watch, %d member rows; floor %s"
          % (len(rows), sum(r["above_line"] == "yes" for r in rows), sum(r["watch"] == "yes" for r in rows), len(members),
             "rate" if c["accepted_drafts_labeled"] else "listing line"))


# ---------- Step 10: agreement sample and step-up ----------
def relabel_records(run):
    recs = {}
    for path in sorted((run / "data/jobs/relabel/inputs").glob("batch_*.md")):
        for chunk in re.split(r"(?m)^(?=## ID )", path.read_text(encoding="utf-8")):
            m = re.match(r"## ID (\S+) ", chunk)
            if m:
                recs[m.group(1)] = chunk.strip()
    if not recs:
        sys.exit("Stopped. No relabel input records in data/jobs/relabel/inputs/.")
    return recs


AGREE_PROMPT = """You check labels another model made. Each record holds a draft, what the provider sent, the label (a
catalog key with its quote) and the catalog entry. Judge whether the label is right for this draft: the situation is
true, the draft did not already do what the entry asks, and the change adds what the entry asks for.
Output one JSON line per record: {"id": "<the record id>", "verdict": "right" | "borderline" | "wrong",
"reason": "<one line that quotes the record>"}. Nothing else.
"""


def cmd_sample(run, c):
    counts = read_csv(run / "fm/counts.csv", ["key", "source", "above_line"])
    mem = collections.defaultdict(list)
    for r in read_csv(run / "data/tables/fm_members.csv", ["message_id", "key"]):
        mem[r["key"]].append(r["message_id"])
    cat = catalog(run)
    recs = relabel_records(run)
    relabel = {r["id"]: r for r in merged(run / "data/jobs/relabel/merged.jsonl")}
    rng = random.Random(c.get("seed", 20261201))
    job = run / "data/jobs/agreement"
    (job / "inputs").mkdir(parents=True, exist_ok=True)
    ids, chunks, plan = [], [], []
    for r in counts:
        if r["above_line"] != "yes" or r["source"] != "relabel":
            continue
        pool = sorted(mem[r["key"]])
        pick = rng.sample(pool, min(c["agreement"]["sample"], len(pool)))
        plan.append(dict(key=r["key"], pool=len(pool), sample=len(pick)))
        for m in pick:
            if m not in recs:
                sys.exit("Stopped. A sampled draft has no relabel input record.")
            lab = [ch for ch in relabel[m][c["count_pass"]].get("changes", []) if ch.get("key") == r["key"]]
            quote = lab[0].get("quote", "") if lab else ""
            body = recs[m].split("\n", 1)[1] if "\n" in recs[m] else ""
            definition = cat[r["key"]].get("definition", cat[r["key"]]["report_label"])
            cid = "%s::%s" % (m, r["key"])
            ids.append(cid)
            chunks.append("## ID %s \n%s\n<<LABEL>> key: %s, fit: yes, quote: %s\n<<CATALOG>> %s\n" % (cid, body, r["key"], quote, definition))
    for n in range(0, len(chunks), 40):
        (job / "inputs" / ("batch_%02d.md" % (n // 40 + 1))).write_text("\n".join(chunks[n:n + 40]), encoding="utf-8")
    (job / "ids.txt").write_text("\n".join(ids) + "\n")
    (job / "job.json").write_text(json.dumps({"required": ["verdict", "reason"],
                                              "enums": {"verdict": ["right", "borderline", "wrong"]}, "per_call": 5}))
    if not (job / "PROMPT-system.md").exists():
        (job / "PROMPT-system.md").write_text(AGREE_PROMPT)
    write_csv(run / "fm/agreement_plan.csv", plan, ["key", "pool", "sample"])
    print("agreement job: %d keys, %d sampled labels" % (len(plan), len(ids)))


def cmd_stepup(run, c, key):
    src = run / "data/jobs/relabel"
    relabel = merged(src / "merged.jsonl")
    yes, part, _ = labels_by_key(relabel, c["count_pass"])
    cand = sorted(yes.get(key, set()) | part.get(key, set()))
    if not cand:
        sys.exit("Stopped. %s has no candidate drafts in the count pass." % key)
    recs = relabel_records(run)
    job = run / "data/jobs" / ("relabel-stepup-%s" % key)
    (job / "inputs").mkdir(parents=True, exist_ok=True)
    for n in range(0, len(cand), 40):
        (job / "inputs" / ("batch_%02d.md" % (n // 40 + 1))).write_text("\n\n".join(recs[m] for m in cand[n:n + 40]) + "\n", encoding="utf-8")
    (job / "ids.txt").write_text("\n".join(cand) + "\n")
    for f in ("PROMPT-system.md", "job.json", "keys.txt"):
        if (src / f).exists():
            shutil.copy(src / f, job / f)
    print("step-up job for %s: %d candidate drafts (yes or partial in the count pass)" % (key, len(cand)))


# ---------- Step 11: size and rank ----------
def draft_seconds(run, c, tab):
    coefs = {}
    for r in read_csv(run / "time/edit_type_seconds.csv", ["read", "term", "coef"]):
        if r["read"] == "all_drafts" and r["term"] != "changed" and fnum(r["coef"]) is not None:
            coefs[r["term"]] = float(r["coef"])
    types = {}
    for r in read_csv(run / "data/tables/edit_labels.csv", ["message_id", "edit_types"]):
        types[r["message_id"]] = [t.strip() for t in r["edit_types"].split(";") if t.strip()]
    cap = float(c["secs_cap"])

    def sec(m):
        v = fnum(tab[m]["secs"])
        return None if v is None else min(v, cap)
    pa, p, a = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for m, r in tab.items():
        if r["outcome"] == "accepted" and sec(m) is not None:
            pa[(r["provider_id"], r["action"])].append(sec(m))
            p[r["provider_id"]].append(sec(m))
            a[r["action"]].append(sec(m))

    def counted(m):
        if tab[m]["outcome"] == "accepted":
            return 0.0
        vals = [coefs[t] for t in types.get(m, []) if t in coefs]
        return max(statistics.mean(vals), 0.0) if vals else 0.0

    def ceiling(m):
        x = sec(m)
        base = counted(m)
        if x is None:
            return base
        r = tab[m]
        for ref in (pa.get((r["provider_id"], r["action"])), p.get(r["provider_id"]), a.get(r["action"])):
            if ref and len(ref) >= 2:
                return max(base, x - statistics.mean(ref), 0.0)
        return base
    return counted, ceiling


def cmd_size(run, c):
    for k in ("drafted_sends", "drafted_sends_per_task", "handle_secs_per_task"):
        if k not in c.get("sizing", {}):
            sys.exit("Stopped. run-config.json sizing lacks %s." % k)
    tab = analysis(run)
    if any("in_sample" in r for r in tab.values()):
        n = sum(1 for r in tab.values() if r["outcome"] in OUTCOMES)
        if float(c["sizing"]["drafted_sends"]) != n:
            sys.exit("Stopped. With a labeled sample, sizing.drafted_sends must be the %d drafted sends in the sample (E23)." % n)
    counts = {r["key"]: r for r in read_csv(run / "fm/counts.csv", ["key", "drafts", "above_line", "watch", "kind"])}
    mem = collections.defaultdict(list)
    for r in read_csv(run / "data/tables/fm_members.csv", ["message_id", "key"]):
        mem[r["key"]].append(r["message_id"])
    agree = {}
    ap = run / "fm/agreement.csv"
    if ap.exists():
        agree = {r["key"]: r["status"] for r in read_csv(ap, ["key", "status"])}
    exc = exceptions(run)
    counted, ceiling = draft_seconds(run, c, tab)
    out = []
    for key, r in counts.items():
        M = mem.get(key, [])
        cs = [counted(m) for m in M]
        ce = [ceiling(m) for m in M]
        kept = [counted(m) for m in M if tab[m]["outcome"] == "edited"]
        held = agree.get(key) == "held" and "veto" not in exc.get(key, {})
        if r["kind"] == "known_cost":
            status, by = "known_cost", ""
        elif held:
            status, by = "held", ""
        elif r["above_line"] == "yes":
            status, by = "listed", "rate" if c["accepted_drafts_labeled"] else "line"
        elif "list" in exc.get(key, {}):
            status, by = "listed", "exception"
        elif r["watch"] == "yes":
            status, by = "watch", ""
        else:
            status, by = "below", ""
        n = len(M)
        acts = collections.Counter(tab[m]["action"] for m in M).most_common(3)
        tasks = collections.Counter(tab[m]["task_type"] for m in M).most_common(3)
        conf = "High" if (r["source"] == "rule" or int(r["kept"]) >= int(r["replaced"])) else "Medium"
        if "veto" in exc.get(key, {}):
            conf = "Medium"
        out.append(dict(rank="", key=key, report_label=r["report_label"], owner=r["owner"], kind=r["kind"], source=r["source"],
                        status=status, listed_by=by, drafts=n, providers=r["providers"],
                        top_provider_share=r["top_provider_share"], kept=r["kept"], replaced=r["replaced"],
                        counted_secs=round(sum(cs), 1), counted_secs_per_draft=round(sum(cs) / n, 1) if n else 0,
                        counted_share=round(share(sum(cs), c), 3), kept_only_secs=round(sum(kept), 1),
                        kept_only_share=round(share(sum(kept), c), 3),
                        ceiling_secs=round(sum(ce), 1), ceiling_secs_per_draft=round(sum(ce) / n, 1) if n else 0,
                        ceiling_share=round(share(sum(ce), c), 3), cross_pass_agree=r.get("cross_pass_agree", ""),
                        agreement=agree.get(key, ""), confidence=conf,
                        top_actions="; ".join("%s %d" % x for x in acts), top_task_types="; ".join("%s %d" % x for x in tasks)))
    order = {"listed": 0, "watch": 1, "held": 2, "known_cost": 3, "below": 4}
    out.sort(key=lambda r: (order[r["status"]], -r["counted_share"], -(fnum(r["cross_pass_agree"]) or 0)))
    rank = 0
    for r in out:
        if r["status"] == "listed":
            rank += 1
            r["rank"] = rank
    write_csv(run / "fm/ranking.csv", out)

    def union(keys):
        lo, hi = {}, {}
        for k in keys:
            for m in mem.get(k, []):
                lo[m] = max(lo.get(m, 0.0), counted(m))
                hi[m] = max(hi.get(m, 0.0), ceiling(m))
        return len(lo), sum(lo.values()), sum(hi.values())
    listed = [r["key"] for r in out if r["status"] == "listed"]
    urows = []
    scopes = [("all_listed", listed)] + [("owner:" + o, [r["key"] for r in out if r["status"] == "listed" and r["owner"] == o])
                                         for o in sorted({r["owner"] for r in out if r["status"] == "listed"})]
    for scope, keys in scopes:
        n, lo, hi = union(keys)
        urows.append(dict(scope=scope, keys=len(keys), drafts=n, counted_secs=round(lo, 1), counted_share=round(share(lo, c), 3),
                          ceiling_secs=round(hi, 1), ceiling_share=round(share(hi, c), 3)))
    urows.append(dict(scope="row_sum_listed", keys=len(listed), drafts=sum(r["drafts"] for r in out if r["status"] == "listed"),
                      counted_secs=round(sum(r["counted_secs"] for r in out if r["status"] == "listed"), 1),
                      counted_share=round(sum(r["counted_share"] for r in out if r["status"] == "listed"), 3),
                      ceiling_secs=round(sum(r["ceiling_secs"] for r in out if r["status"] == "listed"), 1),
                      ceiling_share=round(sum(r["ceiling_share"] for r in out if r["status"] == "listed"), 3)))
    write_csv(run / "fm/ranking_union.csv", urows)
    u = urows[0]
    print("ranking: %d listed, %d watch, %d held, %d known costs; union of listed rows %.2f%% counted, %.2f%% ceiling"
          % (len(listed), sum(r["status"] == "watch" for r in out), sum(r["status"] == "held" for r in out),
             sum(r["status"] == "known_cost" for r in out), u["counted_share"], u["ceiling_share"]))


# ---------- Gate 8: check ----------
def cmd_check(run, c):
    fails = []
    rank = read_csv(run / "fm/ranking.csv", ["key", "status", "listed_by", "counted_secs", "ceiling_secs"])
    counts = {r["key"]: r for r in read_csv(run / "fm/counts.csv", ["key", "drafts", "providers", "top_provider_share"])}
    exc = exceptions(run)
    agree = {}
    if (run / "fm/agreement.csv").exists():
        agree = {r["key"]: r["status"] for r in read_csv(run / "fm/agreement.csv", ["key", "status"])}
    L = c["listing_line"]
    for r in rank:
        k = r["key"]
        if r["status"] != "listed":
            continue
        if r["listed_by"] == "rate" and not c["accepted_drafts_labeled"]:
            fails.append("E10 %s: rate floor used, but accepted drafts were not labeled" % k)
        if r["listed_by"] == "line":
            ct = counts.get(k)
            if ct is None or not (int(ct["drafts"]) >= L["min_drafts"] and int(ct["providers"]) >= L["min_providers"]
                                  and float(ct["top_provider_share"]) <= L["max_top_share"]):
                fails.append("E10 %s: listed by the line but misses it" % k)
        if r["listed_by"] == "exception" and "list" not in exc.get(k, {}):
            fails.append("E10 %s: listed by exception with no dated entry in exceptions.md" % k)
        if agree.get(k) == "held" and "veto" not in exc.get(k, {}):
            fails.append("E9 %s: listed while held at the agreement check" % k)
        if r["listed_by"] not in ("rate", "line", "exception"):
            fails.append("E10 %s: listed with no listing basis" % k)
        if int(r["drafts"]) != int(counts.get(k, {}).get("drafts", -1)):
            fails.append("E10 %s: drafts differ from counts.csv" % k)
    for r in rank:
        if float(r["ceiling_secs"]) + 1e-6 < float(r["counted_secs"]):
            fails.append("E12 %s: ceiling below counted" % r["key"])
    for name in ("ranking.csv", "ranking_union.csv"):
        rows = read_csv(run / "fm" / name, ["counted_secs", "ceiling_secs"])
        for col in rows[0]:
            if re.search(r"secs|share", col) and col != "top_provider_share" and not re.match(r"(counted|ceiling|kept_only)_", col):
                fails.append("E12 %s: column %s has no basis in its name" % (name, col))
            if re.search(r"counted.*ceiling|ceiling.*counted|total", col):
                fails.append("E12 %s: column %s mixes counted and ceiling" % (name, col))
    appr = run / "fm/ranking-approved.csv"
    if appr.exists():
        keys = {r["key"] for r in rank}
        for r in read_csv(appr, ["key", "report_label"]):
            if r["key"] not in keys:
                fails.append("ranking-approved.csv has a key not in ranking.csv: %s" % r["key"])
    for f in fails:
        print("FAIL " + f)
    print("%s: %d listed rows checked, %d failures" % ("PASS E10 E12" if not fails else "FAIL", sum(r["status"] == "listed" for r in rank), len(fails)))
    sys.exit(1 if fails else 0)


# ---------- Step 12: numbers ----------
def cmd_numbers(run, c):
    nums = {}

    def put(key, value, unit, basis, source):
        if value in ("", None):
            return
        nums[key] = dict(value=float(value), unit=unit, basis=basis, source=source)
    tr = json.loads((run / "time/time_results.json").read_text())
    src = "time/time_results.json"
    i = tr["itt"]
    for f in ("coef", "lo", "hi", "control_mean"):
        put("time.itt.%s" % f, i[f], "seconds", "estimate", src)
    put("time.itt.n_providers", i["n_providers"], "count", "count", src)
    put("time.itt.n_sends", i["n_sends"], "count", "count", src)
    for e in tr["outcome_effects"]:
        for f in ("coef", "lo", "hi"):
            put("time.outcome.%s.%s.%s" % (e["read"], e["outcome"], f), e[f], "seconds", "estimate", src)
        put("time.outcome.%s.%s.n_sends" % (e["read"], e["outcome"]), e["n_sends"], "count", "count", src)
    for k, v in tr["bootstrap"].items():
        unit = "ratio" if k in ("breakeven", "ceiling_share") else "seconds"
        for f in ("point", "lo", "hi"):
            put("time.boot.%s.%s" % (k, f), v[f], unit, "ceiling" if k.startswith("ceiling") else "estimate", src)
            if unit == "ratio" and v[f] is not None:
                put("time.boot.%s.%s_pct" % (k, f), v[f] * 100, "percent", "ceiling" if k.startswith("ceiling") else "estimate", src)
    put("time.today_acceptance_pct", tr["today_acceptance"] * 100, "percent", "count", src)
    put("time.control_mean_secs", tr["control_mean_secs"], "seconds", "estimate", src)
    for k, v in tr["counts"].items():
        put("time.counts.%s" % k, v, "count", "count", src)
    put("time.n_providers_outcome", tr["n_providers_outcome"], "count", "count", src)
    tl = run / "time/task_level.csv"
    if tl.exists():
        for r in read_csv(tl, ["window", "part", "coef"]):
            for f in ("coef", "lo", "hi", "control_mean", "mde_80"):
                put("time.task.%s.%s.%s" % (r["window"], r["part"], f), r[f], "seconds", "estimate", "time/task_level.csv")
            if r.get("share_of_total"):
                put("time.task.%s.%s.share_pct" % (r["window"], r["part"]), float(r["share_of_total"]) * 100, "percent", "estimate", "time/task_level.csv")
    for r in read_csv(run / "time/edit_type_seconds.csv", ["read", "term", "coef"]):
        for f in ("coef", "lo", "hi"):
            put("time.edit.%s.%s.%s" % (r["read"], r["term"], f), r[f], "seconds", "estimate", "time/edit_type_seconds.csv")
        put("time.edit.%s.%s.n_drafts" % (r["read"], r["term"]), r["n_drafts"], "count", "count", "time/edit_type_seconds.csv")
    for r in read_csv(run / "fm/ranking.csv", ["key"]):
        k = "fm.%s" % r["key"]
        for f in ("drafts", "providers", "kept", "replaced"):
            put("%s.%s" % (k, f), r[f], "count", "count", "fm/ranking.csv")
        put("%s.top_provider_share_pct" % k, float(r["top_provider_share"]) * 100, "percent", "count", "fm/ranking.csv")
        for basis in ("counted", "ceiling"):
            put("%s.%s_secs" % (k, basis), r["%s_secs" % basis], "seconds", basis, "fm/ranking.csv")
            put("%s.%s_secs_per_draft" % (k, basis), r["%s_secs_per_draft" % basis], "seconds", basis, "fm/ranking.csv")
            put("%s.%s_share_pct" % (k, basis), r["%s_share" % basis], "percent", basis, "fm/ranking.csv")
        put("%s.kept_only_share_pct" % k, r["kept_only_share"], "percent", "kept_only", "fm/ranking.csv")
        if r["rank"]:
            put("%s.rank" % k, r["rank"], "count", "count", "fm/ranking.csv")
    for r in read_csv(run / "fm/ranking_union.csv", ["scope"]):
        k = "fm.union.%s" % r["scope"].replace(":", "_")
        put(k + ".drafts", r["drafts"], "count", "count", "fm/ranking_union.csv")
        for basis in ("counted", "ceiling"):
            put("%s.%s_secs" % (k, basis), r["%s_secs" % basis], "seconds", basis, "fm/ranking_union.csv")
            put("%s.%s_share_pct" % (k, basis), r["%s_share" % basis], "percent", basis, "fm/ranking_union.csv")
    for k, v in c.get("sizing", {}).items():
        put("input.sizing.%s" % k, v, "input", "input", "run-config.json")
    scope_numbers(run, put)
    out = run / "report/report_numbers.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(generated=time.strftime("%Y-%m-%d %H:%M"), numbers=nums), indent=1))
    print("report_numbers.json: %d numbers" % len(nums))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--count", action="store_true")
    g.add_argument("--sample", action="store_true")
    g.add_argument("--stepup", metavar="KEY")
    g.add_argument("--check", action="store_true")
    g.add_argument("--numbers", action="store_true")
    a = ap.parse_args()
    run = Path(a.run)
    c = cfg_of(run)
    if a.count:
        cmd_count(run, c)
    elif a.sample:
        cmd_sample(run, c)
    elif a.stepup:
        cmd_stepup(run, c, a.stepup)
    elif a.check:
        cmd_check(run, c)
    elif a.numbers:
        cmd_numbers(run, c)
    else:
        cmd_size(run, c)


if __name__ == "__main__":
    main()
