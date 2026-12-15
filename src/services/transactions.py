from decimal import Decimal

from src.database.connection import get_connection

FINANCE_THRESHOLD = Decimal("1000000")


class TransactionError(Exception):
    def __init__(self, message, status_code=409):
        super().__init__(message)
        self.status_code = status_code


def fetch(cur, query, params):
    cur.execute(query, params)
    return cur.fetchone()


def get_actor(cur, employee_id):
    actor = fetch(cur, """SELECT id, role, department_id FROM employees
        WHERE id = %s FOR SHARE""", (employee_id,))
    if not actor:
        raise TransactionError("Unknown employee", 403)
    return actor


def audit(cur, actor_id, ticket_id, action):
    cur.execute("""INSERT INTO audit_logs (actor_id, ticket_id, action)
        VALUES (%s, %s, %s)""", (actor_id, ticket_id, action))


def validate_assignment(cur, employee, project_id):
    assignment = fetch(cur, """SELECT p.id FROM projects p
        JOIN project_assignments pa ON pa.project_id = p.id
        WHERE p.id = %s AND pa.employee_id = %s
        AND p.department_id = %s AND p.status = 'active'
        FOR SHARE OF p, pa""", (project_id, employee['id'], employee['department_id']))
    if not assignment:
        raise TransactionError("No active project assignment", 403)


def lock_asset(cur, asset_id):
    asset = fetch(cur, """SELECT id, category, cost, status FROM assets
        WHERE id = %s FOR UPDATE""", (asset_id,))
    if not asset:
        raise TransactionError("Asset not found", 404)
    if asset['category'] != 'GPU':
        raise TransactionError("Asset is not a GPU")
    return asset


def lock_ticket(cur, ticket_id):
    ticket = fetch(cur, """SELECT t.id, t.employee_id, t.asset_id, t.status,
        d.project_id, d.quoted_cost FROM tickets t
        JOIN gpu_request_details d ON d.ticket_id = t.id
        WHERE t.id = %s FOR UPDATE OF t, d""", (ticket_id,))
    if not ticket:
        raise TransactionError("GPU ticket not found", 404)
    return ticket


def approved_stages(cur, ticket_id):
    cur.execute("""SELECT stage FROM approvals WHERE ticket_id = %s
        AND decision = 'approved'""", (ticket_id,))
    return {row['stage'] for row in cur.fetchall()}


from contextlib import contextmanager


@contextmanager
def transaction_connection(conn=None):
    if conn is not None:
        yield conn
    else:
        with get_connection() as own_connection:
            yield own_connection


def create_request(actor_id, project_id, asset_id, description, *, _conn=None):
    with transaction_connection(_conn) as conn, conn.cursor() as cur:
        actor = get_actor(cur, actor_id)
        if actor['role'] not in ('employee', 'manager'):
            raise TransactionError("Request creation denied", 403)
        validate_assignment(cur, actor, project_id)
        asset = lock_asset(cur, asset_id)
        if asset['status'] != 'available':
            raise TransactionError("Asset unavailable")
        duplicate = fetch(cur, """SELECT id FROM tickets WHERE employee_id = %s
            AND asset_id = %s AND status IN ('pending', 'approved')""", (actor_id, asset_id))
        if duplicate:
            raise TransactionError("Duplicate active request")
        ticket = fetch(cur, """INSERT INTO tickets
            (employee_id, asset_id, description, status)
            VALUES (%s, %s, %s, 'pending') RETURNING id""",
            (actor_id, asset_id, description))
        ticket_id = ticket['id']
        cur.execute("""INSERT INTO gpu_request_details (ticket_id, project_id, quoted_cost)
            VALUES (%s, %s, %s)""", (ticket_id, project_id, asset['cost']))
        audit(cur, actor_id, ticket_id, 'REQUEST_CREATED')
        return {'ticket_id': ticket_id, 'status': 'pending',
                'finance_required': asset['cost'] > FINANCE_THRESHOLD}


def review_request(actor_id, ticket_id, stage, decision, *, _conn=None):
    if stage not in ('manager', 'finance'):
        raise TransactionError("Invalid approval stage", 400)
    if decision not in ('approved', 'rejected'):
        raise TransactionError("Invalid decision", 400)
    with transaction_connection(_conn) as conn, conn.cursor() as cur:
        actor = get_actor(cur, actor_id)
        if actor['role'] != 'manager':
            raise TransactionError("Manager role required", 403)
        ticket = lock_ticket(cur, ticket_id)
        requester = get_actor(cur, ticket['employee_id'])
        if actor_id == requester['id']:
            raise TransactionError("Self-approval forbidden", 403)
        if stage == 'manager' and actor['department_id'] != requester['department_id']:
            raise TransactionError("Department approval denied", 403)
        if stage == 'finance' and actor['department_id'] != 'D004':
            raise TransactionError("Finance approval denied", 403)
        if ticket['status'] != 'pending':
            raise TransactionError("Ticket is not pending")
        stages = approved_stages(cur, ticket_id)
        finance_required = ticket['quoted_cost'] > FINANCE_THRESHOLD
        if stage in stages:
            raise TransactionError("Stage already approved")
        if stage == 'finance':
            if not finance_required:
                raise TransactionError("Finance approval not required")
            if 'manager' not in stages:
                raise TransactionError("Manager approval required first")
            prior = fetch(cur, """SELECT approver_id FROM approvals
                WHERE ticket_id = %s AND stage = 'manager' AND decision = 'approved'""", (ticket_id,))
            if prior['approver_id'] == actor_id:
                raise TransactionError("Separate finance approver required", 403)
        cur.execute("""INSERT INTO approvals (ticket_id, approver_id, decision, stage)
            VALUES (%s, %s, %s, %s)""", (ticket_id, actor_id, decision, stage))
        if decision == 'rejected':
            status = 'rejected'
        else:
            stages.add(stage)
            complete = 'manager' in stages and (not finance_required or 'finance' in stages)
            status = 'approved' if complete else 'pending'
        cur.execute('UPDATE tickets SET status = %s WHERE id = %s', (status, ticket_id))
        audit(cur, actor_id, ticket_id, f'{stage.upper()}_{decision.upper()}')
        return {'ticket_id': ticket_id, 'status': status}


def allocate_gpu(actor_id, ticket_id, *, _conn=None):
    with transaction_connection(_conn) as conn, conn.cursor() as cur:
        actor = get_actor(cur, actor_id)
        if actor['role'] != 'admin':
            raise TransactionError("Admin role required", 403)
        ticket = lock_ticket(cur, ticket_id)
        if ticket['status'] != 'approved':
            raise TransactionError("Ticket is not approved")
        stages = approved_stages(cur, ticket_id)
        if 'manager' not in stages:
            raise TransactionError("Manager approval missing")
        requester = get_actor(cur, ticket['employee_id'])
        validate_assignment(cur, requester, ticket['project_id'])
        asset = lock_asset(cur, ticket['asset_id'])
        if asset['status'] != 'available':
            raise TransactionError("Asset unavailable")
        if asset['cost'] != ticket['quoted_cost']:
            raise TransactionError("Asset cost changed; new review required")
        if asset['cost'] > FINANCE_THRESHOLD and 'finance' not in stages:
            raise TransactionError("Finance approval missing")
        cur.execute("UPDATE assets SET status = 'allocated' WHERE id = %s", (asset['id'],))
        cur.execute("UPDATE tickets SET status = 'completed' WHERE id = %s", (ticket_id,))
        audit(cur, actor_id, ticket_id, 'GPU_ALLOCATED')
        return {'ticket_id': ticket_id, 'asset_id': asset['id'],
                'employee_id': requester['id'], 'status': 'completed'}
