# ADA Local Leo — Maintainer & Future Dev Breakdown (v2)

**Last updated:** 19 Feb 2026  
**Repo (fork / origin):** `Cremeagg/ada_local_leo`  
**Upstream:** `nazirlouis/ada_local`  
**Primary platform:** Linux Mint (Ubuntu Noble base), NVIDIA RTX 4090, 32GB RAM

This is the onboarding document for anyone touching this repo. It covers:
- what we’re building,
- what currently works / doesn’t,
- how the app flows end-to-end,
- the repo skeleton a coder should expect,
- and the next milestones (future goals).

> v1 exists for reference, but v2 supersedes it.

---

## 1) What we’re building

We’re taking **ADA Local** and turning it into **our local-first personal assistant** that:

1. Runs locally (no cloud required for core usage).
2. Has a desktop GUI (upstream).
3. Gains a headless API (our extension) so we can add:
   - phone-friendly UI
   - remote access (LAN first; WAN later with auth)
4. Has reliable tools (weather, news, web search, system info, memory).
5. Eventually supports:
   - RAG + citations
   - better long-term memory
   - plugin permissions / scopes

---

## 2) What we have now (current state)

### 2.1 Confirmed working
- ✅ Desktop GUI launches on Linux Mint.
- ✅ Weather shows **Celsius correctly** in the GUI (unit alignment fixed across settings → fetch → UI).
- ✅ API health endpoint works (`/health` returns `{"ok": true}`) when API server is started.
- ✅ Debug/troubleshooting start mode tails logs for diagnosis.

### 2.2 Still broken / not yet improved
- ❌ Answer quality can be shallow/looping if the responder model is small.
- ❌ Internet / news / web-search tool reliability is inconsistent (router selection + dependency rename).
- ⚠️ Tool robustness still needs systematic logging + strict validation.

### 2.3 Key lesson from the weather fix
- Fixing the backend tool is not enough if the GUI hardcodes formatting (e.g., °F).
- Settings defaults in code do not override an existing `~/.pocket_ai/settings.json`.
- Avoid “string injection” logging; prefer explicit edits or Python `logging`.

---

## 3) How ADA fits together (developer mental model)

### 3.1 Two-model design (router + responder)
**Router model**
- Chooses whether to answer directly or call a tool.
- Usually small/fast; often cached locally after Hugging Face download.

**Responder model (Ollama)**
- Generates the final user-facing answer.
- This is where GPU + model choice matters most.

### 3.2 GUI pipeline (simplified)
1. GUI receives user input.
2. Router returns `(function_name, params)` or “normal chat”.
3. Function executor runs the relevant tool manager(s).
4. Tool output is fed into the responder prompt.
5. Responder generates final answer for the UI.

### 3.3 Why tools “feel broken”
Any of these can fail:
- router doesn’t select the tool
- tool init/import fails
- tool runs but returns empty (API/rate limit)
- responder ignores/weakly uses tool output

---

## 4) Repo skeleton (expected layout)

> Confirm your actual local tree with:
> `cd ~/dev/ada_local && tree -a -L 4`

### 4.1 Core repo structure
```
ada_local/
  main.py
  config.py

  core/
    llm.py
    router.py
    function_executor.py
    settings_store.py
    weather.py
    news.py
    history.py
    tts.py
    ...

  gui/
    app.py
    handlers.py
    tabs/
      dashboard.py
      ...

  api/
    server.py

  scripts/
    ...

  docs/
    ...
```

### 4.2 Runtime/local-only (not committed)
```
ada_local/.venv/
ada_local/.run/
~/.pocket_ai/settings.json
```

### 4.3 Convenience artifacts created during setup
Depending on what has been copied/committed, you may see:
- `quick_start.sh`, `quick_start_debug.sh`
- `quick_stop_v2.sh` (and/or `quick_stop.sh`)
- `.desktop` launchers installed into `~/.local/share/applications/`

---

## 5) How to run

### 5.1 Activate venv
```bash
cd ~/dev/ada_local
source .venv/bin/activate
```

### 5.2 GUI
```bash
python3 main.py
```

### 5.3 API
```bash
python3 -m pip install -r requirements.refactor.txt
python3 -m uvicorn api.server:app --host 0.0.0.0 --port 8000
curl http://127.0.0.1:8000/health
```

### 5.4 Debug mode
```bash
ADA_DEBUG=1 ./quick_start_debug.sh
```

---

## 6) Future goals (milestones)

### Goal A — Upgrade answer quality (highest impact)
- Switch `RESPONDER_MODEL` to a capable 14B–32B instruct model on Ollama (4090 can handle this).
- Add “anti-loop” guardrails:
  - max tool retries
  - loop detector
  - force clarifying questions when uncertain

### Goal B — Reliable internet tools (news + web search)
- Standardise DDG search library usage (the `duckduckgo_search` → `ddgs` rename).
- Add deterministic routing triggers:
  - “search …” always calls web search
  - “news/headlines …” always calls news
- Add clear UI error messaging for rate limits / failures.

### Goal C — Tool permissions
- Define tool scopes (read vs write).
- Require confirmation for sensitive actions.
- Keep an audit log of tool calls.

### Goal D — RAG + citations
- Build ingestion pipeline for local docs + optional web captures.
- Build retrieval (vector store + chunking + metadata).
- Return answers with citations and a “show sources” option.

### Goal E — Better memory
- Separate:
  - preferences (stable facts)
  - episodic summaries
  - long-term semantic memory (retrieval)
- Add user controls: remember/forget/inspect.

### Goal F — Remote UI (phone-friendly)
- Extend FastAPI to support `/ws/chat` streaming.
- Build minimal web client.
- Add auth before exposing beyond LAN.

---

## 7) Practical coding standards
- Keep changes small and merge-friendly with upstream.
- Prefer Python `logging` over print spam in production paths (enable debug via env).
- Validate tool boundaries with asserts / typed structures.
- Avoid duplicating pipelines: converge GUI and API onto one shared “engine” over time.

---

## 8) “Read first” map for new devs
1. `main.py`
2. `gui/handlers.py`
3. `core/llm.py` + `core/router.py`
4. `core/function_executor.py`
5. `core/settings_store.py`
6. `core/weather.py`, `core/news.py`
7. `api/server.py`

---

**End of v2**
