# Atlas CareerPilot

## Final merged project blueprint

Repository byline: `atlas-placement-assistant`

This document merges the supplied Atlas Assistant Blueprint v2 with the deterministic safety, testing, fallback, and evaluation guardrails agreed during planning. It is the implementation source of truth alongside the exam problem statement and supplied files.

## 1. Mission and exam contract

Atlas CareerPilot is a Smart Placement & Internship Cell Assistant for Atlas SkillTech University. It receives a student's natural-language query and returns a grounded JSON response using only the supplied policy documents and backend tools.

The examiner runs:

```bash
python run.py --queries queries.json --out results.json
```

Input is a JSON list of strings. Output is a JSON list in the same order, with exactly these keys:

```json
{
  "query": "...",
  "answer": "...",
  "source": "...",
  "confidence_or_reasoning": "..."
}
```

Allowed source values are `document: <file>.txt`, `tool: <function_name>`, a plus-separated combination of those, or `none`.

The application must not hard-code practice answers, edit `tools_stub.py`, require absolute paths, state facts absent from sources, silently guess missing information, or change the required CLI and JSON shape.

## 2. Final architecture decision

The final approach is:

```text
Blueprint v2 full-context tool-calling agent
plus deterministic safety and testing guardrails
```

The 14 policy documents are short enough to include in the model context. A vector database would add chunking, embedding, threshold, and cross-document retrieval failure modes without solving a real scale problem for this exam. RAG becomes appropriate if the policy corpus grows beyond the context window or full-context cost becomes material.

Fine-tuning is not appropriate because policies must remain grounded in documents, student and drive values must come from live tools, and the supplied examples are too small. A multi-agent system is also unnecessary because it increases latency, coordination failures, and evaluation complexity.

## 3. End-to-end flow

```text
Student query
    ↓
LLM receives grounding rules and all policy documents
    ↓
LLM selects zero or more tools through native function calling
    ↓
Code validates tool names, arguments, IDs, and action intent
    ↓
Real tools_stub.py executes sequentially
    ↓
Tool result is returned to the agent
    ↓
Agent applies the relevant policy
    ↓
Agent calls final_answer with a structured schema
    ↓
Code validates the answer and builds source from actual evidence
    ↓
Exact JSON result is written to results.json
```

## 4. Policy layer

Load every `*.txt` file recursively from `docs/`, sorted by basename. Insert each as a labelled block such as:

```text
=== DOCUMENT: placement_eligibility.txt ===
...
```

The model uses documents for static rules, definitions, procedures, thresholds, deadlines, and policies. It must not use outside knowledge.

Important relationships include CTC definition with one-offer tiers, placement eligibility with the Career Readiness Program, withdrawal policy with live drive timing, and internship/PPO/off-campus policies with offer handling.

## 5. Agent and final answer

Use native function calling, temperature zero, a per-query step cap, and sequential processing. The model must not write the final JSON casually; it must call an internal `final_answer` function with:

```json
{
  "answer": "student-facing answer",
  "used_docs": ["document_name.txt"],
  "used_tools": ["tool_name"],
  "reasoning": "one or two grounded sentences",
  "needs_clarification": false,
  "no_answer": false
}
```

The application validates filenames and tool names. It constructs the public `source` field from documents actually loaded and tools actually called. The model is never trusted to invent a source string.

## 6. Tool safety

Use the supplied functions without reimplementing them:

- `check_eligibility`
- `check_drive_status`
- `check_application_status`
- `register_for_drive`
- `withdraw_from_drive`
- `raise_ticket`
- `get_ticket_status`

Safe wrappers inspect actual signatures, generate schemas, strip unknown arguments, validate required values, convert values to strings, catch exceptions, and log calls.

Before a tool call, a student ID or ticket ID must appear in the original query after whitespace normalization. Never fabricate an ID. Company names may be normalized, but unknown companies must be passed to the real tool and its not-found result relayed.

Informational questions such as `Can I register?` or `What happens if I withdraw?` must not call action tools. Explicit commands such as `Register me for NimbusSoft. My ID is P3001.` may call an action only when all required arguments are present. Identical actions execute at most once per query.

Missing student IDs, companies, or ticket IDs produce a specific clarification question and no tool call.

## 7. Mixed-query reasoning

For mixed queries, call the live tool first and then apply the relevant policy. For example, a question about whether P3005 can apply to NimbusSoft requires live eligibility and drive data plus the one-offer tier policy.

Tier reasoning must use fixed annual CTC only. Variable pay, bonuses, and ESOPs are excluded. Tier 3 holders may sit for Tier 2 and Tier 1, Tier 2 holders only for Tier 1, and Tier 1 holders cannot sit for further drives. A lower tier number is better. If a drive tier is missing, compute a provisional tier from fixed CTC and state that the Placement Cell makes the final decision.

## 8. Grounding and fallback

The system answers only from policy text and tool output, supports partial answers, explicitly states unavailable information, and returns `source: none` for unsupported or clarification responses.

If the LLM, provider, parser, or agent loop fails, the batch must continue and return:

```text
I could not complete this request reliably. Please contact the Placement Cell.
```

The fallback must never pretend to know an answer.

## 9. Evaluation plan

Evaluate answer correctness, exact source match, source-component precision and recall, tool-selection accuracy, tool-argument accuracy, task-completion rate, groundedness, trick-query abstention, ambiguity handling, unsafe-action rate, latency, TTFT when streaming is used, consistency across repeated runs, numeric fabrication, and manual failure causes.

Run the practice Q&A as a regression set and add an independent smoke set covering BrightPay, unknown companies, missing IDs, withdrawal timing, ticket lookups, trick questions, and mixed queries. Adopt an optional grounding verifier or semantic retriever only if an ablation improves grounded correctness without reducing task correctness.

The tool layer also keeps an internal evidence and decision trace for
development and viva demonstration. It records tool attempts, blocked calls,
idempotence cache hits, arguments, and backend results. This trace is not added
to the examiner-required output, so the exact four-key JSON contract remains
unchanged.

## 10. Testing and production checklist

- The document loader finds all 14 documents, including nested paths.
- Tool schemas reflect the actual stub signatures.
- Fabricated IDs are blocked.
- Missing IDs and companies cause clarification with no tool call.
- Informational registration and withdrawal questions cause zero action calls.
- Explicit actions execute at most once.
- Tool exceptions do not crash the batch.
- Hallucinated filenames are removed from sources.
- Failed tools are not cited as successful evidence.
- Output contains exactly four required keys in input order.
- BrightPay uses fixed CTC for provisional tiering.
- Practice and independent smoke evaluations run.
- API keys are read from standard environment variables and never committed.
- Requests have timeouts, bounded retries, and a model override.
- Agent steps, tool permissions, and output validation are bounded.
- README, write-up, evaluation output, and tests are ready for submission.

## 11. Git phase plan

Each phase is tested and committed with a clear message:

```text
phase-0-repository-baseline
phase-1-data-contract
phase-2-policy-prompt
phase-3-tool-safety
phase-4-agent-loop
phase-5-grounding-and-output
phase-6-evaluation
phase-7-hardening
phase-8-final-submission
```

The repository must not contain API keys, `.env` files, generated result files, or temporary logs.

## 12. Non-goals

- No unnecessary vector database for this small corpus.
- No fine-tuning.
- No uncontrolled autonomous multi-agent system.
- No hard-coded practice answers or live data.
- No invented policy facts or backend values.
- No action execution without explicit intent and required arguments.

## 13. Final acceptance criteria

The project is complete when the exact examiner command works in a fresh environment, the output has the exact required shape, practice evaluation and offline tests pass, informational queries produce zero action calls, valid explicit actions execute exactly once, trick queries abstain, ambiguous queries clarify, source attribution reflects actual evidence, and the README, write-up, evaluation results, and Git history are ready for submission and viva.
