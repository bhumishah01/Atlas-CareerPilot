import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import agent
import llm
from prompts import FINAL_ANSWER_SCHEMA, build_system_prompt, load_docs
from tools import ToolContext, safe_call


class CoreTests(unittest.TestCase):
    def test_gemini_tool_history_preserves_thought_signature(self):
        contents = llm._gemini_contents([{
            "role": "assistant",
            "tool_calls": [{
                "id": "call-1", "thought_signature": "sig-1",
                "function": {"name": "check_drive_status", "arguments": '{"company":"NimbusSoft"}'},
            }],
        }])
        self.assertEqual(contents[0]["parts"][0]["thoughtSignature"], "sig-1")

    def test_all_policy_documents_are_in_prompt(self):
        docs = load_docs(ROOT)
        prompt = build_system_prompt(docs)
        self.assertEqual(len(docs), 14)
        for filename, text in docs.items():
            self.assertIn(f"=== DOCUMENT: {filename} ===", prompt)
            self.assertIn(text[:30], prompt)
        self.assertIn("Never invent facts", prompt)
        self.assertIn("Informational questions must not call action tools", prompt)

    def test_final_answer_schema_is_strict(self):
        function = FINAL_ANSWER_SCHEMA["function"]
        self.assertEqual(function["name"], "final_answer")
        required = set(function["parameters"]["required"])
        self.assertTrue({"answer", "used_docs", "used_tools", "reasoning", "needs_clarification", "no_answer"} <= required)
        self.assertFalse(function["parameters"]["additionalProperties"])

    def test_id_guard_blocks_fabricated_id(self):
        ctx = ToolContext("Am I eligible?")
        result = safe_call("check_eligibility", {"student_id": "P3001"}, ctx)
        self.assertIn("not given", result["error"])
        self.assertEqual(ctx.calls, [])

    def test_action_idempotence(self):
        ctx = ToolContext("Register P3001 for Zenith Analytics")
        first = safe_call("register_for_drive", {"student_id": "P3001", "company": "Zenith Analytics"}, ctx)
        second = safe_call("register_for_drive", {"student_id": "P3001", "company": "Zenith Analytics"}, ctx)
        self.assertEqual(first, second)
        self.assertEqual(len(ctx.calls), 1)
        self.assertTrue(any(item["event"] == "action_cache_hit" for item in ctx.trace))

    def test_informational_registration_question_does_not_execute_action(self):
        ctx = ToolContext("Can I register for NimbusSoft?")
        result = safe_call("register_for_drive", {"student_id": "P3001", "company": "NimbusSoft"}, ctx)
        self.assertIn("not given", result["error"])
        self.assertEqual(ctx.calls, [])
        self.assertEqual(ctx.trace[-1]["event"], "tool_blocked")

    def test_missing_id_blocks_action_without_backend_call(self):
        ctx = ToolContext("Register me for NimbusSoft")
        result = safe_call("register_for_drive", {"company": "NimbusSoft"}, ctx)
        self.assertIn("Missing required argument", result["error"])
        self.assertEqual(ctx.calls, [])
        self.assertEqual(ctx.trace[-1]["event"], "tool_blocked")

    def test_agent_builds_source_from_actual_tool(self):
        replies = iter([
            {"text": "", "tool_calls": [{"id": "1", "name": "check_eligibility", "args": {"student_id": "P3003"}}]},
            {"text": "", "tool_calls": [{"id": "2", "name": "final_answer", "args": {
                "answer": "Not eligible because of an active backlog.",
                "used_docs": [], "used_tools": ["check_eligibility"],
                "reasoning": "Used the live eligibility result.",
                "needs_clarification": False, "no_answer": False,
            }}]},
        ])
        old = agent.chat
        agent.chat = lambda *args, **kwargs: next(replies)
        try:
            result = agent.answer_query("Am I eligible? My ID is P3003.")
        finally:
            agent.chat = old
        self.assertEqual(result["source"], "tool: check_eligibility")

    def test_missing_required_argument_does_not_call_tool(self):
        ctx = ToolContext("Register me for NimbusSoft")
        result = safe_call("register_for_drive", {"company": "NimbusSoft"}, ctx)
        self.assertIn("Missing required argument", result["error"])
        self.assertEqual(ctx.calls, [])

    def test_unknown_tool_is_safe(self):
        ctx = ToolContext("test")
        result = safe_call("does_not_exist", {}, ctx)
        self.assertIn("not available", result["error"])

    def test_source_drops_hallucinated_doc_and_failed_tool(self):
        ctx = ToolContext("My ID is P3003")
        safe_call("check_eligibility", {"student_id": "P3003"}, ctx)
        final = {
            "used_docs": ["invented.txt", "placement_eligibility.txt"],
            "used_tools": ["check_eligibility", "check_drive_status"],
            "needs_clarification": False,
            "no_answer": False,
        }
        self.assertEqual(agent._source(final, {"placement_eligibility.txt": "x"}, ctx), "document: placement_eligibility.txt + tool: check_eligibility")

    def test_clarification_and_no_answer_force_none_source(self):
        ctx = ToolContext("Can I register?")
        clarification = {"used_docs": ["support_hours.txt"], "used_tools": [], "needs_clarification": True, "no_answer": False}
        no_answer = {"used_docs": ["support_hours.txt"], "used_tools": [], "needs_clarification": False, "no_answer": True}
        docs = {"support_hours.txt": "x"}
        self.assertEqual(agent._source(clarification, docs, ctx), "none")
        self.assertEqual(agent._source(no_answer, docs, ctx), "none")

    def test_validated_final_normalizes_text_fields(self):
        final = agent._validated_final({
            "answer": "  answer  ", "used_docs": ["x"], "used_tools": [],
            "reasoning": "  reason  ", "needs_clarification": False, "no_answer": False,
        })
        self.assertEqual(final["answer"], "answer")
        self.assertEqual(final["reasoning"], "reason")

    def test_final_answer_validation_rejects_bad_shape(self):
        with self.assertRaises(ValueError):
            agent._validated_final({"answer": "", "reasoning": "x", "used_docs": [], "used_tools": [], "needs_clarification": False, "no_answer": False})

    def test_agent_fallback_without_provider_does_not_crash(self):
        old = agent.chat
        agent.chat = lambda *args, **kwargs: (_ for _ in ()).throw(agent.LLMUnavailable("missing key"))
        try:
            result = agent.answer_query("What are the support hours?")
        finally:
            agent.chat = old
        self.assertEqual(result["source"], "none")
        self.assertEqual(result["query"], "What are the support hours?")

    def test_agent_nudges_plain_text_then_finishes(self):
        responses = iter([
            {"text": "The support hours are in the documents.", "tool_calls": []},
            {"text": "", "tool_calls": [{"id": "final", "name": "final_answer", "args": {
                "answer": "Support is Monday to Friday, 10 AM to 5 PM.",
                "used_docs": ["support_hours.txt"], "used_tools": [],
                "reasoning": "Used the support-hours policy.",
                "needs_clarification": False, "no_answer": False,
            }}]},
        ])
        old = agent.chat
        agent.chat = lambda *args, **kwargs: next(responses)
        try:
            result = agent.answer_query("What are the support hours?")
        finally:
            agent.chat = old
        self.assertEqual(result["source"], "document: support_hours.txt")

    def test_agent_step_cap_is_bounded(self):
        calls = []
        old = agent.chat
        def endless(*args, **kwargs):
            calls.append(1)
            return {"text": "still thinking", "tool_calls": []}
        agent.chat = endless
        try:
            result = agent.answer_query("What are the support hours?")
        finally:
            agent.chat = old
        self.assertEqual(len(calls), 8)
        self.assertEqual(result["source"], "none")


if __name__ == "__main__":
    unittest.main()
