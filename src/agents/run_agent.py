import os
import asyncio
import argparse

from dotenv import load_dotenv
from langchain_ollama import ChatOllama

from langchain_core.messages import (
    HumanMessage,
    ToolMessage
)

from langgraph.errors import GraphRecursionError

from src.agents.reasoning_agent import build_agent
from src.mcp_servers.client import create_client


async def main(question: str):

    load_dotenv()

    model = ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
        temperature=0,
        reasoning=False,
        num_predict=1024
    )

    async with (
        create_client() as enterprise,
        create_client(
            "src.mcp_servers.knowledge_server"
        ) as knowledge
    ):

        agent = await build_agent(
            model,
            [enterprise, knowledge]
        )

        try:
            result = await agent.ainvoke(
                {
                    "messages": [
                        HumanMessage(content=question)
                    ]
                },
                config={"recursion_limit": 20}
            )

        except GraphRecursionError:
            print("Agent reached its execution limit.")
            return

        print("\nTOOL EXECUTION TRACE")

        for message in result["messages"]:

            if isinstance(message, ToolMessage):
                print("Executed:", message.name)

        print("\nFINAL RESPONSE")

        print(result["messages"][-1].content)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("question")

    args = parser.parse_args()

    asyncio.run(main(args.question))
