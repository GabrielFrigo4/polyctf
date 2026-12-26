-- Esquema de referencia do banco SQLite (Glass Console)
CREATE TABLE accounts (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL,
    owner_scope TEXT NOT NULL
);

CREATE TABLE records (
    id INTEGER PRIMARY KEY,
    owner TEXT NOT NULL,
    title TEXT NOT NULL,
    classification TEXT NOT NULL
);
