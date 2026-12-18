INSERT OR IGNORE INTO users (id, username, email, password_hash, currency)
VALUES (1, 'demo_user', 'demo@example.com', 'replace_with_bcrypt_hash', 'EGP');

INSERT INTO expenses (title, amount, category, date, notes, user_id, group_id)
VALUES
    ('Lunch', 150.0, 'Food', '2026-12-01', 'Sample lunch expense', 1, NULL),
    ('Metro Ticket', 20.0, 'Transport', '2026-12-02', 'Daily commute', 1, NULL),
    ('Internet Bill', 300.0, 'Bills', '2026-12-05', 'Monthly internet', 1, NULL);

INSERT OR IGNORE INTO budgets (user_id, category, month_start, monthly_limit)
VALUES
    (1, 'Food', '2026-12-01', 2000.0),
    (1, 'Transport', '2026-12-01', 500.0);
