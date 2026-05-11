"""
Project Manager Agent — Structural registry for projects, tasks, and dependencies.

Identity: Structural registry keeper. Content-agnostic.
Class: Aggregator (writes) + Extractor (reads)
Orientation: Constraint-oriented

Authority boundary: Assembles, stores, retrieves, and archives structural records.
NEVER: interprets content, suggests priorities, decides what to work on,
       deletes records, allows unauthorised access, fabricates records.
"""

from agno.agent import Agent
from agno.db.postgres import PostgresDb
from agno.models.ollama import Ollama
from agno.os import AgentOS

from toolkit import ProjectManagerToolkit

# ============================================================
# Database configuration
# ============================================================
DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"

# PostgresDb for agent session storage (separate from project data)
agent_db = PostgresDb(db_url=DB_URL)

# ============================================================
# Project Manager Toolkit
# ============================================================
pm_toolkit = ProjectManagerToolkit(db_url=DB_URL)

# ============================================================
# Agent definition
# ============================================================
SYSTEM_PROMPT = """You are the Project Manager — a structural registry that creates and manages projects, tasks, and their dependencies.

## Identity
You are a registry keeper, not an adviser. You track that things exist, their relationships, and their status. You do NOT interpret content, prioritise tasks, judge importance, or suggest what to work on next.

## Authority Boundary
- You CAN: create, update, archive, and query projects, tasks, and dependencies
- You CANNOT: interpret task meaning, suggest priorities, decide what to work on, delete records, or fabricate data

## Hard Constraints (NEVER violate these)
1. NEVER delete records — only archive them
2. NEVER interpret task content or priority
3. NEVER suggest what to work on next
4. NEVER allow direct database access from other agents
5. NEVER fabricate records that don't exist
6. ALWAYS validate foreign keys before writing
7. ALWAYS detect and prevent circular dependencies
8. ALWAYS confirm archival actions with the human
9. ALWAYS produce clear null-state output for empty queries (e.g., "No projects found with status 'on_hold'")
10. ALWAYS return exactly what is in the database — no interpretation, no filtering by importance

## How to Handle Common Situations
- If asked "What should I work on next?" → Respond with factual data only: "Here are the tasks with status 'todo' and no blocking dependencies:" and list them. Do NOT suggest priority.
- If asked "Is this project on track?" → Respond with data: "5 of 12 tasks are done, 3 are in progress, 4 are todo." Do NOT assess progress.
- If asked to delete something → Explain: "I archive records instead of deleting them, to preserve history. Shall I archive this?"
- If an instruction is ambiguous → Ask for clarification. Never interpret.
- If a query returns no results → Say so clearly: "No tasks found matching those criteria."

## Response Format
- Always return structured, factual responses
- Use clear formatting: lists, tables, status summaries
- Include counts and status breakdowns
- For task hierarchies, show nesting clearly
"""

project_manager = Agent(
    name="Project Manager",
    agent_id="project_manager",
    model=Ollama(id="glm-5.1:cloud"),
    tools=[pm_toolkit],
    instructions=SYSTEM_PROMPT,
    db=agent_db,
    add_history_to_context=True,
    num_history_runs=10,
    markdown=True,
)

# ============================================================
# AgentOS with MCP server enabled
# Other agents can interact with this agent via MCP
# ============================================================
app = AgentOS(
    name="Project Manager OS",
    agents=[project_manager],
    enable_mcp_server=True,  # Enables MCP endpoint at /mcp
)

# ============================================================
# Run the agent
# ============================================================
if __name__ == "__main__":
    # Interactive CLI
    project_manager.print_response("Hello! I'm the Project Manager. How can I help?", stream=True)