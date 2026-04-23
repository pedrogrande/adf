from dotenv import load_dotenv

load_dotenv()
from agno.os import AgentOS

from agents import all_agents, all_teams, all_workflows
from agents.registry import registry
from agents.shared import postgres_db

# Setup our AgentOS with MCP enabled
agent_os = AgentOS(
    id="adf",
    description="Example app with MCP enabled",
    agents=all_agents,
    teams=all_teams,
    workflows=all_workflows,
    enable_mcp_server=True,  # This enables a LLM-friendly MCP server at /mcp
    registry=registry,
    db=postgres_db,
)

app = agent_os.get_app()

if __name__ == "__main__":
    """Run your AgentOS.

    You can see view your LLM-friendly MCP server at:
    http://localhost:7778/mcp

    """
    agent_os.serve(app="agentos:app", port=7778)
