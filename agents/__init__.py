"""
Agent registry — import and list all agents here so agentos.py
stays clean. To add a new agent: create its file in this folder,
define the agent object, then add it to the `all_agents` list below.
"""

from agents.web_research import web_research_agent
from agents.agno_docs import agno_agent
from agents.caste_panel import caste_panel_workflow
from agents.research import research_pipeline_workflow

all_agents = [
    web_research_agent,
    agno_agent,
]

all_workflows = [
    caste_panel_workflow,
    research_pipeline_workflow,
]
