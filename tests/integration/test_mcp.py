import asyncio
import pytest

from src.mcp_servers.client import create_client


@pytest.fixture(scope="module")
def mcp_results():

    async def collect():
        async with create_client() as client:

            tools = await client.list_tools()

            employee = await client.call_tool(
                "get_employee",
                {"employee_id": "E001"}
            )

            inventory = await client.call_tool(
                "check_inventory",
                {"category": "GPU"}
            )

            project = await client.call_tool(
                "get_project",
                {"project_id": "P001"}
            )

            missing = await client.call_tool(
                "get_employee",
                {"employee_id": "UNKNOWN"}
            )

            return {
                "tools": [tool.name for tool in tools],
                "employee": employee.data,
                "inventory": inventory.data,
                "project": project.data,
                "missing": missing.data
            }

    return asyncio.run(collect())


def test_tool_discovery(mcp_results):
    assert {
        "get_employee",
        "check_inventory",
        "get_project"
    }.issubset(mcp_results["tools"])


def test_mcp_employee(mcp_results):
    result = mcp_results["employee"]

    assert result["found"] is True
    assert result["employee"]["id"] == "E001"


def test_mcp_inventory(mcp_results):
    result = mcp_results["inventory"]

    assert result["count"] >= 2

    for asset in result["assets"]:
        assert asset["category"] == "GPU"
        assert asset["status"] == "available"


def test_mcp_project(mcp_results):
    result = mcp_results["project"]

    assert result["found"] is True
    assert result["project"]["id"] == "P001"


def test_mcp_unknown_employee(mcp_results):
    result = mcp_results["missing"]

    assert result["found"] is False
    assert result["employee"] is None
