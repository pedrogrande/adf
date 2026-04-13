"""
AgentOS Studio Registry.

Registers tools, models, and databases for use in Studio's visual builder.
Components defined here become available when composing agents, teams, and
workflows in the control plane.
"""

import os

from agno.models.ollama import Ollama
from agno.registry import Registry
from agno.tools.arxiv import ArxivTools
from agno.tools.mcp import MCPTools
from agno.tools.csv_toolkit import CsvTools
from agno.tools.exa import ExaTools
from agno.tools.file_generation import FileGenerationTools
from agno.tools.hackernews import HackerNewsTools
from agno.tools.knowledge import KnowledgeTools
from agno.tools.local_file_system import LocalFileSystemTools
from agno.tools.memory import MemoryTools
from agno.tools.reasoning import ReasoningTools
from agno.tools.sleep import SleepTools
from agno.tools.webbrowser import WebBrowserTools
from agno.tools.webtools import WebTools

from agents.shared import knowledge, postgres_db, vector_db

_agno_docs_tools = MCPTools(
    url="https://docs.agno.com/mcp", transport="streamable-http"
)
_agno_docs_tools.name = "agno-docs"

_agno_adf_tools = MCPTools(url="http://localhost:7777/mcp", transport="streamable-http")
_agno_adf_tools.name = "agno-adf"

_tools = [
    # MCP servers
    _agno_docs_tools,
    _agno_adf_tools,
    # Search & research
    ExaTools(),
    ArxivTools(),
    HackerNewsTools(),
    WebTools(),
    WebBrowserTools(),
    # Reasoning & memory
    ReasoningTools(),
    KnowledgeTools(knowledge=knowledge),
    MemoryTools(db=postgres_db),
    # Data & files
    CsvTools(),
    FileGenerationTools(),
    LocalFileSystemTools(),
    # Workflow control
    SleepTools(),
]

# LinkupTools requires LINKUP_API_KEY at init time; only register if key is set
if os.getenv("LINKUP_API_KEY"):
    from agno.tools.linkup import LinkupTools

    _tools.append(LinkupTools())

registry = Registry(
    name="ADF Registry",
    tools=_tools,
    models=[
        Ollama(id="minimax-m2.7:cloud"),
        Ollama(id="qwen3.5:397b-cloud"),
        Ollama(id="glm-5:cloud"),
        Ollama(id="glm-5.1:cloud"),
    ],
    dbs=[postgres_db],
    vector_dbs=[vector_db],
)
