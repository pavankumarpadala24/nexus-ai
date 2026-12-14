from src.database.connection import check_connection
from src.database.repository import (
    get_employee,
    check_inventory,
    get_project
)


def test_database_connection():
    assert check_connection() is True


def test_existing_employee():
    employee = get_employee("E001")
    assert employee is not None
    assert employee["role"] == "employee"


def test_unknown_employee():
    assert get_employee("UNKNOWN") is None


def test_available_gpu_inventory():
    assets = check_inventory("GPU")
    assert len(assets) >= 2

    for asset in assets:
        assert asset["status"] == "available"
        assert asset["category"] == "GPU"


def test_existing_project():
    project = get_project("P001")
    assert project is not None
    assert project["priority"] == "high"


def test_unknown_project():
    assert get_project("UNKNOWN") is None
