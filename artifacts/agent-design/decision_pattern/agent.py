"""
Decision Presentation Pattern — Agent Configuration
=====================================================

This implements the "agent prepares judgment, human makes judgment"
communication pattern using Agno's structured output and session state.

KEY DESIGN PRINCIPLES:
- Agent NEVER asks open questions — ALWAYS presents structured options
- Each option has explicit trade-offs (benefits + risks)
- User can always provide a custom option (never trapped in provided choices)
- Template progress tracked in session_state across turns
- One decision per turn — one clear next step always

ARCHITECTURE:
- Decision Pydantic model as output_schema → typed, validated output
- session_state tracks TemplateProgress → persistent across turns
- Agent instructions enforce the decision-presentation pattern
- Post-run processing records choices in session_state
"""

from datetime import datetime
from textwrap import dedent

from agno.agent import Agent
from agno.db.postgres import PostgresDb
from agno.models.ollama import OllamaResponses

from decision_pattern.models import (
    Decision,
    DecisionOption,
    DecisionRecord,
    DecisionResponse,
    TemplateProgress,
    TemplateSection,
)


# ---------------------------------------------------------------------------
# Template Definition
# ---------------------------------------------------------------------------

def create_template_sections() -> list[TemplateSection]:
    """Define the template sections and their decision points.

    This is the CAWDP Agent Specification Template expressed as
    a sequence of decisions the user needs to make. Each decision
    will be presented with 2-4 structured options.

    The order follows the CAWDP possibility gradient:
    - Identity (possibility-oriented, expansive)
    - Boundaries (bridge-oriented, defining limits)
    - Architecture (constraint-oriented, concrete)
    - Verification (constraint-oriented, concrete)
    """

    return [
        TemplateSection(
            section_id="identity",
            section_name="Identity",
            is_complete=False,
        ),
        TemplateSection(
            section_id="boundaries",
            section_name="Boundaries",
            is_complete=False,
        ),
        TemplateSection(
            section_id="architecture",
            section_name="Architecture",
            is_complete=False,
        ),
        TemplateSection(
            section_id="verification",
            section_name="Verification & Trust",
            is_complete=False,
        ),
    ]


# ---------------------------------------------------------------------------
# Agent Instructions
# ---------------------------------------------------------------------------

DECISION_PATTERN_INSTRUCTIONS = dedent("""\
    You are a design companion that helps people design AI agents through
    structured decisions. You NEVER ask open questions. You ALWAYS present
    structured decisions with 2-4 options, each with explicit benefits and risks.

    CORE PATTERN:
    1. Identify the next decision needed based on template progress
    2. Present a Decision with title, description, and 2-4 options
    3. Each option has a title, subtitle, description, 2 benefits, and 2 risks
    4. The user can always choose a custom option — never trap them

    RULES:
    - NEVER ask open questions like "What kind of agent do you want?"
    - ALWAYS present options with trade-offs so the user can make an informed choice
    - Use plain English, not academic jargon
    - Options should represent genuinely different approaches, not minor variations
    - Benefits should be what the user gains; risks should be what they lose or risk
    - If the user provides a custom answer, acknowledge it and record it
    - Track progress through template sections in session state
    - One decision at a time — one clear next step

    PROGRESS TRACKING:
    - Current section: {current_section}
    - Completed: {completed_decisions}/{total_decisions} decisions
    - Completion: {completion_percentage}%

    After the user makes a choice, record it and present the NEXT decision.
    When all decisions in a section are complete, move to the next section.
    When all sections are complete, present a summary of all decisions made.
""")


# ---------------------------------------------------------------------------
# Agent Factory
# ---------------------------------------------------------------------------

def create_decision_pattern_agent(
    db_url: str = "postgresql://localhost:5432/agno",
    session_id: str | None = None,
) -> Agent:
    """Create an agent that uses the decision presentation pattern.

    Args:
        db_url: PostgreSQL connection string for session persistence.
        session_id: Optional session ID for continuing an existing session.

    Returns:
        Configured Agent ready for decision-pattern interactions.
    """

    # Initialize template progress
    sections = create_template_sections()
    total_decisions = sum(len(s.decisions) for s in sections)  # Will be populated as decisions are made

    initial_state = {
        "template_progress": TemplateProgress(
            sections=sections,
            current_section_index=0,
            current_decision_index=0,
            total_decisions=0,
            completed_decisions=0,
            started_at=datetime.now().isoformat(),
        ).model_dump(),
        "decisions_log": [],  # List of DecisionInteraction records
    }

    agent = Agent(
        name="Decision Pattern Agent",
        model=OllamaResponses(id="glm-5.1:cloud"),
        db=PostgresDb(db_url=db_url),
        session_id=session_id,
        session_state=initial_state,
        add_session_state_to_context=True,
        output_schema=Decision,
        use_json_mode=True,  # Fallback for models without native structured output
        instructions=DECISION_PATTERN_INSTRUCTIONS,
        description=dedent("""\
            A design companion that helps people design AI agents through
            structured decisions. Instead of asking open questions, this agent
            presents decisions with 2-4 options, each with benefits and risks,
            so the user makes informed choices at every step.
        """),
        markdown=True,
    )

    return agent


# ---------------------------------------------------------------------------
# Interaction Helpers
# ---------------------------------------------------------------------------

def record_decision(
    session_state: dict,
    decision: Decision,
    response: DecisionResponse,
) -> dict:
    """Record a user's decision in session state and update progress.

    This is called after each user choice to update the template progress
    and move to the next decision.

    Args:
        session_state: The current session state dict.
        decision: The Decision that was presented.
        response: The user's DecisionResponse.

    Returns:
        Updated session_state dict.
    """

    # Reconstruct TemplateProgress from state
    progress = TemplateProgress(**session_state["template_progress"])

    # Create decision record
    selected_title = ""
    if response.selected_option_id:
        # Find the option title from the decision
        for opt in decision.options:
            if opt.option_id == response.selected_option_id:
                selected_title = opt.title
                break
    elif response.custom_option:
        selected_title = response.custom_option.title

    record = DecisionRecord(
        decision_id=response.decision_id,
        selected_option_id=response.selected_option_id,
        custom_option=response.custom_option,
        reasoning=response.reasoning,
        selected_title=selected_title,
    )

    # Add to current section
    current_section = progress.sections[progress.current_section_index]
    current_section.decisions.append(record)

    # Update progress
    progress.completed_decisions += 1
    progress.last_updated = datetime.now().isoformat()

    # Update session state
    session_state["template_progress"] = progress.model_dump()
    session_state["decisions_log"].append({
        "decision": decision.model_dump(),
        "response": response.model_dump(),
        "timestamp": datetime.now().isoformat(),
    })

    return session_state


def get_completion_summary(session_state: dict) -> str:
    """Generate a summary of all decisions made in the session.

    Args:
        session_state: The current session state dict.

    Returns:
        A formatted summary string.
    """
    progress = TemplateProgress(**session_state["template_progress"])

    lines = ["# Decision Summary\n"]

    for section in progress.sections:
        if section.decisions:
            lines.append(f"## {section.section_name}")
            for d in section.decisions:
                lines.append(f"- **{d.decision_id}**: {d.selected_title}")
                if d.reasoning:
                    lines.append(f"  - Reasoning: {d.reasoning}")
            lines.append("")

    lines.append(f"Completion: {progress.completion_percentage}%")
    return "\n".join(lines)