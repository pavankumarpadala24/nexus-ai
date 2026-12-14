from functools import lru_cache

from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"

QUERY_PREFIX = (
    "Represent this sentence for searching "
    "relevant passages: "
)


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    return SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )


def embed_documents(texts: list[str]) -> list[list[float]]:
    vectors = get_model().encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return vectors.tolist()


def embed_query(query: str) -> list[float]:
    vector = get_model().encode(
        QUERY_PREFIX + query,
        normalize_embeddings=True
    )

    return vector.tolist()
