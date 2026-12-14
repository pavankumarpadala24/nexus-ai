from src.rag.retriever import (
    tokenize,
    reciprocal_rank_fusion,
    hybrid_search
)


def test_tokenization():
    assert tokenize("GPU Allocation!") == [
        "gpu", "allocation"
    ]


def test_rrf_rewards_shared_documents():
    first = [
        {"id": 1},
        {"id": 2}
    ]

    second = [
        {"id": 3},
        {"id": 2}
    ]

    results = reciprocal_rank_fusion(
        [first, second]
    )

    assert results[0]["id"] == 2


def test_rrf_deduplication():
    results = reciprocal_rank_fusion([
        [{"id": 1}],
        [{"id": 1}]
    ])

    assert len(results) == 1


def test_rrf_top_k():
    results = reciprocal_rank_fusion(
        [[{"id": 1}, {"id": 2}]],
        top_k=1
    )

    assert len(results) == 1


def test_rrf_empty_results():
    assert reciprocal_rank_fusion([]) == []


def test_blank_query():
    assert hybrid_search(" ") == []
