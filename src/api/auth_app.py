from dataclasses import asdict

from fastapi import FastAPI, Depends, HTTPException

from src.auth.dependencies import (
    current_user,
    require_admin
)

from src.auth.rbac import can_view_employee
from src.database.repository import get_employee


app = FastAPI(
    title="NexusAI Enterprise API",
    version="0.9.0"
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/auth/me")
def profile(principal=Depends(current_user)):
    return asdict(principal)


@app.get("/auth/admin/check")
def admin_check(principal=Depends(require_admin)):
    return {"authorized": True}


@app.get("/auth/employees/{employee_id}")
def employee_profile(
    employee_id: str,
    principal=Depends(current_user)
):

    employee = get_employee(employee_id)

    if not employee or not can_view_employee(
        principal,
        employee["id"],
        employee["department_id"]
    ):
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return {
        "id": employee["id"],
        "name": employee["name"],
        "department_id": employee["department_id"],
        "role": employee["role"]
    }

from src.api.transaction_routes import router as transaction_router

app.include_router(transaction_router)

# Phase 13: request observability
from src.observability.request_logging import (
    RequestLoggingMiddleware, configure_request_logging
)

configure_request_logging()
app.add_middleware(RequestLoggingMiddleware)
