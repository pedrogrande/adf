"""
Research Papers Knowledge Base — Ingest and search academic papers (PDF + ePub).

Uses MarkItDown for PDF/ePub → Markdown conversion, PgVector for vector storage
with full Agno FilterExpr support, and local Ollama embeddings.

Pipeline: parse → enrich → chunk → ingest → search via AgentOS agent.
"""

__version__ = "0.1.0"
