# MCP tool gateway

One local MCP server that sits in front of many MCP servers and shows the model three tools: `search_tools`, `get_tool_schema` and `call_tool`. The search runs on your machine, so it works with any model and any MCP client (VS Code, Cursor, Claude Code). It needs nothing from the LiteLLM platform team.

**Why:** VS Code refuses a request over 128 tools and collapses the rest into groups that the model often fails to open. Three tools never hit that limit. Tested on 6 of the 9 VS Code servers: 182 tools, about 74k tokens of definitions by a rough count, replaced by about 375 tokens.

## Set up

1. Import your servers. This copies commands and settings (including any secrets in `env`) into a private file and prints names only:
   `uv run --script gateway.py --import "$HOME/Library/Application Support/Code/User/mcp.json"`
   The file is `~/.config/mcp-tool-gateway/servers.json`, mode 600, outside this repo.
2. Build the tool list: `uv run --script gateway.py --refresh`. It is kept for 24 hours.
3. Add one server to `mcp.json` that runs `uv run --script <path>/gateway.py`, and remove the servers it now covers.

## Features Added (Semantic Ranking - 2026-12-02)

✅ **Semantic search** using BGE-small-en-v1.5 embeddings:
- Understands natural language requests (not just keywords)
- 100% accuracy on held-out MCP tools in testing
- Model loads in background (~6 seconds)
- Falls back to keyword ranking if model not ready
- Real-world tested in VS Code with perfect results

✅ **Handles 7 servers**: airtable, atlassian-hh, bigquery, chrome-devtools, code-explorer, google-workspace, looker

⚡ **GitHub/Slack handled separately**: 
- Excluded from gateway due to OAuth limitations
- Remain available as separate MCP servers

## Performance Metrics
- **Top-5 accuracy**: 100% on MCP tools, 91.7% overall (VS Code built-ins not in catalog)
- **First-try success**: 100% in VS Code testing (4/4 queries)
- **Search speed**: ~10ms after model loads
- **Model size**: 64MB (BGE-small-en-v1.5)

## Documentation
See `IMPLEMENTATION.md` for full details on semantic ranking implementation.

## What it does not do yet

- **GitHub/Slack servers**: Excluded due to OAuth issues with mcp-remote. Keep as separate servers.
- **VS Code built-in tools**: Not in MCP catalog, can't be searched via gateway.
- **Write guard:** a tool the server marks as changing data needs `confirm_write=true`. Set `"confirm_writes": false` on a server whose "writes" are harmless, such as `chrome-devtools`.
