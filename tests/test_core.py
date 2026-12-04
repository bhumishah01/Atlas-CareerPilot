import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import agent
from prompts import FINAL_ANSWER_SCHEMA, build_system_prompt, load_docs
from tools import ToolContext, safe_call


class CoreTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
