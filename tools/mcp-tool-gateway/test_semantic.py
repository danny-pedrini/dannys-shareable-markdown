#!/usr/bin/env python3
"""Test semantic ranking in the gateway."""
import subprocess
import time
import json
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_gateway() -> None:
    # Start the gateway as a subprocess
    gateway = subprocess.Popen(
        ["/usr/bin/env", "-S", "uv", "run", "--script", "gateway.py"],
        stdout=subprocess.PIPE,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    
    # Give it time to start
    time.sleep(2)
    
    try:
        # Connect to it
        params = StdioServerParameters(
            command="/usr/bin/env",
            args=["-S", "uv", "run", "--script", "gateway.py"],
            env={},
        )
        
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Test search with ranking method
                print("Testing search for 'search for files':")
                result = await session.call_tool("search_tools", {"query": "search for files", "top_k": 5})
                data = json.loads(result.content[0].text)
                print(f"Ranking method: {data.get('ranking', 'not specified')}")
                print(f"Number of matches: {len(data.get('matches', []))}")
                if data.get('matches'):
                    print("First match:")
                    print(f"  Tool ID: {data['matches'][0]['tool_id']}")
                    print(f"  Description: {data['matches'][0]['description'][:100]}...")
                
                print("\nTesting search for 'create jira issue':")
                result = await session.call_tool("search_tools", {"query": "create jira issue", "top_k": 5})
                data = json.loads(result.content[0].text)
                print(f"Ranking method: {data.get('ranking', 'not specified')}")
                print(f"Number of matches: {len(data.get('matches', []))}")
                if data.get('matches'):
                    print("First match:")
                    print(f"  Tool ID: {data['matches'][0]['tool_id']}")
                    
    finally:
        gateway.terminate()
        gateway.wait()

if __name__ == "__main__":
    asyncio.run(test_gateway())