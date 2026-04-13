# ADHD Research Pipeline — Retrospective
**Date**: 2026-04-05  
**Scope**: `adhd_project/` — Scout → Critic → Specialists → Pipeline Orchestrator + SurrealDB integration  
**Facilitator**: Retro Facilitator Agent

---

## 1. Executive Summary

- **Structured design output (9-layer framework) paid for itself**: design docs caught executor/verifier conflation, tool bloat, and spec vagueness before code was written — saving debug cycles.
- **Ollama is not a drop-in for OpenAI-compatible agents**: `output_schema=`, float types, and JSON-in-prose are all Ollama-specific failure modes that must be planned for, not discovered runtime.
- **Pydantic schema and instruction examples must be co-maintained**: every mismatch between the JSON example in an agent's instructions and the Pydantic model definition produced a validation failure. These are two representations of the same contract; treat them as one.
- **MCP was over-used for a job that `AsyncSurreal` does better**: MCP Docker transport was retained long after direct DB writes were the simpler path; the cost was spurious connection errors on every agent call.
- **SurrealDB v2→v3 is a breaking migration, not a patch**: flat response dicts, deprecated `type::thing`, and SCHEMAFULL strictness changes all bit in sequence — next project should pin `surrealdb` Python client version and test schema import first.

---

## 2. What Worked Well

| Pattern | Why It Worked |
|:--------|:--------------|
| **9-layer design review gate** | Caught executor/verifier conflation in Scout design before implementation. Identified `output_schema=` risk. Blocked SurrealDB design for same-agent self-verification. Saved implementation rework. |
| **`AsyncSurreal` for all DB writes** | Direct async client is simpler, debuggable, and correct. No Docker dependency, no `arun()` ambiguity, no connection-per-call overhead. Replaced MCP writes cleanly. |
| **`model_dump_json()` as agent prompt** | Passing full `ScoutOutputRecord.model_dump_json(indent=2)` to Critic/Specialist prompts eliminated "I cannot complete this without metadata" failures entirely. Structured prompt = structured context. |
| **Graceful-degradation error handling** | Wrapping all DB writes in `try/except` + logging to `agent_runs` (without halting the pipeline) meant a failed DB write never killed a run. In-memory results persist even when persistence fails. |
| **`_extract_json_str` with `find("{")`** | Searching for the first `{` and last `}` handles prose-before-JSON, fenced JSON, and plain JSON uniformly. Fence-stripping alone failed when Ollama prefixed answers with explanatory text. |
| **DOI-based deduplication before CREATE** | Pre-checking the DB before writing prevented duplicate source records that would corrupt citation trails. Correctly placed before the costly `arun()` call. |
| **`RecordID` objects for `record<>` fields** | Once the pattern was established, SurrealDB foreign key fields worked reliably. The fix is a one-liner; discovering it required debugging. |
| **Parallel Critic + Specialist execution** | `asyncio.gather()` with per-specialist `asyncio.wait_for(timeout=60)` gave parallelism without a single slow model blocking the pipeline. Timeouts degrade gracefully. |
| **Separate `db.py` for connection factories** | Centralising `SURREALDB_URL`, `_CREDS`, `SURREALDB_NS`, `SURREALDB_DB` in one module prevented credential drift across 4 agent files and made environment changes a single edit. |
| **Schema import via Python split-on-`;`** | Discovering that `surreal import` uses backup protocol (unsupported on SurrealKV) was painful, but the Python `AsyncSurreal` workaround (split on `;`, execute statements one-by-one) is now a documented pattern. |

---

## 3. Gotchas & Anti-Patterns

| Issue | Root Cause | Fix Applied | Prevention |
|:------|:-----------|:------------|:-----------|
| **`output_schema=` fails with Ollama** | Agno's structured output uses OpenAI function-calling format; Ollama returns a `'properties'` error | Removed `output_schema=` from all 10 agents; migrated to explicit JSON schema in instructions + `_extract_json_str` + `model_validate` parsing | Never use `output_schema=` with Ollama. Document this constraint in agent template. |
| **`limitations_noted` type mismatch** | Pydantic: `Optional[str]`. Instructions example: `[]` (list). Model returned a list, Pydantic rejected it | Fixed instructions example to `""`, model returned string | Keep instructions JSON example and Pydantic model in sync — they are the same contract |
| **`domain_corrections_suggested` type mismatch** | Pydantic: `Optional[dict]`. Instructions example: `[]`. Model returned strings | Added normalisation in parsing layer: `if not isinstance(..., (dict, type(None))): set to None` | Use `Optional[dict]` in schema AND show `null` in instructions example, never `[]` |
| **`credibility_score` float returned by Ollama** | Pydantic: `int`. Ollama returned `4.5` | Added `round()` coerce in parsing layer before `model_validate` | Declare `float` in Pydantic and convert to `int` downstream, or use `field_validator` |
| **Critic received only source ID, no metadata** | `critic.arun(f"Review source: {scout_output.source_id}")` — no content | Migrated to `scout_output.model_dump_json(indent=2)` as prompt body | Always pass full structured context object as prompt, not an ID string |
| **MCP Docker transport left in tool lists** | `make_surreal_mcp()` retained after migrating to `AsyncSurreal` | Removed from all agent tool arrays | Remove tools immediately when superseded; stale tools generate real errors |
| **SurrealDB v2→v3 breaking changes** | Response format changed (nested lists → flat dicts); `type::thing` deprecated; SCHEMAFULL strictness increased | Patched Scout parsing; updated schema; removed `type::thing` calls | Pin `surrealdb` Python client version; smoke-test schema import and a round-trip write before writing agent code |
| **`surreal import` CLI fails on SurrealKV** | CLI uses backup protocol; SurrealKV doesn't support it | Python `AsyncSurreal` client, split schema on `;`, execute statements one-by-one | Never use `surreal import` CLI for SurrealKV. Use the Python client pattern from day one. |
| **`agent_id=` and `storage=` wrong Agno API** | Initial code guessed parameter names; neither exists in `Agent.__init__()` | Inspected working agents; correct param is `db=` | Read working agent code before writing new agents; do not guess constructor params |
| **Plain string fails for `record<>` fields** | `"sources:abc"` is a string; SurrealDB `record<sources>` field requires a `RecordID` object | Wrap all record references: `RecordID(table, key)` | Add explicit `RecordID` conversion in every `write_*_to_db()` helper |
| **Fence-stripping failed for prose-prefixed JSON** | `raw.startswith("```")` only strips fences; Ollama often writes a sentence before the JSON block | Use `raw[raw.find("{"):raw.rfind("}")+1]` instead | Never strip fences as primary strategy. Find first `{` and last `}` — this handles all formats |
| **Specialist timeout too short** | 30s default; Ollama models on local hardware take 45–90s for structured output | Increased to `timeout=60` in `run_specialist_with_timeout` | Set timeout ≥ 60s for any agent running on Ollama. Profile first run before committing to a value. |

---

## 4. Reusable Patterns

### P1 · Ollama Structured Output Contract
Never use `output_schema=` with Ollama models. Instead: (1) embed a complete JSON schema example in the agent's instructions, (2) implement a parsing helper that uses `raw.find("{")` / `raw.rfind("}")` to extract the JSON from prose, (3) apply explicit type coercions before `model_validate` (e.g., `round()` for ints, `None` for unexpected list values). This three-part contract is reusable across any Ollama-backed agent.

### P2 · Schema–Instruction Co-Maintenance
The Pydantic model and the JSON example in the agent's instructions are two representations of the same output contract. Treat them as a single artefact: when you change the Pydantic field type, update the example in instructions in the same commit. Any divergence produces a validation failure that requires debugging the output of a live model run — expensive. Use a code comment `# KEEP IN SYNC WITH instructions JSON example` above each field that has a non-obvious representation.

### P3 · Structured Context Prompt
When passing data between agents, always pass the full structured object as the prompt body — not an ID or a summary. Use `source_record.model_dump_json(indent=2)` as the prompt. This prevents the downstream model from refusing or hallucinating due to missing context, and it makes the prompt reproducible and testable without running the upstream agent.

### P4 · Graceful DB Write Wrapper
All agent DB writes should use this pattern: `try: ... async with AsyncSurreal(...) as conn: ...` / `except Exception as e: await log_agent_action(..., notes=str(e)); return None`. Never raise from a DB write helper. Return `None` on failure. This keeps the pipeline alive when persistence fails — in-memory results are still usable for the human even if the write failed. Log every failure to the audit table for later diagnosis.

### P5 · `find("{")`-Based JSON Extraction
Replace all fence-stripping JSON parsers with: `start = raw.find("{"); end = raw.rfind("}"); return raw[start:end+1]`. This is the minimum sufficient parser for Ollama outputs: it handles plain JSON, fenced JSON, and prose-prefixed JSON uniformly. Keep a fence-strip fallback for the edge case where no `{` is found.

### P6 · Parallel Agents with Per-Agent Timeout
Run parallel agents using `asyncio.gather()` with individual per-agent `asyncio.wait_for(coro, timeout=60)` wrappers — not a single outer timeout on the `gather`. Per-agent timeouts enable graceful degradation (timeouts return `None`, filtered out downstream) rather than cancelling the whole batch if one agent is slow.

### P7 · Single DB Connection Module
Put all SurrealDB connection constants (`URL`, `_CREDS`, `NS`, `DB`) in a single `db.py` module. All agents import from this module — never inline connection strings. Enables environment switching (dev/prod) with a single edit and prevents credential drift across agent files.

### P8 · Schema-First SurrealDB Migration
Before writing any agent that touches SurrealDB: (1) apply the full schema via Python `AsyncSurreal` (split on `;`) to a running instance, (2) insert and query a test record for each table, (3) verify `UNIQUE` indexes and `SCHEMAFULL` constraints work as expected. Do this in isolation before wiring agents. Schema issues discovered during agent testing are 5× harder to diagnose than schema issues discovered in a dedicated schema smoke test.

### P9 · Tool Hygiene — Remove on Supersede
When a tool is replaced (e.g., MCP transport replaced by `AsyncSurreal`), remove it from the agent's tool list in the same PR. Stale tools are not inert — they attempt to connect, generate errors, and add confusion. The cost of removing a tool is one line; the cost of leaving it is debugging phantom connection errors during every test run.

---

## 5. Recommended Starting Template

Use this checklist before writing agent code for a new multi-agent research pipeline.

### Infrastructure
- [ ] Pin `surrealdb` Python client version in `requirements.txt`
- [ ] Apply schema via Python `AsyncSurreal` (split on `;`) — do NOT use `surreal import` CLI with SurrealKV
- [ ] Smoke-test schema: insert + query a record for each table; verify UNIQUE indexes enforce
- [ ] Create `db.py` with all connection constants; confirm all agents import from it

### Ollama agent setup
- [ ] No `output_schema=` on any Ollama-backed agent
- [ ] Instructions contain a complete, accurate JSON example for the expected output
- [ ] JSON example matches the Pydantic model field-for-field (types, nullability, list vs dict vs string)
- [ ] `_extract_json_str` uses `raw.find("{")` / `raw.rfind("}")` strategy
- [ ] Parsing layer includes type coercions: `round()` for int fields, `None`-normalisation for dict fields that models return as lists
- [ ] Agno agent constructor uses `db=` (not `storage=`, not `agent_id=`) — verify against working agent

### Prompt design
- [ ] Agents that receive upstream output use `.model_dump_json(indent=2)` as prompt body — never an ID string
- [ ] Agent instructions include the full output JSON schema example, not just field names

### Tool list
- [ ] Each agent's tool list is reviewed: only tools actually needed for the agent's role
- [ ] No stale tools left in from a previous design iteration

### DB write helpers
- [ ] Every `write_*_to_db()` function wraps in `try/except` — never raises
- [ ] All `record<>` field values use `RecordID(table, key)` not plain string
- [ ] `log_agent_action()` called on success AND failure
- [ ] `log_agent_action()` itself is silent on exception (audit trail must not crash pipeline)

### Parallelism
- [ ] Parallel agents use `asyncio.gather()` with per-agent `asyncio.wait_for(timeout=60)` wrappers
- [ ] Timeout ≥ 60s for Ollama models (profile first; adjust based on hardware)
- [ ] `None` results from timeouts are filtered out before downstream parsing

### Schema / Pydantic
- [ ] `SCHEMAFULL` tables in SurrealDB have schema applied before agents run
- [ ] Every optional field in Pydantic that has a non-obvious JSON representation is marked `# KEEP IN SYNC WITH instructions example`
- [ ] Field types validated against what Ollama actually returns (test with a sample prompt before wiring to pipeline)
