#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=1.12,<2", "fastembed"]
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
import traceback
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

from jsonschema import Draft202012Validator

# For semantic ranking
try:
    from fastembed import TextEmbedding
    SEMANTIC_AVAILABLE = True
except ImportError:
    SEMANTIC_AVAILABLE = False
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
        # Build environment
        env_vars = dict(os.environ)
        
        # Add static env variables from config
        env_vars.update({k: expand(str(v)) for k, v in self.cfg.get("env", {}).items()})
        
        # Add dynamic env variables from commands
        if "env_from_command" in self.cfg:
            import subprocess
            for env_var, cmd in self.cfg["env_from_command"].items():
                try:
                    result = subprocess.run(
                        cmd, shell=True, capture_output=True, text=True, check=True
                    )
                    value = result.stdout.strip()
                    # Don't log the actual token value
                    log(f"set {env_var}=[from command] for {self.name}")
                    env_vars[env_var] = value
                except subprocess.CalledProcessError as e:
                    log(f"failed to get {env_var} for {self.name}: {e}")
                    # Don't fail the server, just skip this environment variable
        
        params = StdioServerParameters(
            command=expand(self.cfg["command"]),
            args=[expand(str(a)) for a in self.cfg.get("args", [])],
            env=env_vars,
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
            # Extract more useful error information
            error_msg = str(result)
            
            # Handle ExceptionGroup to get the underlying exception
            if "ExceptionGroup" in error_msg and hasattr(result, 'exceptions'):
                # For ExceptionGroup, get the first sub-exception
                if result.exceptions:
                    first_exc = result.exceptions[0]
                    error_msg = f"ExceptionGroup: {type(first_exc).__name__}: {first_exc}"
                else:
                    error_msg = "ExceptionGroup (no sub-exceptions)"
            
            # Try to extract a more specific error
            import traceback
            tb_lines = traceback.format_exception(type(result), result, result.__traceback__)
            if len(tb_lines) > 1:
                # Look for meaningful lines in traceback
                for line in tb_lines[-5:]:  # Last 5 lines
                    if "Error:" in line or "Exception:" in line or "failed" in line.lower():
                        # Extract just the error part
                        error_match = line.split(":", 2)
                        if len(error_match) > 2:
                            error_msg = error_match[2].strip()[:200]
            
            problems[name] = error_msg[:500]  # Limit length
            continue
        for t in result:
            entries.append({**t, "server": name, "id": f"{name}/{t['name']}"})
    return entries, problems


def tokens(text: str) -> list[str]:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    words = [w for w in re.split(r"[^A-Za-z0-9]+", text.lower()) if w]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


def rank(entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
    """BM25 keyword ranking."""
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


class SemanticRanker:
    """Manages semantic ranking with BGE model."""
    
    def __init__(self) -> None:
        self.model: TextEmbedding | None = None
        self._loading = False
        self._loaded = False
        
    def load(self) -> None:
        """Load the embedding model in the background."""
        if self._loading or self._loaded:
            return
        self._loading = True
        try:
            log("loading BGE-small-en-v1.5 for semantic search...")
            self.model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", max_length=512)
            self._loaded = True
            log("semantic model loaded")
        except Exception as e:
            log(f"failed to load semantic model: {e}")
            self.model = None
        finally:
            self._loading = False
    
    def is_ready(self) -> bool:
        return self._loaded and self.model is not None
    
    def rank(self, entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
        """Semantic ranking using cosine similarity."""
        if not self.is_ready():
            return []
        
        try:
            import numpy as np
            # Build text for each entry
            texts = []
            for e in entries:
                props = (e["schema"] or {}).get("properties", {})
                param_text = " ".join(props.keys())
                text = f"{e['server']} {e['name']} {e['description']} {param_text}"
                texts.append(text)
            
            # Get embeddings
            query_embedding = list(self.model.embed([query]))[0]
            entry_embeddings = list(self.model.embed(texts))
            
            # Calculate cosine similarities
            scored = []
            for i, entry in enumerate(entries):
                emb = entry_embeddings[i]
                # Cosine similarity
                dot = np.dot(query_embedding, emb)
                norm_q = np.linalg.norm(query_embedding)
                norm_e = np.linalg.norm(emb)
                similarity = dot / (norm_q * norm_e + 1e-8)
                scored.append((similarity, entry))
            
            # Sort by similarity
            scored.sort(key=lambda s: -s[0])
            return [e for _, e in scored[:k]]
            
        except Exception as e:
            log(f"semantic ranking failed: {e}")
            return []
    
    def rank_weighted(self, entries: list[dict[str, Any]], query: str, k: int, 
                      semantic_weight: float = 0.7) -> list[dict[str, Any]]:
        """Weighted combination of semantic and keyword ranking."""
        if not self.is_ready():
            return rank(entries, query, k)  # fallback to keyword
        
        try:
            import numpy as np
            # Get semantic scores
            semantic_results = self.rank(entries, query, len(entries))
            semantic_scores = {}
            for i, (score, entry) in enumerate(semantic_results):
                semantic_scores[entry["id"]] = score
            
            # Calculate keyword scores
            keyword_results = rank(entries, query, len(entries))
            keyword_scores = {}
            for i, (score, entry) in enumerate(keyword_results):
                keyword_scores[entry["id"]] = score
            
            # Normalize scores
            if semantic_scores:
                max_semantic = max(semantic_scores.values())
                min_semantic = min(semantic_scores.values())
                range_semantic = max_semantic - min_semantic if max_semantic != min_semantic else 1
                normalized_semantic = {k: (v - min_semantic) / range_semantic for k, v in semantic_scores.items()}
            else:
                normalized_semantic = {}
            
            if keyword_scores:
                max_keyword = max(keyword_scores.values())
                min_keyword = min(keyword_scores.values())
                range_keyword = max_keyword - min_keyword if max_keyword != min_keyword else 1
                normalized_keyword = {k: (v - min_keyword) / range_keyword for k, v in keyword_scores.items()}
            else:
                normalized_keyword = {}
            
            # Combine scores
            combined_scores = []
            for entry in entries:
                entry_id = entry["id"]
                semantic_score = normalized_semantic.get(entry_id, 0)
                keyword_score = normalized_keyword.get(entry_id, 0)
                combined = semantic_weight * semantic_score + (1 - semantic_weight) * keyword_score
                combined_scores.append((combined, entry))
            
            # Sort by combined score
            combined_scores.sort(key=lambda s: -s[0])
            return [e for _, e in combined_scores[:k]]
            
        except Exception as e:
            log(f"weighted ranking failed: {e}")
            return rank(entries, query, k)


# Global semantic ranker instance
SEMANTIC_RANKER = SemanticRanker() if SEMANTIC_AVAILABLE else None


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
        
        # Initialize semantic ranker if needed
        if SEMANTIC_RANKER and not SEMANTIC_RANKER._loaded and not SEMANTIC_RANKER._loading:
            # Start loading in background
            import threading
            threading.Thread(target=SEMANTIC_RANKER.load, daemon=True).start()
        
        # Try semantic ranking first if available and ready
        hits = []
        ranking_method = "keyword"  # default
        
        if SEMANTIC_RANKER and SEMANTIC_RANKER.is_ready():
            semantic_hits = SEMANTIC_RANKER.rank(entries, query, max(1, min(top_k, 20)))
            if semantic_hits:
                hits = semantic_hits
                ranking_method = "semantic"
        
        # Fall back to keyword ranking if semantic didn't produce results
        if not hits:
            hits = rank(entries, query, max(1, min(top_k, 20)))
        
        out: dict[str, Any] = {
            "matches": [brief(e) for e in hits],
            "ranking": ranking_method,
        }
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
    
    # Start loading semantic model in background
    if SEMANTIC_RANKER:
        import threading
        threading.Thread(target=SEMANTIC_RANKER.load, daemon=True).start()
    
    if "--refresh" in sys.argv:
        asyncio.run(refresh())
        return
    build_server().run()


if __name__ == "__main__":
    main()
