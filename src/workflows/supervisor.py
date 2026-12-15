from langgraph.graph import StateGraph, START, END

from src.workflows.state import EnterpriseState


MAX_ATTEMPTS = 2


def route_after_verification(state):

    review = state.get("verification", "").strip()
    verdict = review.splitlines()[0].strip() if review else ""

    if verdict == "PASS" and state.get("evidence"):
        return "report"

    if state.get("attempts", 0) < MAX_ATTEMPTS:
        return "knowledge"

    return "report"


def final_report(state):

    review = state.get("verification", "").strip()
    verdict = review.splitlines()[0].strip() if review else ""

    if verdict == "PASS" and state.get("evidence"):
        status = "LLM REVIEW PASSED"
    else:
        status = "INCOMPLETE - MANUAL REVIEW REQUIRED"

    report = (
        f"Status: {status}\n\n"
        f"Request:\n{state['request']}\n\n"
        f"Execution plan:\n{state.get('plan', '')}\n\n"
        f"Policy analysis:\n{state.get('policy_review', '')}\n\n"
        f"Verification:\n{review}\n\n"
        "No tickets created or assets reserved."
    )

    return {
        "final_report": report,
        "trace": state.get("trace", []) + ["report"]
    }


def build_supervisor(
    specialists,
    checkpointer=None,
    require_review=False
):

    graph = StateGraph(EnterpriseState)

    for name, function in specialists.items():
        graph.add_node(name, function)

    graph.add_node("report", final_report)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "knowledge")
    graph.add_edge("knowledge", "policy")
    graph.add_edge("policy", "verifier")

    graph.add_conditional_edges(
        "verifier",
        route_after_verification,
        {
            "knowledge": "knowledge",
            "report": "report"
        }
    )

    if require_review:

        if checkpointer is None:
            raise ValueError(
                "Human review requires a checkpointer"
            )

        from src.workflows.human_review import human_review

        graph.add_node("human_review", human_review)
        graph.add_edge("report", "human_review")
        graph.add_edge("human_review", END)

    else:
        graph.add_edge("report", END)

    return graph.compile(checkpointer=checkpointer)
