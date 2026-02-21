"""Compatibility wrappers around the upstream FunctionExecutor.

This lets you start using ToolRegistry immediately while keeping upstream behaviour stable.
"""

from __future__ import annotations
from typing import Dict, Any

from core.tools.registry import ToolRegistry
from core.tools.types import ToolSpec
from core.security.scopes import Scope

def build_default_registry() -> ToolRegistry:
    from core.function_executor import executor as function_executor  # upstream singleton

    reg = ToolRegistry()

    def wrap(name: str):
        def _handler(params: Dict[str, Any]) -> Dict[str, Any]:
            return function_executor.execute(name, params)
        return _handler

    reg.register(ToolSpec(
        name="web_search",
        description="Searches the web for information",
        parameters_schema={"type":"object","properties":{"query":{"type":"string"}}, "required":["query"]},
        scope=Scope.NETWORK,
        handler=wrap("web_search"),
    ))

    reg.register(ToolSpec(
        name="control_light",
        description="Control smart lights (Kasa) - on/off/dim/color",
        parameters_schema={"type":"object","properties":{"action":{"type":"string"},"device_name":{"type":"string"}}, "required":["action"]},
        scope=Scope.SMART_HOME,
        handler=wrap("control_light"),
    ))

    reg.register(ToolSpec(
        name="set_timer",
        description="Set a countdown timer",
        parameters_schema={"type":"object","properties":{"duration":{"type":"string"},"label":{"type":"string"}}, "required":["duration"]},
        scope=None,
        handler=wrap("set_timer"),
    ))

    reg.register(ToolSpec(
        name="set_alarm",
        description="Set an alarm",
        parameters_schema={"type":"object","properties":{"time":{"type":"string"},"label":{"type":"string"}}, "required":["time"]},
        scope=None,
        handler=wrap("set_alarm"),
    ))

    reg.register(ToolSpec(
        name="create_calendar_event",
        description="Create a calendar event",
        parameters_schema={"type":"object","properties":{"title":{"type":"string"},"date":{"type":"string"},"time":{"type":"string"}}, "required":["title","date"]},
        scope=Scope.CALENDAR,
        handler=wrap("create_calendar_event"),
    ))

    reg.register(ToolSpec(
        name="add_task",
        description="Add a task",
        parameters_schema={"type":"object","properties":{"text":{"type":"string"}}, "required":["text"]},
        scope=None,
        handler=wrap("add_task"),
    ))

    reg.register(ToolSpec(
        name="get_system_info",
        description="Return current system snapshot (timers, alarms, calendar, tasks, devices, weather, news)",
        parameters_schema={"type":"object","properties":{}},
        scope=None,
        handler=wrap("get_system_info"),
    ))

    reg.register(ToolSpec(
        name="thinking",
        description="Complex reasoning passthrough",
        parameters_schema={"type":"object","properties":{"prompt":{"type":"string"}}, "required":["prompt"]},
        scope=None,
        handler=lambda p: {"success": True, "message": "passthrough", "data": p},
    ))
    reg.register(ToolSpec(
        name="nonthinking",
        description="Simple passthrough",
        parameters_schema={"type":"object","properties":{"prompt":{"type":"string"}}, "required":["prompt"]},
        scope=None,
        handler=lambda p: {"success": True, "message": "passthrough", "data": p},
    ))

    return reg
