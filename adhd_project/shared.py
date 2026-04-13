"""
Shared resources for the ADHD research pipeline agents.
SurrealDB must be running: docker compose up -d surrealdb
"""

from adhd_project.db import make_session_db, make_surreal_mcp

# SurrealDB session storage — no eager connection, safe at import time
db = make_session_db()

__all__ = ["db", "make_surreal_mcp"]
