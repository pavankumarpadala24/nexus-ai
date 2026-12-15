"""Local, single-operator MCP bridge to the authenticated transaction API.

Never register these write tools with an autonomous model.
"""
from typing import Annotated, Literal

import httpx
from fastmcp import FastMCP
from pydantic import Field


API_URL = "http://127.0.0.1:8000"


def create_transaction_server(token: str, *, transport=None, idempotency_key=None):
    """Bind one operator credential outside tool arguments.

    transport is a trusted Python test seam, not an MCP argument.
    """
    server = FastMCP("NexusAI Transactions")

    def post(path, payload, expected_status):
        if not token or any(ch.isspace() for ch in token):
            return {"ok": False, "error": "authentication_required"}

        headers = {"Authorization": f"Bearer {token}"}
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        try:
            with httpx.Client(
                base_url=API_URL,
                headers=headers,
                follow_redirects=False,
                trust_env=False,
                timeout=15.0,
                transport=transport,
            ) as client:
                response = client.post(path, json=payload)
        except httpx.RequestError:
            # The server might have committed before the connection failed.
            return {"ok": False, "error": "outcome_unknown",
                    "message": "Verify ticket state before retrying."}

        errors = {400: "invalid_request", 401: "authentication_required",
                  403: "access_denied", 404: "not_found", 409: "conflict",
                  422: "invalid_request"}
        if response.status_code in errors:
            return {"ok": False, "error": errors[response.status_code],
                    "status_code": response.status_code}
        if response.status_code != expected_status:
            return {"ok": False, "error": "outcome_unknown",
                    "status_code": response.status_code,
                    "message": "Unexpected API response. Verify before retrying."}
        try:
            data = response.json()
        except ValueError:
            data = None
        if (not isinstance(data, dict)
                or type(data.get("ticket_id")) is not int
                or data.get("status") not in {"pending", "approved", "rejected", "completed"}):
            return {"ok": False, "error": "outcome_unknown",
                    "message": "Invalid API response. Verify before retrying."}
        return {"ok": True, "data": data}

    @server.tool
    def create_gpu_request(
        project_id: str,
        asset_id: str,
        description: Annotated[str, Field(min_length=5, max_length=2000)],
    ) -> dict:
        """Create a pending GPU ticket for the authenticated operator."""
        return post("/transactions/requests", {
            "project_id": project_id, "asset_id": asset_id,
            "description": description,
        }, 201)

    @server.tool
    def review_gpu_request(
        ticket_id: Annotated[int, Field(gt=0)],
        stage: Literal["manager", "finance"],
        decision: Literal["approved", "rejected"],
    ) -> dict:
        """Submit one human manager or finance review. API authorizes the actor."""
        return post(f"/transactions/requests/{ticket_id}/review", {
            "stage": stage, "decision": decision,
        }, 200)

    @server.tool
    def allocate_gpu(ticket_id: Annotated[int, Field(gt=0)]) -> dict:
        """Allocate a GPU for an approved ticket. API requires an admin."""
        return post(f"/transactions/requests/{ticket_id}/allocate", {}, 200)

    return server
