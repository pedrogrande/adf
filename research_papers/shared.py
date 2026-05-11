"""
Shared resources for the research papers knowledge base.

Provides PgVector Knowledge, Ollama embedder, and DB connection config.
Reuses the same PostgreSQL instance as chat_analysis (port 5532).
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
    "RESEARCH_PAPERS_DB_URL",
    "postgresql+psycopg://ai:ai@localhost:5532/ai",
)

# ── Agno session storage ─────────────────────────────────────────────────────
try:
    session_db = PostgresDb(db_url=DB_URL)
except Exception:
    session_db = None

# ── Knowledge Base (PgVector for full FilterExpr support) ────────────────────
# PgVector supports AND, OR, NOT, EQ, GT, LT, IN, CONTAINS, STARTSWITH
# which is essential for queries like GT("year", 2020) or EQ("domain", "ml").
#
# Using local Ollama embedder (embeddinggemma:300m, 768-dim) — same as
# chat_analysis and advisor_team. No rate limits, no API keys.
research_knowledge = Knowledge(
    name="Research Papers",
    description="Academic papers (PDF + ePub) with enriched metadata for domain, year, authors",
    vector_db=PgVector(
        table_name="research_papers_v1",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
        embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
    ),
    # contents_db tracks what's been inserted, enabling skip_if_exists
    contents_db=session_db,
)

# Expose the vector_db directly for AgentOS registry
research_vector_db = research_knowledge.vector_db

__all__ = [
    "DB_URL",
    "session_db",
    "research_knowledge",
    "research_vector_db",
]
