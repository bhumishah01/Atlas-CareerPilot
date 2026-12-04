# Atlas CareerPilot

## Architecture and Viva Summary

### 1. Architecture decision

Atlas CareerPilot uses:

```text
Full-context policy-grounded LLM agent
+ Native function/tool calling
+ Deterministic Python safety layer
```

The system is an agent with tool calling. The LLM understands the query and selects the required evidence or tool. Python validates and executes the tool, applies safety rules and constructs the final output.

We did not use:

- Traditional vector-database RAG.
- Fine-tuning.
- A multi-agent architecture.

### 2. Proposed architecture

```text
Student query
      ↓
LLM receives 14 policy documents and tool schemas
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
Python validates output and builds the source
      ↓
Exact results.json output
```

The central principle is:

> The LLM decides what may be needed. Python decides what is allowed and executes it.

### 3. Why full context instead of RAG?

RAG means Retrieval-Augmented Generation. A typical RAG pipeline is:

```text
Documents → chunks → embeddings → vector database
          → retrieved context → LLM answer
```

RAG is useful when the corpus is large and cannot fit into the model context window.

This project has only 14 short policy documents. Full-context prompting is the better exam solution because:

- All policies fit comfortably in context.
- Cross-policy reasoning is easier.
- No embedding model is required.
- No vector database is required.
- No chunk-size or retrieval-threshold tuning is required.
- Incorrect or incomplete retrieval is avoided.
- The solution is easier to build and defend within 2.5 hours.

I considered a hybrid RAG plus tool-calling architecture, but eliminated RAG because it added infrastructure and retrieval failure modes without providing value for this small corpus. If the policy collection grows substantially, RAG would become appropriate.

### 4. Why this is the best fit

The problem contains three types of queries:

| Query type | Example | Correct evidence |
|---|---|---|
| Document | What is the required resume format? | Policy document |
| Tool | What is the NimbusSoft drive status? | `check_drive_status` |
| Mixed | Can a student placed at Zenith apply to NimbusSoft? | Student tool results plus offer policy |

A normal chatbot cannot reliably access live backend data. A pure RAG system cannot execute backend functions. Fine-tuning cannot learn current student or drive state.

Therefore the strongest fit is:

```text
Full-context policies + native tool calling + Python guardrails
```

### 5. Agentic AI and ReAct

Agentic AI can understand a goal, select actions, use tools, observe results and continue toward an answer.

ReAct means Reasoning and Acting. It follows this pattern:

```text
Reason → Act through a tool → Observe → Reason again → Answer
```

Example:

```text
Can P3004 register for NimbusSoft?
→ check_eligibility(P3004)
→ CRP hours are insufficient
→ apply the CRP policy
→ explain that registration cannot proceed
```

CareerPilot is ReAct-like because it uses a bounded tool-calling loop. Private chain-of-thought is not exposed; only a concise justification and audit trace are retained.

### 6. Three basic demonstrations

#### Document lookup

```text
What are the basic eligibility rules to sit for placements?
```

The assistant reads `placement_eligibility.txt`, does not call a backend tool and returns:

```text
document: placement_eligibility.txt
```

#### Live tool calling

```text
What is the status of the NimbusSoft drive?
```

The assistant calls `check_drive_status`, uses its live result and returns:

```text
tool: check_drive_status
```

#### Ambiguity handling

```text
Can I register?
```

The assistant asks for the missing student ID and company/drive, does not call the registration action and returns:

```text
source: none
```

### 7. Safety and hallucination control

The system uses:

- Grounding instructions restricting answers to documents and tools.
- No invented IDs, dates, fees, companies or policies.
- `no_answer=true` for unsupported facts.
- `needs_clarification=true` for incomplete questions.
- A required structured `final_answer` function.
- Python validation of the final answer shape.
- Validation of document filenames.
- Validation of actual successful tool calls.
- Exclusion of failed tools from successful evidence.
- A code-built source field.
- An eight-step agent limit.
- Safe fallback when the API or a tool fails.

### 8. Action safety and idempotence

Action tools are:

```text
register_for_drive
withdraw_from_drive
raise_ticket
```

Before execution, Python checks:

- Explicit action intent.
- Required arguments.
- Student ID presence.
- Whether the ID appeared in the user’s query.
- Valid tool name.
- Duplicate action protection.

Idempotence means repeating the same action does not repeat the side effect. The system caches an action result using the tool name and arguments, so duplicate registration or withdrawal is not executed twice.

### 9. Structured output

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

Python then constructs the required format:

```json
{
  "query": "...",
  "answer": "...",
  "source": "...",
  "confidence_or_reasoning": "..."
}
```

The model does not directly control the final source field.

### 10. API key and model configuration

Gemini is accessed through:

```bash
export GEMINI_API_KEY="your-key"
```

The key is never hard-coded, committed or embedded in the replay page.

The model can be overridden through:

```bash
export MODEL_NAME="gemini-3.5-flash-lite"
```

OpenAI remains an optional provider through the adapter. If the key is missing, invalid or rate-limited, the system returns a safe fallback with `source: none`.

### 11. Evaluation metrics

The system considers:

- Answer correctness.
- Exact source match.
- Tool-selection accuracy.
- Tool-argument accuracy.
- Groundedness and faithfulness.
- Task-completion rate.
- Trick-query abstention.
- Ambiguity handling.
- Unsafe-action rate.
- JSON validity.
- Latency.
- Consistency.
- Numeric hallucination.
- API cost and rate-limit behavior.

The current evaluator directly reports query count, source matches, source-match rate, tool-selection matches, tool-selection rate, average latency, results by query type and failures.

### 12. Latency and TTFT

Latency is the complete time from sending a query to receiving the final answer. It includes model calls, tool execution and agent-loop steps.

TTFT means Time To First Token. It requires streaming and measures the time until the first token arrives.

The current Gemini integration is non-streaming, so the project measures end-to-end latency, not true TTFT.

Viva answer:

> TTFT requires streaming and a timestamp when the first token arrives. Since this implementation is non-streaming, I report end-to-end latency instead of claiming a TTFT measurement.

### 13. Code-flow explanation

#### `run.py`

```text
Reads queries
→ calls answer_query()
→ writes exact JSON output
```

#### `agent.py`

```text
Loads policies
→ calls the LLM
→ handles tool calls
→ validates final_answer
→ builds source
```

#### `prompts.py`

```text
Grounding rules
→ tool-use rules
→ final_answer schema
```

#### `tools.py`

```text
Tool schemas
→ ID guard
→ action protection
→ idempotence
→ trace logging
```

#### `tools_stub.py`

```text
The provided backend functions actually execute here.
```

### 14. Failure handling

If the API fails:

```text
I could not complete this request reliably. Please contact the Placement Cell.
```

The source becomes `none`.

If a tool fails, the agent receives an error result and either explains that the request could not be confirmed, asks for clarification or uses the safe fallback. A failed tool is never cited as successful evidence.

### 15. Final viva answer

> I selected a full-context agentic architecture with native tool calling. The 14 short policy documents fit comfortably in the model context, so I intentionally eliminated traditional RAG, embeddings and vector storage for this exam because they would introduce unnecessary retrieval and setup failure modes. Dynamic student and drive values come only from the seven supplied backend tools. The LLM handles query understanding and tool selection, while Python validates IDs, required arguments, action intent, duplicate actions and final output. The source field is constructed from actual successful evidence rather than trusted from the model. Gemini is accessed through the `GEMINI_API_KEY` environment variable and is never hard-coded. The system evaluates correctness, source attribution, tool selection, safety, abstention, JSON validity and latency.
