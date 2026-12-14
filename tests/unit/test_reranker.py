from unittest.mock import Mock

import src.rag.reranker as module


def test_empty_documents():
    assert module.rerank("GPU", []) == []


def test_blank_query():
    assert module.rerank(
        "",
        [{"content": "GPU policy"}]
    ) == []


def test_reranking_order(monkeypatch):
    model = Mock()
    model.predict.return_value = [0.2, 0.9, 0.5]

    monkeypatch.setattr(
        module,
        "get_reranker",
        lambda: model
    )

    documents = [
        {"id": 1, "content": "Security"},
        {"id": 2, "content": "GPU allocation"},
        {"id": 3, "content": "Inventory"}
    ]

    results = module.rerank(
        "GPU policy",
        documents
    )

    assert [doc["id"] for doc in results] == [
        2, 3, 1
    ]


def test_top_k(monkeypatch):
    model = Mock()
    model.predict.return_value = [0.2, 0.9]

    monkeypatch.setattr(
        module,
        "get_reranker",
        lambda: model
    )

    results = module.rerank(
        "GPU",
        [
            {"content": "Laptop"},
            {"content": "GPU"}
        ],
        top_k=1
    )

    assert len(results) == 1
    assert results[0]["content"] == "GPU"


def test_hybrid_integration(monkeypatch):
    mock_search = Mock(
        return_value=[
            {"id": 1, "content": "GPU policy"}
        ]
    )

    model = Mock()
    model.predict.return_value = [0.95]

    monkeypatch.setattr(
        module, "hybrid_search", mock_search
    )

    monkeypatch.setattr(
        module, "get_reranker", lambda: model
    )

    results = module.reranked_search(
        "GPU", top_k=1
    )

    assert len(results) == 1
    assert results[0]["rerank_score"] == 0.95

    mock_search.assert_called_once_with(
        "GPU", top_k=10
    )
