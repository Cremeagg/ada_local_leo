"""
core.rag

High-level RAG helpers:
- chunk_text
- ollama_embed (calls Ollama /api/embed)
- rag_search against RagStore
- rag_index_text for simple indexing scripts
"""

from __future__ import annotations

from typing import Any, Optional

import numpy as np
import requests

from core.ollama_url import ollama_api_base
from core.rag_store import RagStore


def chunk_text(text: str, *, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    """Simple character-based chunker with overlap."""
    if not text:
        return []
    t = text.strip()
    if len(t) <= chunk_size:
        return [t]

    chunks: list[str] = []
    start = 0
    while start < len(t):
        end = min(len(t), start + chunk_size)
        chunk = t[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(t):
            break
        start = max(0, end - overlap)
    return chunks


def ollama_embed(
    inputs: list[str],
    *,
    model: str,
    ollama_url: str,
    timeout_s: float = 60.0,
) -> list[np.ndarray]:
    """Call Ollama /api/embed and return float32 vectors."""
    api_base = ollama_api_base(ollama_url)
    payload = {"model": model, "input": inputs}

    with requests.Session() as s:
        r = s.post(f"{api_base}/embed", json=payload, timeout=timeout_s)
        r.raise_for_status()
        data = r.json()

    embs = data.get("embeddings") or []
    return [np.asarray(e, dtype=np.float32) for e in embs]


def rag_search(
    query: str,
    *,
    db_path: str,
    embed_model: str,
    ollama_url: str,
    top_k: int = 5,
    source_filter: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Search local vector store for relevant chunks."""
    store = RagStore(db_path)
    try:
        qvec = ollama_embed([query], model=embed_model, ollama_url=ollama_url)[0]
        hits = store.search(query_embedding=qvec, top_k=top_k, source_filter=source_filter)
        return [
            {
                "id": h.chunk_id,
                "source": h.source,
                "chunk_index": h.chunk_index,
                "score": h.score,
                "text": h.text,
                "metadata": h.metadata,
            }
            for h in hits
        ]
    finally:
        store.close()


def rag_index_text(
    *,
    source: str,
    text: str,
    db_path: str,
    embed_model: str,
    ollama_url: str,
    chunk_size: int = 900,
    overlap: int = 120,
    batch_size: int = 16,
    metadata: Optional[dict[str, Any]] = None,
) -> int:
    """Index a text blob under `source`. Returns number of chunks added."""
    chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    if not chunks:
        return 0

    store = RagStore(db_path)
    try:
        total = 0
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            vecs = ollama_embed(batch, model=embed_model, ollama_url=ollama_url)
            store.add_chunks(
                source=source,
                texts=batch,
                embeddings=vecs,
                base_metadata=metadata,
                start_index=i,
            )
            total += len(batch)
        return total
    finally:
        store.close()
