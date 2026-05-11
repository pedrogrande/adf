# Project Manager Agent

A structural registry agent that creates and manages projects, tasks, and their dependencies.

## Architecture

```
Human / Authorised Agents
        │
        ▼
  ┌─────────────────────┐
  │  AgentOS (MCP)      │  ← Other agents connect via MCP
  │  /mcp endpoint      │
  └─────────┬───────────┘
            │
  ┌─────────▼───────────┐
  │  Project Manager    │
  │  Agent               │
  │  ┌─────────────────┐ │
  │  │ ProjectManager  │ │
  │  │ Toolkit (13     │ │
  │  │ tools)          │ │
  │  └────────┬────────┘ │
  │           │          │
  │  ┌────────▼────────┐ │
  │  │ Private DB      │ │
  │  │ project_manager │ │
  │  │ schema          │ │
  │  └─────────────────┘ │
  └──────────────────────┘
            │
  ┌─────────▼───────────┐
  │  Web UI (read-only) │  ← Direct DB reads for dashboard
  └─────────────────────┘
```

## Key Design Decisions

- **Private schema**: `project_manager` schema is writable ONLY through the agent's toolkit. No other agents have direct DB write access. This enforces CC-4 Information Boundaries at the database layer.
- **Archival, not deletion**: Triggers prevent DELETE operations on projects and tasks. Only archival (status → 'archived') is allowed.
- **Circular dependency prevention**: Database trigger detects and prevents cycles in task dependencies.
- **Nestable tasks**: Self-referencing `parent_task_id` enables unlimited task nesting.
- **MCP endpoint**: Other agents connect via `AgentOS /mcp` endpoint to send instructions.

## Setup

### 1. Install dependencies

```bash
uv pip install agno psycopg[binary] ollama
```

### 2. Start PostgreSQL (with PgVector)

```bash
docker run -d \
  -e POSTGRES_DB=ai \
  -e POSTGRES_USER=ai \
  -e POSTGRES_PASSWORD=ai \
  -e PGDATA=/var/lib/postgresql/data/pgdata \
  -v pgvolume:/var/lib/postgresql/data \
  -p 5532:5432 \
  --name pgvector \
  agnohq/pgvector:16
```

### 3. Create the database schema

```bash
PGPASSWORD=ai psql -h localhost -p 5532 -U ai -d ai -f schema.sql
```

### 4. Set environment variables

```bash
export OLLAMA_API_KEY="your_ollama_api_key"
```

### 5. Run the agent

```bash
python agent.py
```

### 6. Run with AgentOS (enables MCP endpoint)

```bash
python agent.py
# AgentOS will be available at http://localhost:7777
# MCP endpoint at http://localhost:7777/mcp
```

## How Other Agents Connect via MCP

```python
from agno.tools.mcp import MCPTools

# In another agent's configuration:
project_manager = MCPTools(
    url="http://localhost:7777/mcp",
)

# The other agent can now call run_agent to send instructions
# to the Project Manager agent
```

## How the Web UI Connects

The web UI reads directly from the `project_manager` schema (read-only access).

Example query for a project dashboard:

```sql
-- Get all active projects with task counts
SELECT
    p.id,
    p.name,
    p.status,
    p.assignee,
    p.due_date,
    COUNT(t.id) FILTER (WHERE t.status = 'todo') AS todo_count,
    COUNT(t.id) FILTER (WHERE t.status = 'in_progress') AS in_progress_count,
    COUNT(t.id) FILTER (WHERE t.status = 'done') AS done_count,
    COUNT(t.id) FILTER (WHERE t.status = 'blocked') AS blocked_count
FROM project_manager.projects p
LEFT JOIN project_manager.tasks t ON t.project_id = p.id AND t.status != 'archived'
WHERE p.status != 'archived'
GROUP BY p.id, p.name, p.status, p.assignee, p.due_date
ORDER BY p.created_at DESC;
```

## Tools (13)

### Projects
1. `create_project` — Create a new project
2. `update_project` — Update project fields
3. `archive_project` — Archive a project (soft delete)
4. `get_project` — Get project details
5. `list_projects` — List projects with optional status filter

### Tasks
6. `create_task` — Create a task (with optional nesting)
7. `update_task` — Update task fields (including reparenting)
8. `archive_task` — Archive a task (soft delete)
9. `get_task` — Get task details with dependencies and subtasks
10. `list_tasks` — List tasks with filters (project, status, assignee, parent)

### Dependencies
11. `add_dependency` — Add a dependency between tasks (prevents cycles)
12. `remove_dependency` — Remove a dependency
13. `list_dependencies` — Get both directions of dependencies for a task

## Status Enums

### Projects
- `active` — Currently in progress
- `on_hold` — Paused
- `completed` — Finished
- `archived` — Soft-deleted

### Tasks
- `todo` — Not yet started
- `in_progress` — Being worked on
- `blocked` — Waiting on dependency
- `done` — Completed
- `archived` — Soft-deleted

### Dependencies
- `blocks` — Task A cannot start until Task B is done
- `related_to` — Tasks are related but not blocking