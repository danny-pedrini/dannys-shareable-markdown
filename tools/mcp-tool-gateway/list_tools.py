#!/usr/bin/env python3
"""List tools from catalog to help create test queries."""
import json
from pathlib import Path

def main():
    cache_path = Path("~/.cache/mcp-tool-gateway/catalog.json").expanduser()
    if not cache_path.exists():
        print("no catalog found")
        return
    
    with cache_path.open() as f:
        data = json.load(f)
    
    servers = []
    tools_by_server = {}
    
    for server_name, entry in data.items():
        if isinstance(entry, dict) and entry.get("tools"):
            servers.append(server_name)
            tools = []
            for tool in entry["tools"]:
                tools.append({
                    "name": tool["name"],
                    "description": tool.get("description", "")[:100] + "...",
                })
            tools_by_server[server_name] = tools
    
    print("Servers found:")
    for server in servers:
        print(f"  - {server}: {len(tools_by_server[server])} tools")
    
    print("\nSample tools from each server:")
    for server in servers[:5]:  # Show first 5 servers
        print(f"\n{server}:")
        for tool in tools_by_server[server][:3]:  # Show first 3 tools per server
            print(f"  - {tool['name']}: {tool['description']}")

if __name__ == "__main__":
    main()