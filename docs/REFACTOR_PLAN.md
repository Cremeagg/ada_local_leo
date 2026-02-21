# ada_local — Concrete Refactor Plan (Upstream-Friendly “Foundation + Extensions”)

**Purpose:** This document is designed to be dropped into your repo as a living implementation guide.
- Suggested location: `docs/REFACTOR_PLAN.md`
- The plan is intentionally structured to minimise conflicts when you pull future upstream updates (fork + upstream remote).

---

## 0) Current repo (baseline)

At time of writing, the upstream repo root contains (at least) these top-level items:

```
ada_local/
  core/
  data/
  gui/
  tests/
  config.py
  main.py
  requirements.txt
  train_function_gemma.py
  generate_training_data.py
  ...
```

Key choke-points (today):
- `core/llm.py` – routes every query through the FunctionGemma router, returns `(func_name, params)`.
- `gui/handlers.py` – action dispatch + context injection + Ollama `/api/chat` streaming.
- `core/function_executor.py` – central tool/action executor and manager wiring.
- `config.py` – model configuration + function schemas.
- `core/router.py` – downloads router weights from HF via `snapshot_download()`.

---

## 1) Target architecture (what we’re building)

We will *add* new modules and keep edits to existing files small and “hook-like”.

**New core pipeline:**
```
User input
  -> Router (pluggable)
  -> ToolRegistry.execute (permission-checked)
  -> ContextBuilder (RAG / web / tool results)
  -> Responder (Ollama chat model streaming)
  -> UI (GUI or Remote API)
```

**Primary upgrades being implemented:**
- RAG + citations
- Better memory
- Plugin permissions (scopes + confirmations)
- Phone/remote UI (FastAPI + WebSocket streaming)

---

## 2) Branching + upstream strategy (recommended)

- `main`: stays close to upstream (only minimal compatibility fixes)
- `dev`: your integration branch
- `feature/*`: feature branches for large changes (rag, api, permissions, memory)

Upstream sync:
- Keep `upstream` remote and regularly merge/rebase upstream main into your `main`, then merge into `dev`.

---

## 3) Repo additions (where new files go)

### 3.1) New folders you will add

```
ada_local/
  docs/
    ARCHITECTURE.md
    CONTRACTS.md
    MODELS.md
    REFACTOR_PLAN.md   <-- this file

  scripts/
    download_router_model.py
    ingest_knowledge.py

  api/
    server.py

  core/
    tools/
      __init__.py
      types.py
      registry.py
      builtin_tools.py

    security/
      __init__.py
      scopes.py
      policy.py

    routing/
      __init__.py
      base.py
      functiongemma.py
      ollama_router.py   (stub initially)

    engine/
      __init__.py
      events.py
      chat_engine.py
      context_builder.py

    rag/
      __init__.py
      ingest.py
      retrieve.py
      store.py

    citations/
      __init__.py
      format.py

    memory/
      __init__.py
      store.py
      embedder.py
      tools.py
      policy.py
```

Notes:
- We keep new work inside **new directories** so upstream merges are clean.
- We only touch upstream files at integration points (section 5).

---

## 4) Concrete commit-by-commit plan (11 commits)

Each commit includes **exact file paths**. You can implement this sequentially.

---

### Commit 1 — `docs: add architecture + contracts`
**Adds**
- `docs/ARCHITECTURE.md` (current flow + target flow)
- `docs/CONTRACTS.md` (router output contract, tool contract, event stream contract)
- `docs/REFACTOR_PLAN.md` (this file)

**No code changes.**

---

### Commit 2 — `core: add ToolRegistry (no behaviour change)`
**Adds**
- `core/tools/types.py` (ToolSpec, ToolResult)
- `core/tools/registry.py` (register/get_schema/execute)
- `core/tools/builtin_tools.py` (wrappers around existing executor functions)

**Modifies (minimal)**
- None, if you initially just wrap existing executor calls.

**Acceptance**
- A small test can call ToolRegistry.execute("set_timer", {...}) and return structured result.

---

### Commit 3 — `core: permissions scaffolding (allow-all default)`
**Adds**
- `core/security/scopes.py` (NETWORK, SMART_HOME, CALENDAR, MEMORY, FILESYSTEM, RAG)
- `core/security/policy.py` (PermissionPolicy.check)

**Modifies**
- `core/tools/registry.py` – call policy before execution

**Acceptance**
- Policy can be configured to deny NETWORK and block `web_search`.

---

### Commit 4 — `core: Router interface + FunctionGemma adapter`
**Adds**
- `core/routing/base.py` (RouterBase)
- `core/routing/functiongemma.py` (wraps existing FunctionGemmaRouter)

**Modifies**
- `core/llm.py` – route_query() uses RouterBase but defaults to FunctionGemma adapter (no UX change)

**Acceptance**
- Existing UI still routes and responds.

---

### Commit 5 — `scripts: reproducible router downloads (pinned revisions)`
**Adds**
- `scripts/download_router_model.py` (HF snapshot_download with optional `ROUTER_REVISION`)
- `docs/MODELS.md` (pinning strategy + cache locations)

**Modifies**
- None required. Existing `core/router.py` will see local files and skip re-download.

**Acceptance**
- Running the script populates `./merged_model` deterministically.

---

### Commit 6 — `memory v1: semantic store + tools (disabled by default)`
**Adds**
- `core/memory/store.py` (SQLite)
- `core/memory/embedder.py` (Ollama embeddings client)
- `core/memory/tools.py` (memory_add, memory_search)
- `core/memory/policy.py` (what gets saved, when)

**Modifies**
- `core/tools/builtin_tools.py` (register memory tools with scope MEMORY)

**Acceptance**
- Add a memory; search retrieves it.

---

### Commit 7 — `rag v1: ingest + retrieve + citation formatter`
**Adds**
- `core/rag/ingest.py` (read from `data/knowledge/`, chunk, store)
- `core/rag/retrieve.py` (embed query, cosine similarity)
- `core/rag/store.py` (SQLite tables for docs/chunks or reuse memory store)
- `core/citations/format.py` (sources block + numbered citations)

**Adds (optional helper)**
- `scripts/ingest_knowledge.py`

**Modifies**
- `core/tools/builtin_tools.py` – register `rag_search` tool (scope RAG/FILESYSTEM)

**Acceptance**
- Ingest a test doc, query returns chunks + formatted citations.

---

### Commit 8 — `engine v1: headless ChatEngine + event stream`
**Adds**
- `core/engine/events.py` (Event dataclasses)
- `core/engine/context_builder.py` (build prompt from tool results + rag chunks)
- `core/engine/chat_engine.py` (router -> tool -> responder streaming -> events)

**Modifies (medium, but contained)**
- `gui/handlers.py`: refactor ChatWorker to call ChatEngine.stream() and forward events to Qt signals.

**Acceptance**
- GUI works as before, but now via ChatEngine.

---

### Commit 9 — `api v1: FastAPI + WebSocket streaming`
**Adds**
- `api/server.py` with:
  - `GET /health`
  - `WS /ws/chat` streams ChatEngine events as JSON messages

**Acceptance**
- Connect via websocket client; receive streamed tokens/events.

---

### Commit 10 — `permissions v1: confirmations + scoped defaults`
**Modifies**
- `core/security/policy.py` – real defaults (deny NETWORK/SMART_HOME/CALENDAR unless allowed)
- `gui/` – add UI confirmation modal per scope (persist user decision)
- `api/server.py` – require explicit allow flags/headers for sensitive scopes

**Acceptance**
- web_search prompts/denies until user approves.

---

### Commit 11 — `tests + CI: lock the contracts`
**Adds**
- `tests/test_router_contract.py`
- `tests/test_permissions.py`
- `tests/test_rag_citations.py`
- `.github/workflows/tests.yml`

**Acceptance**
- CI runs pytest and protects you from upstream breakage.

---

## 5) “Integration touchpoints” (the only upstream files we deliberately touch)

These are the files to keep merges painless by limiting edits:

1) `core/llm.py`
- Replace direct import/init of FunctionGemmaRouter with a Router adapter.
- Keep fallback behaviour: if routing fails, return `("nonthinking", {"prompt": user_input})`.

2) `gui/handlers.py`
- Refactor ChatWorker to use `core/engine/chat_engine.py` instead of duplicating logic.
- Keep signals/events the same so UI doesn’t change.

3) `core/function_executor.py`
- Prefer leaving intact initially.
- In early stages, ToolRegistry can call into this executor (compat layer).
- Later you can migrate each tool into `core/tools/builtin_tools.py` and keep executor for legacy.

4) `config.py`
- Leave existing settings in place.
- Add new settings in a backward-compatible way (e.g., permissions defaults, rag paths).

5) `core/router.py`
- Leave its download logic intact.
- Optionally add “revision pin” support later, but start with the `scripts/` approach.

---

## 6) Implementation tips to keep upstream merges easy

- **Avoid refactors that move existing upstream files** (renames break merges).
- Add new code in new modules and call it from old code (thin hooks).
- Keep your “big changes” behind interfaces:
  - RouterBase
  - ToolRegistry
  - PermissionPolicy
  - ChatEngine

---

## 7) What “done” looks like (end-state checklist)

- [ ] Desktop GUI uses ChatEngine
- [ ] WebSocket API works on LAN (phone UI can be built separately)
- [ ] Tools are permission-scoped with confirmations
- [ ] RAG retrieval provides numbered citations + sources block
- [ ] Memory tools exist and can be enabled/disabled
- [ ] CI tests ensure upstream merges don’t silently break routing/tool contracts

---

### Appendix A — Suggested file naming conventions

- All new modules should have `__init__.py` so they can be imported cleanly.
- Keep business logic out of GUI layer; GUI should only translate events to UI updates.
