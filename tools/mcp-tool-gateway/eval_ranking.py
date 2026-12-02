#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["fastembed", "requests"]
# ///
"""Evaluate tool search ranking.

Loads the saved catalog from ~/.cache/mcp-tool-gateway/catalog.json and runs test queries
against keyword (BM25) and semantic (BGE) ranking. Reports top-1 and top-5 accuracy.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any
import sys

import fastembed
import numpy as np
from fastembed import TextEmbedding


def load_catalog() -> list[dict[str, Any]]:
    cache_path = Path("~/.cache/mcp-tool-gateway/catalog.json").expanduser()
    if not cache_path.exists():
        print(f"no catalog at {cache_path}")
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
    """BM25 ranking used by gateway.py."""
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
        self.embeddings: dict[str, np.ndarray] = {}
        
    def load(self) -> None:
        if self.model is None:
            try:
                print("Loading BGE-small-en-v1.5...", file=sys.stderr)
                self.model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", max_length=512)
                print("  loaded.", file=sys.stderr)
            except Exception as e:
                print(f"  failed: {e}", file=sys.stderr)
                raise
    
    def embed_texts(self, texts: list[str]) -> list[np.ndarray]:
        if self.model is None:
            raise RuntimeError("model not loaded")
        return list(self.model.embed(texts))
    
    def rank_semantic(self, entries: list[dict[str, Any]], query: str, k: int) -> list[dict[str, Any]]:
        if self.model is None:
            # fallback to keyword ranking
            return rank_keyword(entries, query, k)
            
        # embed the query
        query_embedding = list(self.model.embed([query]))[0]
        
        # embed entries if not already cached
        scored = []
        for i, entry in enumerate(entries):
            entry_key = entry["id"]
            if entry_key not in self.embeddings:
                text = entry["text"]
                embedding = list(self.model.embed([text]))[0]
                self.embeddings[entry_key] = embedding
            
            # cosine similarity
            emb = self.embeddings[entry_key]
            similarity = np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb) + 1e-8)
            scored.append((similarity, entry))
        
        scored.sort(key=lambda s: -s[0])
        return [e for _, e in scored[:k]]


def evaluate(entries: list[dict[str, Any]], queries: list[tuple[str, str]]) -> dict[str, dict[str, float]]:
    """Evaluate keyword vs semantic ranking.
    
    Args:
        entries: tool catalog entries
        queries: list of (query, expected_tool_id) pairs
    
    Returns:
        dict with 'keyword' and 'semantic' keys, each containing top1 and top5 accuracy
    """
    semantic_ranker = SemanticRanker()
    try:
        semantic_ranker.load()
    except Exception as e:
        print(f"warning: could not load semantic model, using keyword only: {e}", file=sys.stderr)
        semantic_ranker = None
    
    results = {
        "keyword": {"top1": 0.0, "top5": 0.0, "total": len(queries)},
        "semantic": {"top1": 0.0, "top5": 0.0, "total": len(queries)} if semantic_ranker else None,
    }
    
    for query, expected_id in queries:
        # keyword ranking
        keyword_hits = rank_keyword(entries, query, 5)
        keyword_top1 = keyword_hits[0]["id"] if keyword_hits else None
        keyword_top5 = any(hit["id"] == expected_id for hit in keyword_hits[:5])
        
        if keyword_top1 == expected_id:
            results["keyword"]["top1"] += 1
        if keyword_top5:
            results["keyword"]["top5"] += 1
        
        # semantic ranking (if available)
        if semantic_ranker:
            try:
                semantic_hits = semantic_ranker.rank_semantic(entries, query, 5)
                semantic_top1 = semantic_hits[0]["id"] if semantic_hits else None
                semantic_top5 = any(hit["id"] == expected_id for hit in semantic_hits[:5])
                
                if semantic_top1 == expected_id:
                    results["semantic"]["top1"] += 1
                if semantic_top5:
                    results["semantic"]["top5"] += 1
            except Exception as e:
                print(f"warning: semantic ranking failed for '{query}': {e}", file=sys.stderr)
    
    # convert to percentages
    for key in ["keyword", "semantic"]:
        if key in results and results[key] is not None:
            for metric in ["top1", "top5"]:
                results[key][metric] = 100.0 * results[key][metric] / results[key]["total"]
    
    return results


def main() -> None:
    entries = load_catalog()
    if not entries:
        print("No catalog entries found.")
        return
    
    print(f"Loaded {len(entries)} tools from catalog.")
    
    # Load test queries
    try:
        import json
        tuning_path = Path("test_queries_tuning.json")
        held_out_path = Path("test_queries_held_out.json")
        
        if not tuning_path.exists() or not held_out_path.exists():
            print("No test query files found. Run generate_test_queries.py first.")
            return
            
        with tuning_path.open() as f:
            tuning_queries = json.load(f)
        with held_out_path.open() as f:
            held_out_queries = json.load(f)
            
        print(f"Loaded {len(tuning_queries)} tuning queries and {len(held_out_queries)} held-out queries.")
        
        # Filter queries to only include tools that exist in catalog
        tool_ids = {e["id"]: e for e in entries}
        tuning_filtered = []
        held_out_filtered = []
        
        for query, expected_id in tuning_queries:
            if expected_id in tool_ids or "/" not in expected_id:  # VS Code built-ins
                tuning_filtered.append((query, expected_id))
                
        for query, expected_id in held_out_queries:
            if expected_id in tool_ids or "/" not in expected_id:  # VS Code built-ins
                held_out_filtered.append((query, expected_id))
        
        if not tuning_filtered and not held_out_filtered:
            print("No valid test queries found.")
            return
            
        print(f"After filtering: {len(tuning_filtered)} tuning queries, {len(held_out_filtered)} held-out queries")
        
    except Exception as e:
        print(f"Error loading test queries: {e}")
        return
    
    # Evaluate on both sets
    print("\n" + "="*60)
    print("Tuning Set Evaluation:")
    print("="*60)
    tuning_results = evaluate(entries, tuning_filtered)
    
    print("\n" + "="*60)
    print("Held-Out Set Evaluation:")
    print("="*60)
    held_out_results = evaluate(entries, held_out_filtered)
    
    def print_results(title: str, results: dict) -> None:
        print(f"\n{title}:")
        print("="*40)
        for method, scores in results.items():
            if scores is None:
                continue
            print(f"{method}:")
            print(f"  Top-1 accuracy: {scores['top1']:.1f}% ({int(scores['top1']/100*scores['total'])}/{scores['total']})")
            print(f"  Top-5 accuracy: {scores['top5']:.1f}% ({int(scores['top5']/100*scores['total'])}/{scores['total']})")
    
    print_results("Tuning Set Results", tuning_results)
    print_results("Held-Out Set Results", held_out_results)
    
    # Overall baseline
    print("\n" + "="*60)
    print("SUMMARY - BASELINE (before any improvements):")
    print("="*60)
    print("\nGoal from plan: Top-5 accuracy ≥ 90% on held-out set")
    print("\nNote: VS Code built-in tools are included in the evaluations.")
    print("The semantic model runs on CPU and may take a few seconds to load.")


if __name__ == "__main__":
    main()
