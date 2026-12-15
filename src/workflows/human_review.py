from langgraph.types import interrupt


def human_review(state):

    decision = interrupt({
        "type": "human_review_required",
        "request": state["request"],
        "report": state["final_report"],
        "allowed_decisions": ["accept", "reject"]
    })

    if decision not in ("accept", "reject"):
        raise ValueError("Invalid review decision")

    return {
        "review_decision": decision,
        "review_status": (
            "REPORT_ACCEPTED"
            if decision == "accept"
            else "REPORT_REJECTED"
        ),
        "trace": state.get("trace", []) + [
            f"human_review:{decision}"
        ]
    }
