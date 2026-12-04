# Atlas CareerPilot — Exam Submission

This folder is the clean, self-contained exam submission for the Smart Placement & Internship Cell Assistant.

## Required run command

From this folder:

```bash
python3 -m pip install -r requirements.txt
export GEMINI_API_KEY="your_key_here"
python3 run.py --queries queries.json --out results.json
```

The examiner supplies the held-out `queries.json`. Each result is a JSON list with exactly these fields:

```json
{
  "query": "...",
  "answer": "...",
  "source": "document: file.txt | tool: function_name | ... | none",
  "confidence_or_reasoning": "..."
}
```

## What is included

- `run.py`: required CLI entry point.
- `agent.py`, `llm.py`, `prompts.py`, `tools.py`: implementation modules.
- `docs/`: the 14 supplied policy documents used as full-context evidence.
- `tools_stub.py`: supplied mock backend used for local testing; the examiner may replace it with their copy.
- `requirements.txt`: runtime dependency declaration.
- `WRITEUP.md`: one-page architecture and design explanation.
- `eval.py`, `qna.csv`, `tests/`: development and evaluation support.

## Design summary

The solution is a full-context policy-grounded LLM agent with native function calling and deterministic Python guardrails. It does not use a vector database, fine-tuning, or multiple agents. The source field is built from actual documents and successful tool calls, not trusted from the model.

Never commit an API key. Set it only as an environment variable.
