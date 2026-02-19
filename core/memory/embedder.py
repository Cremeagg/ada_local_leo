from __future__ import annotations

from typing import List

import requests

from core.ollama_url import ollama_api_base


class OllamaEmbedder:
    """Lightweight embedding client for Ollama's /api/embed endpoint."""

    def __init__(
        self,
        ollama_url: str = "http://localhost:11434",
        model: str = "embeddinggemma:latest",
    ) -> None:
        self.api_base = ollama_api_base(ollama_url)
        self.model = (model or "embeddinggemma:latest").strip()
        self.http = requests.Session()

    def embed(self, text: str) -> List[float]:
        payload = {"model": self.model, "input": text}
        r = self.http.post(f"{self.api_base}/embed", json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()

        if "embedding" in data:
            return data["embedding"]
        if "embeddings" in data and data["embeddings"]:
            return data["embeddings"][0]

        raise ValueError("No embedding returned from Ollama")
