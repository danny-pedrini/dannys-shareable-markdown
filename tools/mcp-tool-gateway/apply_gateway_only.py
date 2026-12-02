#!/usr/bin/env python3
"""Swap VS Code's mcp.json to gateway-only, with a backup and a one-command rollback.

  python3 apply_gateway_only.py            show what would change (writes nothing)
  python3 apply_gateway_only.py --apply    back up mcp.json, then keep only the servers listed in KEEP
  python3 apply_gateway_only.py --rollback restore the most recent backup

Run --apply only after the gateway has passed a real chat (PLAN-semantic-ranking.md, step 6). VS Code
restarts its MCP servers when the file changes, so do it with no chat mid-task. Prints server names only.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

MCP = Path("~/Library/Application Support/Code/User/mcp.json").expanduser()
GATEWAY_SERVERS = Path("~/.config/mcp-tool-gateway/servers.json").expanduser()
# Servers VS Code keeps talking to directly. Slack has no automatic sign-in the gateway can use.
KEEP = {"gateway", "slack"}


def main() -> None:
    if "--rollback" in sys.argv:
        backups = sorted(MCP.parent.glob("mcp.json.bak-*"))
        if not backups:
            sys.exit("no backup found")
        shutil.copy2(backups[-1], MCP)
        print(f"restored {backups[-1].name}")
        return
    data = json.loads(MCP.read_text())
    servers = data.get("servers", {})
    behind = set(json.loads(GATEWAY_SERVERS.read_text()).get("mcpServers", {}))
    uncovered = [n for n in servers if n not in KEEP and not any(n == b or n.startswith(b + "-") for b in behind)]
    if uncovered:
        sys.exit(f"not behind the gateway and not in KEEP, so removing them would lose them: {sorted(uncovered)}")
    drop = sorted(n for n in servers if n not in KEEP)
    print(f"keep:   {sorted(n for n in servers if n in KEEP)}")
    print(f"remove: {drop}")
    print(f"tools VS Code would stop loading directly: every tool of those {len(drop)} servers")
    if "--apply" not in sys.argv:
        print("dry run only; add --apply to write")
        return
    backup = MCP.with_name(f"mcp.json.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(MCP, backup)
    backup.chmod(0o600)
    data["servers"] = {n: c for n, c in servers.items() if n in KEEP}
    MCP.write_text(json.dumps(data, indent=2))
    print(f"wrote {MCP.name}; backup {backup.name}; undo with --rollback")


if __name__ == "__main__":
    main()
