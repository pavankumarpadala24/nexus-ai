"""Authenticated dashboard read models; existing transaction routes handle writes."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from src.auth.dependencies import current_user
from src.database.connection import get_connection
from src.rag.corrective import corrective_search

router = APIRouter(prefix='/dashboard', tags=['Dashboard'])

# All parameters come from the verified principal, never the request body.
# Finance managers see cross-department requests only after manager approval,
# and only if finance review is required. Cross-department audit stays private.
TICKET_SCOPE = """(
    %s = 'admin' OR t.employee_id = %s OR
    (%s = 'manager' AND e.department_id = %s) OR
    (%s = 'manager' AND %s = 'D004' AND d.quoted_cost > 1000000
      AND EXISTS (SELECT 1 FROM approvals a WHERE a.ticket_id = t.id
          AND a.stage = 'manager' AND a.decision = 'approved'))
)"""
AUDIT_SCOPE = """(%s = 'admin' OR t.employee_id = %s OR
    (%s = 'manager' AND e.department_id = %s))"""


def rows(sql, args=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()


@router.get('/inventory')
def inventory(principal=Depends(current_user)):
    return rows("""SELECT id, name, cost, status FROM assets
                   WHERE category = 'GPU' ORDER BY cost, id""")


@router.get('/projects')
def projects(principal=Depends(current_user)):
    return rows("""SELECT p.id, p.name FROM project_assignments pa
        JOIN projects p ON p.id = pa.project_id
        WHERE pa.employee_id = %s AND p.status = 'active'
        AND p.department_id = %s ORDER BY p.id""",
        (principal.employee_id, principal.department_id))


@router.get('/tickets')
def tickets(principal=Depends(current_user)):
    r, eid, dept = principal.role, principal.employee_id, principal.department_id
    return rows("""SELECT t.id, t.employee_id, t.asset_id, t.status,
        d.project_id, d.quoted_cost,
        EXISTS (SELECT 1 FROM approvals a WHERE a.ticket_id = t.id
            AND a.stage = 'manager' AND a.decision = 'approved') AS manager_approved,
        EXISTS (SELECT 1 FROM approvals a WHERE a.ticket_id = t.id
            AND a.stage = 'finance' AND a.decision = 'approved') AS finance_approved,
        (d.quoted_cost > 1000000) AS finance_required,
        (e.department_id = %s) AS same_department
        FROM tickets t JOIN gpu_request_details d ON d.ticket_id = t.id
        JOIN employees e ON e.id = t.employee_id WHERE """ + TICKET_SCOPE +
        ' ORDER BY t.id DESC LIMIT 100', (dept, r, eid, r, dept, r, dept))


@router.get('/audit')
def audit(principal=Depends(current_user)):
    r, eid, dept = principal.role, principal.employee_id, principal.department_id
    return rows("""SELECT l.ticket_id, l.actor_id, l.action, l.created_at
        FROM audit_logs l JOIN tickets t ON t.id = l.ticket_id
        JOIN employees e ON e.id = t.employee_id WHERE """ + AUDIT_SCOPE +
        ' ORDER BY l.id DESC LIMIT 100', (r, eid, r, dept))


class PolicyQuestion(BaseModel):
    query: str = Field(min_length=1, max_length=500)


@router.post('/policies')
def policies(question: PolicyQuestion, principal=Depends(current_user)):
    if not question.query.strip():
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail='Question must not be blank')
    return corrective_search(question.query, top_k=3)
