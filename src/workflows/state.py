from typing import TypedDict


class EnterpriseState(TypedDict, total=False):
    request: str
    plan: str
    findings: str
    evidence: list[dict]
    policy_review: str
    verification: str
    attempts: int
    trace: list[str]
    final_report: str
    review_decision: str
    review_status: str
