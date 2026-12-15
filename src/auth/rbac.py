from dataclasses import dataclass

from src.database.connection import get_connection


@dataclass(frozen=True)
class Principal:
    employee_id: str
    name: str
    department_id: str
    role: str


def resolve_identity(issuer, subject):

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    e.id,
                    e.name,
                    e.department_id,
                    e.role
                FROM auth_identities a
                JOIN employees e
                    ON a.employee_id = e.id
                WHERE a.issuer = %s
                    AND a.subject = %s
                """,
                (issuer, subject)
            )

            row = cursor.fetchone()

    if not row:
        return None

    if row["role"] not in (
        "employee", "manager", "admin"
    ):
        return None

    return Principal(
        employee_id=row["id"],
        name=row["name"],
        department_id=row["department_id"],
        role=row["role"]
    )


def can_view_employee(
    principal,
    target_id,
    target_department
):

    if principal.role == "admin":
        return True

    if principal.employee_id == target_id:
        return True

    return (
        principal.role == "manager"
        and principal.department_id == target_department
    )


def can_approve_request(
    principal,
    requester_id,
    requester_department
):

    return (
        principal.role == "manager"
        and principal.department_id == requester_department
        and principal.employee_id != requester_id
    )
