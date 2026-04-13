"""
Pydantic models for the Librarian ingestion pipeline.

Copied verbatim from librarian-team-design.md "Output Schemas" section.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class AIInvolvementLevel(int, Enum):
    """Maps directly to Future's Edge AI Involvement Disclosure Policy.
    Higher number = more human contribution."""

    ai_curated = 1  # AI generated; human provided brief and curated output
    ai_collaborated = 2  # Genuine human-AI co-creation; both contributed substantially
    ai_assisted = 3  # Human-led; AI enhanced, refined, or extended human work
    ai_verified = 4  # Human-authored; AI used only for verification after completion
    human_authored = 5  # No AI involvement at any stage


class AuthorType(str, Enum):
    """Attribution tier. Work-product types map to AIInvolvementLevel."""

    # Work product — aligns with AI Involvement Disclosure Policy levels
    human = "human"  # Level 5: no AI involvement
    ai_verified = "ai_verified"  # Level 4: AI checked human-authored work
    ai_assisted = "ai_assisted"  # Level 3: AI enhanced human-led work
    ai_collaborated = "ai_collaborated"  # Level 2: genuine human-AI co-creation
    ai_curated = "ai_curated"  # Level 1: AI generated, human directed and curated
    # Below policy scale
    agent_autonomous = "agent_autonomous"  # Fully agent-generated; no human in current run; may be reviewed post-hoc
    # External imports
    external = (
        "external"  # Imported from outside; original authorship tracked separately
    )


class EpistemicStatus(str, Enum):
    exploratory = "exploratory"  # raw thinking, AI chat history, brainstorm dumps — do not treat as settled fact
    draft = "draft"  # structured but incomplete; may have gaps or unresolved questions
    working = "working"  # substantially complete, under active refinement; may change
    established = "established"  # stable and validated; reviewed; can be relied upon for decisions
    reference = "reference"  # canonical/authoritative; published external material or final approved work product


class LifecycleState(str, Enum):
    draft = "draft"
    in_progress = "in_progress"
    active = "active"
    under_review = "under_review"
    archived = "archived"
    superseded = "superseded"
    evergreen = "evergreen"  # external reference material that does not expire


class ContentType(str, Enum):
    design_doc = "design_doc"
    implementation_plan = "implementation_plan"
    test_plan = "test_plan"
    test_report = "test_report"
    research_summary = "research_summary"
    opportunity_card = "opportunity_card"
    strategy_doc = "strategy_doc"
    meeting_notes = "meeting_notes"
    personal_notes = "personal_notes"
    ideas_log = "ideas_log"
    decision_log = "decision_log"
    agent_output = "agent_output"
    chat_history = "chat_history"
    retrospective = "retrospective"
    external_article = "external_article"
    academic_paper = "academic_paper"
    industry_report = "industry_report"
    template = "template"
    reference_doc = "reference_doc"
    schema_doc = "schema_doc"
    readme = "readme"


class DocumentRecord(BaseModel):
    doc_id: str = Field(..., description="Unique identifier (UUID)")
    title: str = Field(..., description="Document title, inferred or explicit")
    file_path: str = Field(..., description="Absolute path to source file")
    author_type: AuthorType
    epistemic_status: EpistemicStatus
    content_type: ContentType
    lifecycle_state: LifecycleState
    tags: list[str] = Field(default_factory=list)
    description: Optional[str] = Field(
        None, description="Brief description of document contents"
    )
    # work-product fields
    author: Optional[str] = Field(
        None, description="Author name; defaults to 'user' for human work product"
    )
    # AI involvement disclosure (Future's Edge policy — for all work product; None for external)
    ai_involvement_level: Optional[AIInvolvementLevel] = Field(
        None, description="1–5 per AI Involvement Disclosure Policy"
    )
    ai_involvement_description: Optional[str] = Field(
        None, description="Brief disclosure statement per policy format"
    )
    ai_session_log: Optional[str] = Field(
        None, description="URL or file path to published session log"
    )
    ai_involvement_score: Optional[str] = Field(
        None, description="Tool-provided score e.g. '60% human / 40% AI'"
    )
    # external fields
    source_url: Optional[str] = Field(
        None, description="Source URL; 'unknown' for pre-existing imports without URL"
    )
    retrieval_date: Optional[datetime] = Field(
        None, description="When the document was retrieved/imported"
    )
    discovery_context: Optional[str] = Field(
        None, description="Why/how this document was found"
    )
    # agent_autonomous fields (no human in current run)
    agent_id: Optional[str] = Field(None, description="ID of the producing agent")
    model: Optional[str] = Field(
        None, description="Model used to generate this document"
    )
    run_id: Optional[str] = Field(
        None, description="Session/run ID of the producing agent"
    )
    reviewed_by: Optional[str] = Field(None, description="'human', agent-id, or None")
    review_outcome: Optional[str] = Field(
        None, description="approved | rejected | pending | not_reviewed"
    )
    # lifecycle
    created_at: datetime
    last_indexed_at: datetime
    last_reviewed_at: Optional[datetime] = None
    freshness_policy: Optional[str] = Field(
        None,
        description="permanent | review_after_30_days | review_after_90_days | review_after_1_year",
    )
    superseded_by: Optional[str] = Field(
        None, description="doc_id of the superseding document"
    )
    supersedes: Optional[str] = Field(
        None, description="doc_id of the document this replaces"
    )
    related_to: list[str] = Field(
        default_factory=list, description="doc_ids of related documents"
    )
    vector_indexed: bool = Field(default=False)
    frontmatter_present: bool = Field(
        default=False, description="Whether the source file had YAML frontmatter"
    )


class IngestionResult(BaseModel):
    doc_id: str
    file_path: str
    author_type: AuthorType
    ai_involvement_level: Optional[AIInvolvementLevel] = None
    epistemic_status: EpistemicStatus
    content_type: ContentType
    lifecycle_state: LifecycleState
    tags: list[str]
    source_url: Optional[str]
    discovery_context: Optional[str]
    vector_indexed: bool
    frontmatter_present: bool
    frontmatter_fields_inferred: list[str] = Field(
        default_factory=list,
        description="Fields not in frontmatter; inferred from path or content",
    )
    ingestion_notes: str = Field(
        ..., description="Summary of what was detected and recorded"
    )


class CurationRecommendation(BaseModel):
    doc_id: str
    current_state: LifecycleState
    recommended_state: LifecycleState
    current_epistemic_status: EpistemicStatus
    recommended_epistemic_status: Optional[EpistemicStatus] = None
    rationale: str = Field(
        ..., description="Why this lifecycle or epistemic change is recommended"
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Curator's confidence in recommendation"
    )
    superseded_by: Optional[str] = Field(
        None, description="doc_id if recommending supersession"
    )
    requires_human_approval: bool = Field(default=True)


class RetrievalResult(BaseModel):
    query: str
    results: list[dict] = Field(
        ...,
        description="List of matched document records with relevance, epistemic_status, author_type, and ai_involvement_level",
    )
    related_doc_ids: list[str] = Field(
        default_factory=list, description="Additional related documents surfaced"
    )
    epistemic_warnings: list[str] = Field(
        default_factory=list,
        description="Warnings where high-relevance results carry exploratory or draft epistemic status",
    )
    retrieval_notes: str = Field(
        ..., description="Any caveats, partial matches, or staleness warnings"
    )
