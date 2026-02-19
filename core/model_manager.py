"""
Model Manager - Utilities for loading/unloading Ollama models.

Key behaviours:
- Never unload the responder model (RESPONDER_MODEL).
- Allow disabling auto-unload via env var: ADA_DISABLE_AUTO_UNLOAD=1
- Normalise Ollama base URL so both "http://localhost:11434" and
  "http://localhost:11434/api" (and even ".../api/chat") work safely.
"""

from __future__ import annotations

import os
import threading
from typing import List

import requests

from config import OLLAMA_URL, GRAY, RESET, RESPONDER_MODEL


def _ollama_api_base(url: str) -> str:
    """
    Return an Ollama API base URL ending with '/api'.

    Accepts:
      - http://localhost:11434
      - http://localhost:11434/api
      - http://localhost:11434/api/chat
    """
    u = (url or "").strip().rstrip("/")
    if not u:
        return "http://localhost:11434/api"

    # If someone pasted a full endpoint, strip it back to /api.
    for suffix in ("/chat", "/generate", "/ps", "/tags", "/embeddings"):
        if u.endswith("/api" + suffix):
            u = u[: -len(suffix)]
            break

    return u if u.endswith("/api") else u + "/api"


def _auto_unload_disabled() -> bool:
    return os.getenv("ADA_DISABLE_AUTO_UNLOAD", "0") == "1"


def sync_unload_model(model_name: str) -> bool:
    """
    Synchronously unload a model from Ollama by sending keep_alive=0.
    Returns True if an unload request succeeded, else False.
    """
    if _auto_unload_disabled():
        print(f"{GRAY}[ModelManager] Auto-unload disabled (ADA_DISABLE_AUTO_UNLOAD=1){RESET}")
        return False

    if model_name == RESPONDER_MODEL:
        print(f"{GRAY}[ModelManager] Skipping unload of responder model: {model_name}{RESET}")
        return False

    api_base = _ollama_api_base(OLLAMA_URL)

    try:
        response = requests.post(
            f"{api_base}/generate",
            json={
                "model": model_name,
                "prompt": "",
                "keep_alive": 0,  # immediately unload
            },
            timeout=10,
        )
        if response.status_code == 200:
            print(f"{GRAY}[ModelManager] Unloaded model: {model_name}{RESET}")
            return True

        # Include response text (truncated) – useful when debugging.
        text = (response.text or "")[:200]
        print(f"{GRAY}[ModelManager] Failed to unload {model_name}: {response.status_code} {text}{RESET}")
        return False

    except Exception as e:
        print(f"{GRAY}[ModelManager] Error unloading {model_name}: {e}{RESET}")
        return False


def unload_model(model_name: str) -> None:
    """
    Unload a model from Ollama to free up VRAM.

    - Respects ADA_DISABLE_AUTO_UNLOAD=1 (no-op)
    - Never unloads RESPONDER_MODEL
    - Uses keep_alive=0 via /api/generate
    - Runs in a background thread to avoid blocking the UI
    """
    if _auto_unload_disabled():
        print(f"{GRAY}[ModelManager] Auto-unload disabled (ADA_DISABLE_AUTO_UNLOAD=1){RESET}")
        return

    if model_name == RESPONDER_MODEL:
        print(f"{GRAY}[ModelManager] Skipping unload of responder model: {model_name}{RESET}")
        return

    threading.Thread(target=sync_unload_model, args=(model_name,), daemon=True).start()


def unload_all_models(sync: bool = False) -> None:
    """Unload all currently running models in Ollama (except RESPONDER_MODEL)."""
    if _auto_unload_disabled():
        print(f"{GRAY}[ModelManager] Auto-unload disabled (ADA_DISABLE_AUTO_UNLOAD=1){RESET}")
        return

    api_base = _ollama_api_base(OLLAMA_URL)

    try:
        response = requests.get(f"{api_base}/ps", timeout=5)
        if response.status_code != 200:
            return

        data = response.json()
        models = data.get("models", []) or []
        for model in models:
            model_name = (model.get("name") or "").strip()
            if not model_name or model_name == RESPONDER_MODEL:
                continue
            if sync:
                sync_unload_model(model_name)
            else:
                unload_model(model_name)

    except Exception as e:
        print(f"{GRAY}[ModelManager] Error getting running models: {e}{RESET}")


def get_running_models() -> List[str]:
    """Get list of currently running model names."""
    api_base = _ollama_api_base(OLLAMA_URL)

    try:
        response = requests.get(f"{api_base}/ps", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return [(m.get("name") or "").strip() for m in data.get("models", []) or [] if (m.get("name") or "").strip()]
    except Exception:
        pass

    return []


def ensure_exclusive_qwen(target_model: str) -> None:
    """
    Ensure that no other Qwen models are running except for the target model.

    Helpful for VRAM constrained systems, but will still never unload RESPONDER_MODEL.
    """
    if _auto_unload_disabled():
        print(f"{GRAY}[ModelManager] Auto-unload disabled (ADA_DISABLE_AUTO_UNLOAD=1){RESET}")
        return

    try:
        running = get_running_models()
        to_unload = [
            m
            for m in running
            if "qwen" in m.lower()
            and m != target_model
            and m != RESPONDER_MODEL
        ]

        for m in to_unload:
            unload_model(m)

    except Exception as e:
        print(f"{GRAY}[ModelManager] Error in exclusion logic: {e}{RESET}")
