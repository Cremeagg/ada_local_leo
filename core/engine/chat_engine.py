from __future__ import annotations
import json
from typing import Any, Dict, Iterable, List, Optional

import requests

from core.engine.events import Event
from core.engine.context_builder import build_context_message, build_messages
from core.tools.builtin_tools import build_default_registry

def _ollama_api_base(url: str) -> str:
    """
    Normalise user-supplied Ollama URL to the API base (…/api).
    Accepts values like:
      - http://localhost:11434
      - http://localhost:11434/api
      - http://localhost:11434/api/chat (common mistake)
    """
    u = (url or '').strip().rstrip('/')
    # Strip common endpoint suffixes if the user pasted a full endpoint
    if u.endswith('/api/chat'):
        u = u[:-len('/api/chat')]
    elif u.endswith('/api'):
        return u
    elif u.endswith('/chat'):
        u = u[:-len('/chat')]
    return u + '/api'

class ChatEngine:
    """Headless chat pipeline: route -> tool -> build context -> stream responder."""

    def __init__(self, router=None, tool_registry=None, ollama_url: str = "http://localhost:11434/api"):
        self.http = requests.Session()
        self.router = router  # RouterBase-like
        self.tools = tool_registry or build_default_registry()
        self.ollama_api = _ollama_api_base(ollama_url)

    def stream(self,
               user_text: str,
               history: List[Dict[str, str]],
               model: str,
               system_prompt: str,
               enable_thinking: bool = False) -> Iterable[Event]:
        tool_name = "nonthinking"
        params: Dict[str, Any] = {"prompt": user_text}

        if self.router is not None:
            yield Event("status", {"message": "Routing..."})
            tool_name, params = self.router.route(user_text)
            yield Event("tool_call", {"name": tool_name, "params": params})

        context: Optional[str] = None
        if tool_name in self.tools._tools and tool_name not in ("thinking","nonthinking"):
            yield Event("status", {"message": f"Executing {tool_name}..."})
            tool_result = self.tools.execute(tool_name, params)
            yield Event("tool_result", {"name": tool_name, "result": tool_result})
            context = build_context_message(tool_name, tool_result, user_text)

        messages = build_messages(system_prompt, history, user_text, context=context)

        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "think": enable_thinking,
            "keep_alive": "5m",
        }

        yield Event("status", {"message": f"Generating response... (Ollama: {self.ollama_api}/chat)"})
        with self.http.post(f"{self.ollama_api}/chat", json=payload, stream=True, timeout=600) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line.decode("utf-8"))
                except Exception:
                    continue
                msg = chunk.get("message", {})
                thinking = msg.get("thinking")
                if thinking:
                    yield Event("thinking", {"text": thinking})
                content = msg.get("content")
                if content:
                    yield Event("content", {"text": content})

        yield Event("done", {})