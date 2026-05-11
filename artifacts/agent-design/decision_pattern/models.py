"""
Decision Presentation Pattern — Pydantic Models
================================================

Type collision resolution at the interaction layer.
Decisions are typed objects, not prose walls.

The agent PREPARES structured options with trade-offs.
The human MAKES the decision.
"""

from typing import Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Core Decision Models
# ---------------------------------------------------------------------------

class DecisionOption(BaseModel):
    """A single option within a decision.

    Each option presents a clear choice with explicit trade-offs
    (benefits and risks), so the user can make informed decisions
    without needing to ask follow-up questions.
    """

    option_id: str = Field(
        ...,
        description="Short identifier for this option (e.g., 'explore', 'advise', 'stay_in_lane')",
    )
    title: str = Field(
        ...,
        description="Short, plain-English name for this option (2-5 words)",
    )
    subtitle: str = Field(
        ...,
        description="One-line clarification of what this option means",
    )
    description: str = Field(
        ...,
        description="1-2 sentence explanation of this option and when it's appropriate",
    )
    benefits: list[str] = Field(
        ...,
        min_length=2,
        max_length=2,
        description="Exactly 2 key benefits of this option",
    )
    risks: list[str] = Field(
        ...,
        min_length=2,
        max_length=2,
        description="Exactly 2 risks or downsides of this option",
    )


class Decision(BaseModel):
    """A structured decision presented to the user.

    This is the core communication unit. Instead of asking open questions,
    the agent presents a decision with a title, context, and 2-4 options
    with explicit trade-offs. The user chooses — the agent prepares,
    the human decides.

    This IS type collision resolution at the interaction layer:
    - Title + context → narrative mode (why this decision matters)
    - Options with trade-offs → boundary/evaluation mode (comparing choices)
    - allows_custom → exploratory mode (user can go beyond provided options)
    """

    decision_id: str = Field(
        ...,
        description="Unique identifier for this decision (e.g., 'identity_stance', 'harm_assessment')",
    )
    title: str = Field(
        ...,
        description="Short, plain-English title for this decision (e.g., 'What IS this agent?')",
    )
    description: str = Field(
        ...,
        description="2-3 sentences explaining why this decision matters and what it determines",
    )
    options: list[DecisionOption] = Field(
        ...,
        min_length=2,
        max_length=4,
        description="2-4 options for the user to choose from, each with benefits and risks",
    )
    allows_custom: bool = Field(
        default=True,
        description="Whether the user can provide their own option instead of choosing from the list",
    )
    custom_prompt: str = Field(
        default="Or describe your own approach:",
        description="Prompt to show if allows_custom is True",
    )
    section: str = Field(
        ...,
        description="Which section of the template this decision belongs to (e.g., 'Identity', 'Boundaries')",
    )


# ---------------------------------------------------------------------------
# Response Models (what the user's choice looks like after processing)
# ---------------------------------------------------------------------------

class CustomOption(BaseModel):
    """A custom option provided by the user instead of a pre-defined choice."""

    title: str = Field(..., description="Short name for the custom option")
    description: str = Field(..., description="What this custom option means")


class DecisionResponse(BaseModel):
    """The user's response to a decision.

    Records what the user chose and why, enabling decision archaeology.
    """

    decision_id: str = Field(..., description="The ID of the decision that was answered")
    selected_option_id: Optional[str] = Field(
        None,
        description="The option_id of the chosen option (null if custom)",
    )
    custom_option: Optional[CustomOption] = Field(
        None,
        description="Custom option if user chose to write their own",
    )
    reasoning: Optional[str] = Field(
        None,
        description="Why the user chose this option (optional, for decision archaeology)",
    )


# ---------------------------------------------------------------------------
# Template Progress Tracking
# ---------------------------------------------------------------------------

class DecisionRecord(BaseModel):
    """A completed decision with the user's choice recorded."""

    decision_id: str
    selected_option_id: Optional[str] = None
    custom_option: Optional[CustomOption] = None
    reasoning: Optional[str] = None
    selected_title: str = Field(..., description="Human-readable title of what was chosen")


class TemplateSection(BaseModel):
    """Progress tracking for one section of the template."""

    section_id: str
    section_name: str
    decisions: list[DecisionRecord] = Field(default_factory=list)
    is_complete: bool = False


class TemplateProgress(BaseModel):
    """Tracks overall progress through the template.

    Stored in session_state so the agent knows what's been decided
    and what decision to present next.
    """

    sections: list[TemplateSection] = Field(default_factory=list)
    current_section_index: int = 0
    current_decision_index: int = 0
    total_decisions: int = 0
    completed_decisions: int = 0
    started_at: Optional[str] = None
    last_updated: Optional[str] = None

    @property
    def completion_percentage(self) -> float:
        if self.total_decisions == 0:
            return 0.0
        return round((self.completed_decisions / self.total_decisions) * 100, 1)

    @property
    def current_section(self) -> Optional[str]:
        if self.current_section_index < len(self.sections):
            return self.sections[self.current_section_index].section_name
        return None


# ---------------------------------------------------------------------------
# Convenience: Full Decision Interaction (for rendering)
# ---------------------------------------------------------------------------

class DecisionInteraction(BaseModel):
    """Complete interaction record: the decision presented + the user's response.

    This is the unit of decision archaeology — each DecisionInteraction
    records what was presented, what was chosen, and why.
    """

    decision: Decision
    response: DecisionResponse
    timestamp: Optional[str] = None