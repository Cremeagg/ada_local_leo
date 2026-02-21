# Models & Where They Live

## 1) Router model (Hugging Face)

By default, the upstream router loader will download a router model into:
- ./merged_model

You can also pre-download deterministically using:
- scripts/download_router_model.py

## 2) Chat model (Ollama)

Ollama stores pulled models in its own system-managed directory (not in this repo).
This project references the model by name (e.g. qwen3:1.7b) and calls the Ollama HTTP API.

## 3) Embeddings model (Ollama)

RAG + memory use Ollama's /api/embed endpoint.
Recommended embedding models (example): embeddinggemma, qwen3-embedding, all-minilm.
