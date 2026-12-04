from pathlib import Path


def load_docs(root: Path) -> dict[str, str]:
    docs_dir = root / "docs"
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(docs_dir.rglob("*.txt"))
    }


def build_system_prompt(docs: dict[str, str]) -> str:
    blocks = [
        "You are the Smart Placement & Internship Cell Assistant of Atlas SkillTech University.",
        "Answer student queries using ONLY the policy documents below and outputs returned by tools.",
        "Never invent facts, dates, fees, IDs, policies, company data, or ticket data.",
        "Use documents for static rules and tools for student-specific or live data.",
        "If a tool result changes which policy applies, use both the tool and the relevant document.",
        "When a live tool result directly answers a status or eligibility lookup, cite the successful tool only and do not add a policy document merely to explain the same result. Use a document source only when a policy rule is needed to answer or interpret the query; then cite both sources.",
        "For a student-specific question asking whether the student may apply, sit for, register for, or withdraw from a company drive, use the supplied student ID to check eligibility and check the relevant drive status before deciding. Then apply the one-offer policy if an existing offer or placement tier affects the decision.",
        "Use ctc_definition.txt only when the query asks how CTC components are counted or calculated; do not cite it merely to repeat a tier already defined in one_offer_tier_policy.txt.",
        "A student ID or ticket ID must come from the user's message. Never fabricate one.",
        "Informational questions must not call action tools. Call register/withdraw/raise_ticket only when explicitly commanded and all required arguments are present.",
        "If required information is missing, ask a specific clarification question and set needs_clarification=true.",
        "If the supplied documents and tools cannot answer the question, set no_answer=true and say so plainly.",
        "A document is evidence only when it states the requested fact. Do not cite a document merely because the fact is absent from it; for an unsupported fact, set no_answer=true, leave used_docs empty, and use source none.",
        "For a partial answer, answer only the supported part and state what is unavailable.",
        "Always finish by calling final_answer. Keep the student-facing answer concise and grounded.",
        "The final_answer fields used_docs and used_tools must list only evidence actually used.",
        "\nPOLICY DOCUMENTS:\n",
    ]
    for filename, text in docs.items():
        blocks.append(f"\n=== DOCUMENT: {filename} ===\n{text}")
    return "\n".join(blocks)


FINAL_ANSWER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "final_answer",
        "description": "Return the grounded student-facing answer after using any necessary documents and tools.",
        "parameters": {
            "type": "object",
            "properties": {
                "answer": {"type": "string"},
                "used_docs": {"type": "array", "items": {"type": "string"}},
                "used_tools": {"type": "array", "items": {"type": "string"}},
                "reasoning": {"type": "string"},
                "needs_clarification": {"type": "boolean"},
                "no_answer": {"type": "boolean"},
            },
            "required": ["answer", "used_docs", "used_tools", "reasoning", "needs_clarification", "no_answer"],
            "additionalProperties": False,
        },
    },
}
