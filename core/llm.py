"""
LLM interaction and routing (with small keyword overrides to make tools reliable).
"""
import threading
import logging
import requests

log = logging.getLogger(__name__)

def ollama_chat(
    base_url: str,
    model: str,
    messages: list[dict],
    stream: bool = False,
    keep_alive: str | None = None,
    timeout: int = 120,
):
    """
    Ollama chat wrapper.
    Ollama requires POST /api/chat (base_url is usually http://localhost:11434/api).
    """
    url = base_url.rstrip("/") + "/chat"
    payload = {"model": model, "messages": messages, "stream": stream}
    if keep_alive is not None:
        payload["keep_alive"] = keep_alive

    log.debug("[Ollama] POST %s payload_keys=%s", url, list(payload.keys()))

    r = requests.post(url, json=payload, timeout=timeout)

    if not r.ok:
        # Include response text to expose Ollama errors
        text = (r.text or "")[:800]
        log.error("[Ollama] POST %s -> %s: %s", url, r.status_code, text)

        if r.status_code == 404:
            raise RuntimeError(
                f"Ollama returned 404 for {url}. "
                f"This endpoint requires POST; verify your code isn't using GET. "
                f"Also verify the model exists: {model}."
            )

        raise RuntimeError(f"Ollama error {r.status_code}: {text}")

    return r.json()

from config import (
    MODEL_REGISTRY,
    RESPONDER_MODEL,
    OLLAMA_URL,
    LOCAL_ROUTER_PATH,
    GRAY,
    RESET,
)

http_session = requests.Session()
router = None

def is_router_loaded():
    return router is not None

def should_bypass_router(text: str) -> bool:
    # Kept for compatibility; we route almost everything.
    return False

def _keyword_override(user_input: str):
    t = (user_input or "").strip().lower()

    # Weather/news/system info -> get_system_info
    if any(k in t for k in ["weather", "forecast", "temperature", "rain", "wind", "humidity", "uv index"]):
        return "get_system_info", {}
    if any(k in t for k in ["news", "headlines", "breaking", "latest news"]):
        return "get_system_info", {}
    if any(k in t for k in ["system info", "status", "cpu", "gpu", "ram", "vram", "what's running"]):
        return "get_system_info", {}

    # Direct web-search phrasing -> web_search
    if t.startswith(("search ", "google ", "look up ", "lookup ", "find ")):
        q = user_input.split(" ", 1)[1] if " " in user_input else user_input
        return "web_search", {"query": q.strip()}

    return None

def route_query(user_input):
    """
    Route user query using local FunctionGemmaRouter.
    Lazy loads the router on first use.
    """
    global router

    override = _keyword_override(user_input)
    if override:
        return override

    if not router:
        try:
            from core.router import FunctionGemmaRouter
            router = FunctionGemmaRouter(model_path=LOCAL_ROUTER_PATH, compile_model=False)
        except Exception as e:
            print(f"{GRAY}[Router Init Error: {e}]{RESET}")
            return "nonthinking", {"prompt": user_input}

    try:
        (func_name, params), _elapsed = router.route_with_timing(user_input)
        return func_name, params
    except Exception as e:
        print(f"{GRAY}[Router Error: {e}]{RESET}")
        return "nonthinking", {"prompt": user_input}

def execute_function(name, params):
    # Legacy stub (GUI uses core/function_executor.py); kept for CLI compatibility.
    if name == "web_search":
        q = (params or {}).get("query", "")
        return f"Searching the web for: {q}"
    return f"Function '{name}' routed."

def preload_models():
    """
    Client-side preload to ensure models are in memory before user interaction.
    Parallelized.
    """
    from core.router import FunctionGemmaRouter
    from core.tts import tts
    global router

    print(f"{GRAY}[System] Preloading models...{RESET}")
    threads = []

    def load_router():
        global router
        try:
            router = FunctionGemmaRouter(model_path=LOCAL_ROUTER_PATH, compile_model=False)
        except Exception as e:
            print(f"{GRAY}[Router] Failed to load local model: {e}{RESET}")

def load_responder():
    """
    Preload all responder models listed in MODEL_REGISTRY so switching profiles later
    doesn't incur a large initial delay. Only the "ollama" provider is handled here.
    """
    for profile, cfg in MODEL_REGISTRY.items():
        if cfg.get("provider") != "ollama":
            continue

        model_name = cfg.get("model")
        try:
            print(f"{GRAY}[System] Loading responder model ({model_name}) for profile '{profile}'...{RESET}")
            r = http_session.post(
                f"{OLLAMA_URL}/generate",
                json={
                    "model": model_name,
                    "prompt": "hi",
                    "stream": False,
                    "keep_alive": "30m",
                    "options": {"num_predict": 1},
                },
                timeout=120,
            )
            if r.status_code == 200:
                print(f"{GRAY}[System] Responder model '{model_name}' loaded successfully.{RESET}")
            else:
                print(f"{GRAY}[System] Responder model '{model_name}' load returned status {r.status_code}{RESET}")
        except Exception as e:
            print(f"{GRAY}[System] Failed to preload responder '{model_name}': {e}{RESET}")

    def load_voice():
        print(f"{GRAY}[System] Loading voice model...{RESET}")
        tts.initialize()

    threads.append(threading.Thread(target=load_router))
    threads.append(threading.Thread(target=load_responder))
    threads.append(threading.Thread(target=load_voice))

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    print(f"{GRAY}[System] Models warm and ready.{RESET}")
