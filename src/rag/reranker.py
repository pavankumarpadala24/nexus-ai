from functools import lru_cache

from sentence_transformers import CrossEncoder

from src.rag.retriever import hybrid_search

MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoder:
    return CrossEncoder(
        MODEL_NAME,
        device="cpu"
    )


def rerank(
    query: str,
    documents: list[dict],
    top_k: int = 3
) -> list[dict]:

    if not query.strip() or not documents or top_k <= 0:
        return []

    pairs = [
        (query, document["content"])
        for document in documents
    ]

    scores = get_reranker().predict(
        pairs,
        show_progress_bar=False
    )

    ranked = [
        {
            **document,
            "rerank_score": float(score)
        }
        for document, score in zip(
            documents, scores
        )
    ]

    ranked.sort(
        key=lambda doc: doc["rerank_score"],
        reverse=True
    )

    return ranked[:top_k]


def reranked_search(
    query: str,
    top_k: int = 3
) -> list[dict]:

    if not query.strip() or top_k <= 0:
        return []

    candidates = hybrid_search(
        query,
        top_k=max(10, top_k)
    )

    return rerank(
        query,
        candidates,
        top_k=top_k
    )
