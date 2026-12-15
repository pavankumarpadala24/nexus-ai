from contextlib import contextmanager
import pytest
from src.database.connection import get_connection
from src.services import transactions as tx


@pytest.fixture
def database(monkeypatch):
    with get_connection() as conn:
        with conn.transaction(force_rollback=True):
            @contextmanager
            def test_connection():
                with conn.transaction():
                    yield conn
            monkeypatch.setattr(tx, 'get_connection', test_connection)
            yield conn


def request_gpu():
    return tx.create_request('E001', 'P001', 'A002', 'GPU required for LLM project')


def test_create_request(database):
    result = request_gpu()
    assert result['status'] == 'pending'
    assert result['finance_required'] is True


def test_unassigned_project(database):
    with pytest.raises(tx.TransactionError, match='No active project assignment'):
        tx.create_request('E001', 'P003', 'A002', 'GPU request')


def test_unavailable_asset(database):
    with pytest.raises(tx.TransactionError, match='Asset unavailable'):
        tx.create_request('E001', 'P001', 'A003', 'Unavailable GPU request')


def test_cross_department_approval(database):
    ticket = request_gpu()['ticket_id']
    with pytest.raises(tx.TransactionError) as exc:
        tx.review_request('E005', ticket, 'manager', 'approved')
    assert exc.value.status_code == 403


def test_finance_before_manager(database):
    ticket = request_gpu()['ticket_id']
    with pytest.raises(tx.TransactionError, match='Manager approval required first'):
        tx.review_request('E006', ticket, 'finance', 'approved')


def test_finance_required(database):
    ticket = request_gpu()['ticket_id']
    result = tx.review_request('E002', ticket, 'manager', 'approved')
    assert result['status'] == 'pending'
    with pytest.raises(tx.TransactionError, match='Ticket is not approved'):
        tx.allocate_gpu('E004', ticket)


def test_employee_cannot_allocate(database):
    ticket = request_gpu()['ticket_id']
    with pytest.raises(tx.TransactionError) as exc:
        tx.allocate_gpu('E001', ticket)
    assert exc.value.status_code == 403


def test_complete_gpu_allocation(database):
    ticket = request_gpu()['ticket_id']
    tx.review_request('E002', ticket, 'manager', 'approved')
    result = tx.review_request('E006', ticket, 'finance', 'approved')
    assert result['status'] == 'approved'
    result = tx.allocate_gpu('E004', ticket)
    assert result['status'] == 'completed'
    with database.cursor() as cur:
        cur.execute('SELECT status FROM assets WHERE id = %s', ('A002',))
        assert cur.fetchone()['status'] == 'allocated'
        cur.execute('SELECT COUNT(*) AS count FROM audit_logs WHERE ticket_id = %s', (ticket,))
        assert cur.fetchone()['count'] == 4


def test_rejected_request(database):
    ticket = request_gpu()['ticket_id']
    result = tx.review_request('E002', ticket, 'manager', 'rejected')
    assert result['status'] == 'rejected'
    with pytest.raises(tx.TransactionError, match='Ticket is not approved'):
        tx.allocate_gpu('E004', ticket)


def test_duplicate_request(database):
    request_gpu()
    with pytest.raises(tx.TransactionError, match='Duplicate active request'):
        request_gpu()
