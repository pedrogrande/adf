"""
Apply the SurrealQL schema to the running SurrealDB instance.

Usage:
    python adhd_project_files/apply_schema.py

Requires SurrealDB to be running:
    docker compose up -d surrealdb
"""

import asyncio
import os
import re
from pathlib import Path

from surrealdb import AsyncSurreal

URL = os.getenv("SURREALDB_URL", "ws://localhost:8000")
USER = os.getenv("SURREALDB_USER", "root")
PASS = os.getenv("SURREALDB_PASS", "root")
NS = os.getenv("SURREALDB_NS", "adhd_research")
DB = os.getenv("SURREALDB_DB", "research")

SCHEMA_FILE = Path(__file__).parent / "schema.surql"


def _parse_statements(sql: str) -> list[str]:
    """Split on semicolons, skipping comment-only lines and blank statements."""
    # Strip single-line comments
    sql = re.sub(r"--[^\n]*", "", sql)
    statements = [s.strip() for s in sql.split(";")]
    return [s for s in statements if s]


async def apply() -> None:
    client = AsyncSurreal(url=URL)
    await client.signin({"username": USER, "password": PASS})
    await client.use(namespace=NS, database=DB)

    schema_sql = SCHEMA_FILE.read_text()
    statements = _parse_statements(schema_sql)

    ok = 0
    errors = []

    for stmt in statements:
        preview = stmt[:60].replace("\n", " ").strip()
        try:
            await client.query(stmt)
            print(f"  OK  {preview}")
            ok += 1
        except Exception as e:
            msg = str(e)
            print(f"  ERR {preview}\n      → {msg}")
            errors.append((preview, msg))

    await client.close()

    print(f"\n{ok} statements applied, {len(errors)} errors.")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(apply())
