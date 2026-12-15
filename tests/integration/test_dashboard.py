"""Real PostgreSQL scoped read-model tests with synthetic, rollback-only tickets."""
from contextlib import contextmanager
import pytest
from fastapi.testclient import TestClient
from src.api.dashboard_app import app
from src.api import dashboard_routes as dashboard
from src.auth.dependencies import current_user
from src.auth.rbac import Principal
from src.database.connection import get_connection
from src.services import transactions as tx

client = TestClient(app)


def test_dashboard_shell():
    response = client.get('/')
    assert response.status_code == 200
    assert 'GPU resource desk' in response.text
    assert "script-src 'self'" in response.headers['content-security-policy']
    assert client.get('/ui/dashboard.js').status_code == 200
    assert client.get('/ui/dashboard.css').status_code == 200


@pytest.mark.parametrize('method,path', [('get','inventory'),('get','projects'),('get','tickets'),('get','audit'),('post','policies')])
def test_dashboard_requires_auth(method,path):
    kwargs={'json':{'query':'GPU approval'}} if method=='post' else {}
    assert getattr(client,method)('/dashboard/'+path,**kwargs).status_code==401


@pytest.fixture
def data(monkeypatch):
    with get_connection() as conn:
        with conn.transaction(force_rollback=True):
            @contextmanager
            def shared():
                with conn.transaction():
                    yield conn
            monkeypatch.setattr(tx,'get_connection',shared)
            monkeypatch.setattr(dashboard,'get_connection',shared)
            first=tx.create_request('E001','P001','A002','Dashboard test one')['ticket_id']
            second=tx.create_request('E003','P003','A002','Dashboard test two')['ticket_id']
            tx.review_request('E002',first,'manager','approved')
            yield first,second


@pytest.fixture
def login():
    def set_user(eid,dept,role):
        app.dependency_overrides[current_user]=lambda: Principal(eid,'Synthetic test',dept,role)
    yield set_user
    app.dependency_overrides.pop(current_user,None)


def ticket_ids():
    response=client.get('/dashboard/tickets'); assert response.status_code==200
    return {r['id'] for r in response.json()}


def test_employee_ticket_scope(data,login):
    login('E001','D001','employee'); assert data[0] in ticket_ids(); assert data[1] not in ticket_ids()


def test_manager_ticket_scope(data,login):
    login('E002','D001','manager'); assert data[0] in ticket_ids(); assert data[1] not in ticket_ids()


def test_finance_ticket_scope(data,login):
    login('E006','D004','manager'); assert data[0] in ticket_ids(); assert data[1] not in ticket_ids()


def test_admin_ticket_scope(data,login):
    login('E004','D003','admin'); assert set(data)<=ticket_ids()


def test_audit_scope(data,login):
    login('E001','D001','employee'); response=client.get('/dashboard/audit'); assert response.status_code==200
    ids={r['ticket_id'] for r in response.json()}; assert data[0] in ids and data[1] not in ids
    login('E006','D004','manager'); assert data[0] not in {r['ticket_id'] for r in client.get('/dashboard/audit').json()}


def test_inventory_and_projects(data,login):
    login('E001','D001','employee'); assert 'A002' in {r['id'] for r in client.get('/dashboard/inventory').json()}
    assert {r['id'] for r in client.get('/dashboard/projects').json()}=={'P001'}


def test_policy_evidence(login,monkeypatch):
    login('E001','D001','employee')
    monkeypatch.setattr(dashboard,'corrective_search',lambda query,top_k: {'status':'evidence_found','citations':[{'source':'gpu_policy.txt','quote':'Synthetic policy','chunk_number':0}],'trace':[],'answer':'Synthetic policy'})
    assert client.post('/dashboard/policies',json={'query':'GPU approval'}).json()['citations'][0]['source']=='gpu_policy.txt'
    assert client.post('/dashboard/policies',json={'query':'   '}).status_code==422
