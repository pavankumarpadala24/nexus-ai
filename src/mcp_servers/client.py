import os
import sys
import asyncio
from pathlib import Path
from pprint import pprint

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


def create_client(
    server_module: str = "src.mcp_servers.enterprise_server"
) -> Client:
    root = Path(__file__).resolve().parents[2]

    env = {
        key: os.environ[key]
        for key in (
            "PATH",
            "HOME",
            "USER",
            "DATABASE_URL",
            "DYLD_FALLBACK_LIBRARY_PATH",
        )
        if key in os.environ
    }

    transport = StdioTransport(
        command=sys.executable,
        args=[
            "-m",
            server_module
        ],
        cwd=str(root),
        env=env
    )

    return Client(transport)


async def main():
    async with create_client() as client:

        print("\nDISCOVERED MCP TOOLS")

        tools = await client.list_tools()

        for tool in tools:
            print("-", tool.name)

        print("\nEMPLOYEE INFORMATION")

        employee = await client.call_tool(
            "get_employee",
            {"employee_id": "E001"}
        )

        pprint(employee.data)

        print("\nAVAILABLE GPU INVENTORY")

        inventory = await client.call_tool(
            "check_inventory",
            {"category": "GPU"}
        )

        pprint(inventory.data)

        print("\nPROJECT INFORMATION")

        project = await client.call_tool(
            "get_project",
            {"project_id": "P001"}
        )

        pprint(project.data)

    print("\nMCP communication successful!")


if __name__ == "__main__":
    asyncio.run(main())
