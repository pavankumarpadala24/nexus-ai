from fastmcp import FastMCP

from src.database.repository import (
    get_employee as db_get_employee,
    check_inventory as db_check_inventory,
    get_project as db_get_project,
)

mcp = FastMCP("NexusAI Enterprise Server")


@mcp.tool
def get_employee(employee_id: str) -> dict:
    """Retrieve an employee's department and role."""

    employee = db_get_employee(employee_id)

    if employee is None:
        return {
            "found": False,
            "employee": None
        }

    return {
        "found": True,
        "employee": {
            "id": employee["id"],
            "name": employee["name"],
            "department": employee["department"],
            "role": employee["role"]
        }
    }


@mcp.tool
def check_inventory(category: str = "GPU") -> dict:
    """Find available enterprise assets by category."""

    assets = db_check_inventory(category)

    for asset in assets:
        asset["cost"] = str(asset["cost"])

    return {
        "category": category,
        "count": len(assets),
        "assets": assets
    }


@mcp.tool
def get_project(project_id: str) -> dict:
    """Retrieve engineering project details."""

    project = db_get_project(project_id)

    return {
        "found": project is not None,
        "project": project
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
