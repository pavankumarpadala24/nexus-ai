import asyncio
import argparse
import os

from langchain_ollama import ChatOllama

from src.agents.reasoning_agent import build_agent
from src.agents.specialists import create_specialists
from src.mcp_servers.client import create_client
from src.workflows.supervisor import build_supervisor


async def main(request):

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

        knowledge_agent = await build_agent(
            model,
            [enterprise, knowledge]
        )

        specialists = create_specialists(
            model,
            knowledge_agent
        )

        workflow = build_supervisor(specialists)

        result = await workflow.ainvoke(
            {
                "request": request,
                "attempts": 0,
                "trace": []
            },
            config={"recursion_limit": 20}
        )

        print("\nWORKFLOW TRACE:")
        print(" -> ".join(result["trace"]))

        print("\nRETRIEVAL ATTEMPTS:")
        print(result["attempts"])

        print("\nFINAL REPORT:")
        print(result["final_report"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request")
    args = parser.parse_args()

    asyncio.run(main(args.request))
