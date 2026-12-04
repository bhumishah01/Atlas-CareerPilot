import inspect
import time
from dataclasses import dataclass, field
from typing import Any

import tools_stub


TOOL_NAMES = [
    "check_eligibility",
    "check_drive_status",
    "check_application_status",
    "register_for_drive",
    "withdraw_from_drive",
    "raise_ticket",
    "get_ticket_status",
]
ACTION_TOOLS = {"register_for_drive", "withdraw_from_drive", "raise_ticket"}


@dataclass
class ToolContext:
    query: str
    calls: list[dict[str, Any]] = field(default_factory=list)
    action_cache: dict[tuple[str, tuple[tuple[str, str], ...]], dict] = field(default_factory=dict)
    # Internal audit trail. It is deliberately not added to the examiner's
    # required output JSON, but makes every decision and blocked action
    # inspectable during development and the viva.
    trace: list[dict[str, Any]] = field(default_factory=list)

    def record(self, event: str, **details: Any) -> None:
        self.trace.append({"event": event, "timestamp": time.time(), **details})


def _schema_for(name: str) -> dict | None:
    fn = getattr(tools_stub, name, None)
    if not callable(fn):
        return None
    params = inspect.signature(fn).parameters
    properties = {key: {"type": "string"} for key in params}
    required = [key for key, value in params.items() if value.default is inspect.Parameter.empty]
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": f"Use {name} for the Atlas placement backend. Do not use it for unrelated questions.",
            "parameters": {"type": "object", "properties": properties, "required": required, "additionalProperties": False},
        },
    }


def schemas() -> list[dict]:
    return [schema for name in TOOL_NAMES if (schema := _schema_for(name))]


def _id_in_query(value: str, query: str) -> bool:
    compact_value = "".join(str(value).lower().split())
    compact_query = "".join(str(query).lower().split())
    return bool(compact_value) and compact_value in compact_query


def safe_call(name: str, args: dict, ctx: ToolContext) -> dict:
    ctx.record("tool_attempt", name=name, args=args or {})
    fn = getattr(tools_stub, name, None)
    if not callable(fn):
        result = {"error": f"Tool {name} is not available."}
        ctx.record("tool_blocked", name=name, reason=result["error"])
        return result
    signature = inspect.signature(fn)
    clean = {}
    for key, parameter in signature.parameters.items():
        if key in args and args[key] is not None:
            clean[key] = str(args[key]).strip()
    for required, parameter in signature.parameters.items():
        if parameter.default is inspect.Parameter.empty and not clean.get(required):
            result = {"error": f"Missing required argument: {required}."}
            ctx.record("tool_blocked", name=name, reason=result["error"])
            return result
    for key in ["student_id", "ticket_id"]:
        if key in clean and not _id_in_query(clean[key], ctx.query):
            result = {"error": f"{key} was not given by the user. Ask the user for it."}
            ctx.record("tool_blocked", name=name, reason=result["error"])
            return result
    cache_key = (name, tuple(sorted(clean.items())))
    if name in ACTION_TOOLS and cache_key in ctx.action_cache:
        result = ctx.action_cache[cache_key]
        ctx.record("action_cache_hit", name=name, args=clean, result=result)
        return result
    try:
        output = fn(**clean)
    except Exception as exc:
        output = {"error": f"Tool error: {type(exc).__name__}: {exc}"}
    ctx.calls.append({"name": name, "args": clean, "result": output})
    ctx.record("tool_result", name=name, args=clean, result=output, success="error" not in output and output.get("success", True) is not False)
    if name in ACTION_TOOLS:
        ctx.action_cache[cache_key] = output
    return output
