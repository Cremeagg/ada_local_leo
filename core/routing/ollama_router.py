"""Stub: Router that uses an Ollama model to choose a tool call."""

from __future__ import annotations
from typing import Dict, Any, Tuple

from .base import RouterBase

class OllamaRouter(RouterBase):
    def __init__(self, base_url: str, model: str, tools_schema: list[dict]):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.tools_schema = tools_schema

    def route(self, user_text: str) -> Tuple[str, Dict[str, Any]]:
        raise NotImplementedError("Implement tool-call JSON routing via Ollama chat once you choose a prompt format.")
