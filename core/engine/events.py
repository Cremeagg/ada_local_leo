from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Literal

EventType = Literal["status","tool_call","tool_result","content","thinking","sources","error","done"]

@dataclass
class Event:
    type: EventType
    data: Dict[str, Any]
