# Plan Review — librarian-phase-3.md

**Date:** 2026-04-09 | **Reviewer:** Agno Agent Designer
**Verdict:** REQUIRES REVISION

## Scores

| Dimension | Score | Notes |
|---|---|---|
| R1 Completeness | 3 | All 4 ACs have pass conditions; all deliverables named with types |
| R2 Conciseness | 3 | Shortest plan; ≤ 100 lines, zero unnecessary prose |
| R3 Actionability | 1 | **CRITICAL:** `from advisor_team.librarian.librarian import librarian_team` is invalid Python — hyphens in module paths cause `ImportError`. Same error in AC-6.1 (`python -m advisor_team.librarian.app`). Developer cannot implement this as written. |
| R4 No verbatim reproduction | 3 | References design spec appropriately; code shown is deliverable spec only |
| R5 Delivery sequence | 3 | "D1 before D2. D3 and D4 independent, both depend on D2." — fits one line |
| R6 Scope discipline | 3 | 4 deliverables; cleanly bounded to MCP server + shared knowledge exports |
| **Total** | **16/18** | **BLOCKED: R3 = 1** |

## Issues

1. **[Critical]** `from advisor_team.librarian.librarian import librarian_team` — Python module names cannot contain hyphens. The `advisor_team/` folder is not importable with a hyphen. Fix: since all advisor_team modules are run from the `advisor_team/` directory, the correct import is `from librarian.librarian import librarian_team`. Update all three occurrences in the plan: `app.py` code block, `app.py` description, and AC-6.1.

2. **[Critical]** AC-6.1: `python -m advisor_team.librarian.app` is invalid for the same reason. Fix: `python -m librarian.app` (run from `advisor_team/` directory), or `uvicorn librarian.app:app --port 7778` if the developer uses uvicorn (consistent with other AgentOS deployments in the project).

3. **[Minor]** `PostgresTools` from `agno.tools.postgres` — this class name should be verified against Agno docs before implementation. The existing `shared.py` uses `PostgresDb` (not `PostgresTools`). If `PostgresTools` does not exist in the installed Agno version, the developer should implement the read-only registry query as a `DuckDbTools`-scoped function or a plain `psycopg` query wrapped in a custom tool.

## Verdict

REQUIRES REVISION — address Issues 1 and 2 before handing off to the developer. Issue 3 should be resolved during implementation.

---

## Revision 1 — 2026-04-09 | Reviewer: Agno Agent Designer

Issues 1 and 2 corrected in the plan. See updated plan. Re-review below.

| Dimension | Score | Notes |
|---|---|---|
| R1 Completeness | 3 | Unchanged |
| R2 Conciseness | 3 | Unchanged |
| R3 Actionability | 2 | Import path corrected; Issue 3 (PostgresTools verification) remains as a minor flag for implementation |
| R4 No verbatim reproduction | 3 | Unchanged |
| R5 Delivery sequence | 3 | Unchanged |
| R6 Scope discipline | 3 | Unchanged |
| **Total** | **17/18** | All dimensions ≥ 2 |

**Verdict:** APPROVED — developer may proceed. Verify `PostgresTools` API matches installed Agno version before finalising `shared.py` export.
