from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, Optional

from .scopes import Scope

@dataclass
class PermissionPolicy:
    """Simple permission policy.

    Default is allow-all to avoid breaking upstream behaviour. Later you can:
    - load defaults from settings.json
    - require UI confirmation per scope
    """

    allow: Dict[Scope, bool] = field(default_factory=lambda: {s: True for s in Scope})

    def is_allowed(self, scope: Scope) -> bool:
        return bool(self.allow.get(scope, False))

    def check(self, tool_name: str, scope: Optional[Scope], params: Dict[str, Any]) -> None:
        if scope is None:
            return
        if not self.is_allowed(scope):
            raise PermissionError(f"Tool '{tool_name}' blocked by policy (scope={scope.value}).")
