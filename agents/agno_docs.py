from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools

from agents.shared import db, knowledge

agno_agent = Agent(
    name="Agno Agent",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[MCPTools(transport="streamable-http", url="https://docs.agno.com/mcp")],
    db=db,
    update_memory_on_run=True,
    knowledge=knowledge,
    markdown=True,
)
