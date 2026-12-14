import json
from pathlib import Path

from evaluation.evaluate_retrieval import (
    validate_corpus,
    evaluate
)

from src.rag.retriever import (
    dense_search,
    sparse_search,
    hybrid_search
)

from src.rag.reranker import reranked_search


def main():
    validate_corpus()

    methods = {
        "dense": dense_search,
        "bm25": sparse_search,
        "hybrid": hybrid_search,
        "hybrid_reranked": reranked_search
    }

    report = {}

    for name, search in methods.items():

        # Warm up before measuring latency.
        search("GPU allocation policy", top_k=3)

        report[name] = evaluate(search, top_k=3)

    print(json.dumps(report, indent=2))

    output = Path(
        "evaluation/retrieval_results.json"
    )

    output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nResults saved to:", output)


if __name__ == "__main__":
    main()
