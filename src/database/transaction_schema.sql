BEGIN;

CREATE TABLE IF NOT EXISTS project_assignments (
    employee_id TEXT REFERENCES employees(id),
    project_id TEXT REFERENCES projects(id),
    PRIMARY KEY (employee_id, project_id)
);

CREATE TABLE IF NOT EXISTS gpu_request_details (
    ticket_id BIGINT PRIMARY KEY REFERENCES tickets(id),
    project_id TEXT NOT NULL REFERENCES projects(id),
    quoted_cost NUMERIC NOT NULL CHECK (quoted_cost >= 0)
);

ALTER TABLE approvals
ADD COLUMN IF NOT EXISTS stage TEXT
CHECK (stage IN ('manager', 'finance'));

CREATE UNIQUE INDEX IF NOT EXISTS unique_approval_stage
ON approvals(ticket_id, stage)
WHERE stage IS NOT NULL;

CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    actor_id TEXT NOT NULL REFERENCES employees(id),
    ticket_id BIGINT NOT NULL REFERENCES tickets(id),
    action TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

INSERT INTO project_assignments (
    employee_id, project_id
)
VALUES
    ('E001', 'P001'),
    ('E003', 'P003')
ON CONFLICT DO NOTHING;

INSERT INTO employees (
    id, name, email, department_id, role
)
VALUES (
    'E006',
    'Kavya Reddy',
    'kavya@example.com',
    'D004',
    'manager'
)
ON CONFLICT (id) DO NOTHING;

INSERT INTO auth_identities (
    issuer, subject, employee_id
)
VALUES (
    'urn:nexusai:dev',
    'finance-006',
    'E006'
)
ON CONFLICT DO NOTHING;

COMMIT;
