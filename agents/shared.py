"""
Shared resources (DB, vector store, knowledge base) used across agents.
Import from here to avoid creating duplicate connections.
"""

import os

from agno.db.postgres import PostgresDb
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.pgvector import PgVector

from agents.research.db import make_session_db, make_surreal_mcp

# Database connection — Supabase (session pooler)
# Agno uses SQLAlchemy format: postgresql+psycopg://
# Supabase pooler format: postgresql://postgres.REF:PASS@aws-1-REGION.pooler.supabase.com:5432/postgres
# DB_URL = os.environ.get("SUPABASE_DB_URL")
DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"

# Postgres-backed memory store — may be None if PostgreSQL is not available
try:
    postgres_db = PostgresDb(db_url=DB_URL)
    vector_db = PgVector(
        db_url=DB_URL,
        table_name="agno_docs",
        embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
    )
    knowledge = Knowledge(
        name="Agno Docs",
        contents_db=postgres_db,
        vector_db=vector_db,
    )
except Exception:
    postgres_db = None
    vector_db = None
    knowledge = None

# SurrealDB session storage (replaced SQLite)
db = make_session_db()

# SurrealDB MCP tools factory (each agent creates its own instance)
# Usage: tools=[make_surreal_mcp(), ...other_tools]
__all__ = ["db", "knowledge", "make_surreal_mcp"]
