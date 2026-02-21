# ADA Local Leo — Progress Summary & Repo Guide (as at 17 Feb 2026)

This document is meant to be **dropped into the repo** (recommended path: `docs/PROJECT_STATUS.md`) and kept updated as we extend **nazirlouis/ada_local** into our own fork (**ada_local_leo**).

---

## 1) What we’ve achieved so far (milestones)

### Foundation decisions (architecture & workflow)
- Chosen approach: **Option A (Fork + upstream remote)**  
  - **origin** = our fork (where we push our changes)  
  - **upstream** = the original repo (where we pull future updates)
- Strategy: keep upstream structure as a *foundation*, add an **adapter/abstraction layer** for our extensions so we can:
  - modify behaviour without constantly fighting upstream changes
  - selectively bring in upstream improvements over time

### Environment + baseline app running (Linux Mint)
- OS: **Linux Mint 22.3 (Zena)**, Ubuntu base **24.04 (Noble)**.
- GPU driver installed: `nvidia-driver-590-open` (useful for any GPU-accelerated workloads).
- We successfully launched the upstream **PySide6 GUI app** (`python3 main.py`) after resolving Qt/X11 dependency issues.
  - Upstream uses **PySide6 + QFluentWidgets** (Fluent-style Windows-like GUI). citeturn7view0turn9view1

### Dependency blockers resolved
- **PyAudio build failure** (`fatal error: Python.h: No such file or directory`)  
  Resolved by installing Python dev headers and PortAudio dev libs (system packages) and then installing PyAudio inside the venv.
  - Root cause: compiling PyAudio requires `Python.h` and PortAudio headers. citeturn4search2turn4search6
- `duckduckgo_search` rename warnings observed; installed **ddgs** in the Python environment.
  - `duckduckgo_search` has been renamed to `ddgs`. citeturn0search1

### Repo customisation started (extension scaffolding committed)
- We added and committed the “extension pack” scaffolding (tools/security/engine/api/docs), including:
  - `core/engine/*` (headless streaming pipeline)
  - `core/tools/*` (tool registry concept)
  - `core/security/*` (permission scopes + policy sketch)
  - `core/memory/*`, `core/rag/*`, `core/citations/*` (first-pass stubs for roadmap)
  - `api/server.py` (FastAPI health + WebSocket streaming endpoint)
  - `scripts/*` (router download + knowledge ingestion scripts)
  - `docs/*` (architecture/contracts/models/refactor notes)
- A feature branch was created for incremental work: `feature/engine-hook`.

### API server smoke test
- FastAPI server came up and `/health` returned `{"ok": true}`.
- The WebSocket endpoint exists at `ws://<host>:8000/ws/chat` (see `api/server.py` in the extension pack).
  - FastAPI WebSocket patterns: citeturn4search0turn4search8

---

## 2) Current remotes & branches (Git)

### Remotes
Expected on your machine now:

```bash
cd ~/dev/ada_local
git remote -v
```

- `origin` → our fork (push destination): `https://github.com/Cremeagg/ada_local_leo`
- `upstream` → original repo (read-only “source of truth”): `https://github.com/nazirlouis/ada_local.git`

### Workflow we’re using (keep this consistent)
1) New work:
```bash
git checkout main
git fetch upstream
git merge upstream/main   # (or rebase if you prefer; be consistent)
git push origin main
git checkout -b feature/<short-name>
```

2) Bring in upstream changes later:
```bash
git fetch upstream
git checkout main
git merge upstream/main
git push origin main
git checkout feature/<short-name>
git merge main
```

**Warning for future devs:** avoid making “big rewrites” directly on `main`. Keep them on feature branches; merge once stable.

---

## 3) How upstream ADA is wired (important for future changes)

Upstream `ada_local` is a GUI-first app, with an internal routing + execution pipeline that looks like:

1) **User message** comes into GUI.
2) Router decides which “function” to call.
3) Some functions execute tools (calendar/tasks/web search/kasa/etc).
4) The app sends the conversation to **Ollama `/api/chat`** with streaming enabled.
5) Optional: thinking traces are streamed separately via Ollama’s `think` parameter (for compatible models). citeturn5search5turn5search0

### Key upstream config knobs
Upstream central config is in `config.py`, including:
- `RESPONDER_MODEL` (Ollama model name)
- `OLLAMA_URL` (default `http://localhost:11434/api`)
- Router model paths:
  - `LOCAL_ROUTER_PATH` (defaults to `./merged_model`)
  - `HF_ROUTER_REPO` (Hugging Face repo for router)
citeturn2view0

### Where routing happens
- `core/llm.py` routes queries using a **FunctionGemma router**, and will auto-download the router from Hugging Face using `snapshot_download` if not present. citeturn2view1turn2view2

### Where tool/action execution happens
- The GUI chat handler calls `core.function_executor.executor.execute(...)` for tool-like functions (timers, alarms, calendar, web_search, etc.). citeturn8view0
- This distinction matters because “routing” ≠ “responding”: the routed tool output is injected into the prompt context, then **Ollama** generates the final response.

### Ollama interface assumptions
- Base URL defaults to `http://localhost:11434/api`. citeturn5search14
- Chat endpoint is `POST /api/chat` and supports:
  - `stream: true` for token streaming citeturn0search3
  - `think: true/false` to include a separate reasoning trace for thinking-capable models citeturn5search5turn5search1

---

## 4) What we added (extension pack) and where it lives

These are the **new** (Leo) components we committed. They are scaffolding and are *not yet fully wired into the GUI pipeline*.

### New folders / files (high-level)
```
api/
  server.py                # FastAPI: /health + /ws/chat (streaming)

core/engine/
  chat_engine.py           # Headless pipeline to stream from Ollama
  context_builder.py       # Build message list + optional tool context
  events.py                # Event objects: status/thinking/content/done

core/tools/
  registry.py              # Tool registry concept
  builtin_tools.py         # Default registry (currently minimal)
  types.py                 # Shared types for tool inputs/outputs

core/security/
  scopes.py                # Scope constants
  policy.py                # Policy sketch for tool permissioning

core/memory/               # planned
core/rag/                  # planned
core/citations/            # planned

scripts/
  download_router_model.py
  ingest_knowledge.py

docs/
  ARCHITECTURE.md
  CONTRACTS.md
  MODELS.md
  REFACTOR_PLAN.md
```

### API server behaviour (today)
`api/server.py`:
- `GET /health` → `{"ok": true}`
- `WS /ws/chat`:
  - expects JSON `{text, model, history, system, thinking, ollama_url}`
  - streams JSON events back: `{type, data}`

**Important limitation:** the current WebSocket server constructs:
```python
ChatEngine(router=None, tool_registry=None, ollama_url=...)
```
So **no routing/tool execution happens** yet via this API path—only straight streaming from Ollama.

---

## 5) Known pitfalls & “gotchas” (Linux Mint / dev environment)

### (A) Always use the project venv for Python commands
If you see errors like:
- `No module named pip`
- `No module named uvicorn`

…it almost always means you ran **system** Python, not the **venv** Python.

Correct pattern (from repo root):
```bash
source .venv/bin/activate
python3 -m pip install -r requirements.refactor.txt
python3 -m uvicorn api.server:app --host 0.0.0.0 --port 8000
```

Python venv basics (reference): citeturn4search1turn4search5

### (B) Qt “xcb” plugin crash
If you ever see:
- “Could not load the Qt platform plugin ‘xcb’”

Install the missing system library noted by Qt (“xcb-cursor0/libxcb-cursor0”), then retry.  
Background: Qt 6.5+ may require the xcb cursor library for the xcb platform plugin. citeturn0search2

### (C) `duckduckgo_search` rename warning
Upstream’s news module uses `duckduckgo_search`; newer versions warn it has been renamed to `ddgs`. citeturn0search1  
Options:
- keep as-is (harmless warning), or
- patch upstream code to use `ddgs` directly (preferred long-term).

### (D) “Bracketed paste” showing `^[[200~`
This is a terminal/readline feature. If it ever comes back, you can disable it in `~/.inputrc` by adding:
```
set enable-bracketed-paste off
```
or disable it temporarily for the current terminal with:
```bash
printf "\e[?2004l"
```
References: citeturn4search11turn4search15turn4search7

---

## 6) Repo hygiene notes (for future devs)

### Don’t commit large model artefacts
- Ollama models live in Ollama’s own store (not in git).
- The router model directory `merged_model/` can be large; **do not commit it** unless you explicitly intend to ship weights.

### “Duplicate concepts” warning
Upstream already has:
- a router (`core/router.py`) and routing functions in `core/llm.py`
- a function executor (`core/function_executor.py`)
We added *new* parallel structures under `core/engine/`, `core/tools/`, etc.

**Be careful to avoid two competing “pipelines”.**  
Goal: *adapt* upstream rather than fork the logic in two places.

### Licence note
Upstream README references a `LICENSE` file, but the current repo file listing does not show a licence file in the root. Treat licensing as **unclear until confirmed** (even if the author has said “use it freely”). Consider:
- opening an upstream issue/PR asking to add an explicit licence file, or
- adding a clear licence notice in our fork for our own code while keeping upstream attribution.
citeturn9view1turn11view0

---

## 7) What’s next (roadmap mapped onto the architecture)

These are the “beyond ADA” upgrades we agreed to prioritise:

1) **RAG + citations**
   - Use `scripts/ingest_knowledge.py` to build a local knowledge store
   - Add retrieval in `core/rag/*`
   - Attach citation metadata in `core/citations/*`
   - Inject into prompts via engine/context builder

2) **Phone / remote UI**
   - `api/server.py` already provides a headless interface (HTTP + WebSocket).
   - Next: create a small web UI client and/or mobile-friendly frontend that consumes `/ws/chat`.

3) **Better memory**
   - `core/memory/*` to store:
     - conversation summaries
     - user preferences
     - pinned facts (“project state”, “workflows”, etc.)
   - Must include: conflict resolution + recency logic + “forget” controls.

4) **Plugin permissions**
   - `core/security/*` should gate tool execution by:
     - scopes (read-only vs write vs device control)
     - runtime confirmation prompts (“Are you sure?”)
     - per-tool policy config

---

## 8) Quick commands cheat sheet

### Run GUI (upstream)
```bash
cd ~/dev/ada_local
source .venv/bin/activate
python3 main.py
```

### Run API (Leo extension)
```bash
cd ~/dev/ada_local
source .venv/bin/activate
python3 -m pip install -r requirements.refactor.txt
python3 -m uvicorn api.server:app --host 0.0.0.0 --port 8000
```

### Verify
```bash
curl http://127.0.0.1:8000/health
# -> {"ok": true}
```

---

## 9) Appendix: where to look first (code pointers)

### Upstream “core loop” for chat
- `gui/handlers.py` — builds context and streams Ollama responses citeturn8view0
- `core/llm.py` — routes queries; handles router availability citeturn2view1
- `core/router.py` — manages router model download and local cache citeturn2view2

### Leo extension starting points
- `api/server.py` — clean headless entrypoint (health + websocket)
- `core/engine/chat_engine.py` — where streaming + future tool calls will unify

---

## 10) Action items for the next dev session
- Wire `ChatEngine.router` to upstream router (or our own) so `/ws/chat` can do intent routing.
- Replace/bridge `core.tools` registry with upstream `function_executor` so tools work consistently in both GUI and API.
- Add a simple CLI test client for `/ws/chat` (so we can validate streaming + events without a browser).
