"""Practice-set evaluator. Run with an API key from the project directory."""
import csv
import json
import time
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
    for row in rows:
        start = time.perf_counter()
        actual = answer_query(row["query"], root=root)
        actual["latency_seconds"] = round(time.perf_counter() - start, 4)
        actual["expected_source"] = row["source"]
        actual["type"] = row["type"]
        source_matches += int(actual["source"] == row["source"])
        results.append(actual)
    summary = {
        "count": len(rows),
        "source_matches": source_matches,
        "source_match_rate": source_matches / len(rows) if rows else 0,
        "average_latency_seconds": sum(r["latency_seconds"] for r in results) / len(results) if results else 0,
        "results": results,
    }
    (root / "eval_results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()
