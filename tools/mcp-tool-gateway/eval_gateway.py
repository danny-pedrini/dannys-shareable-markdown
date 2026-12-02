#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=1.12,<2", "fastembed", "jsonschema"]
# ///
"""Score tool search through gateway.py's own ranking code, not a copy of it.

Requests are written the way Danny talks to a model, not the way a tool is named. Each lists the tool
ids that count as a right answer. Run it after changing gateway.py, a server, or a hint.

  uv run --script eval_gateway.py                  all requests, every blend weight
  uv run --script eval_gateway.py --misses         also list what each weight got wrong
  uv run --script eval_gateway.py --no-about       ignore the per-server descriptions, to see what they add
  uv run --script eval_gateway.py --catalog PATH   score a different saved tool list

Reads the saved tool list (default ~/.cache/mcp-tool-gateway/catalog.json), so no servers need to run.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("gateway", Path(__file__).with_name("gateway.py"))
gw = importlib.util.module_from_spec(spec)
sys.modules["gateway"] = gw
spec.loader.exec_module(gw)

# (request, ids that count as right)
REQUESTS: list[tuple[str, set[str]]] = [
    ("who am I signed in as", {"atlassian-hh/atlassianUserInfo"}),
    ("file a new ticket for a bug", {"atlassian-hh/createJiraIssue"}),
    ("move an issue to done", {"atlassian-hh/transitionJiraIssue"}),
    ("find confluence pages about a topic", {"atlassian-hh/searchConfluenceUsingCql", "atlassian-hh/search"}),
    ("look up a jira issue by key", {"atlassian-hh/getJiraIssue"}),
    ("add a note to an existing ticket", {"atlassian-hh/addCommentToJiraIssue"}),
    ("run a sql query on the warehouse", {"bigquery/execute_sql"}),
    ("what columns does this table have", {"bigquery/get_table_info"}),
    ("read the text of a google doc", {"google-workspace/get_doc_as_markdown", "google-workspace/get_doc_content"}),
    ("pull rows from a spreadsheet", {"google-workspace/read_sheet_values"}),
    ("take a picture of the page", {"chrome-devtools/take_screenshot"}),
    ("open a website", {"chrome-devtools/navigate_page", "chrome-devtools/new_page"}),
    ("who calls this function", {"code-explorer/find_callers"}),
    ("search the codebase by meaning", {"code-explorer/semantic_search"}),
    ("list records in an airtable table", {"airtable/list_records"}),
    ("run a looker query", {"looker/query", "looker/query_sql", "looker/run_look"}),
    ("show the dashboards", {"looker/get_dashboards"}),
    ("read a file from a repository", {"github/get_file_contents"}),
    ("open a new issue on github", {"github/issue_write"}),
    ("who am I on github", {"github/get_me"}),
    ("find pull requests about a topic", {"github/search_pull_requests", "github/list_pull_requests"}),
    ("search code across repositories", {"github/search_code"}),
    ("see recent commits on a branch", {"github/list_commits"}),
    ("read what reviewers said on a pull request", {"github/pull_request_read"}),
    ("start a new branch", {"github/create_branch"}),
]
WEIGHTS = [1.0, 0.85, 0.7, 0.5, 0.0]


def load_entries(paths: list[str]) -> list[dict]:
    about: dict[str, str] = {}
    cfg = Path(os.environ.get("MCP_GATEWAY_CONFIG", "~/.config/mcp-tool-gateway/servers.json")).expanduser()
    if cfg.exists():  # only the 'about' sentences are read, nothing else from the file is used or printed
        about = {n: c.get("about", "") for n, c in json.loads(cfg.read_text()).get("mcpServers", {}).items()}
    entries = []
    for p in paths:
        for server, v in json.loads(Path(p).expanduser().read_text()).items():
            for t in v.get("tools", []):
                entries.append({**t, "server": server, "about": about.get(server, ""), "id": f"{server}/{t['name']}"})
    return entries


def main() -> None:
    paths = [sys.argv[sys.argv.index("--catalog") + 1]] if "--catalog" in sys.argv else [
        "~/.cache/mcp-tool-gateway/catalog.json"]
    entries = load_entries(paths)
    if "--no-about" in sys.argv:
        for e in entries:
            e["about"] = ""
    assert len({e["id"] for e in entries}) == len(entries), "duplicate tool ids in the catalog"
    ids = {e["id"] for e in entries}
    unscorable = [q for q, ok in REQUESTS if not ok & ids]
    reqs = [(q, ok) for q, ok in REQUESTS if ok & ids]
    print(f"{len(entries)} tools, {len({e['server'] for e in entries})} servers, {len(reqs)} requests scored"
          + (f" ({len(unscorable)} skipped, answer not in catalog: {unscorable})" if unscorable else ""))
    gw.SEMANTIC_RANKER.load()
    gw.SEMANTIC_RANKER.warm(entries)
    show = "--misses" in sys.argv
    for w in WEIGHTS:
        gw.SEMANTIC_WEIGHT = w
        top1 = top5 = 0
        misses = []
        for q, ok in reqs:
            hits, method = gw.ranked(entries, q, 5)
            got = [h["id"] for h in hits]
            top1 += bool(got) and got[0] in ok
            if any(g in ok for g in got):
                top5 += 1
            else:
                misses.append(q)
        label = "semantic only" if w == 1 else ("keyword only" if w == 0 else f"{w:g} meaning / {1 - w:.2g} keyword")
        print(f"{label:28s} top1 {top1:2d}/{len(reqs)}   top5 {top5:2d}/{len(reqs)}   method reported: {method}")
        if show and misses:
            print("    misses:", misses)


if __name__ == "__main__":
    main()
