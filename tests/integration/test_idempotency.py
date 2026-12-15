"""Real database tests use temporary synthetic assets and independent connections."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from fastmcp import Client

from src.database.connection import get_connection
from src.services import transactions as tx
from src.services.idempotency import execute_once


@pytest.fixture
def sample():
    uid = uuid4().hex
    asset = 'T' + uid[:7]
    prefix = 'phase11-' + uid + '-'
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""INSERT INTO assets (id, name, category, cost, status)
                VALUES (%s, %s, 'GPU', 500000, 'available')""", (asset, 'Test GPU ' + uid))
    try:
        yield asset, prefix
    finally:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('DELETE FROM transaction_idempotency WHERE idempotency_key LIKE %s', (prefix + '%',))
                for table in ('audit_logs', 'approvals', 'gpu_request_details'):
                    # Table names are a fixed local allowlist, not user input.
                    cur.execute(f'DELETE FROM {table} WHERE ticket_id IN (SELECT id FROM tickets WHERE asset_id = %s)', (asset,))
                cur.execute('DELETE FROM tickets WHERE asset_id = %s', (asset,))
                cur.execute('DELETE FROM assets WHERE id = %s', (asset,))


def create(sample, suffix='create', actor='E001', project='P001', description='Synthetic GPU request'):
    asset, prefix = sample
    return execute_once(tx.create_request, actor, prefix + suffix, project, asset, description)


def count(query, params):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()['n']


def approve(ticket, manager='E002'):
    assert tx.review_request(manager, ticket, 'manager', 'approved')['status'] == 'approved'


def parallel(*functions):
    barrier = Barrier(len(functions))
    def run(function):
        barrier.wait(timeout=10)
        try:
            return function()
        except tx.TransactionError as exc:
            return exc
    with ThreadPoolExecutor(max_workers=len(functions)) as pool:
        futures = [pool.submit(run, fn) for fn in functions]
        return [future.result(timeout=30) for future in futures]


def test_create_replay(sample):
    first = create(sample)
    assert create(sample) == first
    assert count('SELECT COUNT(*) AS n FROM tickets WHERE asset_id = %s', (sample[0],)) == 1
    assert count('SELECT COUNT(*) AS n FROM audit_logs WHERE ticket_id = %s', (first['ticket_id'],)) == 1


def test_key_payload_conflict(sample):
    create(sample)
    with pytest.raises(tx.TransactionError, match='different request'):
        create(sample, description='Different request payload')


def test_key_operation_conflict(sample):
    ticket = create(sample)['ticket_id']
    with pytest.raises(tx.TransactionError, match='different request'):
        execute_once(tx.allocate_gpu, 'E001', sample[1] + 'create', ticket)


def test_key_actor_scope(sample):
    first = create(sample)
    second = create(sample, actor='E003', project='P003')
    assert first['ticket_id'] != second['ticket_id']


def test_review_and_allocation_replay(sample):
    ticket = create(sample)['ticket_id']
    prefix = sample[1]
    args = (tx.review_request, 'E002', prefix + 'review', ticket, 'manager', 'approved')
    result = execute_once(*args)
    assert result['status'] == 'approved'
    assert execute_once(*args) == result
    args2 = (tx.allocate_gpu, 'E004', prefix + 'allocate', ticket)
    result2 = execute_once(*args2)
    assert result2['status'] == 'completed'
    assert execute_once(*args2) == result2
    # A replay is the original response, not a fresh status query.
    assert execute_once(*args)['status'] == 'approved'
    assert count('SELECT COUNT(*) AS n FROM audit_logs WHERE ticket_id = %s', (ticket,)) == 3


def test_rollback_and_retry(sample, monkeypatch):
    ticket = create(sample)['ticket_id']
    approve(ticket)
    key = sample[1] + 'allocate'
    original = tx.audit
    def fail_after_writes(*args):
        original(*args)
        raise RuntimeError('injected failure before commit')
    with monkeypatch.context() as patch:
        patch.setattr(tx, 'audit', fail_after_writes)
        with pytest.raises(RuntimeError, match='injected failure'):
            execute_once(tx.allocate_gpu, 'E004', key, ticket)
    assert count('SELECT COUNT(*) AS n FROM tickets WHERE id = %s AND status = %s', (ticket, 'approved')) == 1
    assert count('SELECT COUNT(*) AS n FROM assets WHERE id = %s AND status = %s', (sample[0], 'available')) == 1
    assert count('SELECT COUNT(*) AS n FROM audit_logs WHERE ticket_id = %s', (ticket,)) == 2
    assert count('SELECT COUNT(*) AS n FROM transaction_idempotency WHERE actor_id = %s AND idempotency_key = %s', ('E004', key)) == 0
    assert execute_once(tx.allocate_gpu, 'E004', key, ticket)['status'] == 'completed'


def test_concurrent_same_key(sample):
    a, b = parallel(lambda: create(sample), lambda: create(sample))
    assert isinstance(a, dict) and a == b
    assert count('SELECT COUNT(*) AS n FROM tickets WHERE asset_id = %s', (sample[0],)) == 1


def test_competing_allocations(sample):
    first = create(sample)['ticket_id']
    second = create(sample, actor='E003', project='P003')['ticket_id']
    approve(first)
    approve(second, 'E005')
    outcomes = parallel(
        lambda: execute_once(tx.allocate_gpu, 'E004', sample[1] + 'a', first),
        lambda: execute_once(tx.allocate_gpu, 'E004', sample[1] + 'b', second))
    assert sum(isinstance(outcome, dict) and outcome['status'] == 'completed' for outcome in outcomes) == 1
    failures = [outcome for outcome in outcomes if isinstance(outcome, tx.TransactionError)]
    assert len(failures) == 1 and failures[0].status_code == 409
    assert count('SELECT COUNT(*) AS n FROM tickets WHERE asset_id = %s AND status = %s', (sample[0], 'completed')) == 1


def test_invalid_key(sample):
    with pytest.raises(tx.TransactionError) as exc:
        create(sample, suffix='bad key')
    assert exc.value.status_code == 400


def test_api_header_replay(sample):
    # Identity is injected only in this test. JWT tests cover actual authentication.
    from src.api.auth_app import app
    from src.auth.dependencies import current_user
    from src.auth.rbac import Principal
    original = app.dependency_overrides.copy()
    app.dependency_overrides[current_user] = lambda: Principal('E001', 'Synthetic', 'D001', 'employee')
    try:
        with TestClient(app) as api:
            headers = {'Idempotency-Key': sample[1] + 'api'}
            body = {'project_id': 'P001', 'asset_id': sample[0], 'description': 'Synthetic GPU request'}
            first = api.post('/transactions/requests', headers=headers, json=body)
            second = api.post('/transactions/requests', headers=headers, json=body)
            assert first.status_code == second.status_code == 201
            assert first.json() == second.json()
            body['description'] = 'Changed request'
            assert api.post('/transactions/requests', headers=headers, json=body).status_code == 409
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original)


def test_mcp_forwards_key():
    from src.mcp_servers.transaction_server import create_transaction_server
    key = 'test-' + uuid4().hex
    def handler(request):
        assert request.headers['Idempotency-Key'] == key
        return httpx.Response(201, json={'ticket_id': 42, 'status': 'pending'})
    async def run():
        server = create_transaction_server('local-test-token', transport=httpx.MockTransport(handler), idempotency_key=key)
        async with Client(server) as client:
            result = await client.call_tool('create_gpu_request', {'project_id': 'P001', 'asset_id': 'A002', 'description': 'Synthetic request'})
            assert result.data['ok'] is True
    asyncio.run(run())
