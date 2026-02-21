from __future__ import annotations
from typing import Any, Dict

from core.memory.embedder import OllamaEmbedder
from core.memory.store import MemoryStore

_store = MemoryStore()
_embedder = OllamaEmbedder()

def memory_add(params: Dict[str, Any]) -> Dict[str, Any]:
    text = str(params.get("text", "")).strip()
    if not text:
        return {"success": False, "message": "No text provided", "data": None}
    emb = _embedder.embed(text)
    mid = _store.add(text, emb, meta={"tags": params.get("tags")})
    return {"success": True, "message": "Saved to memory", "data": {"id": mid}}

def memory_search(params: Dict[str, Any]) -> Dict[str, Any]:
    query = str(params.get("query", "")).strip()
    if not query:
        return {"success": False, "message": "No query provided", "data": None}
    return {"success": True, "message": "Search not implemented yet (stub)", "data": {"query": query}}
