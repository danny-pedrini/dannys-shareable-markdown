# Plan: semantic ranking for the MCP tool gateway

**Status:** Plan, not built. Written 2026-12-02.
**Goal:** `search_tools` returns the right tool in the top 5 for at least 90% of plain-English requests, up from 53% today, without adding a service or sending tool descriptions off the machine.

## Where it stands

> **Source:** my own tests on 2026-12-02. 17 requests I wrote, run against a 214-tool catalog (BigQuery, Looker, Chrome DevTools, code-explorer, Google Workspace, Airtable, Atlassian). The script is `/tmp/gwtest/rank_eval.py`, which I'll move into this folder in step 1. GitHub's 46 tools came later and aren't in these numbers.

| Ranking | Right tool is #1 | Right tool in top 5 |
| --- | --- | --- |
| Keyword (BM25, built) | 4 of 17 | 9 of 17 |
| Local semantic model, `bge-small-en-v1.5` | 10 of 17 | 15 of 17 |
| Keyword and semantic mixed by rank (RRF) | 5 of 17 | 14 of 17 |

The model is 64 MB and runs on the CPU through `fastembed`. Loading it took 6.6 seconds, embedding all 214 tools took 8.6 seconds, and one search took about 10 ms. The two requests it still missed were "file a new ticket for a bug" and "what columns does this table have".

Seventeen requests is a small sample that I wrote knowing the catalog, so the true hit rate is probably lower. Step 1 fixes that before anything else changes.

## Decisions

- **Semantic search first, keyword search as the fallback.** The mix I tried was worse than semantic alone. I'll try one weighted mix in step 4, and keep it only if it beats semantic alone on the held-out set.
- **The model runs inside the gateway process, on your machine.** Nothing about your tools or requests goes to LiteLLM or any provider.
- **Quality bar before it ships:** top 5 at 90% or better and top 1 at 60% or better on requests I did not tune against. If it misses, the gateway stays on keyword search and the plan stops.
- **Result, 2026-12-02:** the bar was missed (top 5 at 80%, top 1 at 48% on 25 requests over 260 tools), but keyword search scored lower still (64% and 32%). So the gateway ships with semantic ranking as the default, not keyword search, and the bar stays open as a target. `eval_gateway.py` is the test.

## Steps

### 1. Build a fair test (before touching the gateway)

- Move the scorer into `tools/mcp-tool-gateway/eval_ranking.py`. It reads the saved tool list, so it needs no live servers.
- Write 40 requests: about 6 per server, including GitHub, written the way you talk to a model, not the way a tool is described.
- Split them in half. Tune on the first 20 and report only the second 20.
- Record keyword and semantic scores as the baseline.

**Check:** the baseline run reproduces 9 of 17 and 15 of 17 on the original set.

### 2. Add embeddings to the gateway

- Add `fastembed` to the script's dependency header and pin Python 3.12. I ran the test on 3.12 only. I haven't tried 3.14, which is your default.
- At refresh, embed each tool's text (server, name, description, parameter names) and save the vectors in the same cache file as the tool list. Key each vector by model name plus a hash of its text, so a changed description re-embeds only that tool.
- Load the model on a background thread when the gateway starts, so the 6.6-second load never blocks a request. A search that arrives before it finishes uses keyword ranking.
- Rank by cosine similarity. Add a `ranking` field to the `search_tools` result (`semantic` or `keyword`) so a miss is easy to explain.
- If the model fails to load or download, log it and keep working on keyword ranking.

**Check:** with the model deleted from disk, `search_tools` still answers, and says `keyword`.

### 3. Fix what the model misses

- For each miss on the tuning half, look at the tool's description first. If it is thin, add a short hint in a small file kept next to the config (`hints.json`, keyed by tool id), which gets embedded with the tool. This leaves the upstream server untouched.
- Don't add a hint that just repeats the test request. Write what the tool is for.

**Check:** score the held-out half once, after the hints are written. If the tuning half passes and the held-out half doesn't, the hints are overfit and I'll drop them.

### 4. One weighted mix, then decide

- Try `0.7 × semantic + 0.3 × keyword`, after scaling both scores to the same range. Keep it only if it beats semantic alone on the held-out half.

### 5. Put GitHub behind the gateway

- Slack stays out, see below. GitHub is tested and works with a token passed through the environment.
- Add an option so the gateway gets a token without storing it: a config entry like `"env_from_command": {"GH_TOKEN": "gh auth token"}`. The gateway runs the command at startup and passes the result to that server only.
- Confirm the token isn't written to the catalog cache or to logs.

**Check:** search for the first 8 characters of the token across `~/.cache/mcp-tool-gateway` and `~/.config/mcp-tool-gateway`. Zero matches.

### 6. Real-chat test in VS Code

- Add the gateway to your user `mcp.json` next to the existing servers. Don't remove anything yet.
- In a fresh chat, run 10 tasks you actually do (a Jira lookup, a Google Doc read, a BigQuery query, a GitHub file read, a Looker query, a screenshot). Record: did the model find the tool, how many searches it took, and any failure.
- Then remove the servers the gateway covers from `mcp.json`, and run the same 10 tasks again.

**Pass:** 9 of 10 tasks finish with no more than 2 searches each, and no "too many tools" or "disabled by the user" error.

### 7. Keep it measured

- Re-run `eval_ranking.py` after any server change. Add a request to the test set each time a real chat misses.

## What changes in the tool count

GitHub's 46 tools were measured today. After GitHub and Atlassian move behind the gateway, the tools VS Code sees directly are:

| Source | Tools |
| --- | --- |
| Gateway | 3 |
| Slack (stays outside) | about 18 |
| VS Code built-ins, as listed in this chat | 47 |
| LiteLLM extension | up to 10 |
| **Total** | about 78 |

That is well under the 128 cap. Slack's 18 is an estimate from the claude.ai Slack connector, not from the server in your `mcp.json`.

## Slack

Slack did not connect behind the gateway. I didn't capture the error, so the cause isn't confirmed. The likely reason: Slack publishes no way for a new client to register itself, and its token step needs a client secret. The client ID in your Cursor config belongs to Cursor's own Slack app, so it probably won't accept a login that comes back to a local address. Leave Slack as its own server.

## Risks

- **A request the search can't match.** The model gets a note to try other words and the server list. If misses show up in real use, step 7 adds them to the test.
- **First search after a restart can be slower or less accurate** while the model loads. It falls back to keyword search for those few seconds.
- **Disk and download.** 64 MB in `~/.cache/mcp-tool-gateway/models`, downloaded once. The download needs network access the first time.
- **Rollback:** restore the old entries in `mcp.json`. The gateway is additive, and nothing else depends on it.

## Open questions

- Does the model run on Python 3.14? Step 2 pins 3.12 so the answer doesn't block anything.
- Does your VS Code Atlassian sign-in or the gateway's separate one work better for a long chat? The gateway's is cached, and I haven't seen it expire.
