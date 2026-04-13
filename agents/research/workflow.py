"""
Research Pipeline Workflow
==========================
Orchestrates the full ADHD research pipeline:

  Scout  →  Critic  →  Specialist  →  Connector  →  [Translator ‖ Adversary]

Each agent writes to SurrealDB via MCPTools (surrealmcp Docker image).
State passes between steps through agent JSON outputs AND the shared DB —
agents query DB state rather than relying on prior agent output for full fidelity.

Input (JSON string or dict):
  {
      "topic": "ADHD working memory interventions",
      "attribute_ids": ["attributes:working_memory_deficit", "attributes:task_initiation_paralysis"],
      "max_sources": 10
  }

Output (JSON string):
  {
      "topic": ...,
      "sources_discovered": N,
      "findings_extracted": N,
      "synthesis_runs_created": N,
      "implications_generated": N,
      "runs_challenged": N,
      "status": "complete"
  }
"""

import asyncio
import json

from agno.workflow.workflow import Workflow
from agno.workflow.types import WorkflowExecutionInput

from agents.research.scout import scout_agent
from agents.research.critic import critic_agent
from agents.research.specialist import run_stage3_parallel
from agents.research.connector import connector_agent
from agents.research.translator import translator_agent
from agents.research.adversary import adversary_agent
from agents.research.shared import surreal_session_db


def _parse(output: str | None, key: str, default: int = 0) -> int:
    """Safely extract an integer field from an agent's JSON output."""
    if not output:
        return default
    try:
        return json.loads(output).get(key, default)
    except (json.JSONDecodeError, AttributeError):
        return default


async def research_pipeline_execution(
    workflow: Workflow, execution_input: WorkflowExecutionInput
) -> str:
    """
    Execute the full research pipeline for a given topic.

    Each step passes a focused prompt to its agent. Agents query SurrealDB
    directly for their inputs so they always see the latest DB state.
    """
    raw = execution_input.input
    data = json.loads(raw) if isinstance(raw, str) else raw

    topic: str = data["topic"]
    attribute_ids: list[str] = data.get("attribute_ids", [])
    max_sources: int = data.get("max_sources", 10)

    attr_list = ", ".join(attribute_ids) if attribute_ids else "all relevant attributes"
    print(f"\n[Research Pipeline] Starting. Topic: {topic!r}")

    # -------------------------------------------------------------------------
    # Step 1 — Scout: discover and record sources
    # -------------------------------------------------------------------------
    print("[Step 1] Scout: discovering sources...")
    scout_resp = await scout_agent.arun(
        f"Research topic: {topic}\n"
        f"Max sources: {max_sources}\n"
        f"Target attributes: {attr_list}\n"
        f"Focus on high-quality peer-reviewed and clinical研究 published 2015 or later."
    )
    sources_discovered = _parse(scout_resp.content, "sources_discovered")
    print(f"  → {sources_discovered} sources discovered")

    # -------------------------------------------------------------------------
    # Step 2 — Critic: review quality of discovered sources
    # -------------------------------------------------------------------------
    print("[Step 2] Critic: reviewing source quality...")
    critic_resp = await critic_agent.arun(
        f"Review all pending sources for topic: {topic}\n"
        f"Approve credible sources (status → retrieved), reject weak ones."
    )
    sources_approved = _parse(critic_resp.content, "approved")
    sources_rejected = _parse(critic_resp.content, "rejected")
    print(f"  → {sources_approved} approved, {sources_rejected} rejected")

    if sources_approved == 0:
        print("  [!] No sources approved. Ending pipeline early.")
        return json.dumps(
            {
                "topic": topic,
                "sources_discovered": sources_discovered,
                "sources_approved": 0,
                "findings_extracted": 0,
                "synthesis_runs_created": 0,
                "implications_generated": 0,
                "runs_challenged": 0,
                "status": "early_exit_no_approved_sources",
            },
            indent=2,
        )

    # -------------------------------------------------------------------------
    # Step 3 — Specialist: extract findings from approved sources in parallel
    # -------------------------------------------------------------------------
    print("[Step 3] Specialist: extracting findings across 8 domains...")
    specialist_result = await run_stage3_parallel(
        topic=topic, attribute_ids=attribute_ids
    )
    findings_extracted = specialist_result.get("findings_extracted", 0)
    print(
        f"  → {findings_extracted} findings extracted from {specialist_result.get('sources_processed', 0)} sources"
    )

    if findings_extracted == 0:
        print("  [!] No findings extracted. Ending pipeline early.")
        return json.dumps(
            {
                "topic": topic,
                "sources_discovered": sources_discovered,
                "sources_approved": sources_approved,
                "findings_extracted": 0,
                "synthesis_runs_created": 0,
                "implications_generated": 0,
                "runs_challenged": 0,
                "status": "early_exit_no_findings",
            },
            indent=2,
        )

    # -------------------------------------------------------------------------
    # Step 4 — Critic reviews the extracted findings
    # -------------------------------------------------------------------------
    print("[Step 4] Critic: reviewing extracted findings...")
    critic_findings_resp = await critic_agent.arun(
        f"Review all pending findings (status = 'draft', critic_reviewed = false) "
        f"extracted from sources about: {topic}\n"
        f"Assess strength_of_evidence and novelty_score for each."
    )
    findings_reviewed = _parse(critic_findings_resp.content, "findings_reviewed")
    print(f"  → {findings_reviewed} findings reviewed")

    # -------------------------------------------------------------------------
    # Step 5 — Connector: synthesise per attribute
    # -------------------------------------------------------------------------
    print("[Step 5] Connector: synthesising findings per attribute...")
    connector_resp = await connector_agent.arun(
        f"Synthesise approved findings for attributes: {attr_list}\n"
        f"Topic context: {topic}"
    )
    synthesis_runs_created = _parse(connector_resp.content, "synthesis_runs_created")
    print(f"  → {synthesis_runs_created} synthesis runs created")

    # -------------------------------------------------------------------------
    # Step 6 — Translator + Adversary run in parallel
    # -------------------------------------------------------------------------
    print("[Step 6] Translator + Adversary running in parallel...")

    translator_task = asyncio.create_task(
        translator_agent.arun(
            f"Generate design implications for all approved findings without design_implication "
            f"from topic: {topic}"
        )
    )
    adversary_task = asyncio.create_task(
        adversary_agent.arun("Challenge all synthesis runs not yet adversary-reviewed.")
    )

    translator_resp, adversary_resp = await asyncio.gather(
        translator_task, adversary_task
    )

    implications_generated = _parse(translator_resp.content, "implications_generated")
    runs_challenged = _parse(adversary_resp.content, "runs_challenged")
    print(f"  → {implications_generated} design implications generated")
    print(f"  → {runs_challenged} synthesis runs challenged")

    print("[Research Pipeline] Complete.")

    return json.dumps(
        {
            "topic": topic,
            "sources_discovered": sources_discovered,
            "sources_approved": sources_approved,
            "sources_rejected": sources_rejected,
            "findings_extracted": findings_extracted,
            "findings_reviewed": findings_reviewed,
            "synthesis_runs_created": synthesis_runs_created,
            "implications_generated": implications_generated,
            "runs_challenged": runs_challenged,
            "status": "complete",
        },
        indent=2,
    )


# ---------------------------------------------------------------------------
# Workflow registration
# ---------------------------------------------------------------------------

research_pipeline_workflow = Workflow(
    name="ADHD Research Pipeline",
    id="adhd-research-pipeline",
    description=(
        "Full research pipeline: Scout → Critic → Specialist → Connector → "
        "Translator + Adversary. Writes to SurrealDB via surrealmcp. "
        'Input: {"topic": "...", "attribute_ids": [...], "max_sources": 10}'
    ),
    steps=research_pipeline_execution,
    db=surreal_session_db,
)
