"""
core.rag_store

SQLite-backed chunk store for local RAG.

Notes:
- Stores float32 embeddings as BLOB.
- Embeddings from Ollama /api/embed are L2-normalised by default, so cosine similarity == dot product.
- For small/medium corpora this uses a full scan; you can later replace search() with FAISS/HNSW.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional

import numpy as np


@dataclass(frozen=True)
class RagChunk:
    chunk_id: int
    source: str
    chunk_index: int
    text: str
    score: float
    metadata: dict[str, Any]


class RagStore:
    """SQLite-backed store of (chunk_text, embedding)."""

    def __init__(self, db_path: str):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._ensure_schema()

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass

    def _ensure_schema(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            PRAGMA journal_mode=WAL;
            PRAGMA synchronous=NORMAL;

            CREATE TABLE IF NOT EXISTS rag_chunks (
              id          INTEGER PRIMARY KEY AUTOINCREMENT,
              source      TEXT NOT NULL,
              chunk_index INTEGER NOT NULL,
              text        TEXT NOT NULL,
              meta_json   TEXT,
              embedding   BLOB NOT NULL,
              dim         INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_rag_chunks_source ON rag_chunks(source);
            """
        )
        self._conn.commit()

    @staticmethod
    def _to_f32(vec: Any) -> np.ndarray:
        arr = np.asarray(vec, dtype=np.float32)
        if arr.ndim != 1:
            raise ValueError("Embedding must be 1D")
        return arr

    def add_chunk(
        self,
        *,
        source: str,
        chunk_index: int,
        text: str,
        embedding: Any,
        metadata: Optional[dict[str, Any]] = None,
    ) -> int:
        emb = self._to_f32(embedding)
        meta_json = json.dumps(metadata or {}, ensure_ascii=False)
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO rag_chunks (source, chunk_index, text, meta_json, embedding, dim)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (source, int(chunk_index), text, meta_json, emb.tobytes(), int(emb.size)),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def add_chunks(
        self,
        *,
        source: str,
        texts: Iterable[str],
        embeddings: Iterable[Any],
        base_metadata: Optional[dict[str, Any]] = None,
        start_index: int = 0,
    ) -> list[int]:
        ids: list[int] = []
        cur = self._conn.cursor()
        meta_base = base_metadata or {}
        meta_json = json.dumps(meta_base, ensure_ascii=False)
        for idx, (text, emb) in enumerate(zip(texts, embeddings), start=start_index):
            e = self._to_f32(emb)
            cur.execute(
                """
                INSERT INTO rag_chunks (source, chunk_index, text, meta_json, embedding, dim)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (source, int(idx), text, meta_json, e.tobytes(), int(e.size)),
            )
            ids.append(int(cur.lastrowid))
        self._conn.commit()
        return ids

    def search(
        self,
        *,
        query_embedding: Any,
        top_k: int = 5,
        source_filter: Optional[str] = None,
    ) -> list[RagChunk]:
        q = self._to_f32(query_embedding)

        cur = self._conn.cursor()
        if source_filter:
            rows = cur.execute(
                """
                SELECT id, source, chunk_index, text, meta_json, embedding, dim
                FROM rag_chunks
                WHERE source LIKE ?
                """,
                (f"%{source_filter}%",),
            ).fetchall()
        else:
            rows = cur.execute(
                """
                SELECT id, source, chunk_index, text, meta_json, embedding, dim
                FROM rag_chunks
                """
            ).fetchall()

        scored: list[RagChunk] = []
        for r in rows:
            emb = np.frombuffer(r["embedding"], dtype=np.float32, count=int(r["dim"]))
            score = float(np.dot(q, emb))
            try:
                meta = json.loads(r["meta_json"] or "{}")
            except Exception:
                meta = {}
            scored.append(
                RagChunk(
                    chunk_id=int(r["id"]),
                    source=str(r["source"]),
                    chunk_index=int(r["chunk_index"]),
                    text=str(r["text"]),
                    score=score,
                    metadata=meta,
                )
            )

        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[: max(0, int(top_k))]
