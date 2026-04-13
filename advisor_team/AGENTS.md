# Strategic Innovation System — Agent Context

This file provides essential context for AI agents working on the Strategic Innovation System (advisor_team). Read this first before making any changes.

---

## Project Overview

A 7-agent system for strategy, opportunity discovery, and innovation pipeline management. Built with Agno framework, PostgreSQL backend, and Telegram human interface.

**Current Phase**: Pre-Phase 1 complete. All 7 foundational decisions locked. Ready to build Phase 1 agents.

### Organisation: Future's Edge

| Field | Value |
|-------|-------|
| Name | Future's Edge |
| Mission | AI career accelerator for early career professionals and university students |
| Focus domains | Trustworthy AI, blockchain/web3, education technology, youth empowerment, emerging markets, global social change movements |
| Model | `minimax-m2.7:cloud` (local) |

---

## Architecture Decisions (Locked)

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Memory | PostgreSQL only | Single service; Agno session + business data in one place |
| Communication | Shared database (pull model) | Agents write/read PostgreSQL independently; no coupling |
| Tools | Native Agno tools by default | MCP only when shared across 3+ agents or needs isolation |
| Human interface | Telegram bot | Inline approve/reject buttons; Astro dashboard in Phase 3+ |
| Authority | Advisory only | No DB writes without human Telegram approval |
| Security | `.env` creds / structural separation / per-agent call budgets | See phased-implementation-plan.md Decision 6 |
| Multi-tenancy | Single-user, `user_id` in schema | Future-proof; no auth layer yet |

---

## Tech Stack

### Backend (Python)

| Package | Version | Purpose |
|---------|---------|---------|
| `agno` | >=2.5 | AI agent framework (Agent, Team, Workflow primitives) |
| `psycopg[binary]` | ≥3.1 | PostgreSQL driver |
| `sqlalchemy` | ≥2.0 | ORM for PostgreSQL |
| `pytest` | ≥8.0 | Testing |
| `python-telegram-bot` | latest | Telegram bot API (to be added) |

### Database

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| PostgreSQL + pgvector | `aghnohq/pgvector:16` | 5532 | Agno session storage + all business data |
| SurrealDB | `surrealdb/surrealdb:v3.0.5` | 8000 | NOT used by advisor_team (other projects only) |

**Connection**: `postgresql+psycopg://ai:ai@localhost:5532/ai`

### Frontend (Future — Phase 3+)

| Package | Version | Purpose |
|---------|---------|---------|
| `astro` | ^6.0.5 | Web framework |
| `react` | ^19.2.4 | UI components |
| `shadcn` | ^4.0.8 | Component library |
| `tailwindcss` | ^4.2.1 | Styling |

---

## Project Structure

```
advisor_team/
├── AGENTS.md              # This file — start here
├── shared.py              # PostgreSQL connection, storage factories
├── phased-implementation-plan.md  # Full roadmap and decision log
├── agent-config-suggestions.md   # Original agent specifications
└── (agents to be created)
    ├── scout.py           # Opportunity Scout Agent (Phase 1)
    ├── guardian.py        # Focus Guardian Agent (Phase 1)
    ├── synthesis.py       # Strategy Synthesis Agent (Phase 2)
    ├── monetization.py    # Monetization Analyst Agent (Phase 2)
    ├── pipeline_mgr.py    # Innovation Pipeline Manager (Phase 3)
    ├── design.py          # Design Thinking Facilitator (Phase 3)
    └── orchestrator.py    # Meta-agent coordinator (Phase 4)
```

---
