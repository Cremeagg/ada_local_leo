# Architecture (Extension-Friendly)

This project is being extended in a way that keeps upstream merges easy:
- Most new functionality lives in new modules (core/tools, core/security, core/routing, core/engine, core/rag, core/memory, api, scripts).
- Existing upstream files should only receive thin "hook" edits where required.

## Baseline flow (today)

User text
  -> core/llm.py route_query() (FunctionGemmaRouter)
  -> gui/handlers.py executes actions and streams Ollama /api/chat

## Target flow (after refactor)

User text
  -> Router (pluggable)  [core/routing/*]
  -> ToolRegistry.execute() (permission-checked) [core/tools/* + core/security/*]
  -> ContextBuilder (RAG + tool results) [core/engine/context_builder.py]
  -> Responder streaming via Ollama /api/chat [core/engine/chat_engine.py]
  -> UI (GUI or API) [gui/* or api/server.py]
