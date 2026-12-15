import asyncio
from uuid import uuid4

import pytest

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver
)
from langgraph.types import Command

from src.memory.checkpoints import database_url
from src.workflows.supervisor import build_supervisor


def mock_specialists():

    async def planner(state):
        return {
            "plan": "Investigate request",
            "trace": ["planner"]
        }

    async def knowledge(state):
        return {
            "evidence": [{"tool": "get_employee"}],
            "attempts": 1,
            "trace": state["trace"] + ["knowledge"]
        }

    async def policy(state):
        return {
            "policy_review": "Manager review required",
            "trace": state["trace"] + ["policy"]
        }

    async def verifier(state):
        return {
            "verification": "PASS",
            "trace": state["trace"] + ["verifier"]
        }

    return {
        "planner": planner,
        "knowledge": knowledge,
        "policy": policy,
        "verifier": verifier
    }


def initial_state():
    return {
        "request": "Review GPU request",
        "attempts": 0,
        "trace": []
    }


@pytest.mark.parametrize(
    "decision,expected",
    [
        ("accept", "REPORT_ACCEPTED"),
        ("reject", "REPORT_REJECTED")
    ]
)
def test_human_review(decision, expected):

    async def run():

        graph = build_supervisor(
            mock_specialists(),
            checkpointer=InMemorySaver(),
            require_review=True
        )

        config = {
            "configurable": {
                "thread_id": str(uuid4())
            }
        }

        paused = await graph.ainvoke(
            initial_state(),
            config
        )

        assert paused.get("__interrupt__")
        assert "review_decision" not in paused

        resumed = await graph.ainvoke(
            Command(resume=decision),
            config
        )

        assert resumed["review_status"] == expected
        assert resumed["review_decision"] == decision
        assert resumed["trace"].count("planner") == 1

    asyncio.run(run())


def test_postgres_checkpoint_persistence():

    async def run():

        config = {
            "configurable": {
                "thread_id": str(uuid4())
            }
        }

        db_url = database_url()

        async with AsyncPostgresSaver.from_conn_string(
            db_url
        ) as saver:

            await saver.setup()

            graph = build_supervisor(
                mock_specialists(),
                checkpointer=saver,
                require_review=True
            )

            paused = await graph.ainvoke(
                initial_state(),
                config
            )

            assert paused.get("__interrupt__")

        # Previous PostgreSQL connection is now closed.

        async with AsyncPostgresSaver.from_conn_string(
            db_url
        ) as saver:

            try:
                graph = build_supervisor(
                    mock_specialists(),
                    checkpointer=saver,
                    require_review=True
                )

                resumed = await graph.ainvoke(
                    Command(resume="accept"),
                    config
                )

                assert resumed["review_status"] == (
                    "REPORT_ACCEPTED"
                )

                assert resumed["trace"].count("planner") == 1

            finally:
                await saver.adelete_thread(
                    config["configurable"]["thread_id"]
                )

    asyncio.run(run())
