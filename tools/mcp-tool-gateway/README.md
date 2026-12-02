# MCP tool gateway

One local MCP server that sits in front of many MCP servers and shows the model three tools: `search_tools`, `get_tool_schema` and `call_tool`. The search runs on your machine, so it works with any model and any MCP client (VS Code, Cursor, Claude Code). It needs nothing from the LiteLLM platform team.

**Why:** VS Code refuses a request over 128 tools and collapses the rest into groups that the model often fails to open. Three tools never hit that limit. Tested on 6 of the 9 VS Code servers: 182 tools, about 74k tokens of definitions by a rough count, replaced by about 375 tokens.

## Set up

1. Import your servers. This copies commands and settings (including any secrets in `env`) into a private file and prints names only:
   `uv run --script gateway.py --import "$HOME/Library/Application Support/Code/User/mcp.json"`
   The file is `~/.config/mcp-tool-gateway/servers.json`, mode 600, outside this repo.
2. Build the tool list: `uv run --script gateway.py --refresh`. It is kept for 24 hours.
3. Add one server to `mcp.json` that runs `uv run --script <path>/gateway.py`, and remove the servers it now covers.

## What it does not do yet

- **Remote servers need their own sign-in.** GitHub, Atlassian and Slack are remote servers that VS Code signs in to itself. The gateway reaches them through `mcp-remote`, which holds a separate sign-in and has none saved for these three. Until you sign in once, keep them as normal servers in `mcp.json` (about 100 tools, under the limit).
- **Search is keyword-based** (BM25 over name and description). It can miss a tool whose description shares no words with your request. The `search_tools` description lists the server names to help.
- **Write guard:** a tool the server marks as changing data needs `confirm_write=true`. Set `"confirm_writes": false` on a server whose "writes" are harmless, such as `chrome-devtools`.
- **Not run through a real chat yet.** Tested with a scripted MCP client only.
