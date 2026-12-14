import asyncio
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage
)

from src.agents.reasoning_agent import build_agent


def test_agent_executes_tool():

    async def run():
        client = Mock()

        client.list_tools = AsyncMock(
            return_value=[
                SimpleNamespace(
                    name="get_employee",
                    description="Find employee",
                    input_schema={
                        "type": "object",
                        "properties": {
                            "employee_id": {
                                "type": "string"
                            }
                        },
                        "required": ["employee_id"]
                    }
                )
            ]
        )

        client.call_tool = AsyncMock(
            return_value=SimpleNamespace(
                data={"name": "Arjun Rao"}
            )
        )

        model = Mock()
        bound = Mock()

        bound.ainvoke = AsyncMock(
            side_effect=[
                AIMessage(
                    content="",
                    tool_calls=[{
                        "name": "get_employee",
                        "args": {"employee_id": "E001"},
                        "id": "call_1",
                        "type": "tool_call"
                    }]
                ),
                AIMessage(content="Arjun Rao")
            ]
        )

        model.bind_tools.return_value = bound

        agent = await build_agent(model, [client])

        result = await agent.ainvoke({
            "messages": [
                HumanMessage(content="Who is E001?")
            ]
        })

        client.call_tool.assert_awaited_once_with(
            "get_employee",
            {"employee_id": "E001"}
        )

        assert any(
            isinstance(message, ToolMessage)
            for message in result["messages"]
        )

        assert result["messages"][-1].content == "Arjun Rao"

    asyncio.run(run())


def test_agent_without_tools():

    async def run():
        client = Mock()
        client.list_tools = AsyncMock(return_value=[])
        client.call_tool = AsyncMock()

        model = Mock()
        bound = Mock()

        bound.ainvoke = AsyncMock(
            return_value=AIMessage(content="Hello")
        )

        model.bind_tools.return_value = bound

        agent = await build_agent(model, [client])

        result = await agent.ainvoke({
            "messages": [
                HumanMessage(content="Hello")
            ]
        })

        assert result["messages"][-1].content == "Hello"

        client.call_tool.assert_not_awaited()

    asyncio.run(run())
