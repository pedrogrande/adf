"""
Shared resources for the Strategic Innovation advisor team.

Decision log:
- Memory: PostgreSQL only (consolidated). SurrealDB not used for this team.
  Agno session memory and business data (opportunities, strategies, pipeline records)
  all stored in PostgreSQL. Simplifies stack to a single service.
"""

import os

from agno.db.postgres import PostgresDb
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.pgvector import PgVector, SearchType

# ── Connection ──────────────────────────────────────────────────────────────
DB_URL = os.getenv(
    "ADVISOR_DB_URL",
    "postgresql+psycopg://ai:ai@localhost:5532/ai",
)

# ── Agno session storage (agent run history / session continuity) ────────────
try:
    session_db = PostgresDb(db_url=DB_URL)
except Exception:
    session_db = None

# ── Agno user memory (persistent facts the agent learns about the user) ──────
# In agno 2.5, PostgresDb is used for both session storage and user memory.
try:
    memory_db = PostgresDb(db_url=DB_URL)
except Exception:
    memory_db = None


# ── Per-agent daily tool-call budgets ───────────────────────────────────────
# Increase these values once initial runs are validated.
SCOUT_DAILY_BUDGET: int = int(os.getenv("SCOUT_DAILY_BUDGET", "10"))
GUARDIAN_DAILY_BUDGET: int = int(os.getenv("GUARDIAN_DAILY_BUDGET", "10"))


# ── Per-agent storage factory ────────────────────────────────────────────────
# Each agent should call make_storage(table_name="<agent>_sessions") to get
# its own isolated session store backed by the shared PostgreSQL instance.
# In agno 2.5, Agent uses db= (PostgresDb) not storage=.
def make_storage(table_name: str) -> PostgresDb | None:
    try:
        return PostgresDb(db_url=DB_URL)
    except Exception:
        return None


# ── Librarian Knowledge Base (pgvector for document embeddings) ───────────────
librarian_knowledge = Knowledge(
    vector_db=PgVector(
        table_name="librarian_docs",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
        embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
    )
)

__all__ = [
    "DB_URL",
    "session_db",
    "memory_db",
    "make_storage",
    "SCOUT_DAILY_BUDGET",
    "GUARDIAN_DAILY_BUDGET",
    "librarian_knowledge",
]
