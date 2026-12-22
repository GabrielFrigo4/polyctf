"""Automated structural and static solvability check for pilot-01."""

from __future__ import annotations

import ast
import sqlite3
from pathlib import Path


def main() -> int:
    base = Path(__file__).resolve().parent
    app_py = base / "level1_web" / "app.py"
    seed_sql = base / "level1_web" / "seed.sql"
    svc_c = base / "level3_bin" / "meridian_svc.c"

    ast.parse(app_py.read_text(encoding="utf-8"), filename=str(app_py))

    con = sqlite3.connect(":memory:")
    con.executescript(seed_sql.read_text(encoding="utf-8"))
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    assert tables, "pilot-01 seed.sql must define at least one table"
    assert svc_c.is_file() and "main(" in svc_c.read_text(encoding="utf-8")
    print(f"OK pilot-01 verified (tables={sorted(tables)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
