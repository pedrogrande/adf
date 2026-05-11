"""
Shared resources for the Session Explorer pipeline.

Provides PgVector Knowledge, Ollama embedder, and DB connection config.
Reuses the same PostgreSQL instance as chat_analysis and advisor_team (port 5532).
"""

import os

from dotenv import load_dotenv

load_dotenv()

from agno.db.postgres import PostgresDb
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.pgvector import PgVector, SearchType

# ── Connection ──────────────────────────────────────────────────────────────
DB_URL = os.getenv(
    "SESSION_EXPLORER_DB_URL",
    "postgresql+psycopg://ai:ai@localhost:5532/ai",
)

# ── Agno session storage ─────────────────────────────────────────────────────
try:
    session_db = PostgresDb(db_url=DB_URL)
except Exception:
    session_db = None

# ── Knowledge Base (PgVector for full FilterExpr support) ────────────────────
# PgVector supports AND, OR, NOT, EQ, GT, LT, IN, CONTAINS, STARTSWITH
# which is essential for temporal range queries like GT("month", 6)
# and agent-type filtering like EQ("agent_name", "Focus Guardian").
#
# Using local Ollama embedder (embeddinggemma:300m, 768-dim) — same as
# chat_analysis, research_papers, and advisor_team. No rate limits, no API keys.
session_knowledge = Knowledge(
    name="Agno Sessions",
    description="Exported Agno agent/team sessions, chunked into prompt+response runs with enriched metadata",
    vector_db=PgVector(
        table_name="agno_sessions_v1",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
        embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
    ),
    # contents_db tracks what's been inserted, enabling skip_if_exists
    contents_db=session_db,
)

# Expose the vector_db directly for AgentOS registry
session_vector_db = session_knowledge.vector_db

__all__ = [
    "DB_URL",
    "session_db",
    "session_knowledge",
    "session_vector_db",
]
