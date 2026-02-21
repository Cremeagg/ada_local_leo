"""
core.accuracy

A minimal "accuracy layer" helpers:
- should_verify: gate verification to cases where it helps (RAG/web/thinking)
- verify_prompt/refine_prompt: deterministic prompt templates
- extract_json_object: parse JSON report out of model text
"""

from __future__ import annotations

import json
from typing import Any, Optional


def extract_json_object(text: str) -> Optional[dict[str, Any]]:
    """Best-effort extraction of a JSON object from a response."""
    if not text:
        return None
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    candidate = text[start : end + 1]
    try:
        return json.loads(candidate)
    except Exception:
        return None


def should_verify(*, used_rag: bool, used_web: bool, enable_thinking: bool) -> bool:
    # Conservative: verify only when external retrieval is involved (or thinking explicitly enabled).
    return bool(used_rag or used_web or enable_thinking)


def verify_prompt(context: str, user_question: str, draft_answer: str) -> str:
    return (
        "You are a strict fact-checker for an assistant.\n"
        "You are given: (1) retrieval context, (2) the user's question, (3) a draft answer.\n\n"
        "Task: identify any claims in the draft answer that are not supported by the retrieval context.\n"
        "If citations/links are present, check they actually support the relevant claim.\n\n"
        "Return ONLY valid JSON with this schema:\n"
        "{\n"
        '  "supported": true/false,\n'
        '  "issues": ["..."],\n'
        '  "missing": ["..."],\n'
        '  "recommended_edits": ["..."],\n'
        '  "should_refine": true/false\n'
        "}\n\n"
        "RETRIEVAL CONTEXT:\n"
        f"{context}\n\n"
        "USER QUESTION:\n"
        f"{user_question}\n\n"
        "DRAFT ANSWER:\n"
        f"{draft_answer}\n"
    )


def refine_prompt(context: str, user_question: str, draft_answer: str, report_json: dict[str, Any]) -> str:
    return (
        "You are improving an assistant answer for accuracy.\n"
        "Use ONLY the retrieval context for factual claims. If the context doesn't support a claim, remove it or label it as uncertain.\n"
        "If there are URLs or chunk IDs in the context, cite them inline.\n\n"
        "Here is a verification report in JSON:\n"
        f"{json.dumps(report_json, ensure_ascii=False)}\n\n"
        "RETRIEVAL CONTEXT:\n"
        f"{context}\n\n"
        "USER QUESTION:\n"
        f"{user_question}\n\n"
        "DRAFT ANSWER:\n"
        f"{draft_answer}\n\n"
        "Now write the revised final answer:"
    )
