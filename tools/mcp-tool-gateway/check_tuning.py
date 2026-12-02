#!/usr/bin/env python3
"""Check tuning set failures for semantic ranking."""
import json

def main():
    # Load test queries
    with open("test_queries_tuning.json") as f:
        tuning_queries = json.load(f)
    
    with open("test_queries_held_out.json") as f:
        held_out_queries = json.load(f)
    
    print("Tuning queries:")
    for query, tool in tuning_queries:
        print(f"  {query} -> {tool}")
    
    print(f"\nTotal: {len(tuning_queries)} tuning queries")
    print(f"Total: {len(held_out_queries)} held-out queries")
    
    # Check what tools we might need hints for
    print("\nVS Code built-in tools in held-out set:")
    vscode_tools = []
    for query, tool in held_out_queries:
        if "/" not in tool:  # VS Code built-in
            vscode_tools.append((query, tool))
    
    for query, tool in vscode_tools:
        print(f"  {query} -> {tool}")
    
    print("\nPotential issues:")
    print("1. VS Code built-in tools aren't in the catalog (they're not MCP servers)")
    print("2. Semantic model might not know about VS Code built-ins")
    print("3. Need to handle VS Code built-ins specially")

if __name__ == "__main__":
    main()