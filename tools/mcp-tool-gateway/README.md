# MCP tool gateway

One local MCP server that sits in front of many MCP servers and shows the model three tools: `search_tools`, `get_tool_schema` and `call_tool`. The search runs on your machine, so it works with any model and any MCP client (VS Code, Cursor, Claude Code). It needs nothing from the LiteLLM platform team.

**Why:** VS Code refuses a request over 128 tools and collapses the rest into groups that the model often fails to open. Three tools never hit that limit. Tested on 6 of the 9 VS Code servers: 182 tools, about 74k tokens of definitions by a rough count, replaced by about 375 tokens.

## Set up

## SECURITY WARNING
**Never commit secrets to git!** The imported configuration in `~/.config/mcp-tool-gateway/servers.json` contains sensitive credentials and must remain outside the repository. GitHub push protection will block commits containing secrets.

1. Import your servers. This copies commands and settings (including any secrets in `env`) into a private file and prints names only:
   `uv run --script gateway.py --import "$HOME/Library/Application Support/Code/User/mcp.json"`
   The file is `~/.config/mcp-tool-gateway/servers.json`, mode 600, outside this repo.
2. Build the tool list: `uv run --script gateway.py --refresh`. It is kept for 24 hours.
3. Add one server to `mcp.json` that runs `uv run --script <path>/gateway.py`, and remove the servers it now covers.

## What it does not do yet

- **Remote servers:** Atlassian works behind the gateway after a one-time browser sign-in through `mcp-remote` (32 tools, tested 2026-12-02). GitHub works with a token passed through an environment variable, no browser sign-in (46 tools, tested the same day). Slack did not connect, because it has no automatic client registration, so keep Slack as its own server in `mcp.json`.
- **Search is keyword-based** (BM25 over name and description). It can miss a tool whose description shares no words with your request. The `search_tools` description lists the server names to help.
- **Write guard:** a tool the server marks as changing data needs `confirm_write=true`. Set `"confirm_writes": false` on a server whose "writes" are harmless, such as `chrome-devtools`.
- **Not run through a real chat yet.** Tested with a scripted MCP client only.
