from agno.agent import Agent
from agno.models.ollama import Ollama
from agno.tools.mcp import MCPTools

from agents.shared import db, knowledge

agno_agent = Agent(
    name="Agno Agent",
    model=Ollama(id="glm-5.1:cloud"),
    tools=[MCPTools(transport="streamable-http", url="https://docs.agno.com/mcp")],
    db=db,
    update_memory_on_run=True,
    knowledge=knowledge,
    markdown=True,
)
