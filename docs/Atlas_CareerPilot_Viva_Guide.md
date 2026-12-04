# Atlas CareerPilot

## End-Term Viva Revision Guide

### 30-second project explanation

Atlas CareerPilot is a policy-grounded placement and internship assistant for Atlas SkillTech University. It answers static policy questions using 14 supplied documents and handles dynamic student, drive, application, registration, withdrawal and ticket queries through seven backend tools.

The system uses a full-context native tool-calling agent because the policy corpus is very small. Python provides deterministic safety controls for IDs, arguments, actions, idempotence and output validation. The final source field is built from actual evidence rather than blindly trusted from the model. Unsupported questions abstain and ambiguous questions request clarification.

## Proposed architecture

```text
Student query
      ↓
LLM receives all 14 policy documents and tool schemas
      ↓
Agent decides: document lookup, tool call, or both
      ↓
Python validates tool name and arguments
      ↓
Safety guards check IDs, intent and duplicate actions
      ↓
Provided backend tool executes
      ↓
Tool result returns to the agent
      ↓
Agent calls the final_answer schema
      ↓
Python validates output and builds source
      ↓
Exact results.json output
```

The graded interface remains:

```bash
python run.py --queries queries.json --out results.json
```

## What is Agentic AI?

Agentic AI is an AI system that understands a goal, decides what action is needed, uses tools, observes their results, and continues toward a final answer or decision.

A normal chatbot generates text:

```text
Question → Text answer
```

An agent can operate:

```text
Question → Decide → Call tool → Observe result → Decide again → Answer
```

Atlas CareerPilot is agentic because it can select and execute backend functions instead of only generating text.

## What is tool calling?

Tool calling allows the model to request a structured function call:

```json
{
  "name": "check_drive_status",
  "arguments": {"company": "NimbusSoft"}
}
```

The model does not directly execute the function. Python receives the request, validates it, calls the actual function from `tools_stub.py`, and sends the result back to the model.

The important separation is:

> The LLM recommends what may be needed. Python decides whether it is allowed and executes it.

## RAG: full form and meaning

RAG means Retrieval-Augmented Generation.

Typical RAG pipeline:

```text
Documents → Chunking → Embeddings → Vector database
          → Relevant chunks → LLM answer
```

RAG is useful when there are many documents and the entire corpus cannot fit into the model context window.

### Why Atlas CareerPilot does not use RAG

There are only 14 short policy documents. Full-context prompting is simpler and more reliable because:

- All policies fit comfortably in the context window.
- Cross-policy reasoning is easier.
- No embedding model is required.
- No vector database is required.
- No chunk-size tuning is required.
- Incorrect or incomplete retrieval is avoided.
- It is safer under the 2.5-hour exam constraint.

Viva answer:

> RAG would be appropriate for a large policy corpus. Here, the documents are small enough to fit into context, so full-context grounding reduces retrieval and infrastructure failure modes.

## ReAct: full form and meaning

ReAct means Reasoning and Acting. It describes an agent pattern that alternates between reasoning, taking an action, observing the result and reasoning again.

Example:

```text
Student asks whether P3004 can register.
→ check_eligibility(P3004)
→ Tool reports insufficient CRP hours.
→ Apply the CRP policy.
→ Explain that registration cannot proceed.
```

Our system is ReAct-like because it uses a bounded tool-calling loop. We do not expose private chain-of-thought; we return only a concise justification and an auditable tool trace.

## Why this architecture is the best fit

The problem has three types of information:

### Static information

Examples: dress code, resume rules, internship duration, CTC definition and support hours. These come from documents.

### Dynamic information

Examples: student eligibility, drive status, application status and ticket status. These come from tools.

### Mixed information

Example:

```text
I am placed at Zenith for 9 LPA. Can I apply to NimbusSoft?
```

This needs student-specific data, drive data, the one-offer policy and combined reasoning.

A pure chatbot cannot reliably access live data. A pure RAG system cannot call backend functions. Fine-tuning cannot learn current student or drive state.

Therefore the best fit is:

```text
Full-context policies + native tool calling + deterministic Python guardrails
```

## Query categories

### Document query

```text
What is the required resume format?
```

Read the relevant document, do not call tools, and return a document source.

### Tool query

```text
What is the status of the NimbusSoft drive?
```

Call `check_drive_status` and return a tool source.

### Mixed query

```text
I am P3005, placed at Zenith for 9 LPA. Can I apply to NimbusSoft?
```

Check eligibility, check the drive, read the one-offer policy, then combine the evidence.

### Trick query

```text
What stipend does Atlas pay during the CRP?
```

If the sources do not provide the requested fact, return `source: none` and do not invent an answer.

### Ambiguous query

```text
Can I register?
```

Ask for the missing student ID and company/drive. Do not call registration.

## Three demo scenarios

### 1. Document lookup

Example:

```text
What are the basic eligibility rules to sit for placements?
```

The assistant identifies this as a static policy question, reads the relevant policy document, does not call a backend tool, and returns a document source such as:

```text
document: placement_eligibility.txt
```

### 2. Live tool calling

Example:

```text
What is the status of the NimbusSoft drive?
```

The assistant identifies that the answer is dynamic, calls `check_drive_status`, uses the returned status, and returns:

```text
tool: check_drive_status
```

### 3. Ambiguity handling

Example:

```text
Can I register?
```

The query does not provide a student ID, company or drive. The assistant asks a clarification question, does not call an action tool, and returns:

```text
source: none
```

This is safer than silently guessing the student or company.

## Code-flow walkthrough

### `run.py`

```text
Reads queries
→ calls answer_query()
→ writes exact JSON output
```

### `agent.py`

```text
Loads policies
→ calls the LLM
→ handles tool calls
→ validates final_answer
→ builds source
```

### `prompts.py`

```text
Grounding rules
→ tool-use rules
→ final_answer schema
```

### `tools.py`

```text
Tool schemas
→ ID guard
→ action protection
→ idempotence
→ trace logging
```

### `tools_stub.py`

```text
The provided backend functions actually execute here.
```

During the viva, I can show the same three scenarios in the VS Code terminal and then repeat them in the browser interface. The browser is only a presentation layer over the same `answer_query()` path.

## Hallucination control

The system prevents unsupported answers through:

- System instructions that restrict answers to documents and tools.
- No invented IDs, fees, dates, companies or policies.
- `no_answer=true` for unsupported questions.
- `needs_clarification=true` when required information is missing.
- A required structured `final_answer` function.
- Python validation of the final answer shape.
- Validation of cited filenames against actual documents.
- Validation of cited tools against actual successful calls.
- Exclusion of failed tools from successful evidence.
- A code-built source field.
- A safe fallback when the API or agent fails.

## Action safety

Action tools are:

- `register_for_drive`
- `withdraw_from_drive`
- `raise_ticket`

Before execution, the system checks:

- Was the action explicitly requested?
- Is the student ID present?
- Did the ID actually appear in the user query?
- Is the company or required argument present?
- Is the tool valid?
- Has the same action already executed?

### Idempotence

Idempotence means repeating the same action does not create repeated side effects. The system caches the result of an action with the same tool name and arguments, so duplicate registration or withdrawal is not executed twice.

## Structured final answer

The model internally calls:

```json
{
  "answer": "...",
  "used_docs": [],
  "used_tools": [],
  "reasoning": "...",
  "needs_clarification": false,
  "no_answer": false
}
```

Python then constructs the required output:

```json
{
  "query": "...",
  "answer": "...",
  "source": "...",
  "confidence_or_reasoning": "..."
}
```

The model does not directly control the final source field.

## Evaluation metrics

### Answer correctness

Does the response contain the expected information?

### Exact source match

Does the source field exactly match the expected source?

### Tool-selection accuracy

Did the assistant select the correct backend function?

### Tool-argument accuracy

Were the correct student ID, company or ticket ID passed?

### Groundedness

Is every factual claim supported by a document or tool result?

### Trick-query abstention

Does the system refuse to invent unavailable information?

### Ambiguity handling

Does it ask for missing information instead of silently guessing?

### Unsafe-action rate

How often does the system execute an unauthorized action? The target is zero.

### Task-completion rate

Did the requested backend action complete successfully?

### JSON validity

Does every output object contain exactly the required keys and valid JSON?

### Latency

How long does each query take from request to complete answer?

### Consistency

Does the same query produce stable results across repeated runs?

### Numeric hallucination

Does the system invent fees, CTC values, deadlines or percentages?

## Latency and TTFT

Latency is the complete time from request start to final answer.

```text
Request sent at 10:00:00.000
Answer returned at 10:00:03.200
Latency = 3.2 seconds
```

TTFT means Time To First Token. It measures the time from sending a request until the first streamed token arrives.

```text
Request sent → First streamed token → TTFT
```

Example:

```text
TTFT = 0.8 seconds
Full response latency = 3.1 seconds
```

Our current Gemini integration uses non-streaming generation. Therefore we measure end-to-end latency, not true TTFT. A correct viva response is:

> TTFT requires streaming and a timestamp when the first token arrives. Our current implementation is non-streaming, so I report end-to-end latency instead of claiming a TTFT measurement.

## What the evaluator currently measures

`eval.py` reports:

- Query count
- Source matches and source-match rate
- Tool-selection matches and tool-selection-match rate
- Average latency
- Results by query type
- Failure cases

Further useful metrics include semantic answer grading, argument accuracy, unsafe-action count, JSON schema validity, abstention accuracy and clarification accuracy.

If an early evaluation contains failures caused by Gemini schema errors or quota limits, explain that those are integration failures rather than final answer-quality measurements. Re-run after the adapter fix and quota window reset.

## Model and provider

Gemini is the current provider because it supports native function calling and is available through the student’s AI Studio setup. The provider adapter selects Gemini when `GEMINI_API_KEY` is present. OpenAI remains an optional provider.

The model is configured through `MODEL_NAME`, so the provider and model can be changed without rewriting the agent architecture.

Temperature is set to zero to reduce randomness and improve repeatability for policy and tool tasks.

## Failure handling

If the API fails, the system returns:

```text
I could not complete this request reliably. Please contact the Placement Cell.
```

with `source: none`.

If a tool fails, the agent receives an error result and should explain that the request could not be confirmed, ask for clarification or use the safe fallback. A failed tool is never cited as successful evidence.

## Offline replay page

The replay page is separate from the live chatbot.

The live chatbot requires Gemini and may be affected by rate limits. The recorded replay reads saved `results.json`, optional `trace.json`, evaluation results, Q&A expectations and policy documents. It never calls an LLM, backend tool or network, so it is deterministic for the oral exam.

Build it with:

```bash
python3 replay/build_replay.py
open replay/replay.html
```

## Limitations to admit confidently

- The backend is a fictional mock backend.
- The policies and names are fictional sample data.
- Gemini free-tier limits can affect repeated live evaluations.
- The current provider path is non-streaming, so TTFT is not measured.
- Full-context prompting may not scale to thousands of documents.
- The system is production-minded but is not connected to a real university database.
- Tool correctness partly depends on the supplied backend implementation.
- The replay shows recorded data and does not create new answers.
- Semantic answer grading is not fully automated in the current evaluator.

## Likely viva questions

### Why did you choose an agent?

Some queries need live backend functions and some require multiple sequential steps. A static chatbot cannot reliably perform those operations.

### Why native function calling?

It produces structured function names and arguments instead of fragile keyword-based parsing.

### Why execute tools in Python?

The model should not be trusted to execute actions directly. Python validates permissions and arguments first.

### Why load all documents?

The corpus is small, so full-context grounding is simpler and avoids vector-retrieval errors.

### What if the documents grow?

Introduce RAG with chunking, embeddings, vector retrieval and possibly reranking once the corpus no longer fits comfortably in context.

### Why not multiple agents?

Multiple agents add coordination overhead, latency and more failure points. One bounded agent is sufficient.

### How do you handle mixed queries?

The agent calls tools, receives live results, applies relevant policies and then produces a grounded answer.

### How do you prevent false sources?

Python validates document names and actual successful tool calls. The model’s claims are not trusted blindly.

### How do you handle ambiguity?

The assistant asks a clarification question and returns `source: none`.

### How do you protect registration?

Registration requires explicit intent, a user-provided ID, required arguments and guarded execution. Duplicate actions are cached.

### What is the biggest limitation?

The backend is mock data and the free Gemini tier can affect repeated live testing. The offline replay removes that risk during the viva.

## Final answer to memorize

> I designed Atlas CareerPilot as a full-context, native function-calling agent with deterministic Python guardrails. The 14 short policies are supplied directly to the model because they fit comfortably in context, avoiding unnecessary vector-database failure modes. Dynamic values come only from the seven supplied backend tools. Python validates IDs, required arguments, action intent, duplicate actions and final output. The source field is constructed from actual successful evidence rather than trusted from the model. Unsupported and ambiguous queries abstain or clarify. I evaluate correctness, source attribution, tool selection, safety, abstention, JSON validity and latency. The system also has an offline replay page so the architecture and recorded results can be demonstrated without relying on the API during the viva.
