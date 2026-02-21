from __future__ import annotations

import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from core.engine.chat_engine import ChatEngine

app = FastAPI(title="ADA Local API (extension pack)")

@app.get("/health")
def health():
    return {"ok": True}

@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            raw = await ws.receive_text()
            req = json.loads(raw)
            text = req.get("text", "")
            model = req.get("model", "qwen3:1.7b")
            history = req.get("history", [])
            system_prompt = req.get("system", "You are a helpful assistant.")
            thinking = bool(req.get("thinking", False))
            ollama_url = req.get("ollama_url", "http://localhost:11434/api")

            engine = ChatEngine(router=None, tool_registry=None, ollama_url=ollama_url)

            for ev in engine.stream(
                user_text=text,
                history=history,
                model=model,
                system_prompt=system_prompt,
                enable_thinking=thinking,
            ):
                await ws.send_text(json.dumps({"type": ev.type, "data": ev.data}))
    except WebSocketDisconnect:
        return
