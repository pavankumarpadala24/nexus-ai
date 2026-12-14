import json
import re
from collections import defaultdict

from rank_bm25 import BM25Okapi

from src.database.connection import get_connection
from src.rag.embeddings import embed_query


def tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", text.lower())


def dense_search(query: str, top_k: int = 10) -> list[dict]:
    vector = json.dumps(embed_query(query))

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    id,
                    source,
                    chunk_number,
                    content,
                    1 - (embedding <=> %s::vector)
                        AS similarity
                FROM document_chunks
                ORDER BY embedding <=> %s::vector, id
                LIMIT %s
            """, (vector, vector, top_k))

            return cur.fetchall()


def sparse_search(query: str, top_k: int = 10) -> list[dict]:
    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT id, source, chunk_number, content
                FROM document_chunks
                ORDER BY id
            """)

            chunks = cur.fetchall()

    if not chunks:
        return []

    corpus = [
        tokenize(chunk["content"])
        for chunk in chunks
    ]

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    bm25 = BM25Okapi(corpus)
    scores = bm25.get_scores(query_tokens)

    candidates = [
        i for i, tokens in enumerate(corpus)
        if set(query_tokens).intersection(tokens)
    ]

    ranked = sorted(
        candidates,
        key=lambda i: scores[i],
        reverse=True
    )[:top_k]

    return [
        {
            **chunks[i],
            "bm25_score": float(scores[i])
        }
        for i in ranked
    ]


def reciprocal_rank_fusion(
    ranked_lists: list[list[dict]],
    top_k: int = 5,
    k: int = 60
) -> list[dict]:

    scores = defaultdict(float)
    documents = {}

    for results in ranked_lists:
        for rank, document in enumerate(results, 1):

            doc_id = document["id"]

            documents[doc_id] = document
            scores[doc_id] += 1 / (k + rank)

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )[:top_k]

    return [
        {
            **documents[doc_id],
            "rrf_score": scores[doc_id]
        }
        for doc_id in ranked_ids
    ]


def hybrid_search(
    query: str,
    top_k: int = 5
) -> list[dict]:

    if not query.strip():
        return []

    candidates = max(10, top_k)

    dense = dense_search(query, candidates)
    sparse = sparse_search(query, candidates)

    return reciprocal_rank_fusion(
        [dense, sparse],
        top_k=top_k
    )
