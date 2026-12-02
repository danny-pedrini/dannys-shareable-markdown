#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.12,<2"]
# ///
"""Local MCP tool-search gateway.

One MCP server that fronts many MCP servers and shows the client three tools
instead of hundreds: search_tools, get_tool_schema, call_tool. It works with
any model and any MCP client (VS Code, Cursor, Claude Code), because the
search happens in this process and not in the model provider.

Upstream servers are stdio commands in a config file kept outside the repo
(default ~/.config/mcp-tool-gateway/servers.json, same shape as an
`mcpServers` block). A remote server goes in as `npx -y mcp-remote <url>`, so
its sign-in is the one mcp-remote already caches.

  uv run --script gateway.py                      run as a stdio MCP server
  uv run --script gateway.py --refresh            rebuild the tool catalog and exit
  uv run --script gateway.py --import MCP_JSON    convert a VS Code or Cursor mcp.json into the config
                                                  (secrets are copied, never printed) [--skip a,b]

Per-server option "confirm_writes": false turns off the write prompt for that server (for
example a browser server whose "writes" are only page actions).

Settings (environment): MCP_GATEWAY_CONFIG, MCP_GATEWAY_CACHE,
MCP_GATEWAY_TTL_HOURS (24), MCP_GATEWAY_CONNECT_TIMEOUT seconds (45).
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

from jsonschema import Draft202012Validator
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP
from mcp.types import ContentBlock

CONFIG = Path(os.environ.get("MCP_GATEWAY_CONFIG", "~/.config/mcp-tool-gateway/servers.json")).expanduser()
CACHE = Path(os.environ.get("MCP_GATEWAY_CACHE", "~/.cache/mcp-tool-gateway/catalog.json")).expanduser()
TTL_SECONDS = float(os.environ.get("MCP_GATEWAY_TTL_HOURS", "24")) * 3600
CONNECT_TIMEOUT = float(os.environ.get("MCP_GATEWAY_CONNECT_TIMEOUT", "45"))
MUTATING_WORDS = re.compile(
    r"(^|[_\-.])(create|update|edit|delete|remove|send|post|add|transition|write|merge|push|upload|move|"
    r"archive|set|import|publish|reply|comment|modify|rename|insert|append|batch|execute|assign|link|submit)"
    r"([_\-.]|$)",
    re.I,
)


def log(message: str) -> None:
    print(f"[mcp-tool-gateway] {message}", file=sys.stderr, flush=True)


def load_config() -> dict[str, dict[str, Any]]:
    if not CONFIG.exists():
        log(f"no config at {CONFIG}")
        return {}
    data = json.loads(CONFIG.read_text())
    servers = data.get("mcpServers") or data.get("servers") or {}
    return {name: cfg for name, cfg in servers.items() if cfg.get("command")}


def expand(value: str) -> str:
    return os.path.expandvars(os.path.expanduser(value))


class Upstream:
    """One upstream server, run in its own long-lived task so its stdio contexts open and close together."""

    def __init__(self, name: str, cfg: dict[str, Any]) -> None:
        self.name, self.cfg = name, cfg
        self.session: ClientSession | None = None
        self.error: str | None = None
        self._task: asyncio.Task | None = None
        self._ready = asyncio.Event()
        self._stop = asyncio.Event()

    async def _run(self) -> None:
        params = StdioServerParameters(
            command=expand(self.cfg["command"]),
            args=[expand(str(a)) for a in self.cfg.get("args", [])],
            env={**os.environ, **{k: expand(str(v)) for k, v in self.cfg.get("env", {}).items()}},
        )
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self.session = session
                    self._ready.set()
                    await self._stop.wait()
        except Exception as exc:  # noqa: BLE001 - any failure is reported to the model, never raised into the loop
            self.error = f"{type(exc).__name__}: {exc}"
        finally:
            self.session = None
            self._ready.set()

    async def connect(self) -> ClientSession:
        if self.session:
            return self.session
        if self._task is None or self._task.done():
            self._ready, self._stop, self.error = asyncio.Event(), asyncio.Event(), None
            self._task = asyncio.create_task(self._run())
        try:
            await asyncio.wait_for(self._ready.wait(), CONNECT_TIMEOUT)
        except asyncio.TimeoutError:
            self.error = f"no response within {CONNECT_TIMEOUT:.0f}s (a sign-in prompt may be waiting)"
        if not self.session:
            raise RuntimeError(f"server '{self.name}' is unavailable: {self.error}")
        return self.session


UPSTREAMS: dict[str, Upstream] = {}
_cache: dict[str, Any] = {}


def load_cache() -> None:
    try:
        _cache.update(json.loads(CACHE.read_text()))
    except (OSError, ValueError):
        pass


def save_cache() -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(_cache))


def is_mutating(name: str, annotations: dict[str, Any] | None) -> bool:
    hints = annotations or {}
    if hints.get("readOnlyHint") is True:
        return False
    if hints.get("destructiveHint") is True or hints.get("readOnlyHint") is False:
        return True
    return bool(MUTATING_WORDS.search(name))


async def server_tools(up: Upstream, force: bool = False) -> list[dict[str, Any]]:
    entry = _cache.get(up.name)
    if entry and not force and time.time() - entry["at"] < TTL_SECONDS:
        return entry["tools"]
    session = await up.connect()
    tools: list[dict[str, Any]] = []
    cursor = None
    while True:
        page = await session.list_tools(cursor=cursor) if cursor else await session.list_tools()
        for t in page.tools:
            annotations = t.annotations.model_dump(exclude_none=True) if t.annotations else None
            tools.append(
                {
                    "name": t.name,
                    "description": t.description or "",
                    "schema": t.inputSchema,
                    "mutating": is_mutating(t.name, annotations),
                }
            )
        cursor = page.nextCursor
        if not cursor:
            break
    _cache[up.name] = {"at": time.time(), "tools": tools}
    save_cache()
    return tools


async def catalog(only: str | None = None) -> tuple[list[dict[str, Any]], dict[str, str]]:
    names = [n for n in UPSTREAMS if only in (None, n)]
    results = await asyncio.gather(*(server_tools(UPSTREAMS[n]) for n in names), return_exceptions=True)
    entries: list[dict[str, Any]] = []
    problems: dict[str, str] = {}
    for name, result in zip(names, results):
        if isinstance(result, Exception):
            problems[name] = str(result)
            continue
        for t in result:
            entries.append({**t, "server": name, "id": f"{name}/{t['name']}"})
    return entries, problems


def tokens(text: str) -> list[str]:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    words = [w for w in re.split(r"[^A-Za-z0-9]+", text.lower()) if w]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


def rank(entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
    q = tokens(query)
    docs = [tokens(f"{e['server']} {e['name']} {e['name']} {e['description']}") for e in entries]
    n = len(docs)
    avg = (sum(len(d) for d in docs) / n) if n else 1
    df = Counter(t for d in docs for t in set(d))
    scored = []
    for e, d in zip(entries, docs):
        tf = Counter(d)
        score = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                score += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(d) / (avg or 1)))
        if score > 0:
            scored.append((score, e))
    scored.sort(key=lambda s: -s[0])
    return [e for _, e in scored[:k]]


def brief(e: dict[str, Any]) -> dict[str, Any]:
    props = (e["schema"] or {}).get("properties", {})
    required = set((e["schema"] or {}).get("required", []))
    return {
        "tool_id": e["id"],
        "description": e["description"][:300],
        "parameters": [f"{p}{'*' if p in required else ''}" for p in props],
        "changes_data": e["mutating"],
    }


def build_server() -> FastMCP:
    names = ", ".join(UPSTREAMS) or "none configured"
    mcp = FastMCP("tool-gateway")

    @mcp.tool(
        name="search_tools",
        description=(
            "Find tools by describing what you need in plain words, such as 'create jira issue', "
            "'read google doc', or 'run bigquery sql'. Returns up to top_k matches with tool_id, "
            "description, and parameter names (* means required). Servers behind this gateway: "
            f"{names}. Call get_tool_schema for full parameter details, then call_tool."
        ),
    )
    async def search_tools(query: str, top_k: int = 5, server: str | None = None) -> str:
        entries, problems = await catalog(server)
        hits = rank(entries, query, max(1, min(top_k, 20)))
        out: dict[str, Any] = {"matches": [brief(e) for e in hits]}
        if not hits:
            out["note"] = "No match. Try other words, or name the server."
        if problems:
            out["unavailable_servers"] = problems
        return json.dumps(out, indent=1)

    @mcp.tool(name="get_tool_schema", description="Return the full input schema for one tool_id from search_tools.")
    async def get_tool_schema(tool_id: str) -> str:
        entries, _ = await catalog(tool_id.split("/", 1)[0])
        for e in entries:
            if e["id"] == tool_id:
                return json.dumps({**brief(e), "input_schema": e["schema"]}, indent=1)
        raise ValueError(f"Unknown tool_id '{tool_id}'. Run search_tools first.")

    @mcp.tool(
        name="call_tool",
        description=(
            "Run one tool found with search_tools. Arguments are checked against its schema first. "
            "A tool marked changes_data=true writes or sends something: ask the user, then pass "
            "confirm_write=true."
        ),
    )
    async def call_tool(
        tool_id: str, arguments: dict[str, Any] | None = None, confirm_write: bool = False
    ) -> Sequence[ContentBlock]:
        server, _, name = tool_id.partition("/")
        if server not in UPSTREAMS:
            raise ValueError(f"Unknown server '{server}'. Servers: {names}.")
        entries, _ = await catalog(server)
        entry = next((e for e in entries if e["id"] == tool_id), None)
        if entry is None:
            raise ValueError(f"Unknown tool_id '{tool_id}'. Run search_tools first.")
        guard = UPSTREAMS[server].cfg.get("confirm_writes", True)
        if entry["mutating"] and guard and not confirm_write:
            raise ValueError(f"'{tool_id}' changes data. Ask the user, then call again with confirm_write=true.")
        arguments = arguments or {}
        errors = sorted(Draft202012Validator(entry["schema"] or {}).iter_errors(arguments), key=lambda e: e.path)
        if errors:
            raise ValueError("Invalid arguments: " + "; ".join(e.message for e in errors[:5]))
        session = await UPSTREAMS[server].connect()
        result = await session.call_tool(name, arguments)
        if result.isError:
            text = " ".join(getattr(c, "text", "") for c in result.content) or "tool reported an error"
            raise RuntimeError(text)
        return list(result.content)

    return mcp


def import_config(source: str, skip: set[str]) -> None:
    """Write servers.json from a VS Code ('servers') or Cursor ('mcpServers') file. Prints names only."""
    data = json.loads(Path(source).expanduser().read_text())
    servers = data.get("servers") or data.get("mcpServers") or {}
    out: dict[str, Any] = {}
    for name, cfg in servers.items():
        if name in skip:
            log(f"skipped {name}")
            continue
        if cfg.get("command"):
            entry = {"command": cfg["command"], "args": cfg.get("args", [])}
            if cfg.get("env"):
                entry["env"] = cfg["env"]
        elif cfg.get("url"):
            args = ["-y", "mcp-remote", cfg["url"]]
            for key, value in (cfg.get("headers") or {}).items():
                args += ["--header", f"{key}: {value}"]
            entry = {"command": "npx", "args": args}
        else:
            log(f"skipped {name}: no command or url")
            continue
        out[name] = entry
        log(f"imported {name} ({'remote via mcp-remote' if cfg.get('url') else 'local'})")
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({"mcpServers": out}, indent=2))
    CONFIG.chmod(0o600)
    log(f"wrote {CONFIG} ({len(out)} servers, mode 600)")


async def refresh() -> None:
    for name, up in UPSTREAMS.items():
        start = time.time()
        try:
            tools = await server_tools(up, force=True)
            log(f"{name}: {len(tools)} tools in {time.time() - start:.1f}s")
        except Exception as exc:  # noqa: BLE001
            log(f"{name}: FAILED {exc}")
        finally:
            up._stop.set()
    await asyncio.sleep(0.5)


def main() -> None:
    if "--import" in sys.argv:
        skip = set(sys.argv[sys.argv.index("--skip") + 1].split(",")) if "--skip" in sys.argv else set()
        import_config(sys.argv[sys.argv.index("--import") + 1], skip)
        return
    UPSTREAMS.update({name: Upstream(name, cfg) for name, cfg in load_config().items()})
    load_cache()
    if "--refresh" in sys.argv:
        asyncio.run(refresh())
        return
    build_server().run()


if __name__ == "__main__":
    main()
