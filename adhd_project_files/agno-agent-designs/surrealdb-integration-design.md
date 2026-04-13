# SurrealDB Integration Design Plan v1.1

## Summary

Wire pipeline agents to SurrealDB. Replace SQLite session storage with SurrealSessionDb. Add MCP tools to agents for schema table access. Implement post-execution DB writes with error handling and verification. Append-only audit log ensures reversibility.

**Migration scope**: Session storage + DB write operations + new tables (`specialist_assessments`, `pipeline_runs`).

**Human benefit**: Single query interface (SurrealQL) replaces dual-DB confusion. Audit trail enables retrospective pattern mining without manual log parsing.

---

## Current State vs Target State

### Session Storage
| Component | Current | Target |
|:----------|:--------|:-------|
| Shared DB | SQLite via `agents/shared.py` | SurrealSessionDb via `agents/research/shared.py` |
| Import path | `from agents.shared import db` | `from agents.research.shared import surreal_session_db as db` |

### Agent DB Operations
| Agent | Current Reads | Current Writes | Target Reads | Target Writes | MCP Tools |
|:------|:-------------|:---------------|:-------------|:--------------|:----------|
| Scout | None | None | None | `sources`, `agent_runs` | Yes (WRITE) |
| Critic | None | None | `sources` WHERE status='discovered' | `sources` (UPDATE), `agent_runs` | Yes (READ+WRITE) |
| Specialists | None | None | `sources` by source_id | `specialist_assessments`, `agent_runs` | Yes (READ+WRITE) |
| Pipeline | None | None | `sources` status counts | `pipeline_runs`, `agent_runs` | Yes (READ+WRITE) |

**Evidence**: grep search of `agents/*.py` confirms zero database write operations exist today. All agents return Pydantic models only.

---

## Schema Extensions Required

### New Table: `specialist_assessments`

```surql
DEFINE TABLE specialist_assessments SCHEMAFULL;

DEFINE FIELD source_id                   ON TABLE specialist_assessments TYPE record<sources>;
DEFINE FIELD specialist_domain           ON TABLE specialist_assessments TYPE string
    ASSERT $value IN ["neuroscience", "clinical_psychology", "ux_design", "education", "workplace", "relationships", "technology", "philosophy"];
DEFINE FIELD specialist_agent_id         ON TABLE specialist_assessments TYPE string;
DEFINE FIELD domain_depth_score          ON TABLE specialist_assessments TYPE int
    ASSERT $value >= 0 AND $value <= 10;
DEFINE FIELD domain_relevance            ON TABLE specialist_assessments TYPE string
    ASSERT $value IN ["irrelevant", "surface", "substantive", "central"];
DEFINE FIELD key_insight_preview         ON TABLE specialist_assessments TYPE option<string>;
DEFINE FIELD specialist_notes            ON TABLE specialist_assessments TYPE string;
DEFINE FIELD uncertainty_flag            ON TABLE specialist_assessments TYPE bool     DEFAULT false;
DEFINE FIELD uncertainty_note            ON TABLE specialist_assessments TYPE option<string>;
DEFINE FIELD domain_corrections_suggested ON TABLE specialist_assessments TYPE option<object>;
DEFINE FIELD specialist_reviewed         ON TABLE specialist_assessments TYPE bool     DEFAULT true;
DEFINE FIELD assessed_at                 ON TABLE specialist_assessments TYPE datetime VALUE time::now();
DEFINE FIELD created_at                  ON TABLE specialist_assessments TYPE datetime VALUE $before OR time::now();

DEFINE INDEX specialist_assessments_source ON TABLE specialist_assessments FIELDS source_id;
DEFINE INDEX specialist_assessments_domain ON TABLE specialist_assessments FIELDS specialist_domain;
DEFINE INDEX specialist_assessments_unique ON TABLE specialist_assessments FIELDS source_id, specialist_domain UNIQUE;
```

**Safety note**: UNIQUE index on (source_id, specialist_domain) prevents duplicate assessments.

### New Table: `pipeline_runs`

```surql
DEFINE TABLE pipeline_runs SCHEMAFULL;

DEFINE FIELD pipeline_run_id               ON TABLE pipeline_runs TYPE string;
DEFINE FIELD topic                         ON TABLE pipeline_runs TYPE string;
DEFINE FIELD started_at                    ON TABLE pipeline_runs TYPE datetime;
DEFINE FIELD completed_at                  ON TABLE pipeline_runs TYPE datetime;
DEFINE FIELD runtime_seconds               ON TABLE pipeline_runs TYPE float;
DEFINE FIELD sources_discovered            ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_deduplicated          ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_approved              ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_rejected              ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_held_for_review       ON TABLE pipeline_runs TYPE int;
DEFINE FIELD findings_extracted            ON TABLE pipeline_runs TYPE int     DEFAULT 0;
DEFINE FIELD sources_requiring_human_review ON TABLE pipeline_runs TYPE array<string>;
DEFINE FIELD ids_score                     ON TABLE pipeline_runs TYPE float;
DEFINE FIELD upr_score                     ON TABLE pipeline_runs TYPE float;
DEFINE FIELD approval_rate                 ON TABLE pipeline_runs TYPE float;
DEFINE FIELD uncertainty_rate              ON TABLE pipeline_runs TYPE float;
DEFINE FIELD domain_coverage               ON TABLE pipeline_runs TYPE object;
DEFINE FIELD verification_status           ON TABLE pipeline_runs TYPE option<string>;
DEFINE FIELD verification_details          ON TABLE pipeline_runs TYPE option<object>;
DEFINE FIELD db_write_errors               ON TABLE pipeline_runs TYPE option<array<string>>;
DEFINE FIELD created_at                    ON TABLE pipeline_runs TYPE datetime VALUE $before OR time::now();

DEFINE INDEX pipeline_runs_id ON TABLE pipeline_runs FIELDS pipeline_run_id UNIQUE;
DEFINE INDEX pipeline_runs_topic ON TABLE pipeline_runs FIELDS topic;
```

**Note**: `db_write_errors` field stores agent write failure messages for retrospective analysis.

---

## Implementation Steps

### Step 1: Update `agents/shared.py`

Replace SQLite imports with SurrealDB factories.

**Current:**
```python
from agno.db.sqlite import SqliteDb
db = SqliteDb(db_file="tmp/agentos.db")
```

**Target:**
```python
from agents.research.db import make_session_db, make_surreal_mcp

# Shared session DB for all pipeline agents (SurrealDB-backed)
db = make_session_db()

# Shared MCP tools instance (SurrealDB schema access)
mcp_tools = make_surreal_mcp()
```

**Note:** Keep `knowledge` as-is (PostgresDb vector store is separate concern).

---

### Step 2: Update Agent Tool Lists

Add `mcp_tools` to each agent's `tools` parameter.

| Agent File | Current Tools | Updated Tools |
|:-----------|:-------------|:--------------|
| `agents/scout.py` | `[DuckDuckGoTools(), ArxivTools()]` | `[DuckDuckGoTools(), ArxivTools(), mcp_tools]` |
| `agents/critic.py` | `[]` | `[mcp_tools]` |
| `agents/specialist.py` | `[]` | `[mcp_tools]` |
| `agents/pipeline.py` | `[]` | `[mcp_tools]` |

**Import change (all agent files):**
```python
from agents.shared import db, knowledge, mcp_tools
```

---

### Step 3: Implement Post-Execution DB Writes

Each agent must persist its output to SurrealDB after completing inference. Pattern:

```python
# After agent.run(input) completes:
result = agent.run(topic)  # Returns ScoutOutputRecord / CriticAssessment / etc.

# Persist to SurrealDB
write_result_to_db(result)  # New function per agent

# Log to agent_runs table
log_agent_action(
    agent_id="scout_v1",
    agent_role="scout",
    action_type="source_discovered",
    target_table="sources",
    target_id=result.source_id,
    model_used="minimax-m2.7:cloud",
    duration_ms=elapsed_time_ms,
)
```

---

### Step 4: Scout — Write to `sources` Table

**Function:** `write_scout_to_db(record: ScoutOutputRecord) -> str`

**SurrealQL Operation:**
```sql
CREATE sources CONTENT {
    title: $title,
    authors: $authors,
    year: $year,
    source_type: $source_type,
    publication_venue: $publication_venue,
    doi: $doi,
    url: $url,
    abstract: $abstract,
    full_text_available: false,
    evidence_tier: $evidence_tier,
    domain: $domain,
    design_relevance_score: $design_relevance_score,
    credibility_score: 5,  -- default, Critic will update
    recency_flag: $recency_flag,
    scout_agent_id: "scout_v1",
    critic_reviewed: false,
    status: "discovered",
    created_at: time::now(),
    updated_at: time::now()
};
```

**Returns:** `source_id` (SurrealDB record ID)

**Deduplication Check:** Before CREATE, query `SELECT * FROM sources WHERE doi = $doi` (if DOI exists). If found, set `ScoutOutputRecord.already_exists=True` and return existing ID.

---

### Step 5: Critic — Update `sources` Table

**Function:** `write_critic_to_db(assessment: CriticAssessment) -> None`

**SurrealQL Operation:**
```sql
UPDATE sources:$source_id SET
    credibility_score = $credibility_score,
    limitations_noted = $limitations_noted,
    critic_notes = $critic_notes,
    critic_reviewed = true,
    status = $status,  -- "approved" or "rejected"
    updated_at = time::now();
```

**Tier Correction (if applicable):**
```sql
-- If assessment.tier_correction_suggested == True:
UPDATE sources:$source_id SET
    evidence_tier = $suggested_evidence_tier,
    updated_at = time::now();
```

---

### Step 6: Specialists — Write to `specialist_assessments` Table

**Function:** `write_specialist_to_db(assessment: SpecialistAssessment) -> str`

**SurrealQL Operation:**
```sql
CREATE specialist_assessments CONTENT {
    source_id: type::thing('sources', $source_id),
    specialist_domain: $specialist_domain,
    specialist_agent_id: $specialist_agent_id,
    domain_depth_score: $domain_depth_score,
    domain_relevance: $domain_relevance,
    key_insight_preview: $key_insight_preview,
    specialist_notes: $specialist_notes,
    uncertainty_flag: $uncertainty_flag,
    uncertainty_note: $uncertainty_note,
    domain_corrections_suggested: $domain_corrections_suggested,
    specialist_reviewed: true,
    assessed_at: time::now(),
    created_at: time::now()
};
```

**Returns:** `specialist_assessment_id`

---

### Step 7: Pipeline — Write to `pipeline_runs` Table

**Function:** `write_pipeline_to_db(result: PipelineResult) -> None`

**SurrealQL Operation:**
```sql
CREATE pipeline_runs CONTENT {
    pipeline_run_id: $pipeline_run_id,
    topic: $topic,
    started_at: type::datetime($started_at),
    completed_at: type::datetime($completed_at),
    runtime_seconds: $runtime_seconds,
    sources_discovered: $sources_discovered,
    sources_deduplicated: $sources_deduplicated,
    sources_approved: $sources_approved,
    sources_rejected: $sources_rejected,
    sources_held_for_review: $sources_held_for_review,
    findings_extracted: 0,
    sources_requiring_human_review: $sources_requiring_human_review,
    ids_score: $metrics.ids_score,
    upr_score: $metrics.upr_score,
    approval_rate: $metrics.approval_rate,
    uncertainty_rate: $metrics.uncertainty_rate,
    domain_coverage: $metrics.domain_coverage,
    verification_status: $verification.overall_status,
    verification_details: $verification,
    created_at: time::now()
};
```

---

### Step 8: All Agents — Log to `agent_runs` Table

**Function:** `log_agent_action(agent_id, agent_role, action_type, target_table, target_id, **kwargs) -> None`

**SurrealQL Operation:**
```sql
CREATE agent_runs CONTENT {
    agent_id: $agent_id,
    agent_role: $agent_role,  -- "scout" | "critic" | "specialist" | "pipeline"
    action_type: $action_type,  -- "source_discovered" | "source_reviewed" | "specialist_assessment" | "pipeline_run"
    target_table: $target_table,  -- "sources" | "specialist_assessments" | "pipeline_runs"
    target_id: $target_id,
    input_summary: $input_summary,
    confidence_reported: $confidence_reported,
    uncertainty_flags: $uncertainty_flags,
    model_used: $model_used,
    tokens_used: $tokens_used,
    duration_ms: $duration_ms,
    created_at: time::now()
};
```

**Trigger Points:**

| Agent | Trigger | action_type | target_table |
|:------|:--------|:------------|:-------------|
| Scout | After `write_scout_to_db()` | `source_discovered` | `sources` |
| Critic | After `write_critic_to_db()` | `source_reviewed` | `sources` |
| Specialists | After `write_specialist_to_db()` | `specialist_assessment` | `specialist_assessments` |
| Pipeline | After `write_pipeline_to_db()` | `pipeline_run` | `pipeline_runs` |

---

### Step 9: Error Handling and Fail-Safe Defaults

All DB write operations wrapped in try/except. Pipeline continues on failure; errors logged to audit trail.

**Pattern:**
```python
def write_scout_to_db(record: ScoutOutputRecord) -> str | None:
    """Write Scout record to sources table. Returns source_id or None on failure."""
    try:
        result = mcp_tools.call("surreal_query", query=CREATE_SOURCES_SQL, params={...})
        return result["id"]
    except Exception as e:
        # Log failure to agent_runs with error message
        log_agent_action(
            agent_id="scout_v1",
            agent_role="scout",
            action_type="db_write_failed",
            target_table="sources",
            target_id=None,
            input_summary=f"Failed to write source: {record.title[:100]}",
            uncertainty_flags=["db_write_error"],
            notes=str(e),
        )
        # Pipeline continues with in-memory result
        return None
```

**Fail-Safe Defaults:**

| Error Condition | Agent Behavior | Human Signal | Pipeline Behavior |
|:----------------|:---------------|:-------------|:------------------|
| SurrealDB unavailable | Log error, return in-memory result | stderr warning | Continue execution |
| MCP tool call timeout (>30s) | Log error, set uncertainty flag | stderr warning | Continue execution |
| Schema constraint violation | Log error with violated field | stderr warning + uncertainty flag | Continue execution |
| Duplicate write attempt (UNIQUE index) | Log as warning, return existing ID | No signal (expected) | Continue execution |

**Rationale**: Pipeline outputs are valuable even without persistence. DB writes enhance auditability but are not execution-critical.

---

### Step 10: DB Write Verification

After each agent's DB writes complete, lightweight verification confirms data integrity via simple SELECT queries.

**Verification Checks:**

| Agent | Verification Query | Pass Condition | Fields Verified |
|:------|:------------------|:---------------|:----------------|
| Scout | `SELECT id, title, status FROM sources WHERE id = $source_id` | Record exists; status='discovered' | id, title, status |
| Critic | `SELECT credibility_score, status FROM sources WHERE id = $source_id` | Record exists; credibility_score set; status IN ('approved', 'rejected') | credibility_score, status |
| Specialists | `SELECT COUNT(*) FROM specialist_assessments WHERE source_id = $source_id AND specialist_domain = $domain` | COUNT = 1 | source_id, specialist_domain |
| Pipeline | `SELECT pipeline_run_id, verification_status FROM pipeline_runs WHERE pipeline_run_id = $run_id` | Record exists; verification_status='PASS' | pipeline_run_id, verification_status |

**Implementation:** Add `verify_write(agent_role, target_id, expected_fields)` helper called after each `write_*_to_db()` succeeds. Verification failures logged to `agent_runs` with `action_type='verification_failed'`.

**Note:** This is NOT a separate verifier agent — it's a lightweight sanity check that key fields match expected values. PipelineResultVerifier (existing) verifies pipeline *metrics*, not DB integrity.

---

## Safety and Reversibility

### Reversibility Classification

| Operation | Reversibility | Justification | Rollback Strategy |
|:----------|:-------------|:--------------|:------------------|
| CREATE sources | Irreversible without DELETE | Audit log append-only | None — schema.surql sets DELETE permission to NONE for agent_runs; manual admin intervention required for sources deletion |
| UPDATE sources | Reversible if previous value stored | Critic overwrites Scout defaults | Store previous values in `sources.notes` or create `sources_history` table (future enhancement) |
| CREATE specialist_assessments | Irreversible without DELETE | Append-only audit log | None — UNIQUE index prevents duplicates; DELETE requires admin |
| CREATE pipeline_runs | Irreversible without DELETE | Append-only audit log | None — DELETE requires admin |
| CREATE agent_runs | Structurally immutable | Schema enforces UPDATE/DELETE NONE | None — schema-level guarantee |

**Append-Only Design**: All operations CREATE new records except Critic's UPDATE. No rollback needed — if migration causes issues, revert agents/shared.py import path to SQLite and restart pipeline.

### Rollback Procedure (Migration Reversion)

If production issues arise post-migration:

1. Stop all pipeline agents
2. In `agents/shared.py`, restore SQLite imports:
   ```python
   # Rollback: comment out SurrealDB imports
   # from agents.research.db import make_session_db, make_surreal_mcp
   # db = make_session_db()
   # mcp_tools = make_surreal_mcp()
   
   # Restore SQLite
   from agno.db.sqlite import SqliteDb
   db = SqliteDb(db_file="tmp/agentos.db")
   ```
3. Remove `mcp_tools` from all agent imports and tool lists
4. Comment out all `write_*_to_db()` and `log_agent_action()` calls
5. Verify pipeline runs with in-memory outputs only

**Note:** SurrealDB data remains intact — rollback only affects new writes.

---

## Shared DB Instance Pattern

Reuse `agents/research/shared.py` pattern — **one shared SurrealSessionDb instance** imported by all agents.

**Rationale:**
- SurrealSessionDb constructor does not connect eagerly (safe at module import)
- All agents share same namespace/database (`adhd_research.research`)
- Reduces connection overhead vs. per-agent instances
- Matches existing working pattern in `agents/research/shared.py`

**Implementation:** Update `agents/shared.py` per Step 1; all agents import `db` from there.

---

## MCP Tools Usage Pattern

Each agent gets its own `MCPTools` instance via `make_surreal_mcp()` because:
- Docker stdio transport spawns container per instance (isolated execution)
- Each agent may run in parallel (Specialists via `run_stage2_parallel()`)
- No connection pooling needed — Docker handles lifecycle

**Pattern:**
```python
# In agents/shared.py (module-level):
from agents.research.db import make_surreal_mcp
mcp_tools = make_surreal_mcp()

# In each agent file:
from agents.shared import mcp_tools
agent = Agent(..., tools=[..., mcp_tools])
```

---

## Acceptance Criteria

Criteria grouped by what they prove. Each traces to brief requirement.

### Brief Compliance
Proves migration achieves stated goals: unified database, complete audit trail, persistent outputs.

| # | Criterion | Traces to | Pass Condition |
|:--|:----------|:----------|:--------------|
| 1 | Session storage unified | Brief: "session storage unified" | No SQLite imports in pipeline agent files; all import `surreal_session_db` from `agents/research/shared` |
| 2 | Scout outputs persisted | Brief: "Pipeline agents persist all outputs" | After Scout run, `SELECT COUNT(*) FROM sources WHERE scout_agent_id='scout_v1'` returns ≥1 |
| 3 | Critic updates persisted | Brief: "Pipeline agents persist all outputs" | After Critic run, `SELECT COUNT(*) FROM sources WHERE critic_reviewed=true` returns ≥1 |
| 4 | Specialist assessments persisted | Brief: "Pipeline agents persist all outputs" | After Specialist run, `SELECT COUNT(*) FROM specialist_assessments` returns ≥1 |
| 5 | Pipeline runs persisted | Brief: "Pipeline agents persist all outputs" | After Pipeline run, `SELECT COUNT(*) FROM pipeline_runs` returns ≥1 |
| 6 | Audit trail complete | Brief: "audit trail complete" | After full pipeline, `agent_runs` contains entries for Scout (1), Critic (1), Specialists (8), Pipeline (1) — verifiable via `SELECT agent_id, COUNT(*) FROM agent_runs GROUP BY agent_id` |

### Behavioural Constraints
Proves agents stay within defined DB access boundaries and safety rules.

| # | Criterion | Traces to | Pass Condition |
|:--|:----------|:----------|:--------------|
| 7 | Critic writes UPDATE only, not CREATE | Agent DB Operations Matrix + Layer 2 verifier role | Critic code contains no `CREATE sources` statements; only `UPDATE sources WHERE id=...` |
| 8 | No duplicate specialist assessments | Schema Extensions Required (UNIQUE index) | `specialist_assessments` UNIQUE index on (source_id, specialist_domain) prevents duplicates; attempt to write duplicate returns constraint violation |
| 9 | Audit log immutable | Schema Extensions Required (agent_runs permissions) | `agent_runs` table has `FOR update NONE, FOR delete NONE` in schema.surql; UPDATE/DELETE attempts return permission denied |

### Trust and Safety
Proves Layer 5 verification and Layer 6 error handling are in place.

| # | Criterion | Traces to | Pass Condition |
|:--|:----------|:----------|:--------------|
| 10 | DB writes independently verified | Step 10: DB Write Verification | After each agent completes, `verify_write()` queries DB to confirm key fields match expected values; verification failures logged to `agent_runs` with `action_type='verification_failed'` |
| 11 | Error handling verified | Step 9: Error Handling | Intentionally disconnect SurrealDB mid-pipeline; agents log `db_write_failed` to `agent_runs`, continue with in-memory results, write stderr warnings; pipeline completes without crash |
| 12 | Rollback tested | Safety and Reversibility section | Revert `agents/shared.py` to SQLite per Rollback Procedure; confirm pipeline runs with in-memory outputs; no SurrealDB writes occur; no import errors |

### Output Quality
Proves DB writes produce correct, well-formed data.

| # | Criterion | Traces to | Pass Condition |
|:--|:----------|:----------|:--------------|
| 13 | Schema validation passes | Schema Extensions Required | `surreal import` of updated schema.surql succeeds without errors; DEFINE statements for `specialist_assessments` and `pipeline_runs` execute cleanly |
| 14 | Sources deduplication works | Step 4: Scout deduplication check | Scout run with duplicate DOI sets `already_exists=true`; no second `CREATE sources` issued; existing source_id returned |
| 15 | Specialist domain coverage accurate | Step 6: Specialists write | After full pipeline, `SELECT specialist_domain, COUNT(*) FROM specialist_assessments GROUP BY specialist_domain` shows 8 domains represented (one per specialist) |

### Coverage Check
> Could the agent pass all criteria above and still fail to serve the stated human need?

**Answer:** No. Criteria collectively prove:
- All agents persist outputs (brief compliance #2-5)
- Audit trail captures all actions (brief compliance #6)
- Session storage unified (brief compliance #1)
- DB writes verified (trust #10)
- Error handling functional (safety #11)
- Rollback reversible (safety #12)
- Data integrity maintained (output quality #13-15)

If all 15 criteria pass, migration is production-ready.

---

## Open Questions

| Question | Context | Proposed Decision |
|:---------|:--------|:------------------|
| Should Pipeline log DB write errors to `pipeline_runs.db_write_errors` or only `agent_runs`? | Dual logging vs. single source of truth | Log to both: `agent_runs` for agent-level audit, `pipeline_runs.db_write_errors` for run-level aggregation |
| Should Scout retry failed DB writes or fail once? | Retry logic adds complexity | Fail once with log entry — Docker MCP already has internal retry for connection failures |
| Should verification failures halt pipeline or just log? | Safety vs. resilience trade-off | Just log — DB integrity issues should not block in-memory pipeline outputs |
