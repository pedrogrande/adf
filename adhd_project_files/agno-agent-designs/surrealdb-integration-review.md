# SurrealDB Integration Design Plan v1.1 — Design Review (Pass 2)

## Verdict
**REQUIRES REVISION**

Step 10 DB Write Verification is same-agent self-checking, not independent executor/verifier separation (Layer 5 hard gate still blocked). Error handling pattern (Step 9) is well-designed but "Current State vs Target State" matrix still shows target configuration in "Current Reads/Writes" columns instead of baseline reality. AC#10 claims verification but implementation is agent validating own writes.

## Technical Verification Summary
| Claim | Source in Plan | Verification Result |
| :---- | :------------- | :------------------ |
| `make_session_db()` factory | Step 1, agents/research/db.py | ✅ CONFIRMED (lines 25-27) |
| `make_surreal_mcp()` factory | Step 2, agents/research/db.py | ✅ CONFIRMED (lines 57-71) |
| SurrealSessionDb class | Step 1 | ✅ CONFIRMED (agno.db.surrealdb) |
| MCPTools class | MCP Tools Usage Pattern | ✅ CONFIRMED (agno.tools.mcp) |
| `verify_write()` helper function | Step 10 | ⚠️ UNVERIFIED — described but not implemented; no code exists |
| `agent_runs` permissions NONE for UPDATE/DELETE | Safety and Reversibility, AC#9 | ✅ CONFIRMED (schema.surql lines 230-233) |
| `specialist_assessments` UNIQUE index | Schema Extensions Required | ⚠️ UNVERIFIED — plan shows schema but schema.surql in workspace does not contain this table yet |
| `pipeline_runs` table | Schema Extensions Required | ⚠️ UNVERIFIED — plan shows schema but schema.surql in workspace does not contain this table yet |
| Scout writes to sources in agents/scout.py | Agent DB Operations Matrix | ❌ INCORRECT — agents/scout.py has NO DB write code (line 91 comment only) |
| Critic writes to sources in agents/critic.py | Agent DB Operations Matrix | ❌ INCORRECT — agents/critic.py has NO DB write code |
| Specialists write specialist_assessments | Agent DB Operations Matrix | ❌ INCORRECT — agents/specialist.py has NO DB write code |
| Pipeline writes pipeline_runs | Agent DB Operations Matrix | ❌ INCORRECT — agents/pipeline.py has TODO stubs only (line 100+) |
| DB write code exists in agents/research/ | Verification context | ✅ CONFIRMED — agents/research/{scout,critic,specialist,workflow}.py contain working DB write patterns via MCPTools |

## Acceptance Criteria Review

### Sufficiency Verdict
**SUFFICIENT** (conditional on implementation)

Criteria #10-12 (new additions) address trust/safety gaps from Pass 1. Coverage question answer is coherent. However, AC#10 "DB writes independently verified" is architecturally unsound — `verify_write()` called by same agent is self-verification, not independent verification.

### Findings
| Criterion | Group | Finding Type | Detail |
| :-------- | :---- | :----------- | :----- |
| #10 | Trust and Safety | Not independent | `verify_write()` called immediately after `write_*_to_db()` by same agent; no structural separation of executor (writer) and verifier (validator). Same-agent checking own work is self-auditing, not independent verification (violates Layer 5 hard gate requirement). |
| #1 | Brief Compliance | Traceability gap | "Traces to" = Brief, but actual workspace has `agents/research/shared.py` already implementing this pattern — criterion doesn't acknowledge existing implementation vs. new target |
| #6 | Brief Compliance | Not verifiable | Formula "(1 Scout + 1 Critic + 8 Specialists + 1 Pipeline)" assumes each agent logs exactly once; could pass if Pipeline logs 11x and others log 0x; should verify agent_role distribution, not just COUNT |
| #11 | Trust and Safety | Verifiable | Disconnect test is concrete and falsifiable; good criterion |
| #12 | Trust and Safety | Verifiable | Rollback procedure is step-by-step and testable; good criterion |

### Coverage Gaps
Elements of the brief not covered by any criterion:
- **Schema migration reversibility**: Can `specialist_assessments` and `pipeline_runs` tables be dropped cleanly if migration fails? No criterion validates clean schema rollback
- **Performance under load**: What if 100 sources write to DB concurrently? No latency/throughput criterion
- **Data corruption detection**: If a write succeeds but writes malformed JSON to a field, how is it detected? `verify_write()` checks existence, not content validity

### The coverage question
**Could the agent pass all criteria and still fail to serve the stated human need?**

**REVISED ANSWER: YES** (marginal case). If `verify_write()` passes (confirming record exists) but writes contain malformed data (e.g., `domain` field has invalid ENUM value bypassing schema ASSERT), criteria pass but DB contains corrupt records. Need data integrity criterion beyond existence check.

## 9-Layer Evaluation
| Layer | Score | Key Finding |
| :---- | :---- | :---------- |
| 1 — Purpose | ⚠️ Weak | Purpose stated ("unified database, complete audit trail, persistent outputs") but still fidelity-only. Human capability gain (enrichment axis) not addressed — what does unified storage enable humans to do that dual-DB confusion prevented? |
| 2 — Identity | ❌ Missing | Still infrastructure migration, not agent design. 9-layer framework forced fit. Document should be "SurrealDB Migration Runbook" not agent design plan. |
| 3 — Specification | ⚠️ Weak | **Hard gate improvement but not resolved**: AC#10-12 added (verification, error handling, rollback) but AC#10 architecturally flawed (same-agent self-check). No exploration phase documented (were PostgreSQL, file-based JSON, or keep-SQLite alternatives evaluated?). Coverage question answer improved to "No" but spot-check reveals data integrity gap. |
| 4 — Context | ⚠️ Weak | Step 9 adds error context (what agents log when DB fails) — improvement from Pass 1. Still missing: what context do downstream agents need when upstream DB writes fail partially? |
| 5 — Trust | ❌ Missing | **Hard gate STILL BLOCKED**: Step 10 describes `verify_write()` but it's called by executor agent immediately after write — same agent validates own work. Not architectural separation. PipelineResultVerifier (existing, pipeline.py line 330+) verifies metrics, not DB integrity. No independent DB validator exists. |
| 6 — Safety | ⚠️ Weak | **Hard gate PARTIALLY resolved**: Step 9 error handling pattern is sound (try/except, log failure, continue with in-memory result). Reversibility table present (CREATE operations irreversible without admin DELETE). Rollback procedure documented. HOWEVER: Rollback is code-level (revert imports) not schema-level (DROP tables). If `specialist_assessments` schema is corrupt, rollback doesn't undo it. Fail-safe defaults table is clear and correct. |
| 7 — Ecosystem | ✅ Strong | MCP Tools usage pattern correct (Docker stdio, one instance per agent). Shared DB pattern confirmed working in agents/research/shared.py. Infrastructure assumptions explicit (Docker must be running). |
| 8 — Improvement | ❌ Missing | No retrospective trigger. No before/after metrics planned (latency, error rate). No pattern extraction for future migrations. |
| 9 — Human Enrichment | ❌ Missing | Still not addressed. Unified DB reduces cognitive overhead (one query language vs two) but plan doesn't frame this as human capability gain. |

## Strengths
- **[Layer 6]** Error handling pattern (Step 9) is production-grade — try/except wraps all DB writes, failures logged to `agent_runs` with `db_write_failed` action_type, pipeline continues with in-memory results; graceful degradation design enables resilience
- **[Layer 6]** Reversibility classification table is explicit and accurate — correctly identifies CREATE sources as irreversible without admin DELETE, notes `agent_runs` UPDATE/DELETE NONE schema enforcement (confirmed schema.surql lines 230-233); honest about limitations
- **[Layer 6]** Rollback procedure is concrete and testable — 5-step checklist with code snippets; AC#12 makes rollback a first-class criterion; shows migration is designed to be reversible at code level
- **[Layer 3]** AC#11 (error handling) and AC#12 (rollback) are well-designed — both falsifiable, verifiable, and trace to implemented sections; disconnect-SurrealDB test is a genuine failure injection test
- **[Layer 7]** Technical verification against workspace confirms agents/research/ implementation exists and works — provides proof-of-concept that SurrealDB+MCP pattern is viable before migrating agents/ folder

## Weaknesses
- **[Layer 5 — Hard Gate STILL BLOCKED]** Step 10 "DB Write Verification" is same-agent self-checking, not independent verification — `verify_write()` called by executor agent immediately after `write_*_to_db()` means Scout validates Scout's own writes, Critic validates Critic's own writes. Layer 5 framework requirement: "The separation is not policy; it is architecture." Self-verification is policy (agent chooses to check), not architecture (agent structurally cannot skip check). No independent DB validator agent exists; PipelineResultVerifier (pipeline.py line 330-400) verifies pipeline metrics (IDS, UPR), not database row integrity
- **[Layer 3 — Hard Gate PARTIALLY RESOLVED]** "Current State vs Target State" section title claims to separate baseline from target, but Agent DB Operations table shows "Current Reads" and "Current Writes" columns filled with target operations (e.g., Scout "Current Writes" = "`sources`, `agent_runs`") when actual current state is ZERO writes. Grep evidence confirms agents/{scout,critic,specialist,pipeline}.py contain no DB write code. Matrix should show "Current Writes: None" for all agents, with separate "Target Writes" column showing post-migration operations
- **[Layer 3]** AC#10 "DB writes independently verified" is architecturally false — pass condition says `verify_write()` confirms key fields match expected values, but implementation (Step 10 note) clarifies this is NOT a separate verifier agent, just lightweight sanity check by executor. Criterion claims independence that design does not provide. Should be reworded: "DB writes sanity-checked by executor agent" (honest but fails Layer 5 gate) or redesign to add independent DbWriteVerifier agent (satisfies Layer 5)
- **[Layer 6]** Rollback procedure rolls back code (revert imports, comment out DB calls) but not schema — if `specialist_assessments` table is created with corrupt schema or migration adds invalid data, rollback doesn't include `DROP TABLE specialist_assessments; DROP TABLE pipeline_runs;` step. Schema-level rollback needed for full reversibility
- **[Layer 3]** AC#6 "Audit trail complete" validates total count (11 entries) but not agent_role distribution — could pass if one agent logs 11 times with different action_types while others log zero. Should verify: `SELECT agent_role, COUNT(*) FROM agent_runs GROUP BY agent_role` returns Scout=1, Critic=1, Specialists=8, Pipeline=1 with zero tolerance for deviation
- **[Layer 3]** No exploration phase documented — plan jumps to SurrealDB without evidence that PostgreSQL (already in stack per agents/shared.py knowledge base), file-based JSON append log, or keep-SQLite-with-export-script were considered. Layer 3 hard gate: "Was the option space explored and a direction chosen before criteria were written?" Answer: not documented
- **[Layer 8]** No retrospective mechanism — no commit to measure migration success (latency before/after? error rate? human query time reduction?). No pattern extraction ("DB migration checklist for future work"). No trigger for evaluation ("After 30 days, compare SQLite vs SurrealDB pipeline performance")
- **[Layer 1]** Enrichment axis still missing — plan addresses outputs ("unified database") but not human capability delta. Unified SurrealQL interface should enable researchers to ask questions code doesn't anticipate (graph traversals, retroactive pattern queries) — frame this as human empowerment, not just system functionality
- **[Layer 4]** Partial improvement on context — Step 9 adds error logging context (what gets written to `agent_runs.uncertainty_flags`) but doesn't specify what downstream agents see when upstream DB writes fail. If Scout writes source to DB but write fails, does Critic receive in-memory ScoutOutputRecord with `source_id=None`? What does Critic do with missing DB reference?
- **[Layer 6]** Fail-safe defaults table shows "Continue execution" for all error conditions, but Step 3 pattern shows `write_result_to_db(result)` called AFTER `agent.run()` — if DB write fails, agent still wrote response to session DB (SurrealSessionDb). Is session write atomic with schema write? If session succeeds but schema write fails, does agent re-run on retry or does session DB already have stale result cached?

## Prioritised Recommendations
Ordered by impact — highest first. Each recommendation must be actionable by the designer in a single revision pass.

| Priority | Layer | Recommendation | Rationale |
| :------- | :---- | :------------- | :-------- |
| 1 | Layer 5 | Add Step 11: Independent DB Write Validator — create `DbIntegrityVerifier` agent (separate from executor agents) that runs AFTER all pipeline agents complete; queries each table (sources, specialist_assessments, pipeline_runs, agent_runs), validates row counts match expectations, checks FOREIGN KEY integrity (source_id references exist in sources table), validates ENUM values against schema ASSERT constraints, flags schema violations; logs to `agent_runs` with agent_role='db_verifier'; AC#10 updated to require DbIntegrityVerifier passes before pipeline marked complete | Hard gate: Layer 5 requires executor/verifier architectural separation; `verify_write()` by same agent is self-auditing, not independent validation; separate verifier agent structurally enforces that writer cannot bypass verification |
| 2 | Layer 3 | Fix "Current State vs Target State" — rename "Agent DB Operations" table to "Target DB Operations After Migration" and add NEW section "Current DB Operations Baseline" showing: Scout (Current Reads: None, Current Writes: None), Critic (Current Reads: None, Current Writes: None), Specialists (Current Reads: None, Current Writes: None), Pipeline (Current Reads: None, Current Writes: None); add Evidence column citing grep search results confirming zero DB operations in agents/*.py | Hard gate: accurate baseline is prerequisite for risk assessment; current matrix claims target state as current state; designer must verify actual workspace state per user brief requirement |
| 3 | Layer 6 | Extend Rollback Procedure (Step 5.5): Add schema rollback — after commenting out DB write calls, run `surreal sql --conn ws://localhost:8000 --user root --pass root --ns adhd_research --db research "DROP TABLE IF EXISTS specialist_assessments; DROP TABLE IF EXISTS pipeline_runs;"` to undo schema changes; document that sources/agent_runs tables are NOT dropped (contain pre-migration data); test rollback AC#12 updated to verify both code AND schema revert | Layer 6 reversibility requires schema-level undo, not just code-level; corrupt table schemas or partially-migrated data need clean removal path |
| 4 | Layer 3 | Reword AC#10 from "DB writes independently verified" to "DB writes executor-validated and independently verified" with two-part pass condition: (1) `verify_write()` sanity check by executor passes (current Step 10), (2) DbIntegrityVerifier (new Step 11) independently validates all tables post-pipeline | Layer 3 criteria must be honest about architecture; current AC#10 claims independence that Step 10 note clarifies does not exist; two-tier verification (self-check + independent) satisfies both completeness and Layer 5 separation |
| 5 | Layer 3 | Fix AC#6 to verify agent_role distribution — pass condition: `SELECT agent_role, COUNT(*) FROM agent_runs WHERE created_at >= $pipeline_start GROUP BY agent_role` returns exactly {scout: 1, critic: 1, specialist: 8, pipeline: 1} with zero entries for other roles and zero tolerance for count deviation | Prevents false pass where one agent logs all 11 entries; validates that audit trail captures multi-agent execution correctly |
| 6 | Layer 3 | Add "Exploration Phase" section before Implementation Steps — document alternatives considered: (A) Keep SQLite + Python export script to SurrealDB post-pipeline, (B) Migrate to PostgreSQL (already in stack for vector knowledge), (C) File-based JSON append log + retroactive import, (D) SurrealDB (chosen); justify choice: graph queries needed (RELATE edges for source_attributes, finding_attributes), Docker already required (MCP pattern viable), unified query language reduces researcher cognitive load | Layer 3 hard gate: specification requires option space exploration before committing; plan must show SurrealDB was selected from alternatives, not defaulted into |
| 7 | Layer 4 | Add "Downstream Context on Failure" section in Step 9 — specify what Critic receives when Scout's DB write fails: ScoutOutputRecord with `source_id=None` OR `source_id="TEMP_MEMORY_ONLY"` and `uncertainty_raised=True`, `uncertainty_note="DB write failed; record exists in-memory only"`; Critic must handle missing DB reference gracefully (skip DB UPDATE, log uncertainty) | Layer 4 context: agents need explicit knowledge of failure modes; partial DB writes create ambiguous state; downstream must know upstream failure occurred and how to respond |
| 8 | Layer 1 | Add "Human Impact" section after Summary — explain how SurrealDB enables human capability gains: (1) Researchers query pipeline history retroactively without asking developers (graph traversals like "show me sources approved by Critic but uncertainty-flagged by Specialists in neuroscience domain"), (2) Single SurrealQL syntax reduces context-switching overhead vs dual SQLite+SurrealDB, (3) Audit trail enables pattern mining questions not anticipated by agent code (e.g., "which evidence tiers correlate with high uncertainty rates?") | Layer 1 enrichment axis: frame migration as enabling human discovery and reducing cognitive load, not just system functionality; unified DB is tool for human empowerment, not just agent persistence |
| 9 | Layer 8 | Add "Retrospective Trigger" section after Acceptance Criteria — commit to evaluate migration 30 days post-deployment: measure (1) avg pipeline runtime vs SQLite baseline, (2) DB write error rate, (3) human query time (time from question to answer using SurrealQL), (4) researcher-initiated query count (proxy for empowerment); extract patterns to "DB Migration Checklist" in agents/research/db.py docstring; update pattern library | Layer 8 improvement: migrations without retrospectives waste learning opportunities; structured evaluation triggers ensure system gets smarter from this work |
| 10 | Layer 6 | Clarify atomicity in Step 3 "Post-Execution DB Writes" — document whether `agent.run()` writes to session DB (SurrealSessionDb) atomically with schema DB writes (via MCPTools); if not atomic, specify retry behavior: does agent re-run on DB write failure or does session cache prevent re-execution? Add fail-safe: if session write succeeds but schema write fails, mark session record with `db_write_pending=True` for manual reconciliation | Layer 6 safety: partial success (session written, schema not) creates inconsistent state; atomicity or idempotency must be explicit; retry logic depends on session/schema write ordering |

## Hard Gate Summary

**One hard gate failure blocks APPROVED verdict:**

1. **Layer 5 (Trust) — DB write verification is not independent** — Step 10 describes `verify_write()` helper called by executor agent immediately after `write_*_to_db()` succeeds. Scout calls `verify_write("scout", source_id, ...)`, Critic calls `verify_write("critic", source_id, ...)` — same agent validates own writes. Layer 5 framework requirement: "An executor cannot hold the verify tool for its own output" and "The separation is not policy; it is architecture." Self-verification is policy (agent chooses to check), not structural separation (agent cannot skip check). AC#10 claims "DB writes independently verified" but implementation note in Step 10 clarifies this is "NOT a separate verifier agent — it's a lightweight sanity check." Claims independence; delivers self-auditing. No independent DB validator agent exists. PipelineResultVerifier (existing, pipeline.py lines 330-400) verifies pipeline metrics (IDS, UPR, approval_rate), not database row integrity (record existence, schema compliance, foreign key validity).

**Pass 1 hard gates reassessment:**

2. **Layer 3 (Specification) — PARTIALLY RESOLVED** — AC#10-12 added (verification, error handling, rollback) address Pass 1 coverage gaps. However: (a) AC#10 architecturally flawed (same-agent self-check per finding above), (b) "Current State vs Target State" section exists but Agent DB Operations table still shows target operations in "Current Reads/Writes" columns instead of baseline zero state (grep evidence confirms agents/*.py have no DB writes), (c) No exploration phase documented (were alternatives evaluated before committing to SurrealDB?). Coverage question answer improved to "No" but spot-check reveals data integrity gap (verify_write checks existence, not content validity). Criteria count increased from 10 to 15 but foundational issues remain.

3. **Layer 6 (Safety) — PARTIALLY RESOLVED** — Step 9 error handling pattern is production-ready (try/except, log failure, continue with in-memory result). Reversibility classification table present and accurate. Rollback procedure documented (5 steps, code snippets, testable). HOWEVER: Rollback is code-level only (revert imports, comment out DB calls) — does not include schema rollback (DROP TABLE specialist_assessments, pipeline_runs). If migration creates corrupt schema or partial data, rollback doesn't undo schema changes cleanly. Fail-safe defaults table is sound. Improvement from Pass 1 but not complete resolution.

**Summary:** 1 hard gate still blocked (Layer 5 trust), 2 partially resolved (Layers 3 and 6). Plan shows significant improvement from Pass 1 (error handling, rollback, new criteria) but core architectural issue remains: no independent verification of DB writes.
