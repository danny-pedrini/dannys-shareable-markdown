#!/usr/bin/env python3
"""Show which queries fail in semantic ranking."""
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

# We'll use a different approach since numpy isn't available
import sys


def load_catalog() -> list[dict[str, Any]]:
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


def rank_keyword(entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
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
    def __init__(self) -> None:
        self.model: TextEmbedding | None = None
        
    def load(self) -> None:
        if self.model is None:
            print("Loading BGE-small-en-v1.5...")
            self.model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", max_length=512)
            print("  loaded.")
    
    def rank_semantic(self, entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
        if self.model is None:
            return []
            
        # embed the query
        query_embedding = list(self.model.embed([query]))[0]
        
        # embed entries
        scored = []
        for entry in entries:
            text = entry["text"]
            embedding = list(self.model.embed([text]))[0]
            
            # cosine similarity
            similarity = np.dot(query_embedding, embedding) / (np.linalg.norm(query_embedding) * np.linalg.norm(embedding) + 1e-8)
            scored.append((similarity, entry))
        
        scored.sort(key=lambda s: -s[0])
        return [e for _, e in scored[:k]]


def main():
    entries = load_catalog()
    if not entries:
        print("No catalog found")
        return
    
    # Load test queries
    try:
        with open("test_queries_held_out.json") as f:
            test_queries = json.load(f)
    except Exception as e:
        print(f"Error loading test queries: {e}")
        return
    
    # Filter to only tools that exist
    tool_ids = {e["id"]: e for e in entries}
    filtered_queries = []
    for query, expected_id in test_queries:
        if expected_id in tool_ids or "/" not in expected_id:
            filtered_queries.append((query, expected_id))
    
    print(f"Testing {len(filtered_queries)} queries on held-out set\n")
    
    semantic_ranker = SemanticRanker()
    try:
        semantic_ranker.load()
    except Exception as e:
        print(f"Failed to load semantic model: {e}")
        return
    
    failures = []
    
    for query, expected_id in filtered_queries:
        # Find expected tool
        expected_tool = None
        for entry in entries:
            if entry["id"] == expected_id:
                expected_tool = entry
                break
        
        if not expected_tool:
            # Might be a VS Code built-in
            continue
        
        # Get keyword results
        keyword_results = rank_keyword(entries, query, 5)
        keyword_top5_ids = [r["id"] for r in keyword_results[:5]]
        
        # Get semantic results
        semantic_results = semantic_ranker.rank_semantic(entries, query, 5)
        semantic_top5_ids = [r["id"] for r in semantic_results[:5]]
        
        keyword_found = expected_id in keyword_top5_ids
        semantic_found = expected_id in semantic_top5_ids
        
        if not semantic_found:
            failures.append({
                "query": query,
                "expected_tool": expected_id,
                "expected_name": expected_tool["name"],
                "expected_server": expected_tool["server"],
                "semantic_top5": semantic_top5_ids,
                "keyword_found": keyword_found,
                "semantic_found": semantic_found,
            })
    
    if failures:
        print(f"\nFound {len(failures)} semantic ranking failures:")
        print("="*70)
        
        for i, failure in enumerate(failures, 1):
            print(f"\n{i}. Query: '{failure['query']}'")
            print(f"   Expected: {failure['expected_tool']}")
            print(f"   Semantic top 5:")
            for j, tool_id in enumerate(failure['semantic_top5'], 1):
                print(f"     {j}. {tool_id}")
            print(f"   Keyword found: {failure['keyword_found']}")
            print(f"   Semantic found: {failure['semantic_found']}")
    else:
        print("\nNo failures! Semantic ranking achieved 100% top-5 accuracy.")

if __name__ == "__main__":
    main()