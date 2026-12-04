# Atlas CareerPilot

## Smart Placement and Internship Cell Assistant

### Project Report and Viva Explanation Guide

**Institution:** Atlas SkillTech University  
**System type:** Policy-grounded agentic AI assistant  
**Primary model provider:** Gemini API  
**Submission interface:** `python run.py --queries queries.json --out results.json`

---

## Part I: Formal project report

### 1. Executive summary

Atlas CareerPilot is an intelligent placement and internship assistant that answers student questions using university policy documents and live placement-cell backend tools.

The system handles three kinds of requests:

- Static policy lookup, such as eligibility, resume rules and internship duration.
- Dynamic tool lookup, such as drive status, eligibility, application status and tickets.
- Mixed queries that combine live student data with university policy.

The design uses a full-context LLM agent with native function calling and a deterministic Python safety layer. The system does not allow the model to directly execute actions or invent sources. Python validates tool calls, protects sensitive actions, validates structured output and constructs the final source field from actual evidence.

### 2. Opening explanation for the professor

> I built Atlas CareerPilot, a policy-grounded placement and internship assistant for Atlas SkillTech University. The system receives a student’s natural-language query and decides whether it needs static policy documents, live backend tools, or both.
>
> I loaded all 14 short policy documents into the LLM context and exposed the seven supplied backend functions through native function calling. I deliberately did not use a vector database or traditional RAG because the entire policy corpus is only a few kilobytes and fits comfortably in the model context. Full-context grounding avoids chunking, embedding, retrieval and reranking failure modes, while making cross-policy reasoning easier.
>
> Python acts as the deterministic control layer. It validates tool names and arguments, checks that IDs came from the user’s query, prevents unauthorized actions, protects against duplicate actions, validates the structured final answer and constructs the source field from actual evidence.
>
> Gemini is used through the `GEMINI_API_KEY` environment variable. The key is never hard-coded or committed. The model can be changed through `MODEL_NAME`, and OpenAI is supported as an optional provider.
>
> The final system returns the exact JSON structure required by the exam. It also includes tests, evaluation metrics, an optional tool trace and an offline replay page for the viva.

### 3. Problem and requirements

The assistant receives a student’s natural-language query and must produce a grounded response. The examiner supplies 14 policy documents, sample Q&A data and seven mock backend functions.

The application must:

- Use policy documents for static university rules.
- Use backend tools for live or student-specific values.
- Handle mixed and multi-step queries.
- Avoid hallucinating unsupported facts.
- Protect action tools.
- Produce the exact required JSON list.
- Run through the required CLI command.
- Be evaluated and explained during the viva.

### 4. Proposed architecture

```text
Natural-language query
        ↓
LLM with all 14 policy documents and tool schemas
        ↓
Document lookup, tool call, or mixed reasoning
        ↓
Python safety and argument validation
        ↓
Provided backend tool execution
        ↓
Tool result returned to the agent
        ↓
Structured final_answer function
        ↓
Python validation and source construction
        ↓
results.json
```

The central design principle is:

> The LLM decides what may be needed. Python decides what is allowed and executes it.

### 5. Why full-context instead of RAG?

RAG means Retrieval-Augmented Generation. A traditional RAG pipeline chunks documents, creates embeddings, stores vectors, retrieves relevant chunks and passes them to the LLM.

I considered a hybrid RAG plus tools architecture, but rejected RAG for this exam because:

- The corpus contains only 14 short documents.
- The documents fit comfortably into the context window.
- Cross-policy reasoning is easier with all documents available.
- There is no embedding dependency.
- There is no vector database to configure.
- There is no chunk-size or retrieval-threshold tuning.
- Retrieval could return incomplete or incorrect policy context.
- The approach is faster to implement and easier to defend in a 2.5-hour practical.

If the corpus grows to thousands of documents, I would introduce RAG while keeping the tool and safety layers.

### 6. Why this is agentic AI

Agentic AI can understand a goal, select actions, use tools, observe results and continue toward a final answer.

CareerPilot is agentic because it does not only generate text. It can decide that a live backend function is required, call that function, receive the result and reason over it.

### 7. ReAct and tool calling

ReAct means Reasoning and Acting. The agent alternates between reasoning, acting through a tool, observing the result and reasoning again.

Example:

```text
Question: Can P3004 register for NimbusSoft?
Action: check_eligibility(P3004)
Observation: CRP hours are insufficient.
Policy reasoning: The CRP policy requires 32 completed hours.
Answer: Registration cannot proceed.
```

Native function calling gives the model structured function names and arguments. Python validates and executes the function rather than trusting the model to perform the side effect.

### 8. Implementation layers

#### Policy layer

All 14 `.txt` files are loaded recursively and inserted into the system prompt.

#### LLM layer

Gemini performs query understanding, tool selection, argument generation, policy reasoning and final answer generation.

#### Tool layer

The seven supplied functions provide eligibility, drive, application, registration, withdrawal and ticket operations.

#### Safety layer

Python applies ID validation, action protection, required-argument validation, idempotence and source validation.

#### Output layer

The final answer is validated and converted into the exact examiner-required JSON format.

### 9. API key and provider design

The Gemini key is supplied through the environment:

```bash
export GEMINI_API_KEY="your-key"
```

The key is never written into Python files, committed to Git or included in the replay page.

The model can be changed without changing the architecture:

```bash
export MODEL_NAME="gemini-3.5-flash-lite"
```

OpenAI remains an optional provider through the adapter. Gemini is currently accessed through a standard HTTP request, so the core Gemini path does not depend on a separate Google SDK.

If the API key is missing, invalid or rate-limited, the system returns a safe fallback with `source: none` instead of inventing an answer.

### 10. Safety and hallucination control

The system uses:

- Grounding instructions.
- No invented IDs, dates, fees or policies.
- `no_answer=true` for unsupported questions.
- `needs_clarification=true` for incomplete questions.
- Structured `final_answer` output.
- Python schema validation.
- Validated document filenames.
- Actual successful tool-call tracking.
- ID grounding guards.
- Action guards.
- Idempotence caching.
- An eight-step agent limit.
- Safe API and tool fallbacks.

### 11. Evaluation plan

Metrics considered include:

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

Latency is the time from request start until the complete answer is returned. The evaluator records it with `time.perf_counter()`.

TTFT means Time To First Token. It requires streaming and measures the time until the first token arrives.

This implementation uses non-streaming Gemini generation, so it reports end-to-end latency rather than true TTFT. I would not claim a TTFT number without streaming instrumentation.

### 13. Replay and demonstration layer

The optional replay page reads saved results, evaluation output, traces, Q&A expectations and policy documents. It never calls the LLM, backend tools or network.

This is useful during the oral exam because the live API could be affected by Wi-Fi, API keys or free-tier limits. The replay gives a deterministic record of the system’s behavior.

## Part II: Viva revision and demonstration guide

### 14. Three basic demonstrations

#### Document lookup

```text
What are the basic eligibility rules to sit for placements?
```

Expected behavior:

```text
Read placement_eligibility.txt
Do not call a backend tool
Return document: placement_eligibility.txt
```

#### Live tool calling

```text
What is the status of the NimbusSoft drive?
```

Expected behavior:

```text
Call check_drive_status
Use the returned live status
Return tool: check_drive_status
```

#### Ambiguity handling

```text
Can I register?
```

Expected behavior:

```text
Ask for student ID and company/drive
Do not call register_for_drive
Return source: none
```

### 15. Code-flow walkthrough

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

### 16. Most likely viva questions

#### Why did you choose an agent?

Some queries need live backend functions and some need multiple sequential steps. A normal chatbot cannot reliably perform these operations.

#### Why native function calling?

It provides structured function names and arguments instead of fragile keyword parsing.

#### Why execute tools in Python?

The model should not directly control side effects. Python validates permission and arguments before execution.

#### Why not multiple agents?

Multiple agents add coordination overhead, latency and more failure points. One bounded agent is enough for this problem.

#### Why not fine-tuning?

The dataset is too small, policies should remain editable, and dynamic values still need tools.

#### How do you handle mixed questions?

The agent calls the necessary tools, receives live results, applies relevant policy documents and then produces a grounded answer.

#### How do you prevent false sources?

Python builds the source from actual valid documents and successful tool calls instead of trusting the model’s source claim.

#### What happens if the API fails?

The system returns a safe fallback with `source: none` and does not pretend to know the answer.

#### What happens if the tool fails?

The agent receives an error result and either explains that the request could not be confirmed or safely falls back. The failed tool is not cited as successful evidence.

#### What is the biggest limitation?

The backend is fictional mock data and the free Gemini tier can impose rate limits. The offline replay reduces this risk during the viva.

### 17. Final answer to memorize

> I designed Atlas CareerPilot as a full-context, native function-calling agent with deterministic Python guardrails. The 14 short policies fit comfortably in the model context, so I intentionally eliminated RAG, embeddings and vector storage for this exam because they would introduce unnecessary retrieval and setup failure modes. Dynamic student and drive values come only from the seven supplied backend tools. Python validates IDs, required arguments, action intent, duplicate actions and final output. The source field is constructed from actual successful evidence rather than trusted from the model. Unsupported and ambiguous queries abstain or clarify. Gemini is accessed using the `GEMINI_API_KEY` environment variable and is never hard-coded. I evaluate correctness, source attribution, tool selection, safety, abstention, JSON validity and latency. The system also includes an offline replay page, so the architecture and recorded results can be demonstrated without relying on the live API during the viva.

### 18. Presentation order

```text
1. Show project structure in VS Code.
2. Show prompts.py and the grounding instructions.
3. Show agent.py and the bounded tool loop.
4. Show tools.py and the safety guards.
5. Run one document query in the terminal.
6. Run one live tool query.
7. Run one ambiguous query.
8. Run the automated tests.
9. Open the polished browser interface.
10. Show the offline replay page for recorded evidence.
```
