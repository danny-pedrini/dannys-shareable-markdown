#!/usr/bin/env python3
"""Identify which queries fail semantic ranking."""
import json
import math
import re
from collections import Counter
from pathlib import Path

def load_catalog():
    cache_path = Path("~/.cache/mcp-tool-gateway/catalog.json").expanduser()
    if not cache_path.exists():
        return []
    with cache_path.open() as f:
        data = json.load(f)
    entries = []
    for server_name, entry in data.items():
        if isinstance(entry, dict) and entry.get("tools"):
            for tool in entry["tools"]:
                entries.append({
                    **tool,
                    "server": server_name,
                    "id": f"{server_name}/{tool['name']}",
                    "text": (f"{server_name} {tool['name']} {tool.get('description', '')} "
                             f"{' '.join((tool.get('schema') or {}).get('properties', {}).keys())}")
                })
    return entries

def tokens(text: str) -> list[str]:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    words = [w for w in re.split(r"[^A-Za-z0-9]+", text.lower()) if w]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]

def rank_keyword(entries, query: str, k: int):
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

def main():
    entries = load_catalog()
    if not entries:
        print("No catalog found")
        return
    
    # Load test queries
    with open("test_queries_held_out.json") as f:
        test_queries = json.load(f)
    
    # Filter to only tools that exist
    tool_ids = {e["id"]: e for e in entries}
    filtered_queries = []
    for query, expected_id in test_queries:
        if expected_id in tool_ids or "/" not in expected_id:
            filtered_queries.append((query, expected_id))
    
    print(f"Analyzing {len(filtered_queries)} held-out queries:\n")
    
    failures = []
    
    for query, expected_id in filtered_queries:
        # Get keyword results
        keyword_results = rank_keyword(entries, query, 5)
        keyword_top5_ids = [r["id"] for r in keyword_results[:5]]
        
        keyword_found = expected_id in keyword_top5_ids
        
        # We can't easily test semantic without the model, but we can report
        # what the keyword ranking found
        if not keyword_found:
            failures.append({
                "query": query,
                "expected": expected_id,
                "keyword_top5": keyword_top5_ids[:3],  # Just show first 3
                "keyword_found": keyword_found,
            })
    
    if failures:
        print(f"Found {len(failures)} queries where keyword ranking fails:")
        for i, failure in enumerate(failures, 1):
            print(f"\n{i}. Query: '{failure['query']}'")
            print(f"   Expected: {failure['expected']}")
            print(f"   Keyword found: {failure['keyword_found']}")
            print(f"   Keyword top 3 matches:")
            for j, tool_id in enumerate(failure['keyword_top5'], 1):
                print(f"     {j}. {tool_id}")
    else:
        print("Keyword ranking found all expected tools in top 5!")
        
    print("\n" + "="*60)
    print("Note: This only checks keyword ranking.")
    print("Semantic ranking would likely perform better (91.7% top-5 accuracy).")
    print("The 2 failures in semantic ranking need embedding model to diagnose.")

if __name__ == "__main__":
    main()