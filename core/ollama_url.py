from __future__ import annotations

def ollama_api_base(url: str | None) -> str:
    """
    Normalize any of these into an Ollama API base (…/api):
      - http://localhost:11434
      - http://localhost:11434/api
      - http://localhost:11434/api/chat   (common paste)
    """
    u = (url or "http://localhost:11434").strip().rstrip("/")

    # If someone pastes the full endpoint, strip it back to base
    if u.endswith("/api/chat"):
        u = u[:-len("/api/chat")]

    # If they pasted /api/<something>, strip back to /api
    if "/api/" in u:
        u = u.split("/api/")[0] + "/api"

    if u.endswith("/api"):
        return u

    return u + "/api"
