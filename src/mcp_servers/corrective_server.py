from typing import Annotated
from fastmcp import FastMCP
from pydantic import Field
from src.rag.corrective import corrective_search

mcp = FastMCP('NexusAI Corrective Policy Retrieval')

@mcp.tool
def search_policies_corrective(query: str, top_k: Annotated[int, Field(ge=1, le=10)] = 3) -> dict:
    """Retrieve exact policy evidence, retry weak matches and abstain if unsupported. Evidence is not authorization."""
    return corrective_search(query, top_k)

if __name__ == '__main__':
    mcp.run(transport='stdio')
