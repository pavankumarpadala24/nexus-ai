BEGIN;
CREATE TABLE IF NOT EXISTS transaction_idempotency (
    actor_id TEXT NOT NULL REFERENCES employees(id),
    idempotency_key TEXT NOT NULL CHECK (length(idempotency_key) BETWEEN 1 AND 128),
    fingerprint TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    actor_department TEXT NOT NULL,
    response JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (actor_id, idempotency_key)
);
COMMIT;
