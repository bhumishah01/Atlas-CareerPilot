import argparse
import json
from pathlib import Path

from agent import answer_query


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    queries = json.load(open(args.queries, encoding="utf-8"))
    results = []
    for query in queries:
        try:
            results.append(answer_query(query))
        except Exception as exc:
            results.append({"query": query, "answer": "System error while answering.", "source": "none", "confidence_or_reasoning": f"exception: {exc}"})
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
