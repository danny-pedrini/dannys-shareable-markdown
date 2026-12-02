#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["fastembed"]
# ///
"""Evaluate weighted ranking vs semantic vs keyword."""
import json
import math
import re
from collections import Counter
from pathlib import Path
import sys

import fastembed
from fastembed import TextEmbedding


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


class WeightedEvaluator:
    def __init__(self):
        try:
            print("Loading BGE-small-en-v1.5...")
            self.model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5", max_length=512)
            print("Model loaded.")
        except Exception as e:
            print(f"Failed to load model: {e}")
            self.model = None
    
    def rank_semantic(self, entries, query: str, k: int):
        if not self.model:
            return []
        
        # Build text for each entry
        texts = []
        for e in entries:
            props = (e["schema"] or {}).get("properties", {})
            param_text = " ".join(props.keys())
            text = f"{e['server']} {e['name']} {e['description']} {param_text}"
            texts.append(text)
        
        # Get embeddings
        query_embedding = list(self.model.embed([query]))[0]
        entry_embeddings = list(self.model.embed(texts))
        
        # Calculate cosine similarities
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
            return [e for _, e in scored[:k]]
        except Exception:
            return []
    
    def rank_weighted(self, entries, query: str, k: int, semantic_weight: float = 0.7):
        if not self.model:
            return rank_keyword(entries, query, k)
        
        try:
            import numpy as np
            # Get semantic scores
            semantic_results = self.rank_semantic(entries, query, len(entries))
            semantic_scores = {}
            for score, entry in semantic_results:
                semantic_scores[entry["id"]] = score
            
            # Calculate keyword scores  
            keyword_results = rank_keyword(entries, query, len(entries))
            keyword_scores = {}
            for score, entry in keyword_results:
                keyword_scores[entry["id"]] = score
            
            # Normalize scores
            def normalize(scores):
                if not scores:
                    return {}
                max_val = max(scores.values())
                min_val = min(scores.values())
                range_val = max_val - min_val if max_val != min_val else 1
                return {k: (v - min_val) / range_val for k, v in scores.items()}
            
            norm_semantic = normalize(semantic_scores)
            norm_keyword = normalize(keyword_scores)
            
            # Combine scores
            combined_scores = []
            for entry in entries:
                entry_id = entry["id"]
                sem_score = norm_semantic.get(entry_id, 0)
                kw_score = norm_keyword.get(entry_id, 0)
                combined = semantic_weight * sem_score + (1 - semantic_weight) * kw_score
                combined_scores.append((combined, entry))
            
            # Sort by combined score
            combined_scores.sort(key=lambda s: -s[0])
            return [e for _, e in combined_scores[:k]]
            
        except Exception as e:
            print(f"Weighted ranking error: {e}")
            return rank_keyword(entries, query, k)


def evaluate(entries, queries, method: str = "semantic"):
    evaluator = WeightedEvaluator()
    if not evaluator.model:
        return {"top1": 0, "top5": 0, "total": len(queries)}
    
    top1_correct = 0
    top5_correct = 0
    
    for query, expected_id in queries:
        if method == "semantic":
            results = evaluator.rank_semantic(entries, query, 5)
        elif method == "weighted":
            results = evaluator.rank_weighted(entries, query, 5, semantic_weight=0.7)
        else:
            results = rank_keyword(entries, query, 5)
        
        result_ids = [r["id"] for r in results]
        
        if result_ids and result_ids[0] == expected_id:
            top1_correct += 1
        
        if expected_id in result_ids[:5]:
            top5_correct += 1
    
    return {
        "top1": top1_correct / len(queries) * 100 if queries else 0,
        "top5": top5_correct / len(queries) * 100 if queries else 0,
        "total": len(queries)
    }


def main():
    entries = load_catalog()
    if not entries:
        print("No catalog found")
        return
    
    # Load test queries - use held-out set
    with open("test_queries_held_out.json") as f:
        test_queries = json.load(f)
    
    # Filter to only MCP tools (exclude VS Code built-ins)
    mcp_queries = []
    for query, expected_id in test_queries:
        if "/" in expected_id:  # MCP tools only
            if any(e["id"] == expected_id for e in entries):
                mcp_queries.append((query, expected_id))
    
    print(f"Testing on {len(mcp_queries)} MCP tools from held-out set")
    
    # Evaluate all methods
    methods = ["keyword", "semantic", "weighted"]
    results = {}
    
    for method in methods:
        print(f"\nEvaluating {method} ranking...")
        results[method] = evaluate(entries, mcp_queries, method)
        print(f"  Top-1 accuracy: {results[method]['top1']:.1f}%")
        print(f"  Top-5 accuracy: {results[method]['top5']:.1f}%")
    
    # Compare
    print("\n" + "="*60)
    print("COMPARISON:")
    print("="*60)
    print("Method | Top-1 | Top-5 | Improvement over keyword")
    print("-"*60)
    for method in methods:
        top1 = results[method]['top1']
        top5 = results[method]['top5']
        keyword_top1 = results['keyword']['top1']
        keyword_top5 = results['keyword']['top5']
        
        top1_improvement = top1 - keyword_top1
        top5_improvement = top5 - keyword_top5
        
        print(f"{method:7} | {top1:5.1f}% | {top5:5.1f}% | +{top1_improvement:4.1f}% / +{top5_improvement:4.1f}%")
    
    # Decision
    print("\n" + "="*60)
    print("DECISION (per plan):")
    print("="*60)
    print("Keep weighted ranking only if it beats semantic alone")
    
    weighted_better = (results['weighted']['top5'] > results['semantic']['top5'] + 0.1)
    semantic_at_90 = results['semantic']['top5'] >= 90
    
    print(f"Semantic top-5: {results['semantic']['top5']:.1f}%")
    print(f"Weighted top-5: {results['weighted']['top5']:.1f}%")
    print(f"Goal (≥90%): {'✓ MET' if semantic_at_90 else '✗ NOT MET'}")
    
    if weighted_better:
        print("\n✅ Weighted ranking beats semantic alone. Keep it.")
    else:
        print("\n❌ Weighted ranking does NOT beat semantic alone. Keep semantic only.")


if __name__ == "__main__":
    main()