from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from core.security.scopes import Scope

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters_schema: Dict[str, Any]
    scope: Optional[Scope]
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
