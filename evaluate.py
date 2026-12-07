"""Compare retrieval and answer quality on the labeled demo questions."""

import argparse
import json

from answers import answer
from retrieval import Index, load_passages
from server import ROOT


def evaluate(index, cases, strategy, model=None):
    supported = sum(case["source"] is not None for case in cases)
    recall = reciprocal = correct = abstained = fallbacks = 0
    misses = []
    for case in cases:
        result = answer(index, case["question"], strategy, model)
        fallbacks += result["notice"] is not None
        ranked = [p["id"] for p in result["passages"]]
        source = case["source"]
        if source is None:
            passed = result["abstained"]
            abstained += passed
        else:
            if source in ranked:
                recall += 1
                reciprocal += 1 / (ranked.index(source) + 1)
            passed = any(row["source"] == source and case["phrase"].casefold() in row["quote"].casefold()
                         for row in result["evidence"])
            correct += passed
        if not passed:
            misses.append(case["question"])
    return {
        "recall_at_3": recall / supported,
        "mrr_at_3": reciprocal / supported,
        "evidence_match": correct / supported,
        "unsupported_abstention": abstained / (len(cases) - supported),
        "model_fallbacks": fallbacks,
        "misses": misses,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Local Ollama model name")
    args = parser.parse_args()
    cases = json.loads((ROOT / "benchmark.json").read_text(encoding="utf-8"))
    index = Index(load_passages(ROOT / "corpus"))
    print(json.dumps({strategy: evaluate(index, cases, strategy, args.model)
                      for strategy in ("bm25", "hybrid")}, indent=2))


if __name__ == "__main__":
    main()
