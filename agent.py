import json
import re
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


def _fallback(query: str, exc: Exception) -> dict:
    return {
        "query": query,
        "answer": "I could not complete this request reliably. Please contact the Placement Cell.",
        "source": "none",
        "confidence_or_reasoning": f"LLM unavailable or failed safely: {exc}",
    }


def answer_query(query: str, root: Path | None = None) -> dict:
    root = root or Path(__file__).resolve().parent
    docs = load_docs(root)
    ctx = ToolContext(query=str(query))
    system = build_system_prompt(docs)
    messages = [{"role": "user", "content": str(query)}]
    tool_defs = schemas() + [FINAL_ANSWER_SCHEMA]
    try:
        for step in range(8):
            response = chat(system, messages, tool_defs)
            calls = response["tool_calls"]
            if not calls:
                messages.append({"role": "assistant", "content": response["text"]})
                messages.append({"role": "user", "content": "You must call final_answer with the required schema. Do not answer in plain text."})
                continue
            for call in calls:
                if call["name"] == "final_answer":
                    final = call["args"]
                    answer = _clean_text(final.get("answer")) or "I cannot provide a grounded answer from the supplied sources."
                    reasoning = _clean_text(final.get("reasoning")) or "Answer derived from the supplied documents and tools."
                    return {"query": str(query), "answer": answer, "source": _source(final, docs, ctx), "confidence_or_reasoning": reasoning}
                if call["name"] not in {item["function"]["name"] for item in tool_defs}:
                    tool_result = {"error": f"Unknown tool: {call['name']}"}
                else:
                    tool_result = safe_call(call["name"], call.get("args", {}), ctx)
                messages.append({"role": "assistant", "tool_calls": [{"id": call["id"], "type": "function", "function": {"name": call["name"], "arguments": json.dumps(call.get("args", {}))}}]})
                messages.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": json.dumps(tool_result, ensure_ascii=False)})
        return _fallback(str(query), RuntimeError("agent step cap reached"))
    except LLMUnavailable as exc:
        return _fallback(str(query), exc)
    except Exception as exc:
        return _fallback(str(query), exc)
