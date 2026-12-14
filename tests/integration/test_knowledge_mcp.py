import asyncio

from src.mcp_servers.client import create_client

SERVER = "src.mcp_servers.knowledge_server"


def test_knowledge_tool_discovery():

    async def run():
        async with create_client(SERVER) as client:

            tools = await client.list_tools()
            names = {tool.name for tool in tools}

            assert {
                "search_policies",
                "find_department_managers",
                "find_department_projects",
                "find_available_gpus"
            }.issubset(names)

    asyncio.run(run())


def test_manager_retrieval():

    async def run():
        async with create_client(SERVER) as client:

            result = await client.call_tool(
                "find_department_managers",
                {"employee_id": "E001"}
            )

            assert any(
                manager["manager_id"] == "E002"
                for manager in result.data["managers"]
            )

    asyncio.run(run())


def test_policy_retrieval():

    async def run():
        async with create_client(SERVER) as client:

            result = await client.call_tool(
                "search_policies",
                {
                    "query": "GPU allocation approval",
                    "top_k": 3
                }
            )

            assert any(
                doc["source"] == "gpu_policy.txt"
                for doc in result.data["documents"]
            )

    asyncio.run(run())
