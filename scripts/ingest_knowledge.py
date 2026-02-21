"""Ingest docs from data/knowledge into a small local SQLite index.

This is a minimal starter. It won't run until you wire it to your preferred chunking + embedding strategy.

Planned usage:
  python scripts/ingest_knowledge.py --src data/knowledge --db data/rag/rag.sqlite --model embeddinggemma
"""

from __future__ import annotations
import argparse
from pathlib import Path

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="data/knowledge", help="Folder of markdown/txt/pdf/etc")
    ap.add_argument("--db", default="data/rag/rag.sqlite", help="SQLite DB path")
    ap.add_argument("--model", default="embeddinggemma", help="Ollama embeddings model name")
    args = ap.parse_args()

    src = Path(args.src)
    if not src.exists():
        raise SystemExit(f"Source folder not found: {src}")

    print(f"[stub] Would ingest from: {src}")
    print(f"[stub] Would write index to: {args.db}")
    print(f"[stub] Would embed using Ollama model: {args.model}")
    print("Next step: implement core/rag/ingest.py and call it from here.")

if __name__ == "__main__":
    main()
