"""
Shared resources for the ADHD research pipeline agents.
Imported by all research agents — keep side effects minimal.

SurrealDB must be running before this module is used:
    docker compose up -d surrealdb
"""

from agents.research.db import make_session_db

# Session storage disabled — agents use add_history_to_context=False.
surreal_session_db = None
