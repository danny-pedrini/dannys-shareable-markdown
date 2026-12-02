#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["fastembed"]
# ///
"""Debug which queries semantic ranking fails on."""
import json
import math
import re
from collections import Counter
from pathlib import Path
import sys

import fastembed
from fastembed import TextEmbedding


def load_catalog() -> list[dict]:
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
    
    # Load test queries - use held-out set
    with open("test_queries_held_out.json") as f:
        test_queries = json.load(f)
    
    # Filter out VS Code built-ins since they're not in catalog
    filtered_queries = []
    for query, expected_id in test_queries:
        if "/" in expected_id:  # MCP tools only
            # Check if it exists in catalog
            if any(e["id"] == expected_id for e in entries):
                filtered_queries.append((query, expected_id))
    
    print(f"Testing {len(filtered_queries)} MCP-only queries from held-out set\n")
    
    # Load semantic model
    print("Loading BGE-small-en-v1.5...")
    model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", max_length=512)
    print("Model loaded.")
    
    failures = []
    
    for query, expected_id in filtered_queries:
        # Find expected tool
        expected_tool = None
        for entry in entries:
            if entry["id"] == expected_id:
                expected_tool = entry
                break
        
        if not expected_tool:
            continue
        
        # Get keyword results
        keyword_results = rank_keyword(entries, query, 5)
        keyword_top5_ids = [r["id"] for r in keyword_results[:5]]
        keyword_found = expected_id in keyword_top5_ids
        
        # Get semantic results
        # Build text for each entry
        texts = []
        for entry in entries:
            props = (entry["schema"] or {}).get("properties", {})
            param_text = " ".join(props.keys())
            text = f"{entry['server']} {entry['name']} {entry['description']} {param_text}"
            texts.append(text)
        
        # Get embeddings
        query_embedding = list(model.embed([query]))[0]
        entry_embeddings = list(model.embed(texts))
        
        # Calculate similarities
        try:
            import numpy as np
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
            semantic_results = [e for _, e in scored[:5]]
            semantic_top5_ids = [r["id"] for r in semantic_results[:5]]
            semantic_found = expected_id in semantic_top5_ids
            
            if not semantic_found:
                failures.append({
                    "query": query,
                    "expected": expected_id,
                    "semantic_top5": semantic_top5_ids,
                    "keyword_found": keyword_found,
                    "semantic_found": semantic_found,
                })
                
        except Exception as e:
            print(f"Error processing '{query}': {e}")
            continue
    
    if failures:
        print(f"\nFound {len(failures)} semantic ranking failures:")
        for i, failure in enumerate(failures, 1):
            print(f"\n{i}. Query: '{failure['query']}'")
            print(f"   Expected: {failure['expected']}")
            print(f"   Semantic top 5:")
            for j, tool_id in enumerate(failure['semantic_top5'], 1):
                print(f"     {j}. {tool_id}")
    else:
        print("\nNo failures! Semantic ranking achieved 100% top-5 accuracy on MCP tools.")
    
    # Show overall stats
    print(f"\n{'='*60}")
    print(f"Total MCP queries tested: {len(filtered_queries)}")
    print(f"Semantic failures: {len(failures)}")
    
    if filtered_queries:
        accuracy = 100 * (len(filtered_queries) - len(failures)) / len(filtered_queries)
        print(f"Semantic accuracy on MCP tools: {accuracy:.1f}%")
    
    print("\nNote: VS Code built-in tools (like create_directory, grep_search)")
    print("are not MCP servers and are not in the catalog.")


if __name__ == "__main__":
    main()