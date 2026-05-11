"""
Agent registry — import and list all agents here so agentos.py
stays clean. To add a new agent: create its file in this folder,
define the agent object, then add it to the `all_agents` list below.
"""

from agents.web_research import web_research_agent
from agents.agno_docs import agno_agent
from agents.elinor import elinor_ostrom_agent
from agents.pm_agent import pm_agent
from agents.agent_designer import agent_designer
from agents.chat_analytics import thinking_mirror
from agents.research_papers_agent import researcher_agent
from agents.economics_panel import economics_panel
from agents.design_studio import design_studio
from agents.caste_panel import caste_panel_workflow
from agents.research import research_pipeline_workflow
from agents.session_extractor import session_extractor
from session_explorer.agent import session_explorer_agent
from agents.document_manager import document_manager
from agents.ai_assisted_learning_designer import ai_assisted_learning_designer
from agents.ux_workspace_designer import ux_workspace_designer

all_agents = [
    web_research_agent,
    agno_agent,
    elinor_ostrom_agent,
    pm_agent,
    agent_designer,
    thinking_mirror,
    researcher_agent,
    session_extractor,
    session_explorer_agent,
    document_manager,
    ai_assisted_learning_designer,
    ux_workspace_designer,
]

all_teams = [economics_panel, design_studio]

all_workflows = [
    caste_panel_workflow,
    research_pipeline_workflow,
]
