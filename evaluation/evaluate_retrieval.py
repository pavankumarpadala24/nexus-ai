from statistics import mean
from time import perf_counter

from src.database.connection import get_connection
from src.rag.retriever import (
    dense_search,
    sparse_search,
    hybrid_search
)

DATASET = [
    {
        "question": "Who approves GPU allocations?",
        "source": "gpu_policy.txt"
    },
    {
        "question": "What approval is required for GPU assets costing more than one million INR?",
        "source": "gpu_policy.txt"
    },
    {
        "question": "Can API credentials be stored in source code?",
        "source": "security_policy.txt"
    },
    {
        "question": "What is the initial status of a service ticket?",
        "source": "ticket_policy.txt"
    },
    {
        "question": "How should repeated resource allocation requests be handled?",
        "source": "ticket_policy.txt"
    },
    {
        "question": "Can employees access other employees' service requests?",
        "source": "security_policy.txt"
    }
]


def validate_corpus():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT source FROM document_chunks"
            )
            sources = {
                row["source"] for row in cur.fetchall()
            }

    expected = {
        item["source"] for item in DATASET
    }

    missing = expected - sources

    if missing:
        raise RuntimeError(
            f"Missing indexed documents: {missing}"
        )


def reciprocal_rank(results, source):
    for rank, result in enumerate(results, 1):
        if result["source"] == source:
            return 1 / rank

    return 0.0


def evaluate(search_function, top_k=3):
    ranks = []
    latencies = []

    for item in DATASET:
        start = perf_counter()

        results = search_function(
            item["question"],
            top_k=top_k
        )

        elapsed = perf_counter() - start

        ranks.append(
            reciprocal_rank(
                results,
                item["source"]
            )
        )

        latencies.append(elapsed * 1000)

    return {
        "questions": len(DATASET),
        "mrr@3": round(mean(ranks), 4),
        "hit_rate@3": round(
            mean(rank > 0 for rank in ranks), 4
        ),
        "hit_rate@1": round(
            mean(rank == 1 for rank in ranks), 4
        ),
        "avg_latency_ms": round(
            mean(latencies), 2
        )
    }


if __name__ == "__main__":
    validate_corpus()

    print("NexusAI Retrieval Evaluation")
    print("=" * 60)

    # Warm up the embedding model before timing.
    dense_search("GPU resource allocation", top_k=1)

    for name, function in [
        ("Dense", dense_search),
        ("BM25", sparse_search),
        ("Hybrid", hybrid_search)
    ]:
        result = evaluate(function)

        print(f"\n{name}")
        for metric, value in result.items():
            print(f"  {metric}: {value}")

    print("\nEvaluation completed successfully.")
