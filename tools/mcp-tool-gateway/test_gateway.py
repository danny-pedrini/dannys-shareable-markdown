#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.12,<2"]
# ///
"""Test the gateway's search_tools function."""
import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_search() -> None:
    params = StdioServerParameters(
        command="/Users/dpedrini/Projects/dannys-pm-workspace-care/tools/mcp-tool-gateway/gateway.py",
        args=[],
        env={},
    )
    
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Test search_tools
                result = await session.call_tool("search_tools", {"query": "search for files", "top_k": 5})
                print("Result:")
                print(json.dumps(json.loads(result.content[0].text), indent=2))
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_search())