#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
source .venv/bin/activate

python -m pip install -U pip setuptools wheel

python - <<'PY'
from pathlib import Path
import json
import re

def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")

def write(p: Path, s: str):
    p.write_text(s, encoding="utf-8")

def replace_line_regex(path: str, pattern: str, replacement: str):
    p = Path(path)
    if not p.exists():
        print(f"[skip] {path} not found")
        return
    txt = read(p)
    new = re.sub(pattern, replacement, txt, flags=re.MULTILINE)
    if new != txt:
        write(p, new)
        print(f"[ok] patched {path}")
    else:
        print(f"[ok] no change needed {path}")

def ensure_dep_requirements(req_path: str):
    p = Path(req_path)
    if not p.exists():
        print(f"[skip] {req_path} not found")
        return
    lines = read(p).splitlines()
    out = []
    changed = False
    for line in lines:
        # Replace duckduckgo-search with ddgs
        if re.match(r"^\s*duckduckgo-search\b", line):
            out.append("ddgs>=4.0.0")
            changed = True
        else:
            out.append(line)
    if "ddgs>=4.0.0" not in "\n".join(out):
        out.append("ddgs>=4.0.0")
        changed = True
    if changed:
        write(p, "\n".join(out) + "\n")
        print(f"[ok] updated dependency in {req_path}")
    else:
        print(f"[ok] dependency already fine in {req_path}")

# 1) Requirements: move from duckduckgo-search -> ddgs
ensure_dep_requirements("requirements.txt")
ensure_dep_requirements("requirements.refactor.txt")

# 2) Code: swap imports duckduckgo_search -> ddgs (same DDGS class name)
replace_line_regex("core/news.py", r"from\s+duckduckgo_search\s+import\s+DDGS", "from ddgs import DDGS")
replace_line_regex("core/function_executor.py", r"from\s+duckduckgo_search\s+import\s+DDGS", "from ddgs import DDGS")

# 3) Weather: make it read ~/.pocket_ai/settings.json instead of hardcoding New York/Fahrenheit
weather_path = Path("core/weather.py")
if weather_path.exists():
    txt = read(weather_path)

    # If it's already settings-driven, don't rewrite.
    if "get_settings" not in txt:
        rewritten = """import requests
from datetime import datetime
from core.settings_store import get_settings

class WeatherManager:
    def __init__(self):
        # Read location/unit from settings (falls back to Adelaide + Celsius)
        s = get_settings() or {}
        w = s.get("weather", {}) if isinstance(s, dict) else {}
        self.city = w.get("city", "Adelaide, SA")
        self.lat = float(w.get("latitude", -34.9285))
        self.lon = float(w.get("longitude", 138.6007))
        self.unit = w.get("unit", "celsius")  # "celsius" or "fahrenheit"
        self.url = "https://api.open-meteo.com/v1/forecast"

    def get_weather(self):
        try:
            params = {
                "latitude": self.lat,
                "longitude": self.lon,
                "current_weather": True,
                "temperature_unit": self.unit,
                "timezone": "auto"
            }
            response = requests.get(self.url, params=params, timeout=10)
            data = response.json()

            if "current_weather" in data:
                current = data["current_weather"]
                temp = current.get("temperature")
                wind = current.get("windspeed")
                code = current.get("weathercode")

                unit_sym = "°C" if self.unit == "celsius" else "°F"
                return f"{self.city}: {temp}{unit_sym}, Wind {wind} km/h (code {code})"
            return "Weather data unavailable."
        except Exception as e:
            return f"Weather error: {e}"
"""
        write(weather_path, rewritten)
        print("[ok] rewrote core/weather.py to be settings-driven (Adelaide/Celsius default)")
    else:
        print("[ok] core/weather.py already settings-driven")
else:
    print("[skip] core/weather.py not found")

# 4) Make routing more reliable for web/news/weather by adding keyword overrides to core/llm.py
llm_path = Path("core/llm.py")
if llm_path.exists():
    rewritten_llm = '''"""
LLM interaction and routing (with small keyword overrides to make tools reliable).
"""
import requests
import threading

from config import (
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
        try:
            print(f"{GRAY}[System] Loading responder model ({RESPONDER_MODEL})...{RESET}")
            r = http_session.post(
                f"{OLLAMA_URL}/generate",
                json={
                    "model": RESPONDER_MODEL,
                    "prompt": "hi",
                    "stream": False,
                    "keep_alive": "30m",
                    "options": {"num_predict": 1},
                },
                timeout=120,
            )
            if r.status_code == 200:
                print(f"{GRAY}[System] Responder model loaded successfully.{RESET}")
            else:
                print(f"{GRAY}[System] Responder model load returned status {r.status_code}{RESET}")
        except Exception as e:
            print(f"{GRAY}[System] Failed to preload responder: {e}{RESET}")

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
'''
    write(llm_path, rewritten_llm)
    print("[ok] rewrote core/llm.py with keyword overrides for reliable tools")
else:
    print("[skip] core/llm.py not found")

# 5) Make Settings defaults Adelaide/Celsius (so fresh installs behave)
settings_store = Path("core/settings_store.py")
if settings_store.exists():
    txt = read(settings_store)
    txt2 = txt
    txt2 = txt2.replace('"city": "New York, NY"', '"city": "Adelaide, SA"')
    txt2 = txt2.replace('"latitude": 40.7128', '"latitude": -34.9285')
    txt2 = txt2.replace('"longitude": -74.0060', '"longitude": 138.6007')
    if txt2 != txt:
        write(settings_store, txt2)
        print("[ok] updated core/settings_store.py defaults to Adelaide")
    else:
        print("[ok] core/settings_store.py defaults already updated/unchanged")
else:
    print("[skip] core/settings_store.py not found")

PY

# Now install deps with updated requirements
python -m pip install -U -r requirements.txt

echo
echo "[done] Patch + installs complete."
echo "Next: set your chat model in ~/.pocket_ai/settings.json (step 4 below), then start ADA."
