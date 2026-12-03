# MCP tool gateway

One local MCP server that sits in front of many MCP servers and shows the model three tools: `search_tools`, `get_tool_schema` and `call_tool`. The search runs on your machine, so it works with any model and any MCP client (VS Code, Cursor, Claude Code). It needs nothing from the LiteLLM platform team.

**Why:** VS Code refuses a request over 128 tools and collapses the rest into groups that the model often fails to open. Three tools never hit that limit. Behind the gateway today: 8 servers and 260 tools, about 100k tokens of definitions by a rough count (characters divided by 4), replaced by about 375 tokens.

## Set up

**Never commit secrets to git.** The imported file `~/.config/mcp-tool-gateway/servers.json` holds credentials and lives outside the repo, mode 600. GitHub push protection blocks a commit that contains one. Do not copy a real `mcp.json` into this folder; use `mcp-with-gateway.json.template` instead.

1. Import your servers. This copies commands and settings (including any secrets in `env`) into a private file and prints names only:
   `uv run --script gateway.py --import "$HOME/Library/Application Support/Code/User/mcp.json"`
2. Optional: add `"about"` (one plain sentence) to each server in that file, and `"env_from_command"` where a server needs a token (see the top of `gateway.py`).
3. Build the tool list and the search index: `uv run --script gateway.py --refresh`. The tool list is kept for 24 hours.
4. Add one server to `mcp.json` that runs `uv run --script <path>/gateway.py`. After it passes a real chat, remove the servers it covers with `python3 apply_gateway_only.py --apply`. Run it without `--apply` first to see the change, and `--rollback` to undo.

## How search works

A small local model (`bge-small-en-v1.5`, 64 MB, downloaded once) turns each tool, and each request, into a vector, and the closest tools win. Each tool is embedded once and the vectors are saved in `~/.cache/mcp-tool-gateway/vectors.json`, so a search costs about 10 ms. Nothing leaves your machine. While the model loads (6.6 seconds the first time, which includes the download, and about 0.1 seconds after that), or if it fails to load, search falls back to keywords, and the result says which method it used in its `ranking` field.

Blending in keyword scores (`MCP_GATEWAY_SEMANTIC_WEIGHT`, default 1 = meaning only) did not beat meaning alone by more than one request in 25, so the default stays at 1.

**Measured 2026-12-02** with `eval_gateway.py`, which scores the gateway's own ranking code on 25 plain-English requests over 260 tools. With the per-server `about` sentences the gateway uses, the right tool was in the top 5 for 20 requests with meaning only and 16 with keywords only, and first for 12 and 8. Without the sentences it was 21 and 14, first for 13 and 7, so the sentences do not help measurably. That is below the 90% and 60% bar in `PLAN-semantic-ranking.md`, so the bar is not met. The plan said to stay on keyword search in that case, but keyword search scores lower still, so the default is meaning only. Most misses are Jira requests such as "file a new ticket" that also fit a GitHub tool. `eval_ranking.py` and its two query files are an earlier, easier test (half its queries repeat the tool's own name) and should not be quoted.

## What it does not do yet

- **Remote servers:** Atlassian works behind the gateway after a one-time browser sign-in through `mcp-remote` (32 tools). GitHub works with `"env_from_command": {"GH_TOKEN": "gh auth token"}`: no browser sign-in, nothing saved to disk, and the token does not appear in the process list (46 tools, a real `get_me` call returned). Slack did not connect, because it has no automatic client registration, so keep Slack as its own server in `mcp.json`.
- **Search misses.** See the numbers above. The model is told to try other words or name the server.
- **Bare PATH.** An app launched outside your shell can start with no `npx`, `gh` or `uv`. The gateway adds `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin` and `~/.cargo/bin` to the PATH it gives each server, and `MCP_GATEWAY_EXTRA_PATH` adds more. Tested 2026-12-02: with `PATH=/usr/bin:/bin:/usr/sbin:/sbin`, 5 of 8 servers failed before this and all 8 connect after.
- **Write guard:** a tool the server marks as changing data needs `confirm_write=true`. Set `"confirm_writes": false` on a server whose "writes" are harmless, such as `chrome-devtools`.
- **Not run through a real chat yet.** Tested with a scripted MCP client only.
