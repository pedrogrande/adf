"""
AgentOS Studio Registry.

Registers tools, models, and databases for use in Studio's visual builder.
Components defined here become available when composing agents, teams, and
workflows in the control plane.
"""

from dotenv import load_dotenv

load_dotenv()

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

from agents.session_tools import SessionTools

from agents.shared import (
    knowledge,
    postgres_db,
    typedb_knowledge,
    typedb_vector_db,
    vector_db,
)
from chat_analysis.shared import chat_knowledge, chat_vector_db
from research_papers.shared import research_knowledge, research_vector_db
from session_explorer.shared import session_knowledge, session_vector_db
from agents.document_manager import (
    knowledge as ai_learning_knowledge,
    ai_learning_vector_db,
)
from agents.ai_assisted_learning_designer import (
    knowledge as ai_learning_designer_knowledge,
    ai_learning_vector_db as ai_learning_designer_vector_db,
)
from agents.agent_designer import (
    agent_design_knowledge,
    agent_design_vector_db,
)
from agents.ux_workspace_designer import (
    knowledge as ux_workspace_knowledge,
    ux_workspace_vector_db,
)

mcp_tools = MCPTools(transport="streamable-http", url="https://docs.agno.com/mcp")
mcp_tools.name = "agno_docs_mcp"

typedb_mcp = MCPTools(transport="streamable-http", url="http://localhost:8001/mcp")
typedb_mcp.name = "typedb_mcp"

# Knowledge tools — names must be unique for Studio's tool picker
agno_docs_kt = KnowledgeTools(knowledge=knowledge)
agno_docs_kt.name = "agno_docs_knowledge"

typedb_docs_kt = KnowledgeTools(knowledge=typedb_knowledge)
typedb_docs_kt.name = "typedb_docs_knowledge"

chat_kt = KnowledgeTools(knowledge=chat_knowledge)
chat_kt.name = "chat_analysis_knowledge"

research_kt = KnowledgeTools(knowledge=research_knowledge)
research_kt.name = "research_papers_knowledge"

session_kt = KnowledgeTools(knowledge=session_knowledge)
session_kt.name = "session_explorer_knowledge"

doc_mgr_kt = KnowledgeTools(knowledge=ai_learning_knowledge)
doc_mgr_kt.name = "document_manager_knowledge"

ai_learning_designer_kt = KnowledgeTools(knowledge=ai_learning_designer_knowledge)
ai_learning_designer_kt.name = "ai_learning_designer_knowledge"

agent_design_kt = KnowledgeTools(knowledge=agent_design_knowledge)
agent_design_kt.name = "agent_design_knowledge"

ux_workspace_kt = KnowledgeTools(knowledge=ux_workspace_knowledge)
ux_workspace_kt.name = "ux_workspace_knowledge"

session_tools = SessionTools(
    base_url="http://localhost:7778", db_id="89ae40d3-0894-58af-ac70-4dfd94a01951"
)
session_tools.name = "session_management"

_tools = [
    # MCP servers
    mcp_tools,
    typedb_mcp,
    # Search & research
    ExaTools(),
    ArxivTools(),
    HackerNewsTools(),
    WebTools(),
    WebBrowserTools(),
    # Reasoning & memory
    ReasoningTools(),
    agno_docs_kt,
    typedb_docs_kt,
    chat_kt,
    research_kt,
    session_kt,
    doc_mgr_kt,
    ai_learning_designer_kt,
    agent_design_kt,
    ux_workspace_kt,
    MemoryTools(db=postgres_db),
    # Data & files
    CsvTools(),
    FileGenerationTools(),
    LocalFileSystemTools(),
    # Workflow control
    SleepTools(),
    session_tools,
]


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
    vector_dbs=[
        vector_db,
        typedb_vector_db,
        chat_vector_db,
        research_vector_db,
        session_vector_db,
        ai_learning_vector_db,
        ai_learning_designer_vector_db,
        agent_design_vector_db,
        ux_workspace_vector_db,
    ],
)
