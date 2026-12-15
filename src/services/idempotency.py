"""Atomic, actor-scoped successful-operation replay (READ COMMITTED)."""
import hashlib
import json
import re

from psycopg.types.json import Jsonb
from src.services import transactions as tx


def execute_once(function, actor_id, key, *args):
    if key is None:
        return function(actor_id, *args)
    if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", key):
        raise tx.TransactionError("Invalid idempotency key", 400)
    if function not in (tx.create_request, tx.review_request, tx.allocate_gpu):
        raise ValueError("Unsupported operation")
    fingerprint = hashlib.sha256(json.dumps(
        [function.__name__, args], ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")).hexdigest()
    # The service must use this same connection; no independent commit.
    with tx.get_connection() as conn:
        with conn.cursor() as cur:
            actor = tx.get_actor(cur, actor_id)
            cur.execute("""INSERT INTO transaction_idempotency
                (actor_id, idempotency_key, fingerprint, actor_role, actor_department)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (actor_id, idempotency_key) DO NOTHING""",
                (actor_id, key, fingerprint, actor['role'], actor['department_id']))
            cur.execute("""SELECT fingerprint, actor_role, actor_department, response
                FROM transaction_idempotency WHERE actor_id = %s
                AND idempotency_key = %s FOR UPDATE""", (actor_id, key))
            row = cur.fetchone()
            if row['actor_role'] != actor['role'] or row['actor_department'] != actor['department_id']:
                raise tx.TransactionError("Actor permissions changed", 403)
            if row['fingerprint'] != fingerprint:
                raise tx.TransactionError("Idempotency key already used with different request", 409)
            if row['response'] is not None:
                return row['response']
            result = function(actor_id, *args, _conn=conn)
            cur.execute("""UPDATE transaction_idempotency SET response = %s
                WHERE actor_id = %s AND idempotency_key = %s""",
                (Jsonb(result), actor_id, key))
            return result
