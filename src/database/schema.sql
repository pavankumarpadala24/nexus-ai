BEGIN;

CREATE TABLE IF NOT EXISTS departments (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    budget NUMERIC(14,2) NOT NULL CHECK (budget >= 0)
);

CREATE TABLE IF NOT EXISTS employees (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    department_id VARCHAR(20)
        REFERENCES departments(id),
    role VARCHAR(30) NOT NULL
        CHECK (role IN ('employee', 'manager', 'admin'))
);

CREATE TABLE IF NOT EXISTS projects (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    department_id VARCHAR(20)
        REFERENCES departments(id),
    priority VARCHAR(20) NOT NULL
        CHECK (priority IN ('low', 'medium', 'high')),
    status VARCHAR(30) DEFAULT 'active'
);

CREATE TABLE IF NOT EXISTS assets (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    category VARCHAR(50) NOT NULL,
    cost NUMERIC(12,2) NOT NULL CHECK (cost >= 0),
    status VARCHAR(30) NOT NULL
        CHECK (status IN (
            'available', 'reserved',
            'allocated', 'maintenance'
        ))
);

CREATE TABLE IF NOT EXISTS tickets (
    id BIGSERIAL PRIMARY KEY,
    employee_id VARCHAR(20) NOT NULL
        REFERENCES employees(id),
    asset_id VARCHAR(20)
        REFERENCES assets(id),
    description TEXT NOT NULL,
    status VARCHAR(30) DEFAULT 'pending'
        CHECK (status IN (
            'pending', 'approved', 'rejected',
            'completed', 'failed'
        )),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS approvals (
    id BIGSERIAL PRIMARY KEY,
    ticket_id BIGINT NOT NULL
        REFERENCES tickets(id),
    approver_id VARCHAR(20) NOT NULL
        REFERENCES employees(id),
    decision VARCHAR(20) DEFAULT 'pending'
        CHECK (decision IN (
            'pending', 'approved', 'rejected'
        )),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

COMMIT;
