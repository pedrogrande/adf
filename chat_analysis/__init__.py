"""
Perplexity Chat Analysis Pipeline.

Parses exported Perplexity conversations, chunks them into turn-pairs,
enriches with metadata, ingests into PgVector, and provides an analysis agent
for discovering themes, tracking thinking evolution, and querying conversationally.
"""

__version__ = "0.1.0"
