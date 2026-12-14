from src.database.connection import get_connection


def get_employee(employee_id: str) -> dict | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT e.*, d.name AS department
                FROM employees e
                JOIN departments d
                  ON e.department_id = d.id
                WHERE e.id = %s
            """, (employee_id,))

            return cur.fetchone()


def check_inventory(category: str = "GPU") -> list[dict]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT *
                FROM assets
                WHERE category = %s
                  AND status = 'available'
                ORDER BY cost
            """, (category,))

            return cur.fetchall()


def get_project(project_id: str) -> dict | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT *
                FROM projects
                WHERE id = %s
            """, (project_id,))

            return cur.fetchone()
