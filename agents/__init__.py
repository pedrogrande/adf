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
from agents.economics_panel import economics_panel
from agents.caste_panel import caste_panel_workflow
from agents.research import research_pipeline_workflow

all_agents = [
    web_research_agent,
    agno_agent,
    elinor_ostrom_agent,
    pm_agent,
    agent_designer,
]

all_teams = [economics_panel]

all_workflows = [
    caste_panel_workflow,
    research_pipeline_workflow,
]
