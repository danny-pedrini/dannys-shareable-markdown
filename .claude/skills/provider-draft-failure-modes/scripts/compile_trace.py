"""Compile run-log.md, round.json and the round folder's final counts into the Step 6 trace JSON
(references/trace-schema.md sections 1 and 2). Never hand-write a trace; run this instead.

Run from the round folder:
  python3 -I <skill>/scripts/compile_trace.py --out <trace.json> --meta <meta.json> [--evals <evals.json>]
      [--mode run|resume|report] [--outcome success|partial|failure]

  --out     the trace path, <skill>/observability/traces/YYYY-MM-DD_HHMM_<slug>.json. Write it to the
            scratchpad first if the Bash sandbox blocks writes under .claude/skills/, then copy it
            in with Write.
  --meta    JSON the orchestrator writes from the round's files: input_summary, output_summary,
            context_sources (list), observations (string). Optional `counts` overrides any count
            below (for example tickets_approved, which the script cannot read from a fixed format).
  --evals   JSON list of {eval_id, name, result, detail}, from the run_evals.py output and the E13
            judge. Omit it when the evals did not run (trace-schema.md section 5).

Counts read from the folder: ratings (`| Label rows | n |` in ratings.md), traces (`*Trace tr-...`
headers in export/*.md), ledger_rows, failure_modes, input_issues, tickets_planned (distinct T- and
PD- IDs in ticket-plan.md), tickets_filed (T- and PD- rows in filing-ledger.md), comments.

A `retry_ok` marks the prior `mcp_error` with the same step, server, tool and resource recovered.
When no error matches on all four, it marks the latest earlier unrecovered error with the same step,
server and tool, and the trace `observations` names each loosened match. A `step_end` with no
earlier `step_start` takes its own time as `started`, and `observations` says so.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def parse_fields(s):
    """`key=value; key=value` to a dict. A `;` inside backticks does not split; backticks are stripped."""
    parts, cur, inq, i = [], "", False, 0
    s = s.strip()
    while i < len(s):
        ch = s[i]
        if ch == "`":
            inq = not inq
            cur += ch
        elif ch == ";" and not inq and s[i + 1:i + 2] == " ":
            parts.append(cur)
            cur = ""
            i += 1
        else:
            cur += ch
        i += 1
    if cur:
        parts.append(cur)
    d = {}
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            v = v.strip()
            if v.startswith("`") and v.endswith("`"):
                v = v[1:-1]
            d[k.strip()] = v
    return d


def read_events():
    events = []
    for line in open("run-log.md"):
        m = re.match(r"^(\d{4}-\d\d-\d\dT[\d:]+Z) \| (.*?) \| (\w+) \|(.*)$", line.rstrip("\n"))
        if m:
            events.append((m.group(1), m.group(2).strip(), m.group(3), parse_fields(m.group(4))))
    return events


def rows(path, pat):
    return [l for l in open(path) if re.match(pat, l)] if os.path.exists(path) else []


def skill_version():
    m = re.search(r"\*\*Version:\*\*\s*([\d.]+)", open(os.path.join(HERE, "..", "SKILL.md")).read())
    return m.group(1) if m else None


def compile_log(events):
    steps, order, gates, gorder = {}, [], {}, []
    mcp, stops, subs, qas, loosened = [], [], [], [], []
    for ts, step, ev, f in events:
        if ev in ("step_start", "step_end") and step not in steps:
            steps[step] = {"step": step, "started": ts, "finished": None, "outcome": "partial"}
            order.append(step)
            if ev == "step_end":
                loosened.append(f"step '{step}' has a step_end at {ts} with no earlier step_start; started is set to that time")
        if ev == "step_end":
            steps[step]["finished"] = ts
            steps[step]["outcome"] = f.get("outcome", "partial")
        elif ev == "mcp_error":
            mcp.append({"ts": ts, "step": step, "server": f.get("server"), "tool": f.get("tool"),
                        "resource": f.get("resource"), "error": f.get("error"),
                        "recovered": f.get("recovered", "false") == "true"})
        elif ev == "retry_ok":
            key = (step, f.get("server"), f.get("tool"))
            exact = [e for e in mcp if (e["step"], e["server"], e["tool"]) == key and e["resource"] == f.get("resource")]
            for e in exact:
                e["recovered"] = True
            if not exact:
                # Loosened match: only the latest earlier unrecovered error on the same step, server and tool.
                loose = [e for e in mcp if (e["step"], e["server"], e["tool"]) == key and not e["recovered"]][-1:]
                for e in loose:
                    e["recovered"] = True
                    loosened.append(f"the {ts} retry_ok ({step}, {key[1]}, {key[2]}) marks the {e['ts']} mcp_error "
                                    f"recovered on step, server and tool; its resource differs")
        elif ev == "stop":
            stops.append({"ts": ts, "step": step, "reason": f.get("reason")})
        elif ev in ("gate_presented", "gate_answered"):
            g = f.get("gate", step)
            if g not in gates:
                gates[g] = {"gate": g, "presented": None, "answered": None, "summary": ""}
                gorder.append(g)
            if ev == "gate_presented":
                gates[g]["presented"] = ts
                gates[g]["summary"] = f.get("summary", "")
            else:
                gates[g]["answered"] = ts
                gates[g]["summary"] = (gates[g]["summary"] + " | " if gates[g]["summary"] else "") + f.get("summary", "")
        elif ev == "subagent":
            subs.append({"role": f.get("role"), "batch": f.get("batch"), "output path": f.get("output"),
                         "ok": f.get("ok", "true") == "true"})
        elif ev == "qa_round":
            qas.append({"qa point": f.get("qa_point"), "round": int(f.get("round", 0) or 0),
                        "defects": int(f.get("defects", 0) or 0), "fixed": int(f.get("fixed", 0) or 0)})
    return [steps[s] for s in order], [gates[g] for g in gorder], mcp, stops, subs, qas, loosened


def folder_counts():
    traces = set()
    for fn in glob.glob(os.path.join("export", "*.md")):
        traces |= set(re.findall(r"^\*Trace (tr-[0-9a-f]+)", open(fn).read(), re.M))
    m = re.search(r"\| Label rows \| (\d+) \|", open("ratings.md").read()) if os.path.exists("ratings.md") else None
    planned = set()
    for l in rows("ticket-plan.md", r"^\| (T|PD)-\d+ \|"):
        planned.add(l.split("|")[1].strip())
    return {
        "ratings": int(m.group(1)) if m else None,
        "traces": len(traces),
        "ledger_rows": sum(len(rows(fn, r"^\| [A-Z]{2}-\d{3} \|")) for fn in glob.glob(os.path.join("ledger", "*.md"))),
        "failure_modes": len({l.split("|")[1].strip() for l in rows("failure-modes.md", r"^\| FM-\d+ \|")}),
        "input_issues": len(rows("input-issues.md", r"^\| [A-Z]{2}-\d{3} \|")),
        "tickets_planned": len(planned),
        "tickets_approved": None,
        "tickets_filed": len(rows("filing-ledger.md", r"^\| (T|PD)-\d+ \|")),
        "comments": len(rows("comment-ledger.md", r"^\| C-\d+ \|")),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--evals")
    ap.add_argument("--mode", default="run", choices=["run", "resume", "report"])
    ap.add_argument("--outcome", default="success", choices=["success", "partial", "failure"])
    a = ap.parse_args()
    if not os.path.exists("run-log.md"):
        print("FAIL: run-log.md is missing; run from the round folder.")
        return 1
    meta = json.load(open(a.meta))
    missing = [k for k in ("input_summary", "output_summary", "context_sources", "observations") if k not in meta]
    if missing:
        print(f"FAIL: {a.meta} lacks {', '.join(missing)}.")
        return 1
    events = read_events()
    if not events:
        print("FAIL: run-log.md has no event lines.")
        return 1
    steps, gates, mcp, stops, subs, qas, loosened = compile_log(events)
    counts = folder_counts()
    counts.update(meta.get("counts", {}))
    notes = [meta["observations"].strip()] if meta["observations"].strip() else []
    if counts["tickets_approved"] is None:
        counts["tickets_approved"] = counts["tickets_filed"]
        notes.append("tickets_approved is taken from tickets_filed because the meta file gave no count.")
    if loosened:
        notes.append("Compile notes: " + "; ".join(loosened) + ".")
    waiting = [g["gate"] for g in gates if g["presented"] and not g["answered"]]
    if waiting:
        print(f"WARN: {', '.join(waiting)} presented with no gate_answered; the run is waiting at a gate "
              "(trace-schema.md section 1).")
    rj = json.load(open("round.json"))
    t0 = datetime.datetime.fromisoformat(events[0][0].replace("Z", "+00:00"))
    t1 = datetime.datetime.fromisoformat(events[-1][0].replace("Z", "+00:00"))
    trace = {
        "ts": events[0][0],
        "skill": "provider-draft-failure-modes",
        "version": skill_version(),
        "round": rj.get("round"),
        "mode": a.mode,
        "duration_s": int((t1 - t0).total_seconds()),
        "outcome": a.outcome,
        "input_summary": meta["input_summary"],
        "context_sources": meta["context_sources"],
        "output_summary": meta["output_summary"],
        "steps": steps,
        "gates": gates,
        "subagents": subs,
        "qa_rounds": qas,
        "counts": counts,
        "observations": " ".join(notes),
        "verified": False,
    }
    if mcp:
        trace["mcp_errors"] = mcp
    if stops:
        trace["stops"] = stops
    if a.evals:
        trace["eval_results"] = json.load(open(a.evals))
    json.dump(trace, open(a.out, "w"), indent=2)
    print(f"wrote {a.out}: {len(steps)} steps, {len(gates)} gates, {len(mcp)} mcp errors "
          f"({sum(e['recovered'] for e in mcp)} recovered), {len(loosened)} compile notes, "
          f"{len(stops)} stops, {len(subs)} subagents, {len(qas)} qa rounds; counts {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
