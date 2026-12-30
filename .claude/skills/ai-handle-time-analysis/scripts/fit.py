#!/usr/bin/env python3
"""Time models for ai-handle-time-analysis. Standard library only (no numpy, pandas, scipy or statsmodels).

Run from the repo root:
  python3 .claude/skills/ai-handle-time-analysis/scripts/fit.py outcome <run> [--draws 2000] [--seed 20261201] [--heavy 10]
  python3 .claude/skills/ai-handle-time-analysis/scripts/fit.py edits <run>
  python3 .claude/skills/ai-handle-time-analysis/scripts/fit.py tasks <run>
  python3 .claude/skills/ai-handle-time-analysis/scripts/fit.py selftest

outcome  Step 4. Intent-to-treat (treatment against Control, provider effects plus day effects), then each draft outcome
         against the same provider's Control sends, break-even acceptance N / (N - A) (defined only when A < 0 < N), the
         ceiling -A, and a provider bootstrap. Reads <run>/data/tables/analysis_table.csv. Writes <run>/time/itt.csv,
         outcome_effects.csv, boot_summary.csv, time_results.json, fit_log.txt and <run>/data/tables/fit_providers.csv.
edits    Step 6. Seconds per edit type: one fit on all drafts with a "changed at all" term plus one term per edit type,
         and a changed-only fit. Reads analysis_table.csv and <run>/data/tables/edit_labels.csv. Writes
         <run>/time/edit_type_seconds.csv. Stops if any changed draft has no label row.
tasks    Step 5. Task-level handle time and its parts, by window, clustered by provider and by patient (the wider
         interval is used). Reads <run>/data/tables/task_table.csv. Writes <run>/time/task_level.csv and task_level.json.
selftest Checks fe_ols against a dense dummy-variable solve and one hand calculation.

Column contracts are in references/run-folder-layout.md, "Tables the scripts read". Scripts print counts only.

fe_ols(): weighted least squares with one fixed effect per group (provider) and cluster-robust (CR1) covariance.
  * The within transformation is done algebraically on sparse rows, so a 30k-row, 40-column fit takes seconds.
  * Small-sample factor G/(G-1) * (N-1)/(N-k), with k the number of non-FE regressors. N is the sum of weights.
  * Intervals use a t distribution with G-1 degrees of freedom. Clusters default to the FE groups.
"""
import argparse
import csv
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path


# ---------- distributions ----------
def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = tiny if abs(d) < tiny else d
    d = 1.0 / d
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-14:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1 - front * _betacf(b, a, 1 - x) / b


def beta_quantile(p, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if betainc(a, b, mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def jeffreys_low(k, n, level=0.95):
    """Low end of the Jeffreys interval for k successes in n. Zero when k is zero."""
    if n <= 0 or k <= 0:
        return 0.0
    return beta_quantile((1 - level) / 2, k + 0.5, n - k + 0.5)


def t_cdf(t, df):
    x = df / (df + t * t)
    p = 0.5 * betainc(df / 2, 0.5, x)
    return 1 - p if t > 0 else p


def t_quantile(p, df):
    lo, hi = 0.0, 50.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def t_pvalue(t, df):
    return 2 * (1 - t_cdf(abs(t), df))


def pct(v, q):
    v = sorted(v)
    pos = q * (len(v) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


# ---------- linear algebra ----------
def invert(A):
    n = len(A)
    M = [list(map(float, A[i])) + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-10:
            raise ValueError("singular matrix at column %d" % c)
        M[c], M[p] = M[p], M[c]
        pv = M[c][c]
        M[c] = [v / pv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0.0:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


def matvec(A, v):
    return [sum(a * b for a, b in zip(row, v)) for row in A]


class Fit:
    pass


def fe_ols(rows, names, clusters=None, label=""):
    """rows: list of (fe_group, weight, y, sparse x as [(col, value)]). clusters: optional list of cluster labels,
    parallel to rows (default: the FE group). Drops columns with no within-group variation."""
    k0 = len(names)
    G = {}
    for g, w, y, x in rows:
        d = G.setdefault(g, [0.0, 0.0, {}])
        d[0] += w
        d[1] += w * y
        for j, v in x:
            d[2][j] = d[2].get(j, 0.0) + w * v
    XtX, Xty = {}, {}
    for g, w, y, x in rows:
        for j, v in x:
            Xty[j] = Xty.get(j, 0.0) + w * v * y
            rj = XtX.setdefault(j, {})
            for l, u in x:
                rj[l] = rj.get(l, 0.0) + w * v * u
    A = [[0.0] * k0 for _ in range(k0)]
    b = [0.0] * k0
    for j, r in XtX.items():
        for l, val in r.items():
            A[j][l] = val
    for j, val in Xty.items():
        b[j] = val
    for g, (Wg, Sy, Sx) in G.items():
        items = list(Sx.items())
        for j, sj in items:
            b[j] -= sj * Sy / Wg
            for l, sl in items:
                A[j][l] -= sj * sl / Wg
    keep = [j for j in range(k0) if A[j][j] > 1e-8]
    keep_set = set(keep)
    dropped = [names[j] for j in range(k0) if j not in keep_set]
    idx = {j: i for i, j in enumerate(keep)}
    k = len(keep)
    if k == 0:
        raise ValueError("no column has within-group variation")
    Ainv = invert([[A[j][l] for l in keep] for j in keep])
    beta = matvec(Ainv, [b[j] for j in keep])
    cl = clusters if clusters is not None else [r[0] for r in rows]
    scores = {}
    rss, N = 0.0, 0.0
    for (g, w, y, x), c in zip(rows, cl):
        Wg, Sy, Sx = G[g]
        xd = dict(x)
        e = y - Sy / Wg
        for jj, j in enumerate(keep):
            e -= (xd.get(j, 0.0) - Sx.get(j, 0.0) / Wg) * beta[jj]
        rss += w * e * e
        N += w
        s = scores.setdefault(c, [0.0] * k)
        # demeaned regressors give the same score sum within a cluster that nests the FE group; for clusters that
        # cut across groups (patients), use the demeaned value
        for jj, j in enumerate(keep):
            xv = xd.get(j, 0.0) - Sx.get(j, 0.0) / Wg
            if xv != 0.0:
                s[jj] += w * e * xv
    meat = [[0.0] * k for _ in range(k)]
    for s in scores.values():
        for a in range(k):
            if s[a] != 0.0:
                for c2 in range(k):
                    meat[a][c2] += s[a] * s[c2]
    Gn = len(scores)
    cf = Gn / (Gn - 1) * (N - 1) / (N - k) if Gn > 1 and N > k else 1.0
    B = [[sum(Ainv[a][m] * meat[m][c2] for m in range(k)) for c2 in range(k)] for a in range(k)]
    V = [[cf * sum(B[a][m] * Ainv[m][c2] for m in range(k)) for c2 in range(k)] for a in range(k)]
    f = Fit()
    f.label, f.names, f.dropped, f.beta, f.V = label, [names[j] for j in keep], dropped, beta, V
    f.se = [math.sqrt(max(V[i][i], 0.0)) for i in range(k)]
    f.G, f.N, f.k, f.rss_within, f.df = Gn, N, k, rss, max(Gn - 1, 1)
    f.tcrit = t_quantile(0.975, f.df)
    f.n_groups = len(G)
    return f


def coef(f, name):
    i = f.names.index(name)
    return f.beta[i], f.se[i], f.beta[i] - f.tcrit * f.se[i], f.beta[i] + f.tcrit * f.se[i]


# ---------- io ----------
DEFAULTS = {"secs_cap": 600, "draws": 2000, "seed": 20261201, "heavy_min": 10}
OUTCOMES = ["accepted", "edited", "replaced"]
GROUPS = ["control", "accepted", "edited", "replaced", "no_draft"]


def load_config(run):
    p = Path(run) / "run-config.json"
    cfg = dict(DEFAULTS)
    if p.exists():
        cfg.update(json.loads(p.read_text()))
    return cfg


def in_sample(row):
    """Label-based work covers only the labeled sample. Control and no-draft rows always count, and a table with no
    in_sample column is fully labeled."""
    return row["outcome"] not in OUTCOMES or row.get("in_sample", "yes") == "yes"


def read_csv(path, need):
    path = Path(path)
    if not path.exists():
        sys.exit("Stopped. Missing input: %s" % path)
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    missing = [c for c in need if rows and c not in rows[0]]
    if not rows or missing:
        sys.exit("Stopped. %s is empty or lacks columns: %s" % (path, ", ".join(missing) or "all"))
    return rows


def write_csv(path, rows, cols=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = cols or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class Log:
    def __init__(self):
        self.lines = []

    def __call__(self, s=""):
        print(s)
        self.lines.append(s)


# ---------- outcome (Step 4) ----------
def outcome_design(rows, cols):
    ix = {c: i for i, c in enumerate(cols)}
    out = []
    for r in rows:
        x = []
        o = r["outcome"]
        if o != "control" and ("out:" + o) in ix:
            x.append((ix["out:" + o], 1.0))
        out.append((r["provider_id"], 1.0, r["_y"], x))
    return out


def outcome_stats(A, E, R, w_e, n_acc, n_edi, n_rep, ctrl_mean, rates):
    N = w_e * E + (1 - w_e) * R
    n_dr = n_acc + n_edi + n_rep
    out = dict(A=A, E=E, R=R, N=N, weighted_today=(n_acc * A + n_edi * E + n_rep * R) / n_dr,
               ceiling_secs=-A, ceiling_share=-A / ctrl_mean if ctrl_mean else None)
    out["breakeven"] = N / (N - A) if (A < 0 < N) else None
    for p in rates:
        out["eff_at_%d" % round(100 * p)] = p * A + (1 - p) * N
    return out


def cmd_outcome(a):
    run = Path(a.run)
    cfg = load_config(run)
    log = Log()
    rows = read_csv(run / "data/tables/analysis_table.csv", ["message_id", "provider_id", "arm", "outcome", "secs", "day"])
    bad = [r for r in rows if r["outcome"] not in GROUPS]
    if bad:
        sys.exit("Stopped. %d rows have an outcome outside %s." % (len(bad), GROUPS))
    cap = cfg.get("outcome_secs_cap")
    timed = []
    for r in rows:
        y = fnum(r["secs"])
        if y is None:
            continue
        r["_y"] = min(y, float(cap)) if cap else y
        timed.append(r)
    roster = sorted({r["provider_id"] for r in timed})
    cnt = {p: {"control": 0, "drafted": 0, "treatment": 0} for p in roster}
    for r in timed:
        c = cnt[r["provider_id"]]
        if r["outcome"] == "control":
            c["control"] += 1
        else:
            c["treatment"] += 1
            if r["outcome"] in OUTCOMES:
                c["drafted"] += 1
    prov_rows = []
    itt_set, out_set = set(), set()
    for p in roster:
        c = cnt[p]
        itt_ok = c["control"] > 0 and c["treatment"] > 0
        out_ok = c["control"] > 0 and c["drafted"] > 0
        if itt_ok:
            itt_set.add(p)
        if out_ok:
            out_set.add(p)
        reason = "" if out_ok else ("no_control_sends" if c["control"] == 0 else "no_drafted_sends")
        prov_rows.append(dict(provider_id=p, control_sends=c["control"], drafted_sends=c["drafted"],
                              itt_included="yes" if itt_ok else "no", outcome_included="yes" if out_ok else "no",
                              reason=reason))
    write_csv(run / "data/tables/fit_providers.csv", prov_rows)

    # intent to treat: treatment against Control, provider effects plus day effects
    itt = [r for r in timed if r["provider_id"] in itt_set]
    days = sorted({r["day"] for r in itt})
    cols = ["treat"] + ["day:" + d for d in days[1:]]
    ix = {c: i for i, c in enumerate(cols)}
    drows = []
    for r in itt:
        x = [] if r["outcome"] == "control" else [(0, 1.0)]
        if ("day:" + r["day"]) in ix:
            x.append((ix["day:" + r["day"]], 1.0))
        drows.append((r["provider_id"], 1.0, r["_y"], x))
    fi = fe_ols(drows, cols, label="itt")
    b, se, lo, hi = coef(fi, "treat")
    ctrl_itt = [r["_y"] for r in itt if r["outcome"] == "control"]
    itt_out = [dict(term="treat", coef=round(b, 4), se=round(se, 4), lo=round(lo, 4), hi=round(hi, 4),
                    n_providers=fi.n_groups, n_sends=len(itt), control_mean=round(statistics.mean(ctrl_itt), 4),
                    comparison="same_provider_control", effects="provider + day")]
    write_csv(run / "time/itt.csv", itt_out)
    log("Intent to treat: %+.2f s (95%% CI %+.2f, %+.2f), %d providers, %d sends" % (b, lo, hi, fi.n_groups, len(itt)))

    # each outcome against the same provider's Control sends
    main = [r for r in timed if r["provider_id"] in out_set]
    cols = ["out:" + o for o in OUTCOMES] + ["out:no_draft"]
    n_acc = sum(1 for r in main if r["outcome"] == "accepted")
    n_edi = sum(1 for r in main if r["outcome"] == "edited")
    n_rep = sum(1 for r in main if r["outcome"] == "replaced")
    if min(n_acc, n_edi + n_rep) == 0:
        sys.exit("Stopped. The outcome read needs accepted and changed drafts; got %d accepted, %d changed." % (n_acc, n_edi + n_rep))
    w_e = n_edi / (n_edi + n_rep) if (n_edi + n_rep) else 0.0
    p_today = n_acc / (n_acc + n_edi + n_rep)
    rates = [0.30, 0.50, 0.60, 0.70, 0.80, 1.00]
    drows = outcome_design(main, cols)
    f0 = fe_ols(drows, cols, label="outcome")
    ctrl_mean = statistics.mean([r["_y"] for r in main if r["outcome"] == "control"])
    effects = []
    for c in cols:
        if c not in f0.names:
            continue
        b, se, lo, hi = coef(f0, c)
        effects.append(dict(read="main", outcome=c[4:], coef=round(b, 4), se=round(se, 4), lo=round(lo, 4), hi=round(hi, 4),
                            n_sends=sum(1 for r in main if r["outcome"] == c[4:]), n_providers=f0.n_groups,
                            comparison="same_provider_control"))
    A, E, R = (coef(f0, "out:" + o)[0] for o in OUTCOMES)
    pt = outcome_stats(A, E, R, w_e, n_acc, n_edi, n_rep, ctrl_mean, rates)

    # heavy users: at least --heavy drafted and Control sends
    heavy = {p for p in out_set if cnt[p]["drafted"] >= a.heavy and cnt[p]["control"] >= a.heavy}
    hrows = [r for r in main if r["provider_id"] in heavy]
    status = "ok"
    try:
        fh = fe_ols(outcome_design(hrows, cols), cols, label="heavy") if len(heavy) >= 2 else None
    except ValueError:
        fh = None
    if fh is None:
        status = "underpowered"
    else:
        for c in cols:
            if c in fh.names:
                b, se, lo, hi = coef(fh, c)
                effects.append(dict(read="heavy_user", outcome=c[4:], coef=round(b, 4), se=round(se, 4), lo=round(lo, 4),
                                    hi=round(hi, 4), n_sends=sum(1 for r in hrows if r["outcome"] == c[4:]),
                                    n_providers=fh.n_groups, comparison="same_provider_control"))
    write_csv(run / "time/outcome_effects.csv", effects)

    # provider bootstrap
    by_p = {}
    for row, r in zip(drows, main):
        by_p.setdefault(r["provider_id"], []).append((row[1], row[2], row[3], r["outcome"] == "control"))
    provs = sorted(by_p)
    rng = random.Random(a.seed)
    draws, skipped = [], 0
    t0 = time.time()
    for _ in range(a.draws):
        pick = [provs[rng.randrange(len(provs))] for _ in provs]
        rws, cs = [], []
        for k, p in enumerate(pick):
            lab = "%s#%d" % (p, k)
            for w, y, x, is_c in by_p[p]:
                rws.append((lab, w, y, x))
                if is_c:
                    cs.append(y)
        try:
            f = fe_ols(rws, cols)
            Ab, Eb, Rb = (coef(f, "out:" + o)[0] for o in OUTCOMES)
        except ValueError:
            skipped += 1
            continue
        draws.append(outcome_stats(Ab, Eb, Rb, w_e, n_acc, n_edi, n_rep, statistics.mean(cs), rates))
    log("Bootstrap: %d draws kept, %d skipped, seed %d, %.0f s" % (len(draws), skipped, a.seed, time.time() - t0))
    summary = {}
    srows = []
    for key, p0 in pt.items():
        vals = [d[key] for d in draws if d[key] is not None]
        if not vals:
            continue
        lo_, hi_, med = pct(vals, 0.025), pct(vals, 0.975), statistics.median(vals)
        summary[key] = dict(point=None if p0 is None else round(p0, 4), median=round(med, 4), lo=round(lo_, 4),
                            hi=round(hi_, 4), draws_used=len(vals), draws_undefined=len(draws) - len(vals))
        srows.append(dict(statistic=key, **summary[key]))
    write_csv(run / "time/boot_summary.csv", srows)
    res = dict(itt=itt_out[0], outcome_effects=effects, point=pt, bootstrap=summary, today_acceptance=round(p_today, 4),
               edited_share_of_changed=round(w_e, 4), control_mean_secs=round(ctrl_mean, 4),
               counts=dict(accepted=n_acc, edited=n_edi, replaced=n_rep,
                           control=sum(1 for r in main if r["outcome"] == "control"),
                           no_draft=sum(1 for r in main if r["outcome"] == "no_draft")),
               draws_requested=a.draws, draws_kept=len(draws), seed=a.seed, heavy_min=a.heavy, heavy_status=status,
               n_providers_roster=len(roster), n_providers_outcome=len(out_set), n_providers_excluded=len(roster) - len(out_set),
               breakeven_formula="N / (N - A), defined only when A < 0 < N", outcome_secs_cap=cap)
    (run / "time/time_results.json").write_text(json.dumps(res, indent=1))
    be = pt["breakeven"]
    log("Outcome read: accepted %+.2f, edited %+.2f, replaced %+.2f s against same-provider Control; break-even %s; today %.3f"
        % (A, E, R, "undefined" if be is None else "%.3f" % be, p_today))
    (run / "time/fit_log.txt").write_text("\n".join(log.lines) + "\n")


# ---------- edits (Step 6) ----------
def cmd_edits(a):
    run = Path(a.run)
    cfg = load_config(run)
    cap = float(cfg["secs_cap"])
    rows = read_csv(run / "data/tables/analysis_table.csv", ["message_id", "provider_id", "outcome", "secs"])
    labs = read_csv(run / "data/tables/edit_labels.csv", ["message_id", "edit_types"])
    lab = {r["message_id"]: [t.strip() for t in r["edit_types"].split(";") if t.strip()] for r in labs}
    drafted = [r for r in rows if r["outcome"] in OUTCOMES and in_sample(r) and fnum(r["secs"]) is not None]
    missing = [r for r in drafted if r["outcome"] != "accepted" and r["message_id"] not in lab]
    if missing:
        sys.exit("Stopped. %d changed drafts have no row in edit_labels.csv. Never fill a missing label." % len(missing))
    types = sorted({t for r in drafted for t in lab.get(r["message_id"], [])})
    out = []
    for read, subset, with_changed in (("all_drafts", drafted, True),
                                       ("changed_only", [r for r in drafted if r["outcome"] != "accepted"], False)):
        cols = (["changed"] if with_changed else []) + ["type:" + t for t in types]
        ix = {c: i for i, c in enumerate(cols)}
        drows = []
        for r in subset:
            x = []
            if with_changed and r["outcome"] != "accepted":
                x.append((ix["changed"], 1.0))
            for t in lab.get(r["message_id"], []):
                x.append((ix["type:" + t], 1.0))
            drows.append((r["provider_id"], 1.0, min(float(r["secs"]), cap), x))
        f = fe_ols(drows, cols, label=read)
        for c in cols:
            n = sum(1 for r in subset if (c == "changed" and r["outcome"] != "accepted") or c[5:] in lab.get(r["message_id"], []))
            if c in f.names:
                b, se, lo, hi = coef(f, c)
                out.append(dict(read=read, term=c.replace("type:", ""), coef=round(b, 4), se=round(se, 4), lo=round(lo, 4),
                                hi=round(hi, 4), n_drafts=n, n_providers=f.n_groups, secs_cap=cap))
            else:
                out.append(dict(read=read, term=c.replace("type:", ""), coef="", se="", lo="", hi="", n_drafts=n,
                                n_providers=f.n_groups, secs_cap=cap))
    write_csv(run / "time/edit_type_seconds.csv", out)
    print("Edit-type fits: %d types, %d drafts, %d changed" % (len(types), len(drafted),
                                                              sum(1 for r in drafted if r["outcome"] != "accepted")))


# ---------- tasks (Step 5) ----------
def cmd_tasks(a):
    run = Path(a.run)
    rows = read_csv(run / "data/tables/task_table.csv", ["task_id", "patient_id", "provider_id", "arm", "window", "handle_secs"])
    parts = [c for c in rows[0] if c.startswith("part_")]
    worst = 0.0
    for r in rows:
        tot = fnum(r["handle_secs"])
        s = sum(fnum(r[p]) or 0.0 for p in parts)
        if parts and tot is not None:
            worst = max(worst, abs(s - tot))
    out = []
    for win in sorted({r["window"] for r in rows}):
        sub = [r for r in rows if r["window"] == win and fnum(r["handle_secs"]) is not None]
        total = None
        for y in ["handle_secs"] + parts:
            drows = [(r["provider_id"], 1.0, fnum(r[y]) or 0.0, [] if r["arm"] == "control" else [(0, 1.0)]) for r in sub]
            fp = fe_ols(drows, ["treat"])
            fq = fe_ols(drows, ["treat"], clusters=[r["patient_id"] for r in sub])
            b = fp.beta[0]
            se_used = max(fp.se[0], fq.se[0])
            tcrit = fp.tcrit if fp.se[0] >= fq.se[0] else fq.tcrit
            lo, hi = b - tcrit * se_used, b + tcrit * se_used
            ctrl = [fnum(r[y]) or 0.0 for r in sub if r["arm"] == "control"]
            row = dict(window=win, part=y, coef=round(b, 4), se_provider=round(fp.se[0], 4), se_patient=round(fq.se[0], 4),
                       se_used=round(se_used, 4), lo=round(lo, 4), hi=round(hi, 4),
                       control_mean=round(statistics.mean(ctrl), 4) if ctrl else "", mde_80=round(2.8 * se_used, 4),
                       n_tasks=len(sub), share_of_total="")
            if y == "handle_secs":
                total = (b, lo, hi)
            elif total and (total[1] > 0 or total[2] < 0) and total[0] != 0:
                row["share_of_total"] = round(b / total[0], 4)
            out.append(row)
    write_csv(run / "time/task_level.csv", out)
    (run / "time/task_level.json").write_text(json.dumps(dict(sum_check_max_abs=round(worst, 4), parts=parts, rows=out), indent=1))
    print("Task-level fits: %d rows; largest gap between parts and total %.4f s" % (len(out), worst))
    if worst > 0.5:
        sys.exit("Stopped. The parts do not sum to handle time (largest gap %.2f s)." % worst)


# ---------- selftest ----------
def cmd_selftest(_a):
    rng = random.Random(1)
    rows = []
    for g in range(30):
        alpha = rng.uniform(-20, 20)
        for _ in range(20):
            x1 = rng.random() < 0.5
            x2 = rng.random() < 0.3
            y = alpha + 5.0 * x1 - 3.0 * x2 + rng.gauss(0, 2)
            rows.append(("g%d" % g, 1.0, y, [(j, 1.0) for j, on in ((0, x1), (1, x2)) if on]))
    f = fe_ols(rows, ["x1", "x2"])
    # dense solve with one dummy per group
    groups = sorted({r[0] for r in rows})
    names = ["x1", "x2"] + groups
    X = []
    Y = []
    for g, w, y, x in rows:
        v = [0.0] * len(names)
        for j, val in x:
            v[j] = val
        v[2 + groups.index(g)] = 1.0
        X.append(v)
        Y.append(y)
    XtX = [[sum(X[r][i] * X[r][j] for r in range(len(X))) for j in range(len(names))] for i in range(len(names))]
    XtY = [sum(X[r][i] * Y[r] for r in range(len(X))) for i in range(len(names))]
    dense = matvec(invert(XtX), XtY)
    ok = abs(dense[0] - f.beta[0]) < 1e-6 and abs(dense[1] - f.beta[1]) < 1e-6
    # hand calculation: one binary regressor, two groups, means differ by 4 within each group
    hand = [("a", 1.0, 1.0, []), ("a", 1.0, 5.0, [(0, 1.0)]), ("b", 1.0, 11.0, []), ("b", 1.0, 15.0, [(0, 1.0)])]
    ok = ok and abs(fe_ols(hand, ["t"]).beta[0] - 4.0) < 1e-9
    ok = ok and abs(jeffreys_low(10, 100) - 0.0516) < 0.002
    print("selftest %s: fe %.6f %.6f, dense %.6f %.6f" % ("passed" if ok else "FAILED", f.beta[0], f.beta[1], dense[0], dense[1]))
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("outcome")
    o.add_argument("run")
    o.add_argument("--draws", type=int, default=DEFAULTS["draws"])
    o.add_argument("--seed", type=int, default=DEFAULTS["seed"])
    o.add_argument("--heavy", type=int, default=DEFAULTS["heavy_min"])
    sub.add_parser("edits").add_argument("run")
    sub.add_parser("tasks").add_argument("run")
    sub.add_parser("selftest")
    a = ap.parse_args()
    {"outcome": cmd_outcome, "edits": cmd_edits, "tasks": cmd_tasks, "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    main()
