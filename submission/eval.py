"""Practice-set evaluator. Run with an API key from the project directory."""
import csv
import json
import time
from collections import defaultdict
from pathlib import Path

from agent import answer_query


def main():
    root = Path(__file__).resolve().parent
    qna_path = root / "qna.csv"
    if not qna_path.exists():
        raise SystemExit("qna.csv is not present in the project directory")
    rows = list(csv.DictReader(qna_path.open(encoding="utf-8")))
    results = []
    source_matches = 0
    tool_matches = 0
    by_type = defaultdict(lambda: {"count": 0, "source_matches": 0, "tool_matches": 0})
    failures = []
    for row in rows:
        start = time.perf_counter()
        actual = answer_query(row["query"], root=root)
        actual["latency_seconds"] = round(time.perf_counter() - start, 4)
        actual["expected_source"] = row["source"]
        actual["type"] = row["type"]
        source_matches += int(actual["source"] == row["source"])
        expected_tools = sorted(part.removeprefix("tool: ") for part in row["source"].split(" + ") if part.startswith("tool: "))
        actual_tools = sorted(part.removeprefix("tool: ") for part in actual["source"].split(" + ") if part.startswith("tool: "))
        tool_match = int(expected_tools == actual_tools)
        tool_matches += tool_match
        bucket = by_type[row["type"]]
        bucket["count"] += 1
        bucket["source_matches"] += int(actual["source"] == row["source"])
        bucket["tool_matches"] += tool_match
        if actual["source"] != row["source"]:
            failures.append({"query": row["query"], "expected_source": row["source"], "actual_source": actual["source"], "answer": actual["answer"]})
        results.append(actual)
    summary = {
        "count": len(rows),
        "source_matches": source_matches,
        "source_match_rate": source_matches / len(rows) if rows else 0,
        "tool_selection_matches": tool_matches,
        "tool_selection_match_rate": tool_matches / len(rows) if rows else 0,
        "average_latency_seconds": sum(r["latency_seconds"] for r in results) / len(results) if results else 0,
        "by_type": dict(by_type),
        "failures": failures,
        "results": results,
    }
    (root / "eval_results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()
