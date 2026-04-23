"""
Shared resources for the Economics Panel team.

Uses PostgreSQL for session storage (consistent with advisor_team pattern).
No SurrealDB dependency — the panel is a discussion team, not a research pipeline.
"""

import os

from agno.db.postgres import PostgresDb

# Database connection — local PostgreSQL + pgvector
DB_URL = os.getenv(
    "ECONOMICS_PANEL_DB_URL",
    "postgresql+psycopg://ai:ai@localhost:5532/ai",
)

# Postgres-backed session storage — may be None if PostgreSQL is not available
try:
    db = PostgresDb(db_url=DB_URL)
except Exception:
    db = None

__all__ = ["db", "DB_URL"]
