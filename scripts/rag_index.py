#!/usr/bin/env python3
"""Index local text/markdown files into the SQLite RAG store.

Usage:
  python scripts/rag_index.py data/docs --db data/rag.db --model qwen3-embedding --ollama-url http://localhost:11434/api
"""

from __future__ import annotations

import argparse
from pathlib import Path

from core.rag import rag_index_text


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("path", help="File or folder to index")
    p.add_argument("--db", default="data/rag.db", help="SQLite DB path")
    p.add_argument("--model", default="qwen3-embedding", help="Ollama embedding model name")
    p.add_argument("--ollama-url", default="http://localhost:11434/api", help="Ollama base URL (with /api)")
    p.add_argument("--chunk-size", type=int, default=900)
    p.add_argument("--overlap", type=int, default=120)
    args = p.parse_args()

    target = Path(args.path)
    if not target.exists():
        raise SystemExit(f"Not found: {target}")

    exts = {".txt", ".md", ".rst"}
    files = [target] if target.is_file() else [fp for fp in target.rglob("*") if fp.suffix.lower() in exts]

    total_chunks = 0
    for f in sorted(files):
        text = _read_text(f)
        added = rag_index_text(
            source=str(f),
            text=text,
            db_path=args.db,
            embed_model=args.model,
            ollama_url=args.ollama_url,
            chunk_size=args.chunk_size,
            overlap=args.overlap,
        )
        total_chunks += added
        print(f"[RAG] indexed {added:4d} chunk(s): {f}")

    print(f"[RAG] done. Total chunks indexed: {total_chunks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
