BEGIN;

CREATE TABLE IF NOT EXISTS auth_identities (
    issuer TEXT NOT NULL,
    subject TEXT NOT NULL,
    employee_id TEXT NOT NULL REFERENCES employees(id),
    PRIMARY KEY (issuer, subject)
);

INSERT INTO auth_identities (
    issuer, subject, employee_id
)
VALUES
    ('urn:nexusai:dev', 'employee-001', 'E001'),
    ('urn:nexusai:dev', 'manager-002', 'E002'),
    ('urn:nexusai:dev', 'employee-003', 'E003'),
    ('urn:nexusai:dev', 'admin-004', 'E004'),
    ('urn:nexusai:dev', 'manager-005', 'E005')
ON CONFLICT (issuer, subject) DO NOTHING;

COMMIT;
