# Project Info — Advisor Team

Operational details for the Strategic Innovation System: environment setup, running the stack, testing, and related projects.

---

## Environment Variables

Required in `.env` (never commit to git):

```env
# Database
ADVISOR_DB_URL=postgresql+psycopg://ai:ai@localhost:5532/ai

# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Exa (web search)
EXA_API_KEY=your_exa_key

# LLM Provider (example for OpenAI)
OPENAI_API_KEY=your_openai_key

# Per-agent call budgets (optional, defaults if not set)
SCOUT_DAILY_BUDGET=100
GUARDIAN_DAILY_BUDGET=50
```

---

## Telegram Bot Flow (Phase 1)

1. Agent runs on schedule (e.g., daily at 08:00)
2. Agent produces output (e.g., opportunity card)
3. Agent sends message to Telegram with inline buttons: `[Approve] [Reject] [Edit]`
4. User taps button
5. Bot receives callback, writes to PostgreSQL (if approved), sends confirmation
6. If rejected, record is marked `status='rejected'` (not deleted — for audit)

---

## Running the Stack

```bash
# Start PostgreSQL
docker compose up -d pgvector

# Verify PostgreSQL is running
docker compose ps

# Run database migrations (when schema is ready)
# TODO: add migration command

# Run an agent (example)
python -m advisor_team.scout

# Run Telegram bot listener
# TODO: add bot runner command
```

---

## Testing Strategy

### Unit Tests

- Each agent's output schema (Pydantic models)
- Telegram message formatting
- Database write logic

### Integration Tests

- Telegram approval flow (mock API)
- Agent → DB write path

### End-to-End Test

```
Scout runs → Telegram message → User approves → DB write verified
```

### Running Tests

```bash
pytest advisor_team/tests/
```

---

## Open Questions (Phase 2+)

| Question | Status | Decide By |
|----------|--------|-----------|
| Trigger model: scheduled vs event-driven? | Open | Phase 3 |
| Parallelization: which agents can run concurrently? | Open | Phase 3 |
| Knowledge base (RAG): needed? | Open | Phase 2 |
| Web dashboard: scope? | Open | Phase 3 |

---

## Related Projects in This Repo

| Path | Purpose |
|------|---------|
| `adhd_project/` | ADHD research pipeline (uses SurrealDB) |
| `agents/` | Other Agno agent experiments |
| `frontend/` | Astro dashboard (Phase 3+ target) |
| `agentia/` | Database migrations and schema |

---


## Key Files to Read

| File | Why Read It |
|------|-------------|
| `phased-implementation-plan.md` | Full roadmap, all decisions, timeline, open questions |
| `shared.py` | Database connection, `make_storage()` factory, imports |
| `agno-patterns.md` | Agno framework patterns used in this project |
| `db-schema.md` | PostgreSQL schema for all tables |
| `project-info.md` | Environment setup, running the stack, testing |

---

## Related Files

| File | Purpose |
|------|---------|
| `../agents/shared.py` | Reference implementation from other Agno agents |
| `../agents/registry.py` | Example of Agno tool imports and agent patterns |

---

## Changelog

| Date | Change |
|------|--------|
| 2026-04-07 | Created AGENTS.md; all pre-Phase 1 decisions locked |
| 2026-04-07 | Split AGENTS.md into: AGENTS.md, agno-patterns.md, db-schema.md, project-info.md |