# Contracts

These are the stable interfaces we aim to protect with tests.

## Router contract

Input: user text (str)

Output: (tool_name: str, params: dict)

Rules:
- tool_name must be one of registered tools OR a passthrough ("thinking"/"nonthinking")
- params must be JSON-serialisable

Optional:
- route_with_timing() returns ((tool_name, params), elapsed_seconds)

## Tool contract

Tool execution returns:
{
  "success": bool,
  "message": str,
  "data": object | null
}

## Event stream contract (Engine -> UI/API)

Events are JSON objects with fields:
- type: "status" | "tool_call" | "tool_result" | "content" | "thinking" | "sources" | "error" | "done"
- data: object
