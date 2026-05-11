"""
Shared resources for the chat analysis pipeline.

Provides PgVector Knowledge, embedder, and DB connection config.
Reuses the same PostgreSQL instance as advisor_team (port 5532).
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
    "CHAT_ANALYSIS_DB_URL",
    "postgresql+psycopg://ai:ai@localhost:5532/ai",
)

# ── Agno session storage ─────────────────────────────────────────────────────
try:
    session_db = PostgresDb(db_url=DB_URL)
except Exception:
    session_db = None

# ── Knowledge Base (PgVector for full FilterExpr support) ────────────────────
# PgVector supports AND, OR, NOT, EQ, GT, LT, IN, CONTAINS, STARTSWITH
# which is essential for temporal range queries like GT("month", 6).
# Zilliz/Milvus silently drops FilterExpr — only exact-match dict filters work.
#
# Using local Ollama embedder (embeddinggemma:300m, 768-dim) to avoid:
#   - OpenAI rate limits (429 errors on bulk ingestion)
#   - Dimension mismatch (OpenAI 1536 vs empty embeddings on failure)
# Same model as advisor_team/shared.py librarian_knowledge.
chat_knowledge = Knowledge(
    name="Perplexity Chat Threads",
    description="Pete's Perplexity research threads, chunked into turn-pairs with enriched metadata",
    vector_db=PgVector(
        table_name="chat_analysis_v2",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
        embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
    ),
    # contents_db tracks what's been inserted, enabling skip_if_exists
    contents_db=session_db,
)

# Expose the vector_db directly for AgentOS registry
chat_vector_db = chat_knowledge.vector_db

__all__ = [
    "DB_URL",
    "session_db",
    "chat_knowledge",
    "chat_vector_db",
]
