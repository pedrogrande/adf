"""
SurrealDB connection factories for the ADHD research pipeline.

Three things exported:
  make_session_db()         — Agno session/memory storage (no eager connection)
  make_research_knowledge() — Vector knowledge base (connects on call, SurrealDB must be running)
  make_surreal_mcp()        — MCPTools via Docker stdio transport for agent tool use
"""

import os

from agno.db.surrealdb import SurrealDb as SurrealSessionDb
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.tools.mcp import MCPTools
from agno.vectordb.surrealdb import SurrealDb as SurrealVectorDb
from mcp.client.stdio import StdioServerParameters
from surrealdb import Surreal

SURREALDB_URL = os.getenv("SURREALDB_URL", "ws://localhost:8000")
SURREALDB_USER = os.getenv("SURREALDB_USER", "root")
SURREALDB_PASS = os.getenv("SURREALDB_PASS", "root")
SURREALDB_NS = os.getenv("SURREALDB_NS", "adhd_research")
SURREALDB_DB = os.getenv("SURREALDB_DB", "research")

_CREDS = {"username": SURREALDB_USER, "password": SURREALDB_PASS}

# On macOS, Docker containers reach the host machine via host.docker.internal.
# The /rpc suffix is required by surrealmcp.
_DOCKER_SURREAL_URL = f"ws://host.docker.internal:8000/rpc"


def make_session_db() -> None:
    """Session storage disabled — all agents use add_history_to_context=False."""
    return None


def make_research_knowledge() -> Knowledge:
    """Vector knowledge base over source abstracts and finding claims.
    Connects to SurrealDB synchronously — call only when SurrealDB is running.
    Embeddings use local Ollama model (embeddinggemma:300m)."""
    client = Surreal(url=SURREALDB_URL)
    client.signin(_CREDS)
    client.use(namespace=SURREALDB_NS, database=SURREALDB_DB)
    vector_db = SurrealVectorDb(
        client=client,
        collection="research_embeddings",
        efc=150,  # HNSW construction time/accuracy trade-off
        m=12,  # HNSW max connections per element
        search_ef=40,  # HNSW search time/accuracy trade-off
    )
    return Knowledge(
        vector_db=vector_db,
        embedder=OllamaEmbedder(model="embeddinggemma:300m"),
    )


def make_surreal_mcp() -> MCPTools:
    """SurrealDB MCP tools instance via the official surrealmcp Docker image.

    Uses stdio transport — Docker spawns, accepts MCP requests, then exits.
    Each agent gets its own instance; Docker containers start lazily on first tool call.

    Requires:
        docker pull surrealdb/surrealmcp:latest
        docker compose up -d surrealdb
    """
    server_params = StdioServerParameters(
        command="docker",
        args=["run", "--rm", "-i", "surrealdb/surrealmcp:latest", "start"],
        env={
            "SURREALDB_URL": _DOCKER_SURREAL_URL,
            "SURREALDB_NS": SURREALDB_NS,
            "SURREALDB_DB": SURREALDB_DB,
            "SURREALDB_USER": SURREALDB_USER,
            "SURREALDB_PASS": SURREALDB_PASS,
        },
    )
    return MCPTools(server_params=server_params)
