BEGIN;

INSERT INTO departments (id, name, budget)
VALUES
    ('D001', 'AI Research', 5000000),
    ('D002', 'Software Engineering', 3000000),
    ('D003', 'IT Operations', 2000000),
    ('D004', 'Finance', 1000000)
ON CONFLICT (id) DO NOTHING;

INSERT INTO employees
    (id, name, email, department_id, role)
VALUES
    ('E001', 'Arjun Rao',
     'arjun@example.com', 'D001', 'employee'),
    ('E002', 'Meera Sharma',
     'meera@example.com', 'D001', 'manager'),
    ('E003', 'Ravi Kumar',
     'ravi@example.com', 'D002', 'employee'),
    ('E004', 'Ananya Patel',
     'ananya@example.com', 'D003', 'admin'),
    ('E005', 'Neha Singh',
     'neha@example.com', 'D002', 'manager')
ON CONFLICT (id) DO NOTHING;

INSERT INTO projects
    (id, name, department_id, priority, status)
VALUES
    ('P001', 'Enterprise LLM Assistant',
     'D001', 'high', 'active'),
    ('P002', 'Computer Vision Platform',
     'D001', 'high', 'active'),
    ('P003', 'Cloud Migration',
     'D002', 'medium', 'active')
ON CONFLICT (id) DO NOTHING;

INSERT INTO assets
    (id, name, category, cost, status)
VALUES
    ('A001', 'NVIDIA H100 Workstation',
     'GPU', 2500000, 'available'),
    ('A002', 'NVIDIA A100 Workstation',
     'GPU', 1200000, 'available'),
    ('A003', 'RTX 4090 Workstation',
     'GPU', 250000, 'allocated'),
    ('A004', 'MacBook Pro',
     'Laptop', 200000, 'available'),
    ('A005', 'Dell Precision',
     'Workstation', 180000, 'maintenance')
ON CONFLICT (id) DO NOTHING;

COMMIT;
