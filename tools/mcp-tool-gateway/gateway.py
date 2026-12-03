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

Per-server option "about": one plain sentence on what the server is for, such as "Jira tickets and
Confluence pages". It is searched along with each of that server's tools, which helps when a tool's
own description never names the product (Jira's "Create an issue" also fits GitHub).

Per-server option "env_from_command": {"GH_TOKEN": "gh auth token"} runs the command at connect
time and passes its output to that server only, as an environment variable. Nothing is saved.
In args, write ${GH_TOKEN}; the gateway leaves it for the server to expand, so the token never
appears in a process listing.

Settings (environment): MCP_GATEWAY_CONFIG, MCP_GATEWAY_CACHE,
MCP_GATEWAY_TTL_HOURS (24), MCP_GATEWAY_CONNECT_TIMEOUT seconds (45), MCP_GATEWAY_EXTRA_PATH
(colon-separated folders added to PATH for servers; ~/.local/bin, /opt/homebrew/bin, /usr/local/bin
and ~/.cargo/bin are always added when they exist, so a bare PATH from a Dock-launched app still
finds npx, gh and uv).
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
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
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
MODEL_CACHE = Path(os.environ.get("MCP_GATEWAY_MODELS", "~/.cache/mcp-tool-gateway/models")).expanduser()
VECTORS = Path(os.environ.get("MCP_GATEWAY_VECTORS", "~/.cache/mcp-tool-gateway/vectors.json")).expanduser()
# Share of the score given to meaning. 1 = meaning only, 0 = keywords only. Set by measurement, see PLAN-semantic-ranking.md.
SEMANTIC_WEIGHT = min(1.0, max(0.0, float(os.environ.get("MCP_GATEWAY_SEMANTIC_WEIGHT", "1"))))
MUTATING_WORDS = re.compile(
    r"(^|[_\-.])(create|update|edit|delete|remove|send|post|add|transition|write|merge|push|upload|move|"
    r"archive|set|import|publish|reply|comment|modify|rename|insert|append|batch|execute|assign|link|submit)"
    r"([_\-.]|$)",
    re.I,
)


def log(message: str) -> None:
    print(f"[mcp-tool-gateway] {message}", file=sys.stderr, flush=True)


# An app started from the Dock or by Cursor can have a bare PATH with no npx, gh or uv. Add the usual
# folders after whatever it has, plus any in MCP_GATEWAY_EXTRA_PATH (colon separated).
EXTRA_PATH = [
    *filter(None, os.environ.get("MCP_GATEWAY_EXTRA_PATH", "").split(":")),
    "~/.local/bin", "/opt/homebrew/bin", "/usr/local/bin", "~/.cargo/bin",
    "/usr/bin", "/bin", "/usr/sbin", "/sbin",  # npm and many launchers need `sh`
]


def launch_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Environment for a server or helper command: ours, plus the usual tool folders on PATH."""
    have = [p for p in os.environ.get("PATH", "").split(":") if p]  # an empty entry would mean "current directory"
    add = [p for p in (os.path.expanduser(x) for x in EXTRA_PATH) if p not in have and os.path.isdir(p)]
    return {**os.environ, "PATH": ":".join([*have, *add]), **(extra or {})}


def load_config() -> dict[str, dict[str, Any]]:
    if not CONFIG.exists():
        log(f"no config at {CONFIG}")
        return {}
    data = json.loads(CONFIG.read_text())
    servers = data.get("mcpServers") or data.get("servers") or {}
    return {name: cfg for name, cfg in servers.items() if cfg.get("command")}


def expand(value: str, own_env: dict[str, str] | None = None) -> str:
    """Expand ~ and $VAR. A variable the server's own env defines is left alone, so a token never
    lands in a process argument list; the server (for example mcp-remote) reads it from its env."""
    own = own_env or {}
    value = os.path.expanduser(value)
    return re.sub(
        r"\$\{(\w+)\}|\$(\w+)",
        lambda m: m.group(0) if (m.group(1) or m.group(2)) in own else os.environ.get(m.group(1) or m.group(2), m.group(0)),
        value,
    )


def env_from_commands(cfg: dict[str, Any]) -> dict[str, str]:
    """Run each `env_from_command` entry and return its output as an env value. Output is never logged."""
    out: dict[str, str] = {}
    for name, command in (cfg.get("env_from_command") or {}).items():
        argv = shlex.split(command)
        try:
            done = subprocess.run(argv, capture_output=True, text=True, timeout=15, env=launch_env())
        except FileNotFoundError:
            raise RuntimeError(f"env_from_command for {name}: '{argv[0]}' not found on PATH ({launch_env()['PATH']})") from None
        if done.returncode != 0 or not done.stdout.strip():
            raise RuntimeError(f"env_from_command for {name} failed (exit {done.returncode}); is the command signed in?")
        out[name] = done.stdout.strip()
    return out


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
        try:
            own = {**{k: expand(str(v)) for k, v in self.cfg.get("env", {}).items()}, **env_from_commands(self.cfg)}
            env = launch_env(own)
            command = shutil.which(expand(self.cfg["command"], own), path=env["PATH"])
            if command is None:
                raise RuntimeError(f"'{self.cfg['command']}' not found on PATH ({env['PATH']})")
            params = StdioServerParameters(
                command=command,
                args=[expand(str(a), own) for a in self.cfg.get("args", [])],
                env=env,
            )
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    self.session = session
                    self._ready.set()
                    await self._stop.wait()
        except Exception as exc:  # noqa: BLE001 - any failure is reported to the model, never raised into the loop
            leaf: BaseException = exc
            while isinstance(leaf, BaseExceptionGroup) and leaf.exceptions:
                leaf = leaf.exceptions[0]  # show the real cause, not "unhandled errors in a TaskGroup"
            self.error = f"{type(leaf).__name__}: {leaf}"[:300]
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
            entries.append({**t, "server": name, "about": UPSTREAMS[name].cfg.get("about", ""), "id": f"{name}/{t['name']}"})
    return entries, problems


def tokens(text: str) -> list[str]:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    words = [w for w in re.split(r"[^A-Za-z0-9]+", text.lower()) if w]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]


def keyword_scores(entries: list[dict[str, Any]], query: str) -> list[float]:
    """BM25 score of every entry for the query, in entry order."""
    q = tokens(query)
    docs = [tokens(f"{e['server']} {e.get('about', '')} {e['name']} {e['name']} {e['description']}") for e in entries]
    n = len(docs)
    avg = (sum(len(d) for d in docs) / n) if n else 1
    df = Counter(t for d in docs for t in set(d))
    scores = []
    for d in docs:
        tf = Counter(d)
        score = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                score += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(d) / (avg or 1)))
        scores.append(score)
    return scores


def rank(entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
    """BM25 keyword ranking. Tools that share no word with the query are dropped."""
    scored = [(s, e) for s, e in zip(keyword_scores(entries, query), entries) if s > 0]
    scored.sort(key=lambda s: -s[0])
    return [e for _, e in scored[:k]]


class SemanticRanker:
    """Ranks tools by meaning with a small local embedding model (nothing leaves this machine).

    Each tool is embedded once. Vectors are cached in memory and on disk, keyed by a hash of the
    model name and the tool's text, so a changed description re-embeds only that tool.
    A search then embeds the query alone (about 10 ms).
    """

    def __init__(self) -> None:
        self.model: TextEmbedding | None = None
        self.state = "not started"  # not started, loading, ready, failed
        self.vectors: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def tool_text(e: dict[str, Any]) -> str:
        props = ((e.get("schema") or {}).get("properties") or {}).keys()
        return f"{e['server']} {e.get('about', '')} {e['name']}: {e['description']} {' '.join(props)}"[:1500]

    @staticmethod
    def key(text: str) -> str:
        return hashlib.sha1(f"{EMBED_MODEL}\n{text}".encode()).hexdigest()

    def load(self) -> None:
        """Load the model and the saved vectors. Safe to call from a background thread, and more than once."""
        with self._lock:
            if self.state in ("loading", "ready"):
                return
            self.state = "loading"
        try:
            log(f"loading {EMBED_MODEL}")
            self.model = TextEmbedding(model_name=EMBED_MODEL, cache_dir=str(MODEL_CACHE))
            try:
                self.vectors = json.loads(VECTORS.read_text())
            except (OSError, ValueError):
                self.vectors = {}
            self.state = "ready"
            log("semantic ranking ready")
        except Exception as exc:  # noqa: BLE001 - search falls back to keywords
            self.state = "failed"
            log(f"semantic ranking unavailable, using keyword search: {type(exc).__name__}: {exc}")

    def is_ready(self) -> bool:
        return self.state == "ready" and self.model is not None

    def _vectors_for(self, texts: list[str]) -> list[list[float]]:
        keys = [self.key(t) for t in texts]
        with self._lock:
            missing = sorted({(k, t) for k, t in zip(keys, texts) if k not in self.vectors})
        if missing:
            embedded = [list(map(float, v)) for v in self.model.embed([t for _, t in missing])]
            with self._lock:
                for (k, _), v in zip(missing, embedded):
                    self.vectors[k] = v
                VECTORS.parent.mkdir(parents=True, exist_ok=True)
                self._save()
        return [self.vectors[k] for k in keys]

    def _save(self) -> None:
        """Write the vectors through a temp file, so two gateways running at once never read half a file."""
        tmp = VECTORS.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(self.vectors))
        os.replace(tmp, VECTORS)

    def warm(self, entries: list[dict[str, Any]]) -> None:
        """Embed every tool now, so the first real search is fast."""
        if self.is_ready():
            self._vectors_for([self.tool_text(e) for e in entries])

    def prune(self, entries: list[dict[str, Any]]) -> int:
        """Forget vectors for tools that are gone or whose text changed. Call only with the full catalog."""
        live = {self.key(self.tool_text(e)) for e in entries}
        with self._lock:
            stale = [k for k in self.vectors if k not in live]
            for k in stale:
                del self.vectors[k]
            if stale:
                self._save()
        return len(stale)

    def scores(self, entries: list[dict[str, Any]], query: str) -> list[float]:
        """Cosine similarity of the query to every entry, in entry order."""
        import numpy as np

        matrix = np.array(self._vectors_for([self.tool_text(e) for e in entries]), dtype="float32")
        q = np.array(next(iter(self.model.query_embed([query]))), dtype="float32")
        denom = np.linalg.norm(matrix, axis=1) * np.linalg.norm(q) + 1e-8
        return (matrix @ q / denom).tolist()


def blend(semantic: list[float], keyword: list[float], weight: float) -> list[float]:
    """Mix two score lists after scaling each to 0..1. weight is the share given to meaning."""
    def scale(xs: list[float]) -> list[float]:
        lo, hi = min(xs), max(xs)
        return [(x - lo) / (hi - lo) if hi > lo else 0.0 for x in xs]
    return [weight * s + (1 - weight) * k for s, k in zip(scale(semantic), scale(keyword))]


def ranked(entries: list[dict[str, Any]], query: str, k: int) -> tuple[list[dict[str, Any]], str]:
    """Best k tools for the query, and the method that produced them."""
    failed = False
    if SEMANTIC_RANKER and SEMANTIC_RANKER.is_ready():
        try:
            sem = SEMANTIC_RANKER.scores(entries, query)
            weight = SEMANTIC_WEIGHT
            scores = sem if weight >= 1 else blend(sem, keyword_scores(entries, query), weight)
            order = sorted(range(len(entries)), key=lambda i: -scores[i])[:k]
            return [entries[i] for i in order], "semantic" if weight >= 1 else f"semantic+keyword ({weight:g}/{1 - weight:g})"
        except Exception as exc:  # noqa: BLE001 - never fail a search because ranking failed
            failed = True
            log(f"semantic ranking failed, using keyword search: {type(exc).__name__}: {exc}")
    if failed:
        reason = "keyword (semantic ranking failed)"
    elif SEMANTIC_RANKER and SEMANTIC_RANKER.state == "loading":
        reason = "keyword (model still loading)"
    else:
        reason = "keyword"
    return rank(entries, query, k), reason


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
        if SEMANTIC_RANKER and SEMANTIC_RANKER.state == "not started":
            threading.Thread(target=SEMANTIC_RANKER.load, daemon=True).start()
        # The model call blocks, so run it off the event loop and let other requests through.
        hits, ranking_method = await asyncio.to_thread(ranked, entries, query, max(1, min(top_k, 20)))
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

    if "--refresh" in sys.argv:
        asyncio.run(refresh())
        if SEMANTIC_RANKER:
            SEMANTIC_RANKER.load()
            SEMANTIC_RANKER.warm(cached_entries())
            dropped = SEMANTIC_RANKER.prune(cached_entries())
            log(f"embedded {len(SEMANTIC_RANKER.vectors)} tools (dropped {dropped} stale)")
        return
    if SEMANTIC_RANKER:
        threading.Thread(target=warm_in_background, daemon=True).start()
    build_server().run()


def cached_entries() -> list[dict[str, Any]]:
    return [
        {**t, "server": s, "about": UPSTREAMS[s].cfg.get("about", "") if s in UPSTREAMS else "", "id": f"{s}/{t['name']}"}
        for s, v in _cache.items()
        for t in v.get("tools", [])
    ]


def warm_in_background() -> None:
    """Load the model, then embed every saved tool, so searches use meaning as early as possible."""
    SEMANTIC_RANKER.load()
    try:
        SEMANTIC_RANKER.warm(cached_entries())
    except Exception as exc:  # noqa: BLE001
        log(f"could not embed tools yet: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
