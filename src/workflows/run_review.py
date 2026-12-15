import argparse
import asyncio
import os
from uuid import uuid4

from langchain_ollama import ChatOllama
from langgraph.types import Command
from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver
)

from src.memory.checkpoints import database_url
from src.agents.reasoning_agent import build_agent
from src.agents.specialists import create_specialists
from src.mcp_servers.client import create_client
from src.workflows.supervisor import build_supervisor


async def main(args):

    db_url = database_url()

    model = ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
        temperature=0,
        reasoning=False,
        num_predict=1024
    )

    async with (
        AsyncPostgresSaver.from_conn_string(db_url) as saver,
        create_client() as enterprise,
        create_client(
            "src.mcp_servers.knowledge_server"
        ) as knowledge
    ):

        agent = await build_agent(
            model,
            [enterprise, knowledge]
        )

        specialists = create_specialists(model, agent)

        workflow = build_supervisor(
            specialists,
            checkpointer=saver,
            require_review=True
        )

        thread_id = (
            str(uuid4())
            if args.action == "start"
            else args.thread
        )

        config = {
            "configurable": {
                "thread_id": thread_id
            },
            "recursion_limit": 25
        }

        print("\nTHREAD ID:", thread_id, flush=True)

        if args.action == "start":

            result = await workflow.ainvoke(
                {
                    "request": args.request,
                    "attempts": 0,
                    "trace": []
                },
                config=config
            )

        else:

            snapshot = await workflow.aget_state(config)

            pending = any(
                task.interrupts
                for task in snapshot.tasks
            )

            if not snapshot.values or not pending:
                raise RuntimeError(
                    "No pending human review for this thread"
                )

            result = await workflow.ainvoke(
                Command(resume=args.decision),
                config=config
            )

        print("\nFINAL REPORT:")
        print(result.get("final_report", ""))

        if result.get("__interrupt__"):
            print("\nSTATUS: WAITING FOR HUMAN REVIEW")
            print("Workflow checkpoint saved.")

        else:
            print("\nSTATUS:", result.get(
                "review_status", "UNKNOWN"
            ))

        print("\nWORKFLOW TRACE:")
        print(" -> ".join(result.get("trace", [])))

        print("\nNo enterprise transaction executed.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    subparsers = parser.add_subparsers(
        dest="action",
        required=True
    )

    start = subparsers.add_parser("start")
    start.add_argument("--request", required=True)

    resume = subparsers.add_parser("resume")
    resume.add_argument("--thread", required=True)
    resume.add_argument(
        "--decision",
        choices=["accept", "reject"],
        required=True
    )

    asyncio.run(main(parser.parse_args()))
