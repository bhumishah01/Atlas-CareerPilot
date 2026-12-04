import json
import re
import time
from pathlib import Path

from llm import LLMUnavailable, chat
from prompts import FINAL_ANSWER_SCHEMA, build_system_prompt, load_docs
from tools import ACTION_TOOLS, ToolContext, safe_call, schemas


def _clean_text(value) -> str:
    if not isinstance(value, str):
        return ""
    value = re.sub(r"^```(?:json)?\s*|\s*```$", "", value.strip(), flags=re.I)
    return value.strip()


def _source(final: dict, docs: dict, ctx: ToolContext) -> str:
    used_docs = []
    for name in final.get("used_docs", []):
        name = Path(str(name)).name
        if name in docs and name not in used_docs:
            used_docs.append(name)
    actual_successful = {c["name"] for c in ctx.calls if "error" not in c["result"]}
    declared_tools = [name for name in final.get("used_tools", []) if name in actual_successful]
    used_tools = []
    for name in declared_tools:
        if name not in used_tools:
            used_tools.append(name)
    if not used_tools:
        for call in ctx.calls:
            if "error" not in call["result"] and call["name"] not in used_tools:
                used_tools.append(call["name"])
    if final.get("needs_clarification") or final.get("no_answer"):
        return "none"
    parts = [*(f"document: {name}" for name in used_docs), *(f"tool: {name}" for name in used_tools)]
    return " + ".join(parts) if parts else "none"


def _validated_final(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("final_answer arguments must be an object")
    answer = _clean_text(raw.get("answer"))
    reasoning = _clean_text(raw.get("reasoning"))
    used_docs = raw.get("used_docs", [])
    used_tools = raw.get("used_tools", [])
    if not answer or not reasoning:
        raise ValueError("final_answer requires non-empty answer and reasoning")
    if not isinstance(used_docs, list) or not isinstance(used_tools, list):
        raise ValueError("used_docs and used_tools must be lists")
    if not isinstance(raw.get("needs_clarification"), bool) or not isinstance(raw.get("no_answer"), bool):
        raise ValueError("needs_clarification and no_answer must be booleans")
    return {
        "answer": answer,
        "used_docs": [str(item) for item in used_docs],
        "used_tools": [str(item) for item in used_tools],
        "reasoning": reasoning,
        "needs_clarification": raw["needs_clarification"],
        "no_answer": raw["no_answer"],
    }


def _fallback(query: str, exc: Exception) -> dict:
    return {
        "query": query,
        "answer": "I could not complete this request reliably. Please contact the Placement Cell.",
        "source": "none",
        "confidence_or_reasoning": f"LLM unavailable or failed safely: {exc}",
    }


def _emit_trace(sink: list[dict] | None, query: str, ctx: ToolContext, started: float, llm_calls: int) -> None:
    if sink is not None:
        sink.append({"query": str(query), "steps": ctx.trace, "latency_ms": round((time.perf_counter() - started) * 1000), "llm_calls": llm_calls})


def answer_query(query: str, root: Path | None = None, trace_sink: list[dict] | None = None) -> dict:
    root = root or Path(__file__).resolve().parent
    started = time.perf_counter()
    docs = load_docs(root)
    ctx = ToolContext(query=str(query))
    system = build_system_prompt(docs)
    messages = [{"role": "user", "content": str(query)}]
    tool_defs = schemas() + [FINAL_ANSWER_SCHEMA]
    llm_calls = 0
    try:
        for step in range(8):
            llm_calls += 1
            response = chat(system, messages, tool_defs)
            calls = response["tool_calls"]
            if not calls:
                messages.append({"role": "assistant", "content": response["text"]})
                messages.append({"role": "user", "content": "You must call final_answer with the required schema. Do not answer in plain text."})
                continue
            # Preserve a multi-call model turn as one assistant message. This
            # is required by Gemini and is also the correct OpenAI tool-call
            # history shape. Execute each call locally, then return results.
            tool_results = []
            assistant_calls = []
            for call in calls:
                if call["name"] == "final_answer":
                    final = _validated_final(call["args"])
                    ctx.record("final_answer", used_docs=final["used_docs"], used_tools=final["used_tools"])
                    answer = final["answer"]
                    reasoning = final["reasoning"]
                    _emit_trace(trace_sink, query, ctx, started, llm_calls)
                    return {"query": str(query), "answer": answer, "source": _source(final, docs, ctx), "confidence_or_reasoning": reasoning}
                if call["name"] not in {item["function"]["name"] for item in tool_defs}:
                    tool_result = {"error": f"Unknown tool: {call['name']}"}
                else:
                    tool_result = safe_call(call["name"], call.get("args", {}), ctx)
                tool_call = {
                    "id": call["id"],
                    "type": "function",
                    "function": {"name": call["name"], "arguments": json.dumps(call.get("args", {}))},
                }
                if call.get("thought_signature"):
                    tool_call["thought_signature"] = call["thought_signature"]
                assistant_calls.append(tool_call)
                tool_results.append((call, tool_result))
            messages.append({"role": "assistant", "tool_calls": assistant_calls})
            for call, tool_result in tool_results:
                messages.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": json.dumps(tool_result, ensure_ascii=False)})
        result = _fallback(str(query), RuntimeError("agent step cap reached"))
        _emit_trace(trace_sink, query, ctx, started, llm_calls)
        return result
    except LLMUnavailable as exc:
        result = _fallback(str(query), exc)
        _emit_trace(trace_sink, query, ctx, started, llm_calls)
        return result
    except Exception as exc:
        result = _fallback(str(query), exc)
        _emit_trace(trace_sink, query, ctx, started, llm_calls)
        return result
