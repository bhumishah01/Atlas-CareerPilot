import argparse
import json
from pathlib import Path

from agent import answer_query


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--trace-out", help="optional path for the replay trace; does not change results.json")
    args = ap.parse_args()
    queries = json.load(open(args.queries, encoding="utf-8"))
    results = []
    traces = []
    for query in queries:
        try:
            results.append(answer_query(query, trace_sink=traces if args.trace_out else None))
        except Exception as exc:
            results.append({"query": query, "answer": "System error while answering.", "source": "none", "confidence_or_reasoning": f"exception: {exc}"})
            if args.trace_out:
                traces.append({"query": str(query), "steps": [{"event": "batch_exception", "reason": str(exc)}], "latency_ms": None, "llm_calls": 0})
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False)
    if args.trace_out:
        with open(args.trace_out, "w", encoding="utf-8") as handle:
            json.dump(traces, handle, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
