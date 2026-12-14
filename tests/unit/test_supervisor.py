import asyncio

from src.workflows.supervisor import (
    build_supervisor,
    route_after_verification,
    final_report
)


def test_successful_verification():
    assert route_after_verification({
        "verification": "PASS",
        "evidence": [{"tool": "get_employee"}],
        "attempts": 1
    }) == "report"


def test_retry_verification():
    assert route_after_verification({
        "verification": "RETRY",
        "attempts": 1
    }) == "knowledge"


def test_retry_limit():
    assert route_after_verification({
        "verification": "RETRY",
        "attempts": 2
    }) == "report"


def test_missing_evidence():
    assert route_after_verification({
        "verification": "PASS",
        "evidence": [],
        "attempts": 1
    }) == "knowledge"


def test_incomplete_report():
    result = final_report({
        "request": "Allocate GPU",
        "verification": "RETRY",
        "evidence": []
    })

    assert "MANUAL REVIEW REQUIRED" in (
        result["final_report"]
    )


def test_complete_workflow():

    async def planner(state):
        return {
            "plan": "Look up employee",
            "trace": ["planner"]
        }

    async def knowledge(state):
        return {
            "evidence": [{"tool": "get_employee"}],
            "attempts": state.get("attempts", 0) + 1,
            "trace": state["trace"] + ["knowledge"]
        }

    async def policy(state):
        return {
            "policy_review": "Manager approval required",
            "trace": state["trace"] + ["policy"]
        }

    async def verifier(state):
        return {
            "verification": (
                "RETRY" if state["attempts"] == 1
                else "PASS"
            ),
            "trace": state["trace"] + ["verifier"]
        }

    graph = build_supervisor({
        "planner": planner,
        "knowledge": knowledge,
        "policy": policy,
        "verifier": verifier
    })

    result = asyncio.run(graph.ainvoke({
        "request": "Allocate GPU",
        "attempts": 0,
        "trace": []
    }))

    assert result["attempts"] == 2

    assert result["trace"] == [
        "planner",
        "knowledge",
        "policy",
        "verifier",
        "knowledge",
        "policy",
        "verifier",
        "report"
    ]

    assert "LLM REVIEW PASSED" in result["final_report"]
