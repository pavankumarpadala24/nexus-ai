from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from src.auth.dependencies import current_user
from src.services.transactions import create_request, review_request, allocate_gpu, TransactionError
from src.services.idempotency import execute_once

router = APIRouter(prefix='/transactions', tags=['Enterprise Transactions'])


class GPURequest(BaseModel):
    project_id: str
    asset_id: str
    description: str = Field(min_length=5, max_length=2000)


class ApprovalRequest(BaseModel):
    stage: Literal['manager', 'finance']
    decision: Literal['approved', 'rejected']


def execute(function, actor_id, key, *args):
    try:
        return execute_once(function, actor_id, key, *args)
    except TransactionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post('/requests', status_code=201)
def request_gpu(request: GPURequest, principal=Depends(current_user),
                idempotency_key: str | None = Header(default=None, alias='Idempotency-Key')):
    return execute(create_request, principal.employee_id, idempotency_key,
                   request.project_id, request.asset_id, request.description)


@router.post('/requests/{ticket_id}/review')
def review_gpu(ticket_id: int, request: ApprovalRequest, principal=Depends(current_user),
               idempotency_key: str | None = Header(default=None, alias='Idempotency-Key')):
    return execute(review_request, principal.employee_id, idempotency_key,
                   ticket_id, request.stage, request.decision)


@router.post('/requests/{ticket_id}/allocate')
def allocate(ticket_id: int, principal=Depends(current_user),
             idempotency_key: str | None = Header(default=None, alias='Idempotency-Key')):
    return execute(allocate_gpu, principal.employee_id, idempotency_key, ticket_id)
