CREATE TABLE public_metrics (
    id INTEGER PRIMARY KEY,
    plan TEXT NOT NULL,
    reported_users INTEGER NOT NULL
);

CREATE TABLE internal_audit (
    id INTEGER PRIMARY KEY,
    record_key TEXT NOT NULL,
    record_value TEXT NOT NULL
);
