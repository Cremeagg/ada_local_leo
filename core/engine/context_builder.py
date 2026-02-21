from __future__ import annotations
from typing import Any, Dict, List

def build_context_message(tool_name: str, tool_result: Dict[str, Any], user_text: str) -> str:
    if tool_name == "web_search" and tool_result.get("success") and tool_result.get("data"):
        data = tool_result["data"]
        query = data.get("query", "")
        results = data.get("results", [])
        if results:
            msg = [f"SEARCH RESULTS for '{query}':\n"]
            for i, r in enumerate(results, 1):
                msg.append(f"{i}. {r.get('title','')}\n {r.get('body','')}\n URL: {r.get('url','')}\n")
            msg.append("Use the above search results to answer the user's question. Include relevant URLs in markdown.")
            return "\n".join(msg)

    status = "succeeded" if tool_result.get("success") else "failed"
    return f"ACTION RESULT: {tool_name} {status}. {tool_result.get('message','')}"

def build_messages(system_prompt: str, history: List[Dict[str, str]], user_text: str, context: str | None = None) -> List[Dict[str, str]]:
    messages = []
    if system_prompt:
        messages.append({"role":"system","content":system_prompt})
    messages.extend(history)
    if context:
        messages.append({"role":"user","content": f"{context}\n\nUser asked: {user_text}\n\nRespond naturally and concisely."})
    else:
        messages.append({"role":"user","content": user_text})
    return messages
