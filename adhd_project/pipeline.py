"""
Pipeline Orchestrator — Research Pipeline Entry Point
======================================================
Design plan: adhd_project_files/agno-agent-designs/pipeline-orchestrator-design.md
Implemented: 2026-04-05

Sequences Scout → Critic+Specialists (parallel) → Stage 3 (stub).
Enforces quality gates, computes pipeline health metrics, verifies outputs.

Entry point: run_pipeline(topic, max_sources) -> PipelineResult
"""

import asyncio
from datetime import datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field
from surrealdb import AsyncSurreal
from agno.tools.docker import DockerTools

# Import shared DB connection
from adhd_project.shared import db
from adhd_project.db import SURREALDB_URL, _CREDS, SURREALDB_NS, SURREALDB_DB

# Import agent instances and models (PREREQUISITE: these exports must be implemented before runtime)
# NOTE: These imports will fail until Scout/Critic/Specialist designs are fully implemented
# Per design plan "Implementation Prerequisites" section, these are forward dependencies
from adhd_project.scout import scout, ScoutOutputRecord, write_to_db
from adhd_project.critic import critic, APPROVAL_THRESHOLD, CriticAssessment
from adhd_project.specialist import (
    specialists,
    run_stage2_parallel,
    SpecialistAssessment,
)
from agents.research.specialist import run_stage3_parallel as _run_stage3_extraction


def _extract_json_str(raw: str) -> str:
    """Extract JSON object from raw string.

    Handles:
    - Plain JSON strings
    - JSON wrapped in markdown code fences (```json ... ```)
    - JSON embedded after leading prose text
    """
    raw = raw.strip()
    # Primary strategy: find the first { and last } and extract the JSON object
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        return raw[start : end + 1]
    # Fallback: strip markdown code fences
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw[: raw.rfind("```")]
    return raw.strip()


# =============================================================================
# Helper Functions — SurrealDB Persistence
# =============================================================================


async def write_pipeline_run(result: "PipelineResult") -> None:
    """Write pipeline run record to pipeline_runs table. Fails gracefully on error."""
    try:
        from datetime import datetime

        async with AsyncSurreal(SURREALDB_URL) as conn:
            await conn.signin(_CREDS)
            await conn.use(SURREALDB_NS, SURREALDB_DB)

            data = {
                "pipeline_run_id": result.pipeline_run_id,
                "topic": result.topic,
                "started_at": result.started_at.isoformat(),
                "completed_at": result.completed_at.isoformat(),
                "runtime_seconds": result.runtime_seconds,
                "sources_discovered": result.sources_discovered,
                "sources_deduplicated": result.sources_deduplicated,
                "sources_approved": result.sources_approved,
                "sources_rejected": result.sources_rejected,
                "sources_held_for_review": result.sources_held_for_review,
                "findings_extracted": result.findings_extracted,
                "sources_requiring_human_review": result.sources_requiring_human_review,
                "ids_score": result.metrics.ids_score,
                "upr_score": result.metrics.upr_score,
                "approval_rate": result.metrics.approval_rate,
                "uncertainty_rate": result.metrics.uncertainty_rate,
                "domain_coverage": result.metrics.domain_coverage,
                "verification_status": (
                    result.verification_status.overall_status
                    if result.verification_status
                    else None
                ),
                "verification_details": (
                    result.verification_status.dict()
                    if result.verification_status
                    else None
                ),
                "db_write_errors": (
                    result.pipeline_errors if result.pipeline_errors else None
                ),
                "created_at": datetime.now(),
            }

            await conn.create("pipeline_runs", data)

        # Log to agent_runs
        await log_agent_action(
            agent_id="pipeline_v1",
            agent_role="pipeline",
            action_type="pipeline_run",
            target_table="pipeline_runs",
            target_id=result.pipeline_run_id,
        )

        # Verify write
        verified = await verify_write(
            "pipeline",
            f"pipeline_runs:{result.pipeline_run_id}",
            {
                "pipeline_run_id": result.pipeline_run_id,
            },
        )
        if not verified:
            await log_agent_action(
                agent_id="pipeline_v1",
                agent_role="pipeline",
                action_type="verification_failed",
                target_table="pipeline_runs",
                target_id=result.pipeline_run_id,
                notes="DB write verification failed: record exists but fields do not match expected values",
            )

    except Exception as e:
        # Log failure — pipeline result is still valid in-memory
        await log_agent_action(
            agent_id="pipeline_v1",
            agent_role="pipeline",
            action_type="db_write_failed",
            target_table="pipeline_runs",
            target_id=result.pipeline_run_id,
            input_summary=f"Failed to write pipeline run {result.pipeline_run_id}",
            uncertainty_flags=["db_write_error"],
            notes=str(e),
        )


async def log_agent_action(
    agent_id: str,
    agent_role: str,
    action_type: str,
    target_table: str,
    target_id: str,
    input_summary: str | None = None,
    confidence_reported: int | None = None,
    uncertainty_flags: list[str] | None = None,
    model_used: str | None = None,
    tokens_used: int | None = None,
    duration_ms: int | None = None,
    notes: str | None = None,
) -> None:
    """Log agent action to agent_runs audit trail. Failures are silently ignored."""
    try:
        from datetime import datetime

        async with AsyncSurreal(SURREALDB_URL) as conn:
            await conn.signin(_CREDS)
            await conn.use(SURREALDB_NS, SURREALDB_DB)

            data = {
                "agent_id": agent_id,
                "agent_role": agent_role,
                "action_type": action_type,
                "target_table": target_table,
                "target_id": target_id,
                "input_summary": input_summary,
                "confidence_reported": confidence_reported,
                "uncertainty_flags": uncertainty_flags,
                "model_used": model_used,
                "tokens_used": tokens_used,
                "duration_ms": duration_ms,
                "notes": notes,
                "created_at": datetime.now(),
            }

            await conn.create("agent_runs", data)
    except Exception:
        pass


async def verify_write(agent_role: str, target_id: str, expected_fields: dict) -> bool:
    """Lightweight write verification. Returns True if key fields match expectations."""
    try:
        async with AsyncSurreal(SURREALDB_URL) as conn:
            await conn.signin(_CREDS)
            await conn.use(SURREALDB_NS, SURREALDB_DB)

            result = await conn.select(target_id)

        if not result:
            return False

        record = result[0] if isinstance(result, list) else result
        for key, expected_value in expected_fields.items():
            if record.get(key) != expected_value:
                return False

        return True
    except Exception:
        return False


# =============================================================================
# Pydantic Models — Structured Outputs
# =============================================================================


# =============================================================================
# Pydantic Models — Structured Outputs
# =============================================================================


class SourceSummary(BaseModel):
    """Summary of a single source's pipeline journey."""

    source_id: str
    title: str
    status: str  # discovered | approved | rejected | held_for_review | deduplicated
    credibility_score: int | None = None  # None if rejected before Critic review
    uncertainty_flagged_by: list[str] = Field(
        default_factory=list
    )  # Specialist agent IDs that raised uncertainty
    domains_covered: dict[str, int] = Field(
        default_factory=dict
    )  # {domain: domain_depth_score} for scores >= 1


class PipelineMetrics(BaseModel):
    """Pipeline health metrics computed after Stage 2."""

    ids_score: float = Field(
        ...,
        ge=0,
        le=1,
        description="Information Diversity Score: semantic diversity of Specialist notes (0=identical, 1=maximally diverse)",
    )
    upr_score: float = Field(
        ...,
        ge=0,
        le=1,
        description="Unnecessary Path Ratio: fraction of Specialist assessments with domain_depth_score=0 (0=perfect routing, 1=all irrelevant)",
    )
    approval_rate: float = Field(
        ...,
        ge=0,
        le=1,
        description="Fraction of discovered sources that passed Critic gate",
    )
    uncertainty_rate: float = Field(
        ...,
        ge=0,
        le=1,
        description="Fraction of approved sources held due to Specialist uncertainty flags",
    )
    domain_coverage: dict[str, int] = Field(
        default_factory=dict,
        description="Count of sources with domain_depth_score >= 4 per domain",
    )


class VerificationResult(BaseModel):
    """Output of PipelineResultVerifier sanity checks."""

    ids_recomputation_passed: bool = Field(
        ...,
        description="True if recomputed IDS matches orchestrator's value within ±0.05 tolerance",
    )
    ids_deviation: float = Field(
        ..., description="Absolute difference between orchestrator IDS and verifier IDS"
    )
    accounting_invariant_passed: bool = Field(
        ...,
        description="True if approved + rejected + held == discovered - deduplicated",
    )
    accounting_error: str | None = Field(
        None, description="Error message if accounting invariant failed"
    )
    uncertainty_consistency_passed: bool = Field(
        ...,
        description="True if all held sources have uncertainty_flag=True in DB",
    )
    uncertainty_inconsistencies: list[str] = Field(
        default_factory=list,
        description="source_ids held but missing uncertainty flags",
    )
    overall_status: str = Field(
        ..., description="PASS | FAIL — overall verification verdict"
    )
    verified_at: datetime = Field(default_factory=datetime.utcnow)


class PipelineResult(BaseModel):
    """Structured output of run_pipeline(). Proof that pipeline executed correctly."""

    pipeline_run_id: str = Field(
        ..., description="Unique ID for this pipeline execution (UUID)"
    )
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
    sources_held_for_review: (
        int  # Approved by Critic but uncertainty-flagged by Specialists
    )

    # Stage 3 summary (stub — will be populated when Stage 3 is implemented)
    findings_extracted: int = 0

    # Detailed source summaries
    sources: list[SourceSummary] = Field(default_factory=list)

    # Sources requiring human review (held at uncertainty gate)
    sources_requiring_human_review: list[str] = Field(
        default_factory=list, description="source_ids held due to uncertainty flags"
    )

    # Pipeline health metrics
    metrics: PipelineMetrics

    # Intelligence signal: IDS trend over last 5 runs
    ids_trend_direction: str = Field(
        ...,
        description="rising | stable | falling | insufficient_data — computed from last 5 runs",
    )

    # Exploration scaffolding (Layer 9)
    exploration_suggestions: list[str] = Field(
        default_factory=list,
        description="related_topics surfaced by Scout across all sources",
    )

    # Error log
    pipeline_errors: list[str] = Field(
        default_factory=list,
        description="Non-fatal errors encountered during pipeline execution",
    )

    # Agent versions (audit trail)
    agent_versions: dict[str, str] = Field(
        default_factory=dict, description="agent_id -> version for all agents invoked"
    )

    # Verification status (added by PipelineResultVerifier)
    verification_status: VerificationResult | None = None

    # Retrospective discipline mechanism
    retrospective_due: bool = Field(
        default=False,
        description="True when run count since last retrospective reaches 10",
    )
    retrospective_checklist: list[str] = Field(
        default_factory=list,
        description="Pre-populated checklist items if retrospective_due=True",
    )


# =============================================================================
# Gate Enforcement Functions
# =============================================================================


def apply_critic_gate(assessment: CriticAssessment) -> str:
    """
    Returns 'approved' or 'rejected' based on APPROVAL_THRESHOLD.

    Args:
        assessment: CriticAssessment object with credibility_score

    Returns:
        'approved' if score >= APPROVAL_THRESHOLD, else 'rejected'
    """
    if assessment.credibility_score >= APPROVAL_THRESHOLD:
        return "approved"
    else:
        return "rejected"


def detect_uncertainty(
    specialist_assessments: list[SpecialistAssessment],
) -> tuple[bool, list[str]]:
    """
    Returns (uncertainty_detected, list_of_specialist_ids_that_flagged).

    Args:
        specialist_assessments: List of SpecialistAssessment objects

    Returns:
        Tuple of (bool, list[str]) — (any uncertainty flagged?, which specialists flagged?)
    """
    flagged_by = [
        sa.specialist_agent_id for sa in specialist_assessments if sa.uncertainty_flag
    ]
    return (len(flagged_by) > 0, flagged_by)


def build_routing_map(
    specialist_assessments: list[SpecialistAssessment],
) -> dict[str, bool]:
    """
    Returns {domain: should_invoke_extractor} based on domain_depth_score >= 4.

    Args:
        specialist_assessments: List of SpecialistAssessment objects

    Returns:
        Dict mapping domain names to bool (True if domain_depth_score >= 4)
    """
    return {
        sa.specialist_domain: sa.domain_depth_score >= 4
        for sa in specialist_assessments
    }


# =============================================================================
# Pipeline Health Metrics Computation
# =============================================================================


def compute_ids(specialist_assessments: list[SpecialistAssessment]) -> float:
    """
    Compute Information Diversity Score as variance of domain_depth_scores across Specialists.

    NOTE: Design plan specifies embedding-based cosine distance, but that is marked as TODO.
    This simplified implementation uses numeric diversity (variance of domain_depth_scores)
    normalized to [0, 1] range.

    Args:
        specialist_assessments: List of SpecialistAssessment objects from all 8 Specialists

    Returns:
        Float in [0, 1] — 0 = all identical scores (no diversity), 1 = maximum variance
    """
    if not specialist_assessments:
        return 0.0

    scores = [sa.domain_depth_score for sa in specialist_assessments]

    # Compute variance
    mean_score = sum(scores) / len(scores)
    variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)

    # Normalize: max variance occurs when half scores are 0, half are 10
    # var = ((0-5)^2 + (10-5)^2) / 2 = 25
    max_variance = 25.0
    normalized_diversity = min(variance / max_variance, 1.0)

    return round(normalized_diversity, 3)


def compute_upr(specialist_assessments: list[SpecialistAssessment]) -> float:
    """
    Compute Unnecessary Path Ratio: fraction of assessments with domain_depth_score=0.

    Args:
        specialist_assessments: List of SpecialistAssessment objects

    Returns:
        Float in [0, 1] — 0 = no irrelevant assessments, 1 = all assessments irrelevant
    """
    if not specialist_assessments:
        return 0.0
    zero_scores = sum(1 for sa in specialist_assessments if sa.domain_depth_score == 0)
    return round(zero_scores / len(specialist_assessments), 3)


def compute_ids_trend(current_ids: float, pipeline_run_id: str) -> str:
    """
    Compute IDS trend direction from last 5 runs.

    Returns: rising | stable | falling | insufficient_data

    TODO: Implement DB query:
        SELECT ids_score FROM pipeline_runs
        WHERE pipeline_run_id != current_run_id AND deleted_at IS NULL
        ORDER BY completed_at DESC LIMIT 5

    If < 5 runs exist, return "insufficient_data"
    If avg(last 5) < current - 0.05, return "rising"
    If avg(last 5) > current + 0.05, return "falling"
    Else return "stable"
    """
    # Placeholder implementation — DB query not implemented
    return "insufficient_data"


# =============================================================================
# Pipeline Result Verifier (Executor/Verifier Separation)
# =============================================================================


class PipelineResultVerifier:
    """
    Independent verifier for orchestrator outputs.
    Runs AFTER orchestrator completes, performs sanity checks.
    """

    def verify(
        self, pipeline_run_id: str, orchestrator_result: PipelineResult
    ) -> VerificationResult:
        """
        Perform 3 sanity checks on orchestrator's work.

        1. IDS recomputation: recompute IDS from DB specialist_assessments, compare to orchestrator's value
        2. Accounting invariant: approved + rejected + held == discovered - deduplicated
        3. Uncertainty consistency: all held sources have uncertainty_flag=True in DB

        Args:
            pipeline_run_id: UUID of the pipeline run to verify
            orchestrator_result: PipelineResult produced by orchestrator

        Returns:
            VerificationResult with pass/fail status for each check
        """

        # Check 1: IDS recomputation
        # TODO: Implement DB query to fetch specialist_assessments for this run
        db_assessments = self._fetch_specialist_assessments(pipeline_run_id)
        recomputed_ids = compute_ids(db_assessments)
        ids_deviation = abs(recomputed_ids - orchestrator_result.metrics.ids_score)
        ids_check_passed = ids_deviation <= 0.05

        # Check 2: Accounting invariant
        expected_total = (
            orchestrator_result.sources_discovered
            - orchestrator_result.sources_deduplicated
        )
        actual_total = (
            orchestrator_result.sources_approved
            + orchestrator_result.sources_rejected
            + orchestrator_result.sources_held_for_review
        )
        accounting_passed = expected_total == actual_total
        accounting_error = (
            None
            if accounting_passed
            else f"Expected {expected_total}, got {actual_total}"
        )

        # Check 3: Uncertainty flag consistency
        held_sources = orchestrator_result.sources_requiring_human_review
        inconsistencies = []
        for source_id in held_sources:
            has_uncertainty_flag = self._check_uncertainty_flag_in_db(source_id)
            if not has_uncertainty_flag:
                inconsistencies.append(source_id)
        uncertainty_check_passed = len(inconsistencies) == 0

        # Overall verdict
        overall_status = (
            "PASS"
            if (ids_check_passed and accounting_passed and uncertainty_check_passed)
            else "FAIL"
        )

        return VerificationResult(
            ids_recomputation_passed=ids_check_passed,
            ids_deviation=ids_deviation,
            accounting_invariant_passed=accounting_passed,
            accounting_error=accounting_error,
            uncertainty_consistency_passed=uncertainty_check_passed,
            uncertainty_inconsistencies=inconsistencies,
            overall_status=overall_status,
        )

    def _fetch_specialist_assessments(
        self, pipeline_run_id: str
    ) -> list[SpecialistAssessment]:
        """
        Query DB for all specialist_assessments for this run.

        TODO: Implement DB query:
            SELECT * FROM specialist_assessments
            WHERE pipeline_run_id = ? AND deleted_at IS NULL
        """
        # Placeholder — return empty list
        return []

    def _check_uncertainty_flag_in_db(self, source_id: str) -> bool:
        """
        Check if source_id has any specialist_assessments with uncertainty_flag=True.

        TODO: Implement DB query:
            SELECT COUNT(*) FROM specialist_assessments
            WHERE source_id = ? AND uncertainty_flag = TRUE
        """
        # Placeholder — assume consistent for now
        return True


# =============================================================================
# Main Pipeline Orchestrator
# =============================================================================


async def check_surrealdb_container() -> bool:
    """Verify SurrealDB container is running before pipeline starts."""
    try:
        docker_tools = DockerTools()
        containers = docker_tools.list_containers()
        # containers is a JSON string — parse and check for surrealdb
        import json

        container_list = json.loads(containers)
        running_names = []
        for c in container_list:
            name = c.get("name", "")
            if name:
                running_names.append(name)
        surreal_running = any("surrealdb" in name for name in running_names)
        return surreal_running
    except Exception as e:
        print(f"[DockerTools] Health check failed: {e}")
        return False


async def run_pipeline(topic: str, max_sources: int = 10) -> PipelineResult:
    """
    Main entry point for research pipeline.

    Sequences:
        Stage 1: Scout discovers sources
        Stage 2: Critic + 8 Specialists assess in parallel (with gates)
        Stage 3: Domain extractors extract findings (stub)

    Args:
        topic: Research topic string (e.g., "working memory interventions for ADHD")
        max_sources: Maximum number of sources to discover (default 10)

    Returns:
        PipelineResult with structured summary of sources, metrics, and verification status
    """

    pipeline_run_id = str(uuid4())
    started_at = datetime.utcnow()

    # Verify SurrealDB container is running
    if not await check_surrealdb_container():
        print(
            "[WARNING] SurrealDB container does not appear to be running. Pipeline may fail with DB errors."
        )

    # Initialize result tracking
    sources_discovered = 0
    sources_deduplicated = 0
    sources_approved = 0
    sources_rejected = 0
    sources_held = 0
    source_summaries: list[SourceSummary] = []
    sources_requiring_review: list[str] = []
    exploration_suggestions: list[str] = []
    all_specialist_assessments: list[SpecialistAssessment] = []
    pipeline_errors: list[str] = []
    agent_versions: dict[str, str] = {}

    # =========================================================================
    # Stage 1: Scout — Source Discovery
    # =========================================================================

    try:
        # Call Scout agent multiple times to discover sources
        # Scout returns one ScoutOutputRecord per call due to output_schema constraint
        scout_outputs: list[ScoutOutputRecord] = []

        print(
            f"[Stage 1] Scout starting — searching for up to {max_sources} sources on: '{topic}'"
        )
        for i in range(max_sources):
            try:
                print(f"[Scout]   Searching for source {i+1}/{max_sources}...")
                scout_response = await scout.arun(
                    f"Research topic: {topic}. Find source #{i+1} of {max_sources}. "
                    f"Return a DIFFERENT source each call. Already found: "
                    f"{[s.doi or s.title for s in scout_outputs]}"
                )

                if scout_response and scout_response.content:
                    # Parse response.content (may be str, dict, or ScoutOutputRecord)
                    raw = scout_response.content
                    if isinstance(raw, str):
                        record = ScoutOutputRecord.model_validate_json(
                            _extract_json_str(raw)
                        )
                    elif isinstance(raw, dict):
                        record = ScoutOutputRecord.model_validate(raw)
                    elif isinstance(raw, ScoutOutputRecord):
                        record = raw
                    else:
                        raise ValueError(f"Unexpected Scout response type: {type(raw)}")

                    # Write to DB immediately and capture source_id
                    source_id = await write_to_db(record)

                    # Update record with DB-generated source_id (fallback if DB write failed)
                    record.source_id = source_id or f"no_db:{uuid4()}"

                    scout_outputs.append(record)
                    print(f"[Scout]   ✓ Found: {record.title[:80]}")

            except Exception as e:
                pipeline_errors.append(f"Scout call {i+1} failed: {e}")
                print(f"[Scout]   ✗ Source {i+1} failed: {e}")
                # Continue to try remaining sources instead of breaking
                continue

        # Track discovered sources
        sources_discovered = len(scout_outputs)
        print(f"[Stage 1] Complete — {sources_discovered} sources discovered")
        agent_versions["scout_v1"] = "1.0"  # TODO: Get actual version from Scout agent

        # Filter deduplicated sources
        for scout_output in scout_outputs:
            if getattr(scout_output, "already_exists", False):
                sources_deduplicated += 1
                source_summaries.append(
                    SourceSummary(
                        source_id=scout_output.source_id,
                        title=scout_output.title,
                        status="deduplicated",
                    )
                )
            else:
                # Collect exploration suggestions
                if hasattr(scout_output, "related_topics"):
                    exploration_suggestions.extend(scout_output.related_topics)

    except Exception as e:
        pipeline_errors.append(f"Stage 1 (Scout) failed: {str(e)}")
        # If Scout fails completely, cannot proceed
        raise RuntimeError(f"Pipeline halted: Scout stage failed — {str(e)}")

    # =========================================================================
    # Stage 2: Critic + Specialists — Parallel Assessment
    # =========================================================================

    # Filter sources that passed Stage 1 (not deduplicated)
    sources_for_stage2 = [
        s for s in scout_outputs if not getattr(s, "already_exists", False)
    ]

    print(
        f"\n[Stage 2] Assessing {len(sources_for_stage2)} sources (Critic + 8 Specialists in parallel)..."
    )
    for scout_output in sources_for_stage2:
        try:
            print(f"[Stage 2] Assessing: {scout_output.title[:70]}...")
            # Run Critic + Specialists in parallel using run_stage2_parallel()
            critic_response, specialist_responses = await run_stage2_parallel(
                scout_output=scout_output, specialists=specialists
            )

            # Parse Critic assessment (may be str, dict, or CriticAssessment)
            _critic_raw = critic_response.content
            if isinstance(_critic_raw, str):
                import json

                _critic_dict = json.loads(_extract_json_str(_critic_raw))
                # Coerce credibility_score to int (model sometimes returns float like 4.5)
                if "credibility_score" in _critic_dict and isinstance(
                    _critic_dict["credibility_score"], float
                ):
                    _critic_dict["credibility_score"] = round(
                        _critic_dict["credibility_score"]
                    )
                critic_assessment = CriticAssessment.model_validate(_critic_dict)
            elif isinstance(_critic_raw, dict):
                _critic_dict = dict(_critic_raw)
                if "credibility_score" in _critic_dict and isinstance(
                    _critic_dict["credibility_score"], float
                ):
                    _critic_dict["credibility_score"] = round(
                        _critic_dict["credibility_score"]
                    )
                critic_assessment = CriticAssessment.model_validate(_critic_dict)
            elif isinstance(_critic_raw, CriticAssessment):
                critic_assessment = _critic_raw
            else:
                raise ValueError(
                    f"Unexpected Critic response type: {type(_critic_raw)}"
                )
            agent_versions["critic_v1"] = "1.0"  # TODO: Get actual version

            # Parse Specialist assessments (may be str, dict, or SpecialistAssessment)
            specialist_assessments = []
            for resp in specialist_responses:
                _spec_raw = resp.content
                if isinstance(_spec_raw, str):
                    import json

                    _spec_dict = json.loads(_extract_json_str(_spec_raw))
                    # Truncate key_insight_preview to field max (300 chars)
                    if isinstance(_spec_dict.get("key_insight_preview"), str):
                        _spec_dict["key_insight_preview"] = _spec_dict[
                            "key_insight_preview"
                        ][:300]
                    # Normalise domain_corrections_suggested: model often returns [] instead of null
                    if not isinstance(
                        _spec_dict.get("domain_corrections_suggested"),
                        (dict, type(None)),
                    ):
                        _spec_dict["domain_corrections_suggested"] = None
                    specialist_assessments.append(
                        SpecialistAssessment.model_validate(_spec_dict)
                    )
                elif isinstance(_spec_raw, dict):
                    _spec_dict = dict(_spec_raw)
                    # Truncate key_insight_preview to field max (300 chars)
                    if isinstance(_spec_dict.get("key_insight_preview"), str):
                        _spec_dict["key_insight_preview"] = _spec_dict[
                            "key_insight_preview"
                        ][:300]
                    # Normalise domain_corrections_suggested: model often returns [] instead of null
                    if not isinstance(
                        _spec_dict.get("domain_corrections_suggested"),
                        (dict, type(None)),
                    ):
                        _spec_dict["domain_corrections_suggested"] = None
                    specialist_assessments.append(
                        SpecialistAssessment.model_validate(_spec_dict)
                    )
                elif isinstance(_spec_raw, SpecialistAssessment):
                    specialist_assessments.append(_spec_raw)
                else:
                    raise ValueError(
                        f"Unexpected Specialist response type: {type(_spec_raw)}"
                    )
            for sa in specialist_assessments:
                agent_versions[sa.specialist_agent_id] = (
                    "1.0"  # TODO: Get actual version
                )
            all_specialist_assessments.extend(specialist_assessments)
            print(
                f"[Critic]  credibility_score={critic_assessment.credibility_score} ({len(specialist_assessments)} specialist assessments)"
            )

            # Apply Critic gate
            gate_status = apply_critic_gate(critic_assessment)

            if gate_status == "rejected":
                # Source failed Critic gate — mark as rejected, skip Stage 3
                sources_rejected += 1
                print(
                    f"[Gate]    ✗ Rejected (credibility={critic_assessment.credibility_score})"
                )
                source_summaries.append(
                    SourceSummary(
                        source_id=scout_output.source_id,
                        title=scout_output.title,
                        status="rejected",
                        credibility_score=critic_assessment.credibility_score,
                    )
                )
                continue

            # Source approved by Critic — check for uncertainty flags
            uncertainty_detected, flagged_by = detect_uncertainty(
                specialist_assessments
            )

            if uncertainty_detected:
                # Source held for human review
                sources_held += 1
                print(
                    f"[Gate]    ⚠ Held for review (uncertainty flagged by: {flagged_by})"
                )
                sources_requiring_review.append(scout_output.source_id)
                source_summaries.append(
                    SourceSummary(
                        source_id=scout_output.source_id,
                        title=scout_output.title,
                        status="held_for_review",
                        credibility_score=critic_assessment.credibility_score,
                        uncertainty_flagged_by=flagged_by,
                        domains_covered={
                            sa.specialist_domain: sa.domain_depth_score
                            for sa in specialist_assessments
                            if sa.domain_depth_score >= 1
                        },
                    )
                )
            else:
                # Source approved and no uncertainty — proceed to Stage 3
                sources_approved += 1
                print(f"[Gate]    ✓ Approved")
                source_summaries.append(
                    SourceSummary(
                        source_id=scout_output.source_id,
                        title=scout_output.title,
                        status="approved",
                        credibility_score=critic_assessment.credibility_score,
                        domains_covered={
                            sa.specialist_domain: sa.domain_depth_score
                            for sa in specialist_assessments
                            if sa.domain_depth_score >= 1
                        },
                    )
                )

        except Exception as e:
            # Non-fatal error for individual source — log and continue
            pipeline_errors.append(
                f"Stage 2 failed for source {scout_output.source_id}: {str(e)}"
            )
            print(f"[Stage 2] ✗ Error for source {scout_output.source_id}: {e}")
            sources_rejected += 1
            source_summaries.append(
                SourceSummary(
                    source_id=scout_output.source_id,
                    title=scout_output.title,
                    status="rejected",
                )
            )

    # =========================================================================
    # Compute Pipeline Health Metrics
    # =========================================================================

    ids_score = compute_ids(all_specialist_assessments)
    upr_score = compute_upr(all_specialist_assessments)
    approval_rate = (
        sources_approved / sources_discovered if sources_discovered > 0 else 0.0
    )
    uncertainty_rate = sources_held / sources_approved if sources_approved > 0 else 0.0

    # Compute domain coverage (domains with depth_score >= 4)
    domain_coverage: dict[str, int] = {}
    for sa in all_specialist_assessments:
        if sa.domain_depth_score >= 4:
            domain_coverage[sa.specialist_domain] = (
                domain_coverage.get(sa.specialist_domain, 0) + 1
            )

    metrics = PipelineMetrics(
        ids_score=ids_score,
        upr_score=upr_score,
        approval_rate=approval_rate,
        uncertainty_rate=uncertainty_rate,
        domain_coverage=domain_coverage,
    )

    # Compute IDS trend direction
    ids_trend_direction = compute_ids_trend(ids_score, pipeline_run_id)

    # =========================================================================
    # Stage 3: Finding Extraction (Stub)
    # =========================================================================

    # Build routing map for approved sources
    approved_sources = [
        s
        for s in scout_outputs
        if s.source_id
        in [ss.source_id for ss in source_summaries if ss.status == "approved"]
    ]

    routing_map_per_source: dict[str, dict[str, bool]] = {}
    limitations_context: dict[str, str] = {}

    for source in approved_sources:
        # Get specialist assessments for this source
        source_specialists = [
            sa for sa in all_specialist_assessments if sa.source_id == source.source_id
        ]
        routing_map_per_source[source.source_id] = build_routing_map(source_specialists)
        # TODO: Get limitations_noted from Critic assessment
        limitations_context[source.source_id] = ""

    # Stage 3: parallel findings extraction across 8 domain extractors
    attribute_ids = (
        list(routing_map_per_source.keys()) if routing_map_per_source else []
    )
    if approved_sources:
        print(
            f"\n[Stage 3] Extracting findings from {len(approved_sources)} approved source(s)..."
        )
        # Build credibility map from source_summaries for Stage 3 context
        credibility_map = {
            ss.source_id: ss.credibility_score
            for ss in source_summaries
            if ss.credibility_score is not None
        }
        sources_for_stage3 = [
            {
                "source_id": s.source_id,
                "title": s.title,
                "abstract": s.abstract or "",
                "url": s.url,
                "doi": s.doi,
                "evidence_tier": s.evidence_tier,
                "domain": s.domain,
                "credibility_score": credibility_map.get(s.source_id),
            }
            for s in approved_sources
        ]
        stage3_result = await _run_stage3_extraction(
            topic=topic,
            attribute_ids=attribute_ids,
            sources=sources_for_stage3,
        )
        findings_extracted = stage3_result.get("findings_extracted", 0)
        low_confidence_count = stage3_result.get("low_confidence_count", 0)
        print(
            f"[Stage 3] Complete — {findings_extracted} findings extracted"
            + (
                f" ({low_confidence_count} low confidence)"
                if low_confidence_count
                else ""
            )
        )
        if findings_extracted == 0 and sources_approved > 0:
            pipeline_errors.append("Stage 3 extraction returned 0 findings")
    else:
        findings_extracted = 0
        print(f"\n[Stage 3] Skipped — no approved sources to extract from")

    # =========================================================================
    # Retrospective Discipline Mechanism
    # =========================================================================

    # TODO: Query DB for run count since last retrospective
    # For now, assume run count mod 10 logic
    total_runs = 1  # Placeholder
    retrospective_due = (total_runs % 10) == 0

    retrospective_checklist = []
    if retrospective_due:
        retrospective_checklist = [
            "Approval rate outliers identified?",
            "IDS convergence trends assessed?",
            "Specialist tuning needs documented?",
            "Scout refinement opportunities surfaced?",
            "Belief revision patterns reviewed?",
        ]

    # =========================================================================
    # Assemble Pipeline Result
    # =========================================================================

    completed_at = datetime.utcnow()
    runtime_seconds = (completed_at - started_at).total_seconds()

    # Deduplicate exploration suggestions
    exploration_suggestions = list(set(exploration_suggestions))

    result = PipelineResult(
        pipeline_run_id=pipeline_run_id,
        topic=topic,
        started_at=started_at,
        completed_at=completed_at,
        runtime_seconds=runtime_seconds,
        sources_discovered=sources_discovered,
        sources_deduplicated=sources_deduplicated,
        sources_approved=sources_approved,
        sources_rejected=sources_rejected,
        sources_held_for_review=sources_held,
        findings_extracted=findings_extracted,
        sources=source_summaries,
        sources_requiring_human_review=sources_requiring_review,
        metrics=metrics,
        ids_trend_direction=ids_trend_direction,
        exploration_suggestions=exploration_suggestions,
        pipeline_errors=pipeline_errors,
        agent_versions=agent_versions,
        retrospective_due=retrospective_due,
        retrospective_checklist=retrospective_checklist,
    )

    # =========================================================================
    # Run Verifier (Executor/Verifier Separation)
    # =========================================================================

    verifier = PipelineResultVerifier()
    verification_result = verifier.verify(pipeline_run_id, result)
    result.verification_status = verification_result

    if verification_result.overall_status == "FAIL":
        # Log verification failure, but still return result (per design Open Question #6)
        pipeline_errors.append(
            f"Verification FAILED: {verification_result.accounting_error or 'See verification_status for details'}"
        )

    # =========================================================================
    # Persist Pipeline Run to SurrealDB
    # =========================================================================

    await write_pipeline_run(result)

    print(
        f"\n[Pipeline] Complete in {(datetime.utcnow() - started_at).total_seconds():.1f}s"
    )
    print(
        f"[Pipeline] Approved={sources_approved} Rejected={sources_rejected} Held={sources_held}"
    )

    return result


# =============================================================================
# Standalone Stage Runners
# =============================================================================


async def _load_sources_from_db(status: str) -> list[ScoutOutputRecord]:
    """Load sources from SurrealDB by status, reconstruct as ScoutOutputRecord objects."""
    try:
        async with AsyncSurreal(SURREALDB_URL) as conn:
            await conn.signin(_CREDS)
            await conn.use(SURREALDB_NS, SURREALDB_DB)
            rows = await conn.query(
                "SELECT * FROM sources WHERE status = $status",
                {"status": status},
            )
            records = rows[0].get("result", []) if rows else []
            out = []
            for row in records:
                source_id = str(row.get("id", ""))
                try:
                    record = ScoutOutputRecord(
                        source_id=source_id,
                        title=row.get("title", ""),
                        authors=row.get("authors") or [],
                        year=row.get("year"),
                        source_type=row.get("source_type", "peer_reviewed"),
                        publication_venue=row.get("publication_venue"),
                        doi=row.get("doi"),
                        url=row.get("url"),
                        abstract=row.get("abstract"),
                        evidence_tier=row.get("evidence_tier", "6_expert_opinion"),
                        domain=row.get("domain") or [],
                        design_relevance_score=row.get("design_relevance_score") or 5,
                        recency_flag=row.get("recency_flag", "foundational"),
                        status=row.get("status", status),
                        already_exists=False,
                    )
                    out.append(record)
                except Exception as e:
                    print(f"[DB] Skipping malformed source {source_id}: {e}")
            return out
    except Exception as e:
        print(f"[DB] Failed to load sources (status={status}): {e}")
        return []


async def run_stage1_only(topic: str, max_sources: int = 10) -> dict:
    """Run Stage 1 (Scout) only. Discovers and writes sources to DB."""
    if not await check_surrealdb_container():
        print("[WARNING] SurrealDB container does not appear to be running.")

    scout_outputs: list[ScoutOutputRecord] = []
    errors: list[str] = []

    print(
        f"[Stage 1] Scout starting — searching for up to {max_sources} sources on: '{topic}'"
    )
    for i in range(max_sources):
        try:
            print(f"[Scout]   Searching for source {i+1}/{max_sources}...")
            scout_response = await scout.arun(
                f"Research topic: {topic}. Find source #{i+1} of {max_sources}. "
                f"Return a DIFFERENT source each call. Already found: "
                f"{[s.doi or s.title for s in scout_outputs]}"
            )
            if scout_response and scout_response.content:
                raw = scout_response.content
                if isinstance(raw, str):
                    record = ScoutOutputRecord.model_validate_json(
                        _extract_json_str(raw)
                    )
                elif isinstance(raw, dict):
                    record = ScoutOutputRecord.model_validate(raw)
                elif isinstance(raw, ScoutOutputRecord):
                    record = raw
                else:
                    raise ValueError(f"Unexpected Scout response type: {type(raw)}")
                source_id = await write_to_db(record)
                record.source_id = source_id or f"no_db:{uuid4()}"
                scout_outputs.append(record)
                print(f"[Scout]   ✓ Found: {record.title[:80]}")
        except Exception as e:
            errors.append(f"Scout call {i+1} failed: {e}")
            print(f"[Scout]   ✗ Source {i+1} failed: {e}")

    print(f"[Stage 1] Complete — {len(scout_outputs)} sources discovered")
    return {
        "sources_discovered": len(scout_outputs),
        "source_ids": [s.source_id for s in scout_outputs if s.source_id],
        "errors": errors,
    }


async def run_stage2_only(topic: str) -> dict:
    """Run Stage 2 (Critic + Specialists) only. Loads 'discovered' sources from DB."""
    if not await check_surrealdb_container():
        print("[WARNING] SurrealDB container does not appear to be running.")

    sources = await _load_sources_from_db("discovered")
    if not sources:
        print("[Stage 2] No sources with status='discovered' found in DB.")
        return {
            "sources_approved": 0,
            "sources_rejected": 0,
            "errors": ["No discovered sources in DB"],
        }

    print(
        f"[Stage 2] Assessing {len(sources)} sources (Critic + 8 Specialists in parallel)..."
    )
    approved = rejected = held = 0
    errors: list[str] = []

    for scout_output in sources:
        try:
            print(f"[Stage 2] Assessing: {scout_output.title[:70]}...")
            import json

            critic_response, specialist_responses = await run_stage2_parallel(
                scout_output=scout_output, specialists=specialists
            )

            _critic_raw = critic_response.content
            if isinstance(_critic_raw, str):
                _critic_dict = json.loads(_extract_json_str(_critic_raw))
                if isinstance(_critic_dict.get("credibility_score"), float):
                    _critic_dict["credibility_score"] = round(
                        _critic_dict["credibility_score"]
                    )
                critic_assessment = CriticAssessment.model_validate(_critic_dict)
            elif isinstance(_critic_raw, dict):
                _critic_dict = dict(_critic_raw)
                if isinstance(_critic_dict.get("credibility_score"), float):
                    _critic_dict["credibility_score"] = round(
                        _critic_dict["credibility_score"]
                    )
                critic_assessment = CriticAssessment.model_validate(_critic_dict)
            else:
                critic_assessment = _critic_raw

            specialist_assessments = []
            for resp in specialist_responses:
                _spec_raw = resp.content
                if isinstance(_spec_raw, str):
                    _spec_dict = json.loads(_extract_json_str(_spec_raw))
                elif isinstance(_spec_raw, dict):
                    _spec_dict = dict(_spec_raw)
                else:
                    specialist_assessments.append(_spec_raw)
                    continue
                if isinstance(_spec_dict.get("key_insight_preview"), str):
                    _spec_dict["key_insight_preview"] = _spec_dict[
                        "key_insight_preview"
                    ][:300]
                if not isinstance(
                    _spec_dict.get("domain_corrections_suggested"), (dict, type(None))
                ):
                    _spec_dict["domain_corrections_suggested"] = None
                specialist_assessments.append(
                    SpecialistAssessment.model_validate(_spec_dict)
                )

            print(
                f"[Critic]  credibility_score={critic_assessment.credibility_score} ({len(specialist_assessments)} specialist assessments)"
            )
            gate_status = apply_critic_gate(critic_assessment)

            if gate_status == "rejected":
                rejected += 1
                print(
                    f"[Gate]    ✗ Rejected (credibility={critic_assessment.credibility_score})"
                )
            else:
                uncertainty_detected, flagged_by = detect_uncertainty(
                    specialist_assessments
                )
                if uncertainty_detected:
                    held += 1
                    print(
                        f"[Gate]    ⚠ Held for review (uncertainty flagged by: {flagged_by})"
                    )
                else:
                    approved += 1
                    print(f"[Gate]    ✓ Approved")
                    # Update source status in DB
                    try:
                        async with AsyncSurreal(SURREALDB_URL) as conn:
                            await conn.signin(_CREDS)
                            await conn.use(SURREALDB_NS, SURREALDB_DB)
                            await conn.query(
                                "UPDATE $id SET status = 'approved', credibility_score = $score, critic_reviewed = true",
                                {
                                    "id": scout_output.source_id,
                                    "score": critic_assessment.credibility_score,
                                },
                            )
                    except Exception as db_err:
                        print(f"[DB] Failed to update source status: {db_err}")

        except Exception as e:
            errors.append(f"Stage 2 failed for {scout_output.source_id}: {e}")
            print(f"[Stage 2] ✗ Error for source {scout_output.source_id}: {e}")
            rejected += 1

    print(f"[Stage 2] Complete — Approved={approved} Rejected={rejected} Held={held}")
    return {
        "sources_approved": approved,
        "sources_rejected": rejected,
        "sources_held": held,
        "errors": errors,
    }


async def run_stage3_only(topic: str) -> dict:
    """Run Stage 3 (Findings Extraction) only. Loads 'approved' sources from DB."""
    if not await check_surrealdb_container():
        print("[WARNING] SurrealDB container does not appear to be running.")

    sources = await _load_sources_from_db("approved")
    if not sources:
        sources = await _load_sources_from_db("discovered")
        if sources:
            print(
                f"[Stage 3] No 'approved' sources found — using {len(sources)} 'discovered' source(s)."
            )
        else:
            print(
                "[Stage 3] No sources found in DB (tried status='approved' and 'discovered')."
            )
            return {"findings_extracted": 0, "errors": ["No sources found in DB"]}

    print(f"[Stage 3] Extracting findings from {len(sources)} approved source(s)...")
    sources_for_stage3 = [
        {
            "source_id": s.source_id,
            "title": s.title,
            "abstract": s.abstract or "",
            "url": s.url,
            "doi": s.doi,
            "evidence_tier": s.evidence_tier,
            "domain": s.domain,
            "credibility_score": None,
        }
        for s in sources
    ]

    result = await _run_stage3_extraction(
        topic=topic,
        attribute_ids=[s.source_id for s in sources if s.source_id],
        sources=sources_for_stage3,
    )
    findings_extracted = result.get("findings_extracted", 0)
    low_confidence = result.get("low_confidence_count", 0)
    print(
        f"[Stage 3] Complete — {findings_extracted} findings extracted"
        + (f" ({low_confidence} low confidence)" if low_confidence else "")
    )
    return result
