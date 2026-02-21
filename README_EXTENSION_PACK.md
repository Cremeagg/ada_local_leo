# Extension Pack — What to copy where

This pack is designed to be unzipped into the ROOT of your ada_local repo.

It only ADDS new files. It does NOT overwrite upstream files.

## 1) Copy into repo root

From inside your repo:
  unzip ada_local_extension_pack.zip -d .

(Or copy the folders manually.)

## 2) Router model files

You do NOT need to manually place router files if you let the app download them on first use.
If you want to pre-download:
  python scripts/download_router_model.py --out ./merged_model

## 3) Ollama models

Ollama models are NOT stored in this repo.
You pull them with:
  ollama pull qwen3:1.7b
  ollama pull embeddinggemma

## 4) RAG documents

Put documents you want to search into:
  data/knowledge/

Then (later) run the ingest script once you implement ingestion:
  python scripts/ingest_knowledge.py

## 5) Remote API

Install extra deps:
  pip install -r requirements.refactor.txt

Run:
  uvicorn api.server:app --host 0.0.0.0 --port 8000

WebSocket:
  ws://<host>:8000/ws/chat
