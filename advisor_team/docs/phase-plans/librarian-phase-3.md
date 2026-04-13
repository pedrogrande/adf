# Librarian — Phase 3: Ecosystem Integration (MCP + Shared Knowledge)

**Version:** 1.0 | **Date:** 2026-04-08 | **Status:** Ready after Phase 2 complete
**Design spec:** `advisor_team/docs/librarian-team-design.md`
**Depends on:** `librarian-phase-2.md` fully passing all ACs

---

## Deliverables

| # | Path | Type | Required by |
|---|---|---|---|
| D1 | `advisor_team/librarian/app.py` | Python | AC-6.1, AC-6.2 |
| D2 | `advisor_team/shared.py` (append) | Python | AC-7.1, AC-7.2 |
| D3 | `advisor_team/scout.py` (append) | Python | AC-7.1 |
| D4 | `advisor_team/guardian.py` (append) | Python | AC-7.2 |

> Delivery sequence: D1 before D2. D3 and D4 are independent of each other, both depend on D2.

---

## Context

- `librarian_knowledge` (pgvector, `SearchType.hybrid`) already declared in `shared.py` from Phase 1
- `DB_URL` and `make_storage` already in `shared.py`
- Scout and Guardian agents (`scout.py`, `guardian.py`) are built and passing Phase 1 advisor_team ACs
- Agno `AgentOS` pattern: `AgentOS(agents=[...], enable_mcp_server=True)` exposes `/mcp` endpoint

---

## MCP Server (D1)

`librarian/app.py` — wraps the Librarian Team as an `AgentOS` with MCP enabled.

```python
from agno.os import AgentOS
from librarian.librarian import librarian_team  # run from advisor_team/ directory

agent_os = AgentOS(
    description="Librarian knowledge base — document retrieval and lifecycle management",
    teams=[librarian_team],
    enable_mcp_server=True,
)

app = agent_os.get_app()
```

- Serves on port `7778` (distinct from any advisor_team AgentOS on `7777`)
- MCP endpoint available at `http://localhost:7778/mcp`
- Exposes: `run_team` (librarian), `get_sessions_for_team`
- No authentication in Phase 3 (localhost only; production auth is out of scope)

---

## Shared Knowledge Exports (D2, append to `shared.py`)

```python
from agno.tools.postgres import PostgresTools

# Read-only SQL tool scoped to document_registry only
# Import this in any consuming agent that needs registry metadata queries
librarian_registry_tool = PostgresTools(
    db_url=DB_URL,
    tables=["document_registry"],
    enable_insert=False,
    enable_update=False,
    enable_delete=False,
)
```

`librarian_knowledge` is already exported from Phase 1. This adds `librarian_registry_tool`. Do not modify existing exports.

---

## Scout Integration (D3, append to `scout.py`)

Add two behaviours to the existing Scout agent (do not rewrite):

1. **Source deduplication**: before running any Exa search, call `librarian_registry_tool` to check if `source_url` already exists in `document_registry`. Skip if already ingested within the last 7 days.

2. **Knowledge context**: add `librarian_knowledge` to Scout's `knowledge` parameter with `search_knowledge=True`. Scout queries prior research before starting a scan run. Instruction addition: *"Before searching externally, check the knowledge base for relevant prior research."*

---

## Guardian Integration (D4, append to `guardian.py`)

Add one behaviour to the existing Guardian agent (do not rewrite):

1. **Strategy document retrieval**: add `librarian_knowledge` to Guardian's `knowledge` parameter with `search_knowledge=True`. Instruction addition: *"Query the knowledge base for relevant strategy documents, design decisions, and established context before assessing any opportunity."*

---

## Acceptance Criteria

| AC | Pass condition |
|---|---|
| AC-6.1 | `python -m librarian.app` (run from `advisor_team/` directory) starts without error; `GET http://localhost:7778/mcp` returns a valid MCP capabilities response |
| AC-6.2 | An external MCP client calling `run_team` with `team_id="librarian"` and a retrieval query receives a valid `RetrievalResult`-shaped response |
| AC-7.1 | Scout session log shows a `document_registry` query call before Exa search; if a matching `source_url` exists with `last_indexed_at` within 7 days, no duplicate Exa call is made for that URL |
| AC-7.2 | Guardian session log shows a `knowledge` search call before producing a `FocusAssessment`; at least one retrieved document appears in the `reasoning` field of the assessment |

---

## Constraints

- `librarian_registry_tool` is read-only — `enable_insert`, `enable_update`, `enable_delete` all `False`
- Scout and Guardian append knowledge/tool usage only — do not modify output schemas or Telegram flow
- MCP server runs on port `7778`; do not reuse `7777` if advisor_team AgentOS is running
- No cross-agent writes: Scout and Guardian read from the library; they do not write to `document_registry`
