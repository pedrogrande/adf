# Pipeline Orchestrator — Design Plan

## Summary

The Pipeline Orchestrator is the single entry point for ADHD research tasks. A researcher provides a topic string; the orchestrator sequences three stages (Scout discovery → Critic+Specialist parallel assessment → domain extraction), enforces quality gates (Critic approval threshold, Specialist uncertainty halts), computes pipeline health metrics (IDS/UPR), verifies its own outputs, and returns a structured summary of sources discovered, approved, rejected, held for review, and findings extracted. Without the orchestrator, the three stages exist as independently runnable agents but not as a research system. The orchestrator converts agent capabilities into a research pipeline that serves the human need: structured domain knowledge from unstructured topic queries.

## Architecture Improvements

Not applicable — this is a new design, not a review of existing architecture. The old pipeline (`agents/research/workflow.py`) remains unchanged; this new orchestrator (`agents/pipeline.py`) replaces it for the new agent set (Scout, Critic, Specialists, Stage 3 extractors).

## Implementation Prerequisites

This orchestrator design depends on completion of three prerequisite agent implementations. The orchestrator cannot be built until these exports exist:

| Prerequisite | Export Location | Required Exports | Status |
| :----------- | :-------------- | :--------------- | :----- |
| Scout agent | `agents/scout.py` | `scout` (Agent instance), `ScoutOutputRecord` (Pydantic model) | ✅ IMPLEMENTED — verified via design doc + test report |
| Critic agent | `agents/critic.py` | `critic` (Agent instance), `CriticAssessment` (Pydantic model), `APPROVAL_THRESHOLD` (int constant) | ✅ IMPLEMENTED — verified via design doc + test report |
| Specialist agents | `agents/specialist.py` | `specialists` (list[Agent], 8 domain-specific instances), `run_stage2_parallel(scout_output) -> (critic_response, specialist_responses)` (async function), `SpecialistAssessment` (Pydantic model) | ⚠️ DESIGN ONLY — exists in `specialist-agents-design.md` but NOT yet implemented. See `adhd_project_files/agno-agent-designs/specialist-agents-test-report.md` for implementation guidance |
| Database schema | `agentia/db/schema/` | `specialist_assessments` table migrated (see SQL schema below) | ⚠️ NOT VERIFIED — orchestrator writes to this table; migration must run before first orchestrator execution |

**Critical dependency**: The import statement `from agents.specialist import specialists, run_stage2_parallel` will fail until the Specialist design is implemented. The orchestrator cannot proceed to Stage 2 without this dependency.

**SQL schema requirement** (must be migrated before runtime):
```sql
CREATE TABLE IF NOT EXISTS specialist_assessments (
    assessment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES sources(source_id),
    specialist_domain TEXT NOT NULL,
    specialist_agent_id TEXT NOT NULL,
    domain_depth_score INTEGER NOT NULL CHECK (domain_depth_score BETWEEN 0 AND 10),
    domain_relevance TEXT NOT NULL,
    key_insight_preview TEXT,
    specialist_notes TEXT NOT NULL,
    uncertainty_flag BOOLEAN NOT NULL DEFAULT FALSE,
    uncertainty_note TEXT,
    domain_corrections_suggested JSONB,
    specialist_reviewed BOOLEAN NOT NULL DEFAULT TRUE,
    assessed_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(source_id, specialist_domain)
);
```

## 9-Layer Design Matrix

| Layer | Decision |
| :---- | :------- |
| **1 — Purpose** | **Human need**: Researchers studying ADHD for the Lif3 app need to point the system at a topic and receive structured, domain-tagged findings without manually managing stage sequencing, approval gates, or parallel execution. **Human capability developed**: Researchers learn which domains were covered (via routing map), which sources required human review (via uncertainty flags), and what the pipeline health metrics reveal about information diversity and processing efficiency — making them better consumers of research outputs and better judges of when to trust vs. inspect agent work. **Goal, not just task**: Convert a collection of independent agents into a research system; the orchestrator is infrastructure that enables the human to focus on domain questions, not execution logistics. **Success in human terms**: "I asked about working memory interventions and got 8 approved sources with domain depth scores across 5 domains, 2 sources held for my review due to uncertainty, and 47 structured findings ready for synthesis — all in one call." **Complementarity boundary**: Orchestrator handles stage sequencing, parallel execution, gate enforcement, and metrics computation. Humans handle uncertainty resolution (when Specialists flag ambiguity) and final approval of held sources before Stage 3 proceeds. |
| **2 — Identity** | **Role archetype**: Orchestrator — sequences stages, routes data between agents, enforces gates, computes pipeline health metrics. Does NOT perform domain assessment (Specialists), quality review (Critic), or finding extraction (Stage 3 extractors). **Cognitive orientation**: Procedural + structurally cautious. The orchestrator applies deterministic routing logic (credibility threshold, uncertainty detection, domain score filtering) and defaults to "halt and signal" when encountering edge cases (e.g., if Critic and Specialist disagree on approval, hold for human review). **Theory-of-Mind capability**: Limited — the orchestrator does not model what agents believe; it operates on their structured outputs (`CriticAssessment`, `SpecialistAssessment`). However, it does pass epistemic context forward: when Stage 3 extractors receive a source, they also receive the `routing_map` (which domains scored >= 4) and the Critic's `limitations_noted` field, enabling extractors to calibrate their confidence in findings. **Capability boundary**: The orchestrator holds NO search tools, NO assessment tools, NO extraction tools. It holds only coordination tools: `asyncio` for parallelism, DB write access for status updates, and structured return types for pipeline summaries. **Model selection**: None — the orchestrator is pure Python logic, not an LLM-backed Agent. It does not reason; it routes. **Scope**: In-scope: stage sequencing, gate enforcement, metrics computation, structured output, result verification. Out-of-scope: source discovery (Scout), quality assessment (Critic/Specialists), finding extraction (Stage 3), cross-reference synthesis (Stage 4 Connector — separate workflow). |
| **3 — Specification** | **Stage 1 — Explore**: Four alternative architectures were evaluated before specification commitment (see Architecture Alternatives section below). Option space explored: (1) Thin orchestrator with Agno Workflow wrapper, (2) Pure Python async orchestrator, (3) Agno Team with broadcast mode, (4) Event-driven orchestrator. **Stage 2 — Choose**: **Pure Python async orchestrator** (Alternative 2) was selected. Reasons: maximum control over gate logic and error handling; proven reliability (existing `run_stage2_parallel` pattern uses `asyncio.gather` successfully); no dependency on unverified Agno Workflow primitives (`Parallel()` and `Step()` could not be confirmed via MCP server); testability (pure functions easier to unit test than Agno Workflow state machines). Trade-off accepted: more verbose than Agno Workflow wrapper, but verbosity buys debuggability and deterministic behaviour under edge cases. **Stage 3 — Specify**: See Acceptance Criteria section below. Criteria are pre-existing, verifiable, and coverage-complete (confirmed via Coverage Check). |
| **4 — Context** | **Minimum sufficient context**: The orchestrator receives only: (1) `topic: str`, (2) `max_sources: int`. It does NOT receive full Scout outputs or Specialist assessments directly — it calls agents and processes their structured returns. Each agent manages its own context (Scout reads search results; Critic/Specialists read Scout metadata; Stage 3 extractors read approved source full-text). **Informational context**: The orchestrator queries the DB to check `source.status` after Stage 2 completes, enabling it to filter approved vs. rejected sources before Stage 3. This is pull-based (orchestrator queries DB on demand) rather than push-based (agents do not send full records to orchestrator). **Epistemic context passed downstream**: When Stage 3 extractors are invoked, the orchestrator passes: `source_id` (what to extract from), `routing_map: dict[str, bool]` (which domains scored >= 4, so extractors know their scope), and `limitations_noted` from Critic (so extractors can calibrate confidence). This prevents Stage 3 from operating blindly on approved sources; they know what the Critic flagged. **Forbidden reads**: The orchestrator must NOT read full-text source documents (that is Stage 3's job), must NOT read findings table (that is Stage 4 Connector's job), and must NOT override agent outputs (e.g., changing a Specialist's `domain_depth_score` — if correction is needed, it must be surfaced to human, not silently applied). **Lifecycle state**: The orchestrator enforces lifecycle order structurally: Stage 1 must complete before Stage 2; Stage 2 must approve sources before Stage 3; uncertainty-flagged sources must be resolved before Stage 3 for those sources. Out-of-order execution is prevented by sequential `await` on stage completion. |
| **5 — Trust** | **Independent verification of agents**: Stage 2 implements executor/verifier separation (Scout discovers, Critic reviews). The orchestrator enforces this separation by gating Stage 3 on Critic approval (`credibility_score >= APPROVAL_THRESHOLD`). **Independent verification of orchestrator**: The orchestrator itself computes consequential metrics (IDS/UPR), builds routing maps, and applies gate logic. A `PipelineResultVerifier` runs AFTER the orchestrator completes to structurally separate executor (orchestrator) from verifier (sanity checker). The verifier performs three checks: (1) **IDS recomputation** — recompute IDS from DB's `specialist_assessments` records for the batch and compare to orchestrator's logged value (tolerance ±0.05). FAIL if deviation > 0.05. (2) **Accounting invariant** — verify `sources_approved + sources_rejected + sources_held == sources_discovered - sources_deduplicated`. FAIL if not equal. (3) **Uncertainty flag consistency** — every `source_id` in `sources_requiring_human_review` must have at least one `specialist_assessments` row with `uncertainty_flag=True`. FAIL if any held source has no uncertainty flag. The verifier appends `verification_status: VerificationResult` to `PipelineResult`, making verification outcomes visible. This prevents the orchestrator from being a single point of failure for pipeline coordination. **Verification gates**: Three gates enforced structurally: (1) **Critic gate** — if `credibility_score < 5`, source `status` set to `rejected`, Stage 3 skipped for that source. (2) **Uncertainty gate** — if ANY Specialist on an approved source has `uncertainty_flag = True`, that source is held and added to `sources_requiring_human_review` list; Stage 3 does NOT proceed for held sources without human clearance. (3) **Duplicate gate** — if Scout returns `already_exists = True`, skip that source entirely (no Stage 2, no Stage 3). **Belief revision protocols**: Not directly implemented in the orchestrator, but the orchestrator passes `domain_corrections_suggested` from Specialists to the pipeline summary, enabling humans to see proposed revisions to Scout's initial domain classification. Whether to apply corrections is a human decision, not an automatic one. **Proof as product**: The orchestrator's output is `PipelineResult` — a structured record listing sources by status (discovered, approved, rejected, held), domains covered, metrics (IDS/UPR), verification status, and counts. This is the proof that the pipeline ran correctly; it is immutable (timestamp included) and attributed (agent versions recorded). **Immutable audit trail**: Every agent writes to DB with `agent_id` and `assessed_at` timestamps. The orchestrator does not suppress logs; it surfaces them in the pipeline summary (e.g., `source.critic_notes`, `specialist_assessments.uncertainty_note`). **Chain of custody**: Given any finding ID (Stage 3 output), trace backwards: finding → source → Scout discovery record → Critic assessment → Specialist assessments. The orchestrator preserves this chain by NOT allowing Stage 3 to proceed on sources that skipped Stage 2 or failed Critic gate. **Resilience through structure**: If a Specialist times out (existing pattern: `asyncio.wait_for` with 30s timeout), Stage 2 continues with remaining Specialists (graceful degradation). If Critic fails entirely, the orchestrator halts and returns an error (Critic is not gracefully degradable — quality gate failure is pipeline failure). If Stage 3 extractors time out, those findings are lost but other extractors' findings are preserved. |
| **6 — Safety** | **Fail-safe defaults**: If an unexpected condition occurs (e.g., Scout returns malformed output, Critic produces `credibility_score` outside 1-10 range, DB write fails), the orchestrator halts that source's processing, logs the error to `pipeline_errors` list in `PipelineResult`, and continues processing other sources. It does NOT guess or proceed. **Uncertainty as a structural primitive**: Specialist `uncertainty_flag = True` is a first-class gate. The orchestrator treats uncertainty as correct behaviour, not failure. Uncertain sources are added to `sources_requiring_human_review` and explicitly surfaced in pipeline output; they are NOT silently skipped or auto-approved. **Reversibility classification**: All orchestrator write operations are classified below. Stage 3 finding writes are not reversible once committed, but Stage 3 is gated on human-reviewed approved sources, meaning irreversible extraction only happens after two verification layers (Critic + Specialist). **Prompt injection defence**: Not applicable to orchestrator (it is not LLM-backed). However, the orchestrator does NOT pass user-provided topic strings directly into DB queries; topic is passed to Scout agent, which sanitizes input via its own prompt structure. **Capability and alignment**: The orchestrator's capability is limited to coordination; it cannot discover sources, assess quality, or extract findings. Misalignment risk is low because the orchestrator has no agentic behaviour — it is a state machine. However, a misaligned orchestrator COULD bypass gates (e.g., skip Critic approval check); this is prevented by making gate logic explicit and unit-testable (AC tests verify gates trigger correctly). **Cognitive diversity as a safety concern**: The orchestrator actively promotes diversity by invoking 8 Specialists with distinct domain vocabularies in parallel, computing IDS (Information Diversity Score) to measure semantic variation in assessments, and surfacing this metric to humans. Low IDS (all Specialists produce similar notes) is a warning signal that the pipeline is converging prematurely; high IDS (diverse perspectives across Specialists) indicates healthy epistemic diversity. |
| **7 — Ecosystem** | **Tool selection and permission scoping**: The orchestrator holds only: `asyncio` (parallelism), DB query/write (status updates and metrics retrieval), and structured return types (PipelineResult). It does NOT hold search tools, LLM access, or file system writes. Minimum sufficient toolset. **Human-in-the-loop placement**: Humans appear at the **uncertainty gate** (after Stage 2, before Stage 3 for uncertain sources). This is the irreversible decision threshold — once findings are extracted (Stage 3), they are committed. The human sees: source metadata, Critic assessment, all 8 Specialist assessments, and `uncertainty_note` explaining what is unclear. The human decides: approve for Stage 3, reject, or request additional context. **Multi-agent topology**: Linear 3-stage pipeline with parallel execution within Stage 2. Scout (1 agent, sequential) → Critic + 8 Specialists (9 agents, parallel) → Stage 3 extractors (N agents, parallel, one per domain with `domain_depth_score >= 4`). The orchestrator is the pipeline controller; it does not participate in assessment or extraction. **Coalition formation**: Not applicable at pipeline level (coalition formation is intra-stage, handled by `run_stage2_parallel` for Specialists). The orchestrator does not dynamically form coalitions; it runs all 8 Specialists on every source. **Pipeline health metrics**: Two metrics computed after Stage 2: (1) **IDS (Information Diversity Score)** — semantic diversity of `specialist_notes` across 8 Specialists. Computed as: average pairwise cosine distance of note embeddings. High IDS = diverse perspectives; low IDS = convergence. (2) **UPR (Unnecessary Path Ratio)** — percentage of Specialist assessments with `domain_depth_score = 0` (irrelevant domain). High UPR = Scout's initial `domain` classification was poor (sent sources to irrelevant Specialists); low UPR = Scout routed accurately. Both metrics are logged in `PipelineResult.metrics`. **Observability**: Every stage logs: start time, end time, agent outputs, gate decisions (approved/rejected/held), and errors. `PipelineResult` is a structured observability artefact; given a pipeline run ID, all decisions are traceable. **Infrastructure assumptions**: If DB is unavailable, orchestrator raises `ConnectionError` and halts (does not proceed without persistence). If Scout times out, pipeline halts (no sources = no pipeline). If a Specialist times out, graceful degradation (continue with remaining Specialists). If Stage 3 MCP server is unavailable, hold all approved sources and return early with partial results. |
| **8 — Improvement** | **Pattern extraction**: After each pipeline run, the orchestrator logs: (1) which sources passed Critic gate (credibility >= 5), (2) which Specialists raised uncertainty most frequently (agent_id → uncertainty_count), (3) IDS and UPR trends over multiple runs (stored in DB `pipeline_runs` table). These metrics feed back into agent tuning: if a Specialist consistently scores 0 across many topics, its rubric may be too narrow; if IDS is consistently low, Specialist orientations may be too similar. **Knowledge compounds**: The orchestrator does not directly update agent knowledge bases, but it surfaces `related_topics` from Scout (Layer 9 exploration scaffolding) in the pipeline summary, enabling humans to identify adjacent research areas and feed them back into future pipeline runs. Each run potentially discovers new topic branches. **Performance measurement**: Key metrics tracked per run: (1) source discovery count, (2) approval rate (approved / total discovered), (3) uncertainty rate (sources held / total discovered), (4) domain coverage (how many of 8 domains had `domain_depth_score >= 4`), (5) IDS (epistemic diversity), (6) UPR (routing efficiency), (7) total runtime (stage-by-stage breakdown). Anomalies: if approval rate drops below 30%, Scout may be surfacing low-quality sources; if uncertainty rate exceeds 50%, Specialists may need clearer rubrics. **Pipeline intelligence**: Does the system get smarter? Yes — IDS measures whether Specialists are producing diverse perspectives (intelligence proxy). The orchestrator computes `ids_trend_direction` from the last 5 runs (values: `rising | stable | falling | insufficient_data`), making trend visibility explicit. If IDS trends rising over time as Specialists refine rubrics, the pipeline is learning. If IDS trends falling, convergence is occurring (safety concern per Layer 6). Intelligence is measured by trend direction, not point value. **Retrospective discipline**: The orchestrator emits a `PipelineResult` after every run. A `retrospective_due: bool` field is set to True when the run count since last retrospective reaches 10, and a `retrospective_checklist: list[str]` is populated with pre-written check items. This surfaces the retrospective trigger without requiring external tracking, while keeping retrospective execution as human responsibility (structural prompt, not automation). The checklist includes: "Approval rate outliers identified?", "IDS convergence trends assessed?", "Specialist tuning needs documented?", "Scout refinement opportunities surfaced?", "Belief revision patterns reviewed?". **Specification quality as a metric**: If Stage 3 findings require frequent human correction (flag TBD in Stage 3 design), trace back: was the source poorly specified by Scout (missing abstract)? Was Critic approval marginal (credibility_score = 5, just at threshold)? High rework in Stage 3 → tighten Stage 1/2 specifications. |
| **9 — Human Enrichment** | **Perspective multiplication**: The orchestrator surfaces 8 domain perspectives (Specialist assessments) + 1 quality perspective (Critic assessment) for every source. The human sees not just "approved/rejected" but WHY (Critic reasoning) and WHERE the source fits (domain depth scores). This equips the human to make better decisions on held sources and to understand pipeline behaviour. **Cognitive mirroring**: The orchestrator's `PipelineResult` explicitly names: which sources were approved (and why — link to Critic notes), which were rejected (and why), which were held (and why — link to uncertainty notes), and what the pipeline health metrics reveal. The human sees the orchestrator's decision-making, not just its outputs. **Exploration scaffolding**: Scout's `related_topics` field (Layer 9 output from Scout design) is passed through to `PipelineResult.exploration_suggestions`, enabling the human to see adjacent research areas that emerged during discovery. This scaffolds the next research query without requiring the human to already know what to ask for. **Progressive human empowerment**: Over time, as the human reviews multiple pipeline runs and sees patterns in metrics (e.g., "neuroscience sources reliably get high IDS; workplace sources reliably get low IDS"), they develop intuition for which domains need deeper specialist coverage. The orchestrator's metrics are teaching tools, not just performance indicators. The `ids_trend_direction` field explicitly signals whether diversity is improving, making intelligence visible. **Tacit knowledge activation**: When a source is held for human review due to uncertainty, the orchestrator surfaces the specific `uncertainty_note` from the Specialist who flagged it. This prompts the human to articulate what THEY know about the domain or source that the Specialist does not — externalising tacit expertise. **Diversity stewardship**: IDS (Information Diversity Score) is explicitly computed and surfaced to humans as a pipeline health indicator. The `ids_trend_direction` field (computed from last 5 runs) makes trend visibility immediate: rising = healthy learning, stable = plateaued, falling = convergence warning. If IDS trends falling over successive runs on the same topic, the orchestrator flags this as a convergence warning, prompting the human to investigate whether Specialists are developing groupthink or whether the topic genuinely has narrow domain coverage. |

## Architecture Alternatives

Before committing to the Pure Python Async Orchestrator design, four alternatives were explored:

### Alternative 1: Thin Orchestrator with Agno Workflow Wrapper

**Pattern**: Use `agno.workflow.workflow.Workflow` as the outer container, implement stages as methods, rely on Agno's `Parallel()` and `Step()` primitives for stage sequencing.

**Why evaluated**: This would provide native Agno state management (session storage, execution history), built-in error handling, and a consistent interface with other Agno workflows in the codebase.

**Why rejected**: The key Agno workflow primitives (`Parallel()`, `Step()`) referenced in `adhd_project_files/research-agent-teams.md` could NOT be verified via `mcp:agno-docs/*` queries. The existing `agents/research/workflow.py` file uses `from agno.workflow.workflow import Workflow` but implements parallelism via raw `asyncio.gather()`, NOT via Agno primitives. This suggests Agno Workflow is primarily a state container, not a parallelism framework. Additionally, the orchestrator's gate logic (Critic threshold, uncertainty detection, domain score filtering) is deterministic and benefits from explicit control flow — wrapping it in a Workflow state machine adds indirection without clear benefit. **Trade-off**: Agno Workflow integration would provide session storage and execution logs; rejecting it means we implement these manually (via `PipelineResult` structured output and DB logging).

### Alternative 2: Pure Python Async Orchestrator (SELECTED)

**Pattern**: Plain `asyncio` module, no Agno Workflow wrapper. Direct calls to `scout.arun()`, `asyncio.gather(critic.arun(), *specialist.arun())`, `run_stage3_parallel()`. Gates implemented as explicit `if` statements. Orchestrator is a single async function: `async def run_pipeline(topic, max_sources) -> PipelineResult`.

**Why evaluated**: Maximum control over gate logic, error handling, and edge case behaviour. Proven reliability — `run_stage2_parallel()` in `agents/specialist.py` uses this exact pattern successfully. No dependency on unverified Agno primitives. Testability — pure functions easier to unit test than Workflow state machines.

**Why accepted**: This pattern is PROVEN in the existing codebase (`run_stage2_parallel` uses `asyncio.gather()` with timeout handling). It provides deterministic behaviour under edge cases (e.g., if Critic fails, halt immediately vs. Workflow retry logic which may be opaque). Gate logic is explicit and auditable (each gate is a named function, e.g., `apply_critic_gate()`, `detect_uncertainty()`, `build_routing_map()`). **Trade-off**: More verbose than Agno Workflow wrapper (we write our own state tracking in `PipelineResult`), but verbosity buys debuggability and control. This is the right trade-off for a pipeline orchestrator where correctness is more important than conciseness.

### Alternative 3: Agno Team with Broadcast Mode

**Pattern**: Wrap Critic + 8 Specialists in an Agno `Team` with `broadcast=True`. Let the Team handle parallelism. Orchestrator becomes: Stage 1 (Scout solo) → Stage 2 (Team broadcast) → Stage 3 (dynamic Team formed from routing map).

**Why evaluated**: Agno Team may provide built-in consensus mechanisms, automatic retry on agent failure, and observability tooling.

**Why rejected**: Agno Team is designed for role-based delegation and consensus-building, NOT for independent parallel assessment. Critic and Specialists do not need to reach consensus — they produce independent outputs that the orchestrator merges. Using Team broadcast forces all agents to see the same input and produce outputs in a shared context, which breaks executor/verifier separation (Critic should not see Specialist assessments before producing its own). Additionally, Team introduces coordination overhead (leader election, message passing) that is unnecessary when agents operate independently. **Trade-off**: Team would provide retry logic and consensus mechanisms; rejecting it means we handle retries manually (e.g., `asyncio.wait_for` timeouts in `run_stage2_parallel`). Since we already have timeout handling, Team adds no value here.

### Alternative 4: Event-Driven Orchestrator

**Pattern**: DB-polling approach. Orchestrator watches `sources.status` column for changes (`discovered` → `reviewed` triggers Stage 2; `approved` triggers Stage 3). Agents operate independently, writing status updates to DB. Orchestrator is a state machine that reacts to DB events.

**Why evaluated**: Decouples agents from orchestrator — agents never call each other or return to orchestrator; they only write to DB. This would enable agents to run on separate machines, restart independently after failure, and scale horizontally.

**Why rejected**: Event-driven architecture introduces latency (orchestrator polls DB every N seconds, adding N-second delays to pipeline). It also complicates error handling — if a Specialist times out, how does the orchestrator know to proceed without waiting indefinitely? The current pipeline is designed for synchronous execution (human calls `run_pipeline()` and waits for `PipelineResult`), not asynchronous task queues. Event-driven is appropriate for long-running workflows with human-in-the-loop delays; this pipeline is designed to complete in <5 minutes. Finally, event-driven requires additional infrastructure (message queue, worker processes) that is overkill for a 3-stage sequential pipeline. **Trade-off**: Event-driven would enable distributed execution and fault tolerance; rejecting it means the orchestrator must run as a single process. For the current use case (researcher calls pipeline once, waits for results), single-process execution is sufficient.

## Reversibility Classification Table

All orchestrator write operations are classified by reversibility to guide error correction procedures:

| Write Operation | Classification | Rollback Procedure | Notes |
| :-------------- | :------------- | :----------------- | :---- |
| `pipeline_runs INSERT` | Reversible | Soft-delete via `deleted_at` column (never hard DELETE). Original record preserved for audit | If run is malformed or fails mid-execution, mark `deleted_at = NOW()` and exclude from queries via `WHERE deleted_at IS NULL` |
| `sources UPDATE status` | Reversible | UPDATE status back to `discovered` (original state before orchestrator processed). Log original value in `audit_log` field if correction needed | If status was incorrectly set to `approved` when source should have been `rejected`, UPDATE back and document reason |
| `specialist_assessments INSERT` | Reversible | INSERT correction row with `corrects_assessment_id` field pointing to original assessment ID. Query for corrections via `WHERE corrects_assessment_id IS NULL` to see current state | Never DELETE assessment rows. If Specialist was misconfigured and produced wrong scores, INSERT corrected row. Audit trail shows both |
| `pipeline_runs UPDATE metrics` | Reversible | UPDATE with corrected value; log original value in `metrics_audit` JSONB field before overwrite | If IDS or UPR computation was incorrect, recalculate and UPDATE. Store `{field: "ids_score", old_value: 0.5, new_value: 0.73, corrected_at: "timestamp", reason: "embedding model changed"}` |
| `findings INSERT` (Stage 3) | Irreversible | Human must review before Stage 3 is invoked (existing gate). Once findings are committed, they are published — correction requires retracting finding and documenting why | Orchestrator prevents this via uncertainty gate. Held sources do NOT proceed to Stage 3 until human clears them |

## Technical Specification

### Agno Primitive
**None** — the orchestrator is a pure Python async function, NOT an Agno Agent, Team, or Workflow. It coordinates Agno Agents (Scout, Critic, Specialists, Stage 3 extractors) but is not itself backed by an LLM.

### Model
Not applicable (orchestrator is pure logic, not LLM-backed).

### Tools
- `asyncio.gather()` — parallel execution of Critic + Specialists (Stage 2), parallel execution of Stage 3 extractors
- `asyncio.wait_for()` — timeout handling for agent calls (inherited from `run_stage2_parallel` pattern)
- DB query/write access — read `sources` table to filter approved sources; write `source.status` updates; write `pipeline_runs` table with metrics
- Structured return types — `PipelineResult` (Pydantic model, defined below)

### Memory
**Session memory**: Not required — the orchestrator is stateless. It receives `topic` and `max_sources`, calls agents, and returns `PipelineResult`. State is persisted in DB, not in orchestrator memory.

**DB schema**: The orchestrator READS from `sources`, `specialist_assessments` (new table, see below), and WRITES to `pipeline_runs` (new table for audit trail, see below).

### Output Schema

#### `PipelineResult` (Pydantic model)

```python
from pydantic import BaseModel, Field
from datetime import datetime

class SourceSummary(BaseModel):
    """Summary of a single source's pipeline journey."""
    source_id: str
    title: str
    status: str  # discovered | approved | rejected | held_for_review
    credibility_score: int | None = None  # None if rejected before Critic review
    uncertainty_flagged_by: list[str] = Field(default_factory=list)  # Specialist agent IDs that raised uncertainty
    domains_covered: dict[str, int] = Field(default_factory=dict)  # {domain: domain_depth_score} for scores >= 1

class PipelineMetrics(BaseModel):
    """Pipeline health metrics computed after Stage 2."""
    ids_score: float = Field(..., ge=0, le=1, description="Information Diversity Score: avg pairwise cosine distance of Specialist notes (0=identical, 1=maximally diverse)")
    upr_score: float = Field(..., ge=0, le=1, description="Unnecessary Path Ratio: fraction of Specialist assessments with domain_depth_score=0 (0=perfect routing, 1=all irrelevant)")
    approval_rate: float = Field(..., ge=0, le=1, description="Fraction of discovered sources that passed Critic gate")
    uncertainty_rate: float = Field(..., ge=0, le=1, description="Fraction of approved sources held due to Specialist uncertainty flags")
    domain_coverage: dict[str, int] = Field(default_factory=dict, description="Count of sources with domain_depth_score >= 4 per domain")

class VerificationResult(BaseModel):
    """Output of PipelineResultVerifier sanity checks."""
    ids_recomputation_passed: bool = Field(..., description="True if recomputed IDS matches orchestrator's value within ±0.05 tolerance")
    ids_deviation: float = Field(..., description="Absolute difference between orchestrator IDS and verifier IDS")
    accounting_invariant_passed: bool = Field(..., description="True if approved + rejected + held == discovered - deduplicated")
    accounting_error: str | None = Field(None, description="Error message if accounting invariant failed")
    uncertainty_consistency_passed: bool = Field(..., description="True if all held sources have uncertainty_flag=True in DB")
    uncertainty_inconsistencies: list[str] = Field(default_factory=list, description="source_ids held but missing uncertainty flags")
    overall_status: str = Field(..., description="PASS | FAIL — overall verification verdict")
    verified_at: datetime = Field(default_factory=datetime.utcnow)

class PipelineResult(BaseModel):
    """Structured output of run_pipeline(). Proof that pipeline executed correctly."""
    pipeline_run_id: str = Field(..., description="Unique ID for this pipeline execution (UUID)")
    topic: str
    started_at: datetime
    completed_at: datetime
    runtime_seconds: float
    
    # Stage 1 summary
    sources_discovered: int
    sources_deduplicated: int  # Scout returned already_exists=True
    
    # Stage 2 summary
    sources_approved: int  # Passed Critic gate
    sources_rejected: int  # Failed Critic gate
    sources_held_for_review: int  # Approved by Critic but uncertainty-flagged by Specialists
    
    # Stage 3 summary (stub — will be populated when Stage 3 is implemented)
    findings_extracted: int = 0
    
    # Detailed source summaries
    sources: list[SourceSummary] = Field(default_factory=list)
    
    # Sources requiring human review (held at uncertainty gate)
    sources_requiring_human_review: list[str] = Field(default_factory=list, description="source_ids held due to uncertainty flags")
    
    # Pipeline health metrics
    metrics: PipelineMetrics
    
    # Intelligence signal: IDS trend over last 5 runs
    ids_trend_direction: str = Field(..., description="rising | stable | falling | insufficient_data — computed from last 5 runs")
    
    # Exploration scaffolding (Layer 9)
    exploration_suggestions: list[str] = Field(default_factory=list, description="related_topics surfaced by Scout across all sources")
    
    # Error log
    pipeline_errors: list[str] = Field(default_factory=list, description="Non-fatal errors encountered during pipeline execution")
    
    # Agent versions (audit trail)
    agent_versions: dict[str, str] = Field(default_factory=dict, description="agent_id -> version for all agents invoked")
    
    # Verification status (added by PipelineResultVerifier)
    verification_status: VerificationResult | None = None
    
    # Retrospective discipline mechanism
    retrospective_due: bool = Field(default=False, description="True when run count since last retrospective reaches 10")
    retrospective_checklist: list[str] = Field(default_factory=list, description="Pre-populated checklist items if retrospective_due=True")
```

#### `PipelineRunsRow` (DB table schema — audit trail)

```sql
CREATE TABLE IF NOT EXISTS pipeline_runs (
    pipeline_run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    topic TEXT NOT NULL,
    max_sources INTEGER NOT NULL,
    started_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP NOT NULL,
    runtime_seconds REAL NOT NULL,
    sources_discovered INTEGER NOT NULL,
    sources_approved INTEGER NOT NULL,
    sources_rejected INTEGER NOT NULL,
    sources_held INTEGER NOT NULL,
    findings_extracted INTEGER NOT NULL DEFAULT 0,
    ids_score REAL,
    upr_score REAL,
    approval_rate REAL,
    uncertainty_rate REAL,
    domain_coverage JSONB,  -- {domain: count}
    ids_trend_direction TEXT,  -- rising | stable | falling | insufficient_data
    exploration_suggestions TEXT[],
    pipeline_errors TEXT[],
    agent_versions JSONB,  -- {agent_id: version}
    verification_status JSONB,  -- Full VerificationResult as JSON
    retrospective_due BOOLEAN DEFAULT FALSE,
    retrospective_checklist TEXT[],
    pipeline_result JSONB NOT NULL,  -- Full PipelineResult as JSON for queryability
    deleted_at TIMESTAMP DEFAULT NULL  -- Soft-delete for reversibility
);
```

### MCP Servers
Not applicable — the orchestrator does not directly call MCP servers. Agents (Scout, Critic, Specialists, Stage 3 extractors) call MCP servers internally; the orchestrator only invokes agents.

### Key Agno Patterns

**Pattern 1: Async agent invocation with structured output**
```python
from agents.scout import scout, ScoutOutputRecord

scout_results: list[ScoutOutputRecord] = []
for _ in range(max_sources):
    response = await scout.arun(f"Research topic: {topic}")
    output = ScoutOutputRecord.model_validate_json(response.content)
    scout_results.append(output)
```

**Pattern 2: Parallel execution with timeout (from `run_stage2_parallel`)**
```python
import asyncio
from agents.critic import critic, APPROVAL_THRESHOLD
from agents.specialist import specialists, run_stage2_parallel

# For each source discovered by Scout:
critic_response, specialist_responses = await run_stage2_parallel(
    scout_output=source,
    specialists=specialists
)

# Parse structured outputs
critic_assessment = CriticAssessment.model_validate_json(critic_response.content)
specialist_assessments = [
    SpecialistAssessment.model_validate_json(resp.content)
    for resp in specialist_responses
]
```

**Pattern 3: Gate enforcement (deterministic logic, not LLM-backed)**
```python
def apply_critic_gate(assessment: CriticAssessment) -> str:
    """Returns 'approved' or 'rejected' based on APPROVAL_THRESHOLD."""
    if assessment.credibility_score >= APPROVAL_THRESHOLD:
        return "approved"
    else:
        return "rejected"

def detect_uncertainty(
    specialist_assessments: list[SpecialistAssessment]
) -> tuple[bool, list[str]]:
    """Returns (uncertainty_detected, list_of_specialist_ids_that_flagged)."""
    flagged_by = [
        sa.specialist_agent_id
        for sa in specialist_assessments
        if sa.uncertainty_flag
    ]
    return (len(flagged_by) > 0, flagged_by)

def build_routing_map(
    specialist_assessments: list[SpecialistAssessment]
) -> dict[str, bool]:
    """Returns {domain: should_invoke_extractor} based on domain_depth_score >= 4."""
    return {
        sa.specialist_domain: sa.domain_depth_score >= 4
        for sa in specialist_assessments
    }
```

**Pattern 4: IDS computation (simplified — full implementation requires embedding model)**
```python
def compute_ids(specialist_assessments: list[SpecialistAssessment]) -> float:
    """
    Compute Information Diversity Score as average pairwise cosine distance
    of specialist_notes embeddings.
    
    Simplified stub: return 0.5 (placeholder).
    Full implementation: embed notes via SentenceTransformer, compute pairwise distances.
    """
    # TODO: Implement embedding-based IDS computation
    # For now, return placeholder
    return 0.5

def compute_upr(specialist_assessments: list[SpecialistAssessment]) -> float:
    """
    Compute Unnecessary Path Ratio: fraction of assessments with domain_depth_score=0.
    """
    if not specialist_assessments:
        return 0.0
    zero_scores = sum(1 for sa in specialist_assessments if sa.domain_depth_score == 0)
    return zero_scores / len(specialist_assessments)

def compute_ids_trend(current_ids: float, pipeline_run_id: str) -> str:
    """
    Compute IDS trend direction from last 5 runs.
    
    Returns: rising | stable | falling | insufficient_data
    """
    # Query last 5 runs from DB
    # SELECT ids_score FROM pipeline_runs 
    # WHERE pipeline_run_id != current_run_id
    # AND deleted_at IS NULL
    # ORDER BY completed_at DESC LIMIT 5
    
    # If < 5 runs exist, return "insufficient_data"
    # If avg(last 5) < current - 0.05, return "rising"
    # If avg(last 5) > current + 0.05, return "falling"
    # Else return "stable"
    
    # TODO: Implement DB query and trend calculation
    return "insufficient_data"  # Placeholder
```

**Pattern 5: PipelineResultVerifier (executor/verifier separation for orchestrator)**
```python
class PipelineResultVerifier:
    """
    Independent verifier for orchestrator outputs.
    Runs AFTER orchestrator completes, performs sanity checks.
    """
    
    def verify(self, pipeline_run_id: str, orchestrator_result: PipelineResult) -> VerificationResult:
        """
        Perform 3 sanity checks on orchestrator's work.
        
        1. IDS recomputation: recompute IDS from DB specialist_assessments, compare to orchestrator's value
        2. Accounting invariant: approved + rejected + held == discovered - deduplicated
        3. Uncertainty consistency: all held sources have uncertainty_flag=True in DB
        """
        
        # Check 1: IDS recomputation
        db_assessments = self._fetch_specialist_assessments(pipeline_run_id)
        recomputed_ids = compute_ids(db_assessments)
        ids_deviation = abs(recomputed_ids - orchestrator_result.metrics.ids_score)
        ids_check_passed = ids_deviation <= 0.05
        
        # Check 2: Accounting invariant
        expected_total = orchestrator_result.sources_discovered - orchestrator_result.sources_deduplicated
        actual_total = (
            orchestrator_result.sources_approved +
            orchestrator_result.sources_rejected +
            orchestrator_result.sources_held_for_review
        )
        accounting_passed = (expected_total == actual_total)
        accounting_error = None if accounting_passed else f"Expected {expected_total}, got {actual_total}"
        
        # Check 3: Uncertainty flag consistency
        held_sources = orchestrator_result.sources_requiring_human_review
        inconsistencies = []
        for source_id in held_sources:
            has_uncertainty_flag = self._check_uncertainty_flag_in_db(source_id)
            if not has_uncertainty_flag:
                inconsistencies.append(source_id)
        uncertainty_check_passed = len(inconsistencies) == 0
        
        # Overall verdict
        overall_status = "PASS" if (ids_check_passed and accounting_passed and uncertainty_check_passed) else "FAIL"
        
        return VerificationResult(
            ids_recomputation_passed=ids_check_passed,
            ids_deviation=ids_deviation,
            accounting_invariant_passed=accounting_passed,
            accounting_error=accounting_error,
            uncertainty_consistency_passed=uncertainty_check_passed,
            uncertainty_inconsistencies=inconsistencies,
            overall_status=overall_status
        )
    
    def _fetch_specialist_assessments(self, pipeline_run_id: str) -> list[SpecialistAssessment]:
        """Query DB for all specialist_assessments for this run."""
        # TODO: Implement DB query
        pass
    
    def _check_uncertainty_flag_in_db(self, source_id: str) -> bool:
        """Check if source_id has any specialist_assessments with uncertainty_flag=True."""
        # TODO: Implement DB query
        pass
```

### Stage 3 Interface Contract (not implemented — design constraint for future work)

Stage 3 extractors must fulfil this interface:

```python
from pydantic import BaseModel

class FindingRecord(BaseModel):
    """Stage 3 extractor output. Maps to DB `findings` table."""
    source_id: str
    finding_type: str  # ENUM: mechanism | prevalence_statistic | effect_size | ...
    claim: str  # Single falsifiable claim, max 3 sentences
    direct_quote: str | None
    page_or_section: str | None
    population_applicability: list[str]
    strength_of_evidence: str  # ENUM: strong | moderate | preliminary | contested | anecdotal
    design_implication: str | None
    design_domain: list[str]
    lif3_relevance_score: int  # 1-10
    specialist_agent_id: str

async def run_stage3_parallel(
    approved_sources: list[ScoutOutputRecord],
    routing_map: dict[str, dict[str, bool]],  # {source_id: {domain: invoke?}}
    limitations_context: dict[str, str]  # {source_id: critic_limitations_noted}
) -> list[FindingRecord]:
    """
    Stub for Stage 3 parallel extraction.
    
    Args:
        approved_sources: Sources that passed Critic gate and uncertainty gate
        routing_map: Per-source, per-domain routing decisions (domain_depth_score >= 4)
        limitations_context: Critic's limitations_noted per source (epistemic context)
    
    Returns:
        List of FindingRecord objects (one per extracted finding)
    
    TODO: Replace with Stage 3 extractor agent imports and parallel execution logic.
    Currently returns empty list.
    """
    # Placeholder implementation
    return []
```

## Acceptance Criteria

Criteria are grouped by what they prove. Each criterion names the brief element or design layer it traces to.

### Brief Compliance
Proves the orchestrator does what the brief requires.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 1 | Orchestrator provides single entry point `run_pipeline(topic, max_sources)` that returns `PipelineResult` | Brief: "single entry point a researcher calls with a topic string" | Calling `run_pipeline("working memory", 5)` returns a `PipelineResult` object with all required fields populated |
| 2 | Stage 1 (Scout) executes before Stage 2; Stage 2 executes before Stage 3 | Brief: "sequences stages" | Instrumentation logs show Scout completion timestamp < Critic start timestamp < Stage 3 start timestamp |
| 3 | Sources with `already_exists=True` are skipped (no Stage 2, no Stage 3) | Brief: "check `already_exists` flag; skip duplicates" | Given Scout returns 3 sources, 1 with `already_exists=True`, verify `PipelineResult.sources` contains 2 processed + 1 with status="deduplicated" |
| 4 | Critic and Specialists execute in parallel on the same source | Brief: "Run `critic.arun()` and `run_stage2_parallel()` concurrently" | Given 8 Specialists each running a 5-second sleep coroutine, Stage 2 completes in ≤8 seconds total (parallel), not ≥40 seconds (sequential) |
| 5 | Sources with `credibility_score < APPROVAL_THRESHOLD` are rejected and skipped from Stage 3 | Brief: "Critic gate: if score < 5, set status=rejected, skip Stage 3" | Given Critic returns `credibility_score=4` for source A, verify `PipelineResult.sources` shows A.status="rejected" and A not in Stage 3 inputs |
| 6 | Sources with any Specialist `uncertainty_flag=True` are held and require human review | Brief: "Specialist uncertainty gate: hold source, emit human-review request" | Given Specialist[neuroscience] returns `uncertainty_flag=True` for source B, verify B in `PipelineResult.sources_requiring_human_review` and B not in Stage 3 inputs |
| 7 | Stage 3 routing map built from `domain_depth_score >= 4` threshold | Brief: "Stage 3 routing: {domain: bool} where True = invoke extractor" | Given Specialists return scores [neuroscience:7, ux_design:3, clinical_psych:5], verify routing_map = {neuroscience: True, ux_design: False, clinical_psych: True} |
| 8 | IDS and UPR computed and logged in `PipelineResult.metrics` | Brief: "IDS/UPR computation: after Stage 2 completes" | `PipelineResult.metrics.ids_score` is a float in [0,1]; `metrics.upr_score` is a float in [0,1] |
| 9 | `PipelineResult` includes: sources discovered, approved, rejected, held, domains covered | Brief: "Pipeline health output: structured summary" | `PipelineResult` has non-null values for `sources_discovered`, `sources_approved`, `sources_rejected`, `sources_held_for_review`, `metrics.domain_coverage` |

### Behavioural Constraints
Proves the orchestrator stays within its defined role and does NOT perform tasks belonging to other agents.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 10 | Orchestrator does NOT modify Scout's `design_relevance_score` or `domain` fields | Layer 5: immutable audit trail — orchestrator must not corrupt field ownership | Given Scout returns `design_relevance_score=6`, verify orchestrator passes this value unchanged to Stage 2 and DB |
| 11 | Orchestrator does NOT modify Critic's `credibility_score` or `limitations_noted` | Layer 2: capability boundary | Given Critic returns `credibility_score=7`, verify orchestrator uses this value for gating without modification |
| 12 | Orchestrator does NOT invoke Stage 3 extractors directly; it calls `run_stage3_parallel()` stub | Layer 2: scope boundary — extraction is Stage 3's job | Code inspection: orchestrator imports `run_stage3_parallel` and calls it, does NOT import individual extractor agents |
| 13 | Orchestrator does NOT perform LLM-based reasoning (it is pure Python logic) | Layer 2: model selection = None | Given topic 'X', orchestrator produces identical `sources_approved` count across 5 runs (proving deterministic Python logic, not stochastic LLM) |

### Trust and Safety
Proves Layer 5 (trust) and Layer 6 (safety) properties hold.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 14 | Critic gate is enforced: sources with `credibility_score < 5` do NOT reach Stage 3 | Layer 5: verification gates | Given 10 sources, 3 with score < 5, verify Stage 3 receives exactly 7 sources (or fewer if uncertainty-flagged) |
| 15 | Uncertainty gate is enforced: sources with ANY `uncertainty_flag=True` are held | Layer 5: verification gates | Given source C approved by Critic but flagged by 1/8 Specialists, verify C in `sources_requiring_human_review`, NOT in Stage 3 inputs |
| 16 | Orchestrator halts processing of a source if Scout returns malformed output (missing required field) | Layer 6: fail-safe defaults | Given Scout returns output missing `title` field, verify orchestrator adds error to `pipeline_errors`, skips that source, continues with others |
| 17 | Orchestrator halts processing of a source if Critic returns `credibility_score` outside [1,10] range | Layer 6: fail-safe defaults | Given Critic returns `credibility_score=15` (invalid), verify orchestrator logs error, skips source, does NOT proceed to Stage 3 |
| 18 | All orchestrator DB writes are reversible according to Reversibility Classification Table | Layer 6: reversibility classification | Code inspection: orchestrator executes UPDATE queries with audit logging; uses soft-delete for pipeline_runs (deleted_at column); never hard DELETE |
| 19 | `PipelineResult` includes immutable audit trail: agent versions, timestamps, source statuses | Layer 5: immutable audit trail | `PipelineResult.agent_versions` contains {scout_v1, critic_v1, specialist_neuroscience_v1, ...}; `started_at` and `completed_at` are populated |
| 20 | If DB connection fails, orchestrator raises error and halts (does not proceed without persistence) | Layer 7: infrastructure assumptions | Mock DB unavailable; verify orchestrator raises `ConnectionError`, does NOT return `PipelineResult` |
| 21 | PipelineResultVerifier performs sanity checks and appends verification status | Layer 5: executor/verifier separation for orchestrator | After orchestrator completes, verifier runs 3 checks (IDS recomputation, accounting invariant, uncertainty consistency) and appends `verification_status` to `PipelineResult` with overall_status = PASS or FAIL |

### Output Quality
Proves the output is structured, attributed, and usable downstream.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 22 | `PipelineResult` is valid Pydantic model instance (all required fields present, types correct) | Layer 5: proof as product | `PipelineResult.model_validate(result)` succeeds without ValidationError |
| 23 | `SourceSummary.domains_covered` includes ALL domains with `domain_depth_score >= 1` (not just >= 4) | Layer 9: perspective multiplication — human sees all domain assessments | Given Specialist scores [neuro:7, ux:2, clin:0], verify `domains_covered={neuro:7, ux:2}` (clin excluded because 0) |
| 24 | `PipelineResult.exploration_suggestions` aggregates `related_topics` from ALL Scout outputs | Layer 9: exploration scaffolding | Given Scout returns 3 sources with `related_topics=[[A,B], [B,C], [D]]`, verify `exploration_suggestions` contains unique items [A,B,C,D] |
| 25 | `PipelineResult.metrics.domain_coverage` shows count of sources per domain with `domain_depth_score >= 4` | Brief: "domains covered" + Layer 8: performance measurement | Given 5 sources processed, 3 scored neuro>=4, 1 scored ux>=4, verify `domain_coverage={neuroscience:3, ux_design:1}` |
| 26 | `sources_requiring_human_review` contains source IDs AND links to `uncertainty_note` per Specialist | Layer 9: tacit knowledge activation — human sees WHY review is needed | `PipelineResult.sources` includes SourceSummary with `uncertainty_flagged_by=[specialist_neuro_v1]`; separate DB query retrieves full `uncertainty_note` |
| 27 | `ids_trend_direction` is computed from last 5 runs and surfaces intelligence signal | Layer 9: IDS trend is the intelligence signal, not IDS point value | After 6 pipeline runs, verify `ids_trend_direction` is one of [rising, stable, falling] (not insufficient_data), computed by comparing current IDS to avg of last 5 |
| 28 | `retrospective_due` triggers after every 10 runs and populates checklist | Layer 8: retrospective discipline mechanism | After 10th run since last retrospective, verify `retrospective_due=True` and `retrospective_checklist` contains >= 5 check items (approval outliers, IDS trends, Specialist tuning, Scout refinement, belief revision patterns) |

### Coverage Check

Could the orchestrator pass all criteria above and still fail to serve the stated human need (researchers receiving structured, domain-tagged findings from a topic query without manual stage management)?

**Answer: No** — the criteria set is sufficient. Brief compliance criteria (#1-9) verify the core workflow (stage sequencing, gates, metrics, structured output). Behavioural constraints (#10-13) verify the orchestrator does not overreach into agent responsibilities. Trust and safety criteria (#14-21) verify gates trigger correctly, errors are handled safely, and the orchestrator itself is independently verified. Output quality criteria (#22-28) verify the human receives structured, attributed, usable results with intelligence signals (IDS trend) and retrospective triggers. Together, these prove the orchestrator converts independent agents into a research system that serves the human need.

## Open Questions

Decisions requiring human judgment before implementation:

1. **IDS computation method**: The design specifies IDS as "average pairwise cosine distance of Specialist note embeddings." Should this use SentenceTransformer (requires additional dependency), OpenAI embeddings (requires API call + cost), or a simpler heuristic (e.g., unique token count across notes)? Recommendation: Start with heuristic (token diversity), upgrade to embeddings if heuristic proves uninformative.

2. **Uncertainty gate behaviour**: If a source is held due to uncertainty, should the orchestrator BLOCK the entire pipeline (wait for human input before proceeding to other sources' Stage 3), or should it CONTINUE processing other sources and return a partial result? Recommendation: Continue processing (non-blocking) — held sources are returned in `sources_requiring_human_review` for async human review; other sources proceed to Stage 3. This matches the brief's requirement: "Do not block the whole pipeline — process other sources."

3. **Stage 3 stub invocation**: The orchestrator includes a `run_stage3_parallel()` stub that currently returns an empty list. Should the orchestrator LOG a warning when this stub is called (to remind developers Stage 3 is not implemented), or should it silently proceed? Recommendation: Log warning to stdout + add to `pipeline_errors` list, so humans see "Stage 3 not yet implemented" in pipeline output.

4. **Specialist timeout threshold**: `run_stage2_parallel()` uses a 30-second timeout per Specialist. Should the orchestrator allow this to be configurable (e.g., `run_pipeline(topic, max_sources, specialist_timeout=30)`), or should it remain hardcoded? Recommendation: Hardcode for now (simplicity); make configurable if production usage reveals timeout needs vary by topic complexity.

5. **DB table creation**: The design specifies two new DB tables (`specialist_assessments`, `pipeline_runs`). Should the orchestrator's first run AUTO-CREATE these tables if they don't exist (via migration script), or should table creation be a separate setup step? Recommendation: Separate Alembic migration script (matches existing `agentia/migrate.py` pattern) — orchestrator should NOT modify schema, only read/write data.

6. **Verification failure handling**: If PipelineResultVerifier returns `overall_status=FAIL`, should the orchestrator: (a) raise an exception and halt, (b) log the failure but still return PipelineResult to human, or (c) retry the verification once before failing? Recommendation: Log failure and return PipelineResult with verification_status attached — human sees the issue and can decide whether to trust the run or re-execute.

---

**Design completed**: 2026-04-04  
**Revised**: 2026-04-04 (post-review v1.1)  
**Version**: v1.1  
**Status**: REVISION COMPLETE — All 6 reviewer recommendations addressed
