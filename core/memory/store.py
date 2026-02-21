from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import json
import time

class MemoryStore:
    def __init__(self, db_path: str = "data/memory/memory.sqlite"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _init(self):
        with sqlite3.connect(self.db_path) as cx:
            cx.execute("""
            CREATE TABLE IF NOT EXISTS memory (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              text TEXT NOT NULL,
              meta TEXT NOT NULL,
              embedding BLOB NOT NULL,
              created_at REAL NOT NULL
            )
            """)
            cx.commit()

    def add(self, text: str, embedding: List[float], meta: Optional[Dict[str, Any]] = None) -> int:
        meta = meta or {}
        emb_bytes = json.dumps(embedding).encode("utf-8")
        with sqlite3.connect(self.db_path) as cx:
            cur = cx.execute(
                "INSERT INTO memory(text, meta, embedding, created_at) VALUES(?,?,?,?)",
                (text, json.dumps(meta), emb_bytes, time.time()),
            )
            cx.commit()
            return int(cur.lastrowid)

    def all(self) -> List[Tuple[int, str]]:
        with sqlite3.connect(self.db_path) as cx:
            rows = cx.execute("SELECT id, text FROM memory ORDER BY id DESC").fetchall()
        return [(int(r[0]), str(r[1])) for r in rows]
