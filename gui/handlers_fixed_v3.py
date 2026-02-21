from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, Iterable, Optional, Set, Tuple

from PySide6.QtCore import QObject, Signal

from config import MAX_HISTORY, OLLAMA_URL, RESPONDER_MODEL
from core.function_executor import executor as function_executor
from core.history import history_manager
from core.llm import http_session, route_query, should_bypass_router
from core.model_manager import ensure_exclusive_qwen
from core.model_persistence import ensure_qwen_loaded, mark_qwen_used
from core.ollama_url import ollama_api_base
from core.settings_store import settings as app_settings
from core.tts import SentenceBuffer, tts

# Functions that are actions (not passthrough)
ACTION_FUNCTIONS = {
    "control_light",
    "set_timer",
    "set_alarm",
    "create_calendar_event",
    "add_task",
    "web_search",
}

# DEBUG: Set to True to test streaming without TTS blocking
DEBUG_SKIP_TTS = False

# Cache /api/tags to avoid hammering Ollama
_MODEL_CACHE_TTL_S = 30.0
_model_cache_ts: float = 0.0
_model_cache_names: Set[str] = set()
_warned_missing_models: Set[str] = set()


def _get_available_models(api_base: str) -> Set[str]:
    """Return locally available model names via GET {api_base}/tags.

    Ollama serves its API under http://localhost:11434/api by default.
    """
    global _model_cache_ts, _model_cache_names

    now = time.time()
    if _model_cache_names and (now - _model_cache_ts) < _MODEL_CACHE_TTL_S:
        return _model_cache_names

    try:
        r = http_session.get(f"{api_base}/tags", timeout=5)
        if r.status_code == 200:
            data = r.json() or {}
            models = data.get("models", []) or []
            names = {m.get("name") for m in models if isinstance(m, dict) and m.get("name")}
            _model_cache_names = set(names)
            _model_cache_ts = now
            return _model_cache_names
    except Exception:
        # keep previous cache if any
        pass

    return _model_cache_names


def _pick_chat_model(api_base: str, desired: Optional[str]) -> str:
    """Pick a safe chat model.

    If desired isn't installed locally, fall back to RESPONDER_MODEL.

    Note: Ollama returns HTTP 404 when the model doesn't exist locally.
    """
    desired_str = (desired or "").strip() or RESPONDER_MODEL
    available = _get_available_models(api_base)

    # If we can see local models, enforce membership.
    if available and desired_str not in available:
        if os.getenv("ADA_DEBUG") == "1":
            print(
                f"[Ollama][WARN] model {desired_str!r} not found in /tags; "
                f"falling back to {RESPONDER_MODEL!r}"
            )
        return RESPONDER_MODEL

    return desired_str


def _iter_ollama_ndjson_lines(r) -> Iterable[str]:
    """Yield non-empty decoded lines from a streaming Ollama response."""
    for raw in r.iter_lines(decode_unicode=True):
        if not raw:
            continue
        if isinstance(raw, bytes):
            try:
                yield raw.decode("utf-8", errors="ignore")
            except Exception:
                continue
        else:
            yield str(raw)


class ChatWorker(QObject):
    """Background worker for LLM processing with Qt signals."""

    # Signals for thread-safe UI updates
    thought_chunk = Signal(str)
    response_chunk = Signal(str)
    think_start = Signal(bool)  # Pass whether thinking is enabled
    think_end = Signal()
    simple_response = Signal(str)
    error = Signal(str)
    status = Signal(str)
    done = Signal()
    ui_update = Signal()
    toast = Signal(str, bool)  # message, success
    set_timer_signal = Signal(int, str)  # seconds, label
    reload_alarms = Signal()  # trigger alarm list reload
    reload_calendar = Signal()  # trigger calendar refresh
    search_start = Signal(str)  # query
    search_end = Signal()

    def __init__(
        self,
        user_text: str,
        messages: list,
        is_tts_enabled: bool,
        current_session_id: str,
        stop_event,
    ):
        super().__init__()
        self.user_text = user_text
        self.messages = messages
        self.is_tts_enabled = is_tts_enabled
        self.current_session_id = current_session_id
        self.stop_event = stop_event
        self.full_response = ""

    def process(self):
        """Background processing method."""
        try:
            if should_bypass_router(self.user_text):
                func_name = "nonthinking"
                params = {"prompt": self.user_text}
            else:
                self.status.emit("Routing...")
                func_name, params = route_query(self.user_text)

            # Handle action functions
            if func_name in ACTION_FUNCTIONS:
                self.status.emit(f"Executing {func_name}...")

                # Emit search start for web_search
                if func_name == "web_search":
                    query = params.get("query", "")
                    self.search_start.emit(query)

                result = function_executor.execute(func_name, params)

                # Emit search end for web_search
                if func_name == "web_search":
                    self.search_end.emit()

                # Emit toast notification
                self.toast.emit(result.get("message", ""), bool(result.get("success")))

                # Emit GUI update signals for specific actions
                if func_name == "set_timer" and result.get("success"):
                    seconds = result.get("data", {}).get("seconds", 0)
                    label = result.get("data", {}).get("label", "Timer")
                    self.set_timer_signal.emit(int(seconds), str(label))
                elif func_name == "set_alarm" and result.get("success"):
                    self.reload_alarms.emit()
                elif func_name == "create_calendar_event" and result.get("success"):
                    self.reload_calendar.emit()

                # Enable thinking for web_search
                enable_thinking = func_name == "web_search"

                # Generate response with context
                self._generate_response_with_context(func_name, result, enable_thinking)

            # Handle get_system_info (context query)
            elif func_name == "get_system_info":
                self.status.emit("Gathering system info...")
                result = function_executor.execute(func_name, params)
                self._generate_response_with_context(func_name, result, enable_thinking=True)

            # Handle thinking/nonthinking (direct passthrough)
            elif func_name in ("thinking", "nonthinking"):
                enable_thinking = func_name == "thinking"
                self._stream_response(enable_thinking)

            # Unknown function - treat as nonthinking
            else:
                self._stream_response(False)

        except Exception as e:
            self.error.emit(str(e))

        finally:
            self.done.emit()

    def _generate_response_with_context(self, func_name: str, result: dict, enable_thinking: bool = False):
        """Generate a response with function result as context."""
        status = "succeeded" if result.get("success") else "failed"

        # Special handling for web_search to include full results
        if func_name == "web_search" and result.get("success") and result.get("data"):
            search_data = result.get("data", {})
            query = search_data.get("query", "")
            results = search_data.get("results", [])

            if results:
                context_msg = f"SEARCH RESULTS for '{query}':\n\n"
                for i, r in enumerate(results, 1):
                    title = r.get("title", "")
                    body = r.get("body", "")
                    url = r.get("url", "")
                    context_msg += f"{i}. {title}\n"
                    context_msg += f"   {body}\n"
                    context_msg += f"   URL: {url}\n\n"
                context_msg += (
                    "Use the above search results to answer the user's question. "
                    "Include relevant URLs in your response using markdown link format [text](url)."
                )
            else:
                context_msg = f"ACTION RESULT: {func_name} {status}. {result.get('message', '')}"
        else:
            context_msg = f"ACTION RESULT: {func_name} {status}. {result.get('message', '')}"

        # Prepare messages with context
        max_hist = app_settings.get("general.max_history", MAX_HISTORY)
        if len(self.messages) > max_hist:
            self.messages = [self.messages[0]] + self.messages[-(max_hist - 1) :]

        context_prompt = (
            f"{context_msg}\n\nUser asked: {self.user_text}\n\n"
            "Respond naturally and concisely."
        )
        self.messages.append({"role": "user", "content": context_prompt})

        self.ui_update.emit()
        self.status.emit("Generating response...")

        self._stream_messages(self.messages, enable_thinking)

    def _stream_response(self, enable_thinking: bool):
        """Stream a direct response (for thinking/nonthinking)."""
        max_hist = app_settings.get("general.max_history", MAX_HISTORY)
        if len(self.messages) > max_hist:
            self.messages = [self.messages[0]] + self.messages[-(max_hist - 1) :]

        self.messages.append({"role": "user", "content": self.user_text})

        self.ui_update.emit()
        self.status.emit("Generating...")

        self._stream_messages(self.messages, enable_thinking)

    def _stream_messages(self, messages: list, enable_thinking: bool):
        """Core streaming method for Ollama chat."""
        ollama_url = app_settings.get("ollama_url", OLLAMA_URL)
        api_base = ollama_api_base(ollama_url)

        # Pick model from settings, but ensure it's actually available.
        desired = os.getenv("ADA_FORCE_MODEL") or app_settings.get("models.chat", RESPONDER_MODEL)
        model = _pick_chat_model(api_base, desired)

        # One-time user-visible warning if their configured model is missing.
        if model != (desired or "").strip() and (desired or "").strip():
            if desired not in _warned_missing_models:
                _warned_missing_models.add(desired)
                self.toast.emit(
                    f"Model '{desired}' not found locally. Using '{model}' instead.",
                    False,
                )

        # Keep current behaviour (Qwen persistence) but align with chosen model
        ensure_qwen_loaded()
        mark_qwen_used()
        ensure_exclusive_qwen(model)

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": True,
            "think": enable_thinking,
            "keep_alive": "5m",
        }

        sentence_buffer = SentenceBuffer()
        self.full_response = ""
        self.think_start.emit(enable_thinking)

        url = f"{api_base}/chat"
        if os.getenv("ADA_DEBUG") == "1":
            print(f"[Ollama][DEBUG] POST {url}")
            print(f"[Ollama][DEBUG] model={model!r}")

        with http_session.post(url, json=payload, stream=True, timeout=600) as r:
            if os.getenv("ADA_DEBUG") == "1":
                print(f"[Ollama][DEBUG] status={r.status_code} content-type={r.headers.get('content-type')}")
                if r.status_code != 200:
                    try:
                        print(f"[Ollama][DEBUG] error_body={r.text[:500]!r}")
                    except Exception:
                        pass

            r.raise_for_status()

            for line in _iter_ollama_ndjson_lines(r):
                if self.stop_event.is_set():
                    break

                try:
                    chunk = json.loads(line)
                except Exception:
                    continue

                # Ollama may stream an error object
                if isinstance(chunk, dict) and chunk.get("error"):
                    self.error.emit(str(chunk.get("error")))
                    break

                msg = chunk.get("message", {}) if isinstance(chunk, dict) else {}

                # thinking chunks
                thinking = msg.get("thinking")
                if thinking:
                    self.thought_chunk.emit(str(thinking))

                content = msg.get("content")
                if content:
                    content_str = str(content)
                    self.full_response += content_str
                    self.response_chunk.emit(content_str)

                    if self.is_tts_enabled and not DEBUG_SKIP_TTS:
                        for s in sentence_buffer.add(content_str):
                            tts.queue_sentence(s)

                if isinstance(chunk, dict) and chunk.get("done"):
                    break

        self.think_end.emit()

        if self.is_tts_enabled and not DEBUG_SKIP_TTS and not self.stop_event.is_set():
            rem = sentence_buffer.flush()
            if rem:
                tts.queue_sentence(rem)

        self.messages.append({"role": "assistant", "content": self.full_response})

        if self.current_session_id:
            history_manager.add_message(self.current_session_id, "assistant", self.full_response)
