import pytest

from rdflib import Literal
from rdflib.namespace import RDF, XSD

from src.knowledge_graph.builder import (
    NX,
    build_graph,
    validate_graph
)

from src.knowledge_graph.queries import (
    get_department_managers,
    get_department_projects,
    get_available_gpus
)


@pytest.fixture
def graph():
    return build_graph()


def test_graph_contains_employee(graph):
    assert (
        NX.E001, RDF.type, NX.Employee
    ) in graph


def test_department_relationship(graph):
    assert (
        NX.E001, NX.belongsTo, NX.D001
    ) in graph


def test_valid_graph(graph):
    valid, _ = validate_graph(graph)
    assert valid is True


def test_invalid_employee_role(graph):
    graph.set((
        NX.E001,
        NX.employeeRole,
        Literal("invalid_role")
    ))

    valid, _ = validate_graph(graph)
    assert valid is False


def test_negative_asset_cost(graph):
    graph.set((
        NX.A001,
        NX.assetCost,
        Literal("-100", datatype=XSD.decimal)
    ))

    valid, _ = validate_graph(graph)
    assert valid is False


def test_department_manager(graph):
    managers = get_department_managers(
        "E001", graph
    )

    assert any(
        row["manager_id"] == "E002"
        for row in managers
    )


def test_department_projects(graph):
    projects = get_department_projects(
        "E001", graph
    )

    assert {
        row["project_id"] for row in projects
    } == {"P001", "P002"}


def test_available_gpu_assets(graph):
    assets = get_available_gpus(graph)

    assert [
        row["asset_id"] for row in assets
    ] == ["A002", "A001"]


def test_unknown_employee(graph):
    assert get_department_managers(
        "UNKNOWN", graph
    ) == []
