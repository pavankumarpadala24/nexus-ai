from fastmcp import FastMCP
from pydantic import Field
from typing import Annotated

from src.rag.retriever import dense_search
from src.rag.reranker import reranked_search

from src.knowledge_graph.queries import (
    get_department_managers,
    get_department_projects,
    get_available_gpus
)

mcp = FastMCP("NexusAI Knowledge Server")


@mcp.tool
def search_policies(
    query: str,
    top_k: Annotated[int, Field(ge=1, le=10)] = 3,
    use_reranking: bool = False
) -> dict:
    """Retrieve enterprise policy passages with sources."""

    if not query.strip():
        return {"documents": []}

    search = (
        reranked_search
        if use_reranking
        else dense_search
    )

    results = search(query, top_k)

    return {
        "documents": [
            {
                "source": row["source"],
                "chunk_number": row["chunk_number"],
                "content": row["content"]
            }
            for row in results
        ]
    }


@mcp.tool
def find_department_managers(employee_id: str) -> dict:
    """Find managers in the employee's department."""

    return {
        "managers": get_department_managers(
            employee_id
        )
    }


@mcp.tool
def find_department_projects(employee_id: str) -> dict:
    """Find active projects belonging to the department."""

    return {
        "projects": get_department_projects(
            employee_id
        )
    }


@mcp.tool
def find_available_gpus() -> dict:
    """Find available GPU assets using SPARQL."""

    return {
        "assets": get_available_gpus()
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
