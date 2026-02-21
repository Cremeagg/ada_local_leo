from __future__ import annotations
from typing import Dict, Any, Optional

from core.security.policy import PermissionPolicy
from .types import ToolSpec

class ToolRegistry:
    def __init__(self, policy: Optional[PermissionPolicy] = None):
        self._tools: Dict[str, ToolSpec] = {}
        self._policy = policy or PermissionPolicy()

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def has(self, name: str) -> bool:
        return name in self._tools

    def get_schema(self) -> list[dict]:
        out = []
        for t in self._tools.values():
            out.append({
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters_schema,
                }
            })
        return out

    def execute(self, name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if name not in self._tools:
            return {"success": False, "message": f"Unknown tool: {name}", "data": None}
        tool = self._tools[name]
        self._policy.check(tool.name, tool.scope, params)
        return tool.handler(params)
