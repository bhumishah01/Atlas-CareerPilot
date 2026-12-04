"""Small provider adapter for the exam agent.

Gemini is selected when GEMINI_API_KEY is present. OpenAI remains supported
for portability, but the project can run with Gemini using only the standard
library plus the existing requirements.
"""

import json
import os
import time
import urllib.error
import urllib.request


class LLMUnavailable(RuntimeError):
    pass


def _openai_chat(system: str, messages: list[dict], tools: list[dict]) -> dict:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise LLMUnavailable("The openai package is not installed.") from exc
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise LLMUnavailable("OPENAI_API_KEY is not set.")
    client = OpenAI(api_key=key, timeout=60.0, max_retries=0)
    model = os.getenv("MODEL_NAME", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[{"role": "system", "content": system}] + messages,
        tools=tools,
        tool_choice="auto",
    )
    message = response.choices[0].message
    calls = []
    for call in message.tool_calls or []:
        try:
            arguments = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError:
            arguments = {}
        calls.append({"id": call.id, "name": call.function.name, "args": arguments})
    return {"text": message.content or "", "tool_calls": calls, "raw": message}


def _gemini_tools(openai_tools: list[dict]) -> list[dict]:
    def gemini_parameters(schema: dict) -> dict:
        """Convert our OpenAI-compatible JSON schema to Gemini's subset."""
        converted = {}
        for key, value in schema.items():
            # Gemini's generateContent function declarations reject this
            # OpenAI-only keyword. The remaining JSON-schema fields used by
            # this project are supported and should be preserved.
            if key == "additionalProperties":
                continue
            if key == "properties" and isinstance(value, dict):
                converted[key] = {
                    name: gemini_parameters(spec) if isinstance(spec, dict) else spec
                    for name, spec in value.items()
                }
            elif key == "items" and isinstance(value, dict):
                converted[key] = gemini_parameters(value)
            else:
                converted[key] = value
        return converted

    declarations = []
    for item in openai_tools:
        fn = item.get("function", {})
        declarations.append({
            "name": fn.get("name"),
            "description": fn.get("description", ""),
            "parameters": gemini_parameters(fn.get("parameters", {"type": "object", "properties": {}})),
        })
    return [{"functionDeclarations": declarations}]


def _gemini_contents(messages: list[dict]) -> list[dict]:
    contents = []
    for message in messages:
        role = message.get("role")
        if role == "user":
            contents.append({"role": "user", "parts": [{"text": str(message.get("content", ""))}]})
        elif role == "assistant":
            parts = []
            if message.get("content"):
                parts.append({"text": str(message["content"])})
            for call in message.get("tool_calls", []):
                fn = call.get("function", {})
                try:
                    args = json.loads(fn.get("arguments", "{}"))
                except json.JSONDecodeError:
                    args = {}
                function_part = {"functionCall": {"name": fn.get("name"), "args": args}}
                # Gemini 3.x requires the thought signature returned with a
                # function call to be echoed in the next request.
                if call.get("thought_signature"):
                    function_part["thoughtSignature"] = call["thought_signature"]
                parts.append(function_part)
            if parts:
                contents.append({"role": "model", "parts": parts})
        elif role == "tool":
            try:
                result = json.loads(message.get("content", "{}"))
            except json.JSONDecodeError:
                result = {"result": message.get("content", "")}
            response_part = {"functionResponse": {"name": message.get("name", ""), "response": result}}
            # Multiple results belonging to one model turn should be returned
            # as parts of one user content block.
            if contents and contents[-1].get("role") == "user" and all("functionResponse" in part for part in contents[-1].get("parts", [])):
                contents[-1]["parts"].append(response_part)
            else:
                contents.append({"role": "user", "parts": [response_part]})
    return contents


def _gemini_chat(system: str, messages: list[dict], tools: list[dict]) -> dict:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise LLMUnavailable("GEMINI_API_KEY is not set.")
    model = os.getenv("MODEL_NAME", "gemini-3.5-flash-lite")
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": _gemini_contents(messages),
        "tools": _gemini_tools(tools),
        "generationConfig": {"temperature": 0},
    }
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise LLMUnavailable(f"Gemini API error {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise LLMUnavailable(f"Gemini request failed: {exc}") from exc

    candidates = body.get("candidates") or []
    if not candidates:
        raise LLMUnavailable(f"Gemini returned no candidate: {body.get('promptFeedback', body)}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts if part.get("text"))
    calls = []
    for index, part in enumerate(parts):
        function_call = part.get("functionCall")
        if function_call:
            calls.append({
                "id": f"gemini-call-{index}",
                "name": function_call.get("name", ""),
                "args": function_call.get("args") or {},
                "thought_signature": part.get("thoughtSignature"),
            })
    return {"text": text, "tool_calls": calls, "raw": body}


def chat(system: str, messages: list[dict], tools: list[dict]) -> dict:
    provider = "gemini" if os.getenv("GEMINI_API_KEY") else "openai"
    last_error = None
    for attempt in range(3):
        try:
            if provider == "gemini":
                return _gemini_chat(system, messages, tools)
            return _openai_chat(system, messages, tools)
        except Exception as exc:
            last_error = exc
            # Schema/auth/model errors will not improve through retries and
            # can unnecessarily consume free-tier quota.
            permanent = any(token in str(exc) for token in ("API error 400", "API error 401", "API error 403", "API error 404"))
            if attempt < 2 and not permanent:
                time.sleep(2 ** attempt)
    raise LLMUnavailable(f"{provider} request failed after retries: {last_error}")
