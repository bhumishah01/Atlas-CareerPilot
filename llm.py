import json
import os
import time
from typing import Any


class LLMUnavailable(RuntimeError):
    pass


def _client():
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise LLMUnavailable("The openai package is not installed.") from exc
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise LLMUnavailable("OPENAI_API_KEY is not set.")
    return OpenAI(api_key=key, timeout=60.0, max_retries=0)


def chat(system: str, messages: list[dict], tools: list[dict]) -> dict:
    client = _client()
    model = os.getenv("MODEL_NAME", "gpt-4o-mini")
    last_error = None
    for attempt in range(3):
        try:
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
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise LLMUnavailable(f"LLM request failed after retries: {last_error}")
