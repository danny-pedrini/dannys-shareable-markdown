#!/usr/bin/env python3
"""Run one reader job through a LiteLLM gateway (OpenAI-compatible). Runs in Danny's terminal; the Claude Code sandbox
cannot reach the gateway. Adapted from Quality-of-Care/Phase-3/Analytics/relabel-v2/run_relabel.py.

  python3 run_reader.py --check [--model <m>]     # one tiny call; prints OK or the error
  python3 run_reader.py --list                    # model names the gateway offers (for the step-up reader string)
  python3 run_reader.py run --job <job-folder> --tag p1 --temperature 0 [--model <m>] [--only ids.txt] [--mock]

A job folder (references/reader-jobs.md) holds inputs/batch_NN.md (records opening "## ID <id> "), ids.txt,
PROMPT-system.md and an optional job.json:
  {"required": ["changes"], "keys_file": true, "enums": {"verdict": ["right", "borderline", "wrong"]},
   "per_call": 5, "workers": 8}
keys_file true checks every changes[].key against keys.txt (catalog keys), plus NONE, PREFERENCE, NEW:<tag>
and PREFERENCE:<tag>. Output goes to <job>/out_<tag>/labels.jsonl. A rerun resumes and retries only failed inputs.
The screen ends with "<n> labeled, <m> left". IDs still left are written to out_<tag>/left.txt, never printed.

Environment: LITELLM_BASE_URL (the script posts to <base>/chat/completions), LITELLM_API_KEY, and LITELLM_MODEL unless
--model is given. Optional: LITELLM_TEMPERATURE ("none" omits it; --temperature wins), LITELLM_MAX_TOKENS (default 8000),
LITELLM_TOKEN_PARAM (max_tokens, or max_completion_tokens if an HTTP 400 names it).
Step-up reader: pass --model with the Opus 5.5 string from --list, or GPT-6 Sol with --temperature none.
Never put the key in a command or paste it into chat.
"""
import argparse
import http.client
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


class GatewayError(Exception):
    pass


SETTINGS = {"model": None, "temperature": None}


def env_ok():
    if not os.environ.get("LITELLM_BASE_URL") or not os.environ.get("LITELLM_API_KEY"):
        sys.exit("Set LITELLM_BASE_URL and LITELLM_API_KEY first, or use --mock.")
    if not (SETTINGS["model"] or os.environ.get("LITELLM_MODEL")):
        sys.exit("Set LITELLM_MODEL or pass --model.")


def headers():
    return {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LITELLM_API_KEY"],
            "User-Agent": "ai-handle-time-analysis/1.0"}


def call_model(system, user):
    """Return the reply text. Raise GatewayError after repeated failures."""
    base = os.environ["LITELLM_BASE_URL"].rstrip("/")
    payload = {"model": SETTINGS["model"] or os.environ["LITELLM_MODEL"],
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    temp = SETTINGS["temperature"] if SETTINGS["temperature"] is not None else os.environ.get("LITELLM_TEMPERATURE", "0")
    if str(temp).lower() != "none":
        payload["temperature"] = float(temp)
    payload[os.environ.get("LITELLM_TOKEN_PARAM", "max_tokens")] = int(os.environ.get("LITELLM_MAX_TOKENS", "8000"))
    body = json.dumps(payload).encode()
    last = ""
    for attempt in range(6):
        wait = min(120, 5 * 2 ** attempt) * (0.5 + random.random())
        try:
            req = urllib.request.Request(base + "/chat/completions", data=body, headers=headers())
            with urllib.request.urlopen(req, timeout=300) as resp:
                data = json.load(resp)
            content = data["choices"][0]["message"].get("content")
            if isinstance(content, list):
                content = "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
            if not content:
                last = "empty content (token limit or filter?)"
                time.sleep(wait / 4)
                continue
            return content
        except urllib.error.HTTPError as e:
            last = "HTTP %s: %r" % (e.code, e.read()[:300])
            if e.code in (429, 500, 502, 503, 504):
                ra = e.headers.get("Retry-After") if e.headers else None
                time.sleep(float(ra) if ra and ra.isdigit() else wait)
                continue
            raise GatewayError(last)  # 400, 401, 403, 404: retrying will not help
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException,
                json.JSONDecodeError, KeyError, IndexError, TypeError) as e:
            last = "%s: %s" % (type(e).__name__, e)
            time.sleep(wait)
    raise GatewayError("gave up after 6 attempts; last error: " + last)


def json_objects(text):
    """Yield every top-level JSON object in text, one-line or pretty-printed. Skips fences and prose."""
    text = re.sub(r"```(?:json|jsonl)?", "", text or "")
    dec, i = json.JSONDecoder(), 0
    while True:
        i = text.find("{", i)
        if i < 0:
            return
        try:
            obj, end = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(obj, dict):
            yield obj
        i = end


class Job:
    def __init__(self, folder):
        self.dir = Path(folder)
        for need in ("inputs", "ids.txt", "PROMPT-system.md"):
            if not (self.dir / need).exists():
                sys.exit("Stopped. The job folder lacks %s: %s" % (need, self.dir))
        self.cfg = json.loads((self.dir / "job.json").read_text()) if (self.dir / "job.json").exists() else {}
        self.system = (self.dir / "PROMPT-system.md").read_text(encoding="utf-8")
        self.ids = [l.strip() for l in (self.dir / "ids.txt").read_text().splitlines() if l.strip()]
        self.recs = {}
        for path in sorted((self.dir / "inputs").glob("batch_*.md")):
            for chunk in re.split(r"(?m)^(?=## ID )", path.read_text(encoding="utf-8")):
                m = re.match(r"## ID (\S+) ", chunk)
                if m:
                    self.recs[m.group(1)] = chunk.strip() + "\n"
        self.keys = None
        if self.cfg.get("keys_file"):
            kp = self.dir / "keys.txt"
            if not kp.exists():
                sys.exit("Stopped. job.json asks for keys.txt, which is missing.")
            self.keys = {l.strip() for l in kp.read_text().splitlines() if l.strip()}

    def valid(self, obj, expected):
        i = obj.get("id")
        if not isinstance(i, str) or i not in expected:
            return None, "unexpected id"
        for f in self.cfg.get("required", []):
            if f not in obj:
                return None, "missing field " + f
        for f, allowed in self.cfg.get("enums", {}).items():
            if f in obj and obj[f] not in allowed:
                return None, "bad value for " + f
        if self.keys is not None:
            ch = obj.get("changes")
            if not isinstance(ch, list) or not ch:
                return None, "no changes list"
            for c in ch:
                if not isinstance(c, dict):
                    return None, "change is not an object"
                k = c.get("key")
                cat = isinstance(k, str) and k in self.keys
                if not (cat or (isinstance(k, str) and (k in ("NONE", "PREFERENCE") or k.startswith(("NEW:", "PREFERENCE:"))))):
                    return None, "invalid key"
                if not cat:
                    c.setdefault("fit", "yes")
                if c.get("fit") not in ("yes", "partial"):
                    return None, "invalid fit"
        return i, ""

    def parse(self, text, expected):
        good, problems = {}, []
        for obj in json_objects(text):
            i, why = self.valid(obj, expected)
            if i:
                good[i] = obj
            else:
                problems.append(why)
        return good, problems

    def mock(self, user):
        lines = []
        for m in re.finditer(r"(?m)^## ID (\S+) ", user):
            o = {"id": m.group(1)}
            for f in self.cfg.get("required", []):
                o[f] = self.cfg.get("enums", {}).get(f, ["mock"])[0]
            if self.keys is not None or "changes" in self.cfg.get("required", []):
                o["changes"] = [{"what": "mock", "quote": "", "key": "NONE", "fit": "yes"}]
            lines.append(json.dumps(o))
        return "\n".join(lines)


def label_group(job, ids, mock):
    def ask(group):
        user = "Read the following records. Output one JSON line per record and nothing else.\n\n<records>\n" + \
               "\n".join(job.recs[i] for i in group) + "</records>\n"
        return job.mock(user) if mock else call_model(job.system, user)
    got, _ = job.parse(ask(ids), set(ids))
    for i in [i for i in ids if i not in got]:
        g1, p1 = job.parse(ask([i]), {i})
        got.update(g1)
        if i not in g1:
            got[i] = {"id": i, "_failed": True, "note": "; ".join(p1)[:200]}
    return got


def read_out(path):
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                o = json.loads(line)
                out[o["id"]] = o
            except (json.JSONDecodeError, KeyError, TypeError):
                pass
    return out


def cmd_run(a):
    job = Job(a.job)
    if not a.mock:
        env_ok()
    out_dir = job.dir / ("out_%s" % a.tag)
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "labels.jsonl"
    ids = job.ids
    if a.only:
        wanted = {l.strip() for l in Path(a.only).read_text().splitlines() if l.strip()}
        ids = [i for i in ids if i in wanted]
    existing = read_out(out_path)
    done = {i for i, o in existing.items() if not o.get("_failed")}
    todo = [i for i in ids if i in job.recs and i not in done]
    absent = [i for i in ids if i not in job.recs]
    print("%d inputs, %d already labeled, %d to do, %d with no input record" % (len(ids), len(done & set(ids)), len(todo), len(absent)))
    per = int(job.cfg.get("per_call", 5))
    groups = [todo[i:i + per] for i in range(0, len(todo), per)]
    n, stopped = 0, 0
    ex = ThreadPoolExecutor(int(job.cfg.get("workers", 8)))
    try:
        futs = {ex.submit(label_group, job, g, a.mock): g for g in groups}
        for fut in as_completed(futs):
            try:
                got = fut.result()
            except GatewayError as e:
                stopped += 1
                print("  a group of %d was left unlabeled: %s" % (len(futs[fut]), e), flush=True)
                if stopped >= 3:
                    print("Three groups failed on the gateway. Stopping; rerun the same command to resume.")
                    ex.shutdown(wait=False, cancel_futures=True)
                    break
                continue
            with open(out_path, "a", encoding="utf-8") as fh:
                for obj in got.values():
                    fh.write(json.dumps(obj) + "\n")
            n += len(got)
            print("  read %d/%d" % (n, len(todo)), flush=True)
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    final = read_out(out_path)
    left = [i for i in ids if i not in final or final[i].get("_failed")]
    (out_dir / "left.txt").write_text("\n".join(left) + ("\n" if left else ""))
    print("%d labeled, %d left" % (len(ids) - len(left), len(left)))
    sys.exit(0 if not left else 2)


def cmd_check(a):
    env_ok()
    try:
        reply = call_model("You are a connectivity check.", "Reply with the single word OK.")
    except GatewayError as e:
        sys.exit("Check failed for model %s: %s" % (SETTINGS["model"] or os.environ.get("LITELLM_MODEL"), e))
    print("OK: model %s answered (%d characters)" % (SETTINGS["model"] or os.environ.get("LITELLM_MODEL"), len(reply)))


def cmd_list(_a):
    if not os.environ.get("LITELLM_BASE_URL") or not os.environ.get("LITELLM_API_KEY"):
        sys.exit("Set LITELLM_BASE_URL and LITELLM_API_KEY first.")
    req = urllib.request.Request(os.environ["LITELLM_BASE_URL"].rstrip("/") + "/models", headers=headers())
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as e:
        sys.exit("Listing failed: %s" % e)
    for m in sorted(d.get("id", "") for d in data.get("data", [])):
        print(m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["run"])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--job")
    ap.add_argument("--tag", default="p1")
    ap.add_argument("--temperature", help='number, or "none" to omit it')
    ap.add_argument("--model")
    ap.add_argument("--only", help="file of IDs, one per line: read just these")
    ap.add_argument("--mock", action="store_true", help="fake output, no network, for plumbing tests")
    a = ap.parse_args()
    SETTINGS["model"] = a.model
    SETTINGS["temperature"] = a.temperature
    if a.check:
        cmd_check(a)
    elif a.list:
        cmd_list(a)
    elif a.cmd == "run":
        if not a.job:
            sys.exit("run needs --job <job-folder>")
        cmd_run(a)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
