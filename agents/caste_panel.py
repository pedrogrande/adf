"""
Caste Panel Workflow
====================

Two-pass caste agent panel with integrative synthesis + evaluation layer.

Input: {"problem_id": "p01", "problem_text": "..."}

Architecture:
  Control:   single general-purpose agent fires immediately as a background task
  Pass 1:    5 caste agents run in parallel (blind, no control)
  Pass 2:    5 caste agents re-run with 300-char peer summaries injected
  Synthesis: integrative agent receives all Pass 2 outputs
  Evaluation (sequential, after both arms complete):
    - blind_evaluator: scores Output A vs Output B (A/B randomly assigned)
    - diagnostician:   analyses caste behaviour (sees all labels)

All outputs are stored in TypeDB under db_name="poc1_outputs".
"""

import asyncio
import json
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.workflow.workflow import Workflow
from agno.workflow.types import WorkflowExecutionInput

from agents.shared import db
from tools.typedb_tools import TypeDBTools, POC1_SCHEMA

# ---------------------------------------------------------------------------
# Skill loading
# ---------------------------------------------------------------------------

_SKILLS_DIR = Path(__file__).parent.parent / "poc1" / "skills"


def _load_skill(name: str) -> str:
    return (_SKILLS_DIR / f"skill.{name}.md").read_text()


# ---------------------------------------------------------------------------
# TypeDB handle — called directly by the orchestrator, not via LLM tool use
# ---------------------------------------------------------------------------

_typedb = TypeDBTools(db_name="poc1_outputs", schema=POC1_SCHEMA)

# ---------------------------------------------------------------------------
# Agents
#
# No db= passed — TypeDB is the persistence layer for this workflow.
# Module-level instances are safe here because we don't pass session state
# and each arun() call creates an isolated inference context.
# ---------------------------------------------------------------------------

_model = Claude(id="claude-sonnet-4-5")

_control_agent = Agent(
    name="Control Agent",
    model=_model,
    instructions=(
        "You are a thoughtful, balanced analyst. "
        "Respond to the problem with your best analysis and recommendation."
    ),
)

_critical_agent = Agent(
    name="Critical Agent",
    model=_model,
    instructions=_load_skill("critical"),
)

_creative_agent = Agent(
    name="Creative Agent",
    model=_model,
    instructions=_load_skill("creative"),
)

_factual_agent = Agent(
    name="Factual Agent",
    model=_model,
    instructions=_load_skill("factual"),
)

_empathic_agent = Agent(
    name="Empathic Agent",
    model=_model,
    instructions=_load_skill("empathic"),
)

_procedural_agent = Agent(
    name="Procedural Agent",
    model=_model,
    instructions=_load_skill("procedural"),
)

_integrative_agent = Agent(
    name="Integrative Agent",
    model=_model,
    instructions=_load_skill("integrative"),
)

_blind_evaluator_agent = Agent(
    name="Blind Evaluator Agent",
    model=_model,
    instructions=_load_skill("blind_evaluator"),
)

_diagnostician_agent = Agent(
    name="Diagnostician Agent",
    model=_model,
    instructions=_load_skill("diagnostician"),
)

# Ordered list used for pass 1/2 iteration and peer context assembly
_CASTE_AGENTS = [
    ("critical", _critical_agent),
    ("creative", _creative_agent),
    ("factual", _factual_agent),
    ("empathic", _empathic_agent),
    ("procedural", _procedural_agent),
]


# ---------------------------------------------------------------------------
# Orchestration function
# ---------------------------------------------------------------------------


async def caste_panel_execution(
    workflow: Workflow, execution_input: WorkflowExecutionInput
) -> str:
    """
    Two-pass caste panel orchestrator with evaluation layer.

    Accepts input as a JSON string or dict with keys:
      - problem_id  (str)  e.g. "p01"
      - problem_text (str) the full problem statement
    """
    raw = execution_input.input
    if isinstance(raw, str):
        data = json.loads(raw)
    else:
        data = raw  # type: ignore[assignment]

    problem_id: str = data["problem_id"]
    problem_text: str = data["problem_text"]
    run_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    _typedb.store_problem_run(run_id, problem_id, problem_text, timestamp)
    print(f"\n[{problem_id}] Starting. run_id={run_id}")

    # -----------------------------------------------------------------------
    # Control arm — fire immediately as a background task so it runs
    # concurrently with the entire caste pipeline
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Control arm: firing background task...")
    control_task = asyncio.create_task(_control_agent.arun(problem_text))

    # -----------------------------------------------------------------------
    # Pass 1 — blind parallel execution (5 caste agents only)
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Pass 1: parallel caste execution...")

    pass1_coros = [agent.arun(problem_text) for _, agent in _CASTE_AGENTS]
    pass1_responses = await asyncio.gather(*pass1_coros)
    caste_pass1 = list(zip([name for name, _ in _CASTE_AGENTS], pass1_responses))

    for name, resp in caste_pass1:
        _typedb.store_agent_output(run_id, name, "caste", 1, resp.content or "")

    # -----------------------------------------------------------------------
    # Build peer context — 300-char cap per agent to avoid context bloat
    # -----------------------------------------------------------------------
    peer_context = "\n\n".join(
        f"[{name.upper()}]: {(resp.content or '')[:300]}..."
        for name, resp in caste_pass1
    )
    pass2_message = (
        f"{problem_text}\n\n---\nPeer analysis summaries for context:\n{peer_context}"
    )

    # -----------------------------------------------------------------------
    # Pass 2 — caste agents re-run with peer context injected
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Pass 2: parallel execution with peer context...")

    pass2_coros = [agent.arun(pass2_message) for _, agent in _CASTE_AGENTS]
    pass2_responses = await asyncio.gather(*pass2_coros)
    caste_pass2 = list(zip([name for name, _ in _CASTE_AGENTS], pass2_responses))

    for name, resp in caste_pass2:
        _typedb.store_agent_output(run_id, name, "caste", 2, resp.content or "")

    # -----------------------------------------------------------------------
    # Synthesis — integrative agent receives full Pass 2 outputs
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Synthesis...")

    synthesis_parts = [f"PROBLEM:\n{problem_text}\n\n---\nSPECIALIST OUTPUTS (Pass 2):"]
    for name, resp in caste_pass2:
        synthesis_parts.append(f"[{name.upper()} AGENT]:\n{resp.content or ''}")
    synthesis_message = "\n\n".join(synthesis_parts)

    synthesis_resp = await _integrative_agent.arun(synthesis_message)
    _typedb.store_agent_output(
        run_id, "integrative", "integrative", 0, synthesis_resp.content or ""
    )

    # -----------------------------------------------------------------------
    # Collect control arm result (almost certainly complete by now)
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Awaiting control arm...")
    control_resp = await control_task
    _typedb.store_agent_output(
        run_id, "control", "control", 0, control_resp.content or ""
    )

    # -----------------------------------------------------------------------
    # Blind evaluation — A/B randomly assigned, no provenance given
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Blind evaluation...")

    control_text = control_resp.content or ""
    synthesis_text = synthesis_resp.content or ""

    # Randomise which slot is A vs B — the reveal key is stored in the result JSON
    if random.random() < 0.5:
        output_a, output_b = control_text, synthesis_text
        arm_assignment = {"A": "control", "B": "synthesis"}
    else:
        output_a, output_b = synthesis_text, control_text
        arm_assignment = {"A": "synthesis", "B": "control"}

    blind_eval_message = (
        f"PROBLEM:\n{problem_text}\n\n"
        f"OUTPUT A:\n{output_a}\n\n"
        f"OUTPUT B:\n{output_b}"
    )
    blind_eval_resp = await _blind_evaluator_agent.arun(blind_eval_message)
    _typedb.store_agent_output(
        run_id, "blind_evaluator", "blind_evaluator", 0, blind_eval_resp.content or ""
    )

    # -----------------------------------------------------------------------
    # Diagnostician — sees all caste outputs with labels, no control arm
    # -----------------------------------------------------------------------
    print(f"[{problem_id}] Caste diagnostics...")

    diag_parts = [f"PROBLEM:\n{problem_text}\n\n---\nCASTE OUTPUTS:"]
    for name, resp in caste_pass1:
        diag_parts.append(f"[{name.upper()} — PASS 1]:\n{resp.content or ''}")
    for name, resp in caste_pass2:
        diag_parts.append(f"[{name.upper()} — PASS 2]:\n{resp.content or ''}")
    diag_parts.append(f"[INTEGRATIVE SYNTHESIS]:\n{synthesis_text}")
    diag_message = "\n\n".join(diag_parts)

    diag_resp = await _diagnostician_agent.arun(diag_message)
    _typedb.store_agent_output(
        run_id, "diagnostician", "diagnostician", 0, diag_resp.content or ""
    )

    print(f"[{problem_id}] Complete.")

    return json.dumps(
        {
            "run_id": run_id,
            "problem_id": problem_id,
            "arm_assignment": arm_assignment,
            "control": control_text,
            "synthesis": synthesis_text,
            "blind_evaluation": blind_eval_resp.content or "",
            "diagnostic": diag_resp.content or "",
        },
        indent=2,
    )


# ---------------------------------------------------------------------------
# Workflow registration
# ---------------------------------------------------------------------------

caste_panel_workflow = Workflow(
    name="Agent Panel",
    id="caste-panel",
    description=(
        "Two-pass caste agent panel with integrative synthesis. "
        'Input: {"problem_id": "p01", "problem_text": "..."}'
    ),
    steps=caste_panel_execution,
    db=db,
)
