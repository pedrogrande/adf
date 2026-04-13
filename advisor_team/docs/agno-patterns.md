# Agno Patterns — Advisor Team

This file documents Agno framework patterns used in the Strategic Innovation System. Add new patterns as they are discovered or implemented.

---

## Agent Primitive (Phase 1–3)

All Phase 1–3 agents are standalone `Agent` instances:

```python
from agno.agent import Agent
from agno.tools.exa import ExaTools
from advisor_team.shared import make_storage

scout = Agent(
    name="Opportunity Scout",
    model="openai:gpt-4o",  # or your preferred model
    tools=[ExaTools()],
    storage=make_storage("scout_sessions"),
    instructions="You are an opportunity radar...",
)
```

---

## Team/Workflow (Phase 4 only)

The Orchestrator will use `Team` or `Workflow` for multi-agent coordination. Not needed until Phase 4.

```python
# Placeholder — implement in Phase 4
from agno.team import Team

orchestrator = Team(
    name="Advisor Orchestrator",
    members=[scout, guardian, synthesis, monetization],
    # ... coordination logic
)
```

---

## Memory

### Session Storage

Per-agent session tables via `make_storage()`:

```python
from advisor_team.shared import make_storage

# Each agent gets its own session table
storage = make_storage("scout_sessions")
```

### User Memory

Persistent facts about the user:

```python
from agno.memory.db.postgres import PostgresMemoryDb
from advisor_team.shared import DB_URL

memory_db = PostgresMemoryDb(db_url=DB_URL, table_name="advisor_user_memory")
```

### Knowledge Base (Phase 2+)

Deferred. PostgreSQL + pgvector available if needed:

```python
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.pgvector import PgVector
from agno.knowledge.embedder.ollama import OllamaEmbedder

# Placeholder — implement in Phase 2 if needed
knowledge = Knowledge(
    name="Advisor Knowledge",
    vector_db=PgVector(
        db_url=DB_URL,
        table_name="advisor_embeddings",
        embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
    ),
)
```

---

## Structured Output (Pydantic)

Agents produce structured outputs for database writes:

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class OpportunityCard(BaseModel):
    """Structured output from Scout agent."""
    title: str = Field(..., description="Concise opportunity title")
    description: str = Field(..., description="2-3 sentence description")
    signal_strength: str = Field("weak", pattern="^(weak|moderate|strong)$")
    time_to_mainstream_estimate: Optional[str] = Field(None, description="e.g., '2-3 years'")
    market_size_potential: Optional[str] = Field(None, description="TAM estimate")
    key_players: list[str] = Field(default_factory=list)
    strategic_fit_score: int = Field(..., ge=1, le=10)
    source_url: Optional[str] = None

# Agent with structured output
scout = Agent(
    name="Opportunity Scout",
    model="openai:gpt-4o",
    tools=[ExaTools()],
    response_model=OpportunityCard,
    instructions="You are an opportunity radar...",
)
```

---

## Tool Integration

### Native Agno Tools (Preferred)

```python
from agno.tools.exa import ExaTools
from agno.tools.hackernews import HackerNewsTools
from agno.tools.arxiv import ArxivTools

# Use directly in agent
agent = Agent(
    tools=[ExaTools(), HackerNewsTools()],
    # ...
)
```

### MCP Servers (When Shared or Isolated)

```python
from agno.tools.mcp import MCPTools

# For tools shared across 3+ agents or needing process isolation
mcp_tools = MCPTools(
    command="python",
    args=["path/to/mcp_server.py"],
)
```

---

## Error Handling

### Retry Logic

```python
from agno.agent import Agent

agent = Agent(
    name="Scout",
    retries=3,  # Retry on transient failures
    # ...
)
```

### Structured Error Output

```python
from pydantic import BaseModel
from typing import Union

class Success(BaseModel):
    opportunity: OpportunityCard

class Failure(BaseModel):
    error: str
    details: str

class ScoutOutput(BaseModel):
    result: Union[Success, Failure]

agent = Agent(
    response_model=ScoutOutput,
    # ...
)
```

---

## Patterns to Add

As new patterns are discovered, add them here:

- [ ] Telegram bot integration pattern
- [ ] Database write with human approval flow
- [ ] Per-agent call budget enforcement
- [ ] Multi-agent handoff (Phase 4)
- [ ] Knowledge base RAG pattern (Phase 2+)