"""Excerpt from LedgerMind staging metrics route (redacted)."""


def fetch_metrics(conn, plan: str) -> list[tuple[str, int]]:
    query = f"SELECT plan, reported_users FROM public_metrics WHERE plan = '{plan}'"
    return conn.execute(query).fetchall()
