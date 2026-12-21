CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    owner TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL
);

INSERT OR IGNORE INTO tickets (id, owner, title, status) VALUES
    (1, 'alice', 'Rotate SSH host keys', 'open'),
    (2, 'bob', 'Verify FreeBSD rc.d startup', 'closed'),
    (3, 'admin', 'Internal Meridian audit token', 'restricted');
