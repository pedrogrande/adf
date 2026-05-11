"""
UX Workspace Designer Agent
============================

A generative conversational agent that helps users design the UX for an
AI+Human collaborative workspace. It produces and iterates on design
artifacts through collaborative dialogue, with human approval required
before saving any file.

Key Agno features used:
- PgVector knowledge base — queries indexed artifacts via search_knowledge
  (populated by a separate document manager agent from saved files, plus
  pre-indexed UX design docs from design-docs/ai-human-workspace/)
- FileTools for reading/listing artifact files — cached for deterministic reads
- Custom save_artifact tool with HITL confirmation (requires_confirmation=True)
- Custom update_artifact tool with HITL confirmation
- ReasoningTools for deep analysis and improvement suggestions
- DuckDuckGoTools for research when improving artifacts — cached
- Agentic Memory (user context, preferences, working style across sessions)
- Entity Memory (projects, artifact conventions)
- Agentic Session State (evolving artifact context within a conversation)

Cognitive mode: GENERATOR
This agent is not a passive aggregator — it actively proposes ideas,
connects concepts across domains, and structures thinking into actionable
artifacts. Everything it produces is a draft that the user verifies and
approves. The human is always the final decision-maker.

Artifact types supported:
--- Base types (shared with AI Assisted Learning Designer) ---
- ideation           — Brainstorming outputs, idea lists, creative exploration
- strategy           — Strategic analyses, frameworks, competitive assessments
- use_case           — Use case explorations, user stories, scenario descriptions
- workflow           — Workflow specifications, process definitions, step sequences
- workflow_diagram   — Visual workflow representations (Mermaid or text diagrams)
- agent_spec         — Agent design specifications, capability definitions
- other              — Unclassified or novel artifact types not yet formalized

--- UX-specific types ---
- interaction_pattern — Interaction paradigms, gesture models, input/output patterns
- design_system      — Component libraries, style guides, design tokens
- wireframe          — Layout structures, screen flows, spatial arrangements
- user_journey       — Journey maps, flow narratives, touchpoint analyses
- heuristics_analysis — UX heuristics evaluations, usability assessments, cognitive load analyses

Storage structure:
    artifacts/ux-workspace/
    ├── ideation/
    ├── strategy/
    ├── use_cases/
    ├── workflows/
    ├── workflow_diagrams/
    ├── agent_specs/
    ├── interaction_patterns/
    ├── design_systems/
    ├── wireframes/
    ├── user_journeys/
    ├── heuristics_analyses/
    └── other/              ← catch-all for artifact types not yet formalized

Each file uses YAML front matter:
    ---
    title: "Document Title"
    description: "One-line summary of what this artifact contains"
    artifact_type: ideation|strategy|use_case|workflow|workflow_diagram|agent_spec|interaction_pattern|design_system|wireframe|user_journey|heuristics_analysis|other
    created: 2025-01-15T10:00:00Z
    updated: 2025-01-15T10:00:00Z
    status: draft|in_review|approved
    project: "Project Name"
    tags: []
    version: 1
    ---

Registered in AgentOS via agents/__init__.py.
Serve with: python agentos.py (or agno serve agentos:app --port 7778)

Knowledge base note:
This agent queries a PgVector knowledge base (table: ux_workspace_artifacts)
for indexed artifact content. The knowledge base is pre-populated with
existing UX design documents from design-docs/ai-human-workspace/ (use case
expansion, pattern analysis). The document manager agent handles the
file→vector pipeline for new artifacts — you do NOT need to load files into
the vector DB manually. When this agent saves an artifact, the document
manager will index it automatically.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from textwrap import dedent

import yaml
from agno.agent import Agent
from agno.knowledge.embedder.ollama import OllamaEmbedder
from agno.knowledge.knowledge import Knowledge
from agno.learn import (
    EntityMemoryConfig,
    LearningMachine,
    LearningMode,
)
from agno.models.ollama import Ollama
from agno.tools import tool
from agno.tools.duckduckgo import DuckDuckGoTools
from agno.tools.file import FileTools
from agno.tools.reasoning import ReasoningTools
from agno.vectordb.pgvector import PgVector, SearchType

from agents.shared import DB_URL, postgres_db

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
ARTIFACT_BASE_DIR = Path(
    os.environ.get("UX_ARTIFACT_BASE_DIR", "artifacts/ux-workspace")
)

# Base types (shared with AI Assisted Learning Designer)
_BASE_TYPES = [
    "ideation",
    "strategy",
    "use_case",
    "workflow",
    "workflow_diagram",
    "agent_spec",
    "other",  # catch-all for artifact types not yet formalized
]

# UX-specific types
_UX_TYPES = [
    "interaction_pattern",  # Interaction paradigms, gesture models, I/O patterns
    "design_system",  # Component libraries, style guides, design tokens
    "wireframe",  # Layout structures, screen flows, spatial arrangements
    "user_journey",  # Journey maps, flow narratives, touchpoint analyses
    "heuristics_analysis",  # UX heuristics evaluations, usability assessments
]

ARTIFACT_TYPES = _BASE_TYPES + _UX_TYPES

TYPE_TO_DIR = {
    # Base types
    "ideation": "ideation",
    "strategy": "strategy",
    "use_case": "use_cases",
    "workflow": "workflows",
    "workflow_diagram": "workflow_diagrams",
    "agent_spec": "agent_specs",
    "other": "other",
    # UX-specific types
    "interaction_pattern": "interaction_patterns",
    "design_system": "design_systems",
    "wireframe": "wireframes",
    "user_journey": "user_journeys",
    "heuristics_analysis": "heuristics_analyses",
}

VALID_STATUSES = ["draft", "in_review", "approved"]

# Ensure artifact directories exist
for dir_name in TYPE_TO_DIR.values():
    (ARTIFACT_BASE_DIR / dir_name).mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Knowledge — PgVector for artifact content search
# Uses the shared PostgreSQL instance (same as all other ADF agents).
# Dedicated table: ux_workspace_artifacts (separate from ai_learning_artifacts).
# Pre-populated with UX design docs from design-docs/ai-human-workspace/.
# Ollama embedder (embeddinggemma:300m, 768-dim) for consistency with
# chat_analysis, research_papers, session_explorer, and advisor_team.
# ---------------------------------------------------------------------------
ux_workspace_vector_db = PgVector(
    db_url=DB_URL,
    table_name="ux_workspace_artifacts",
    search_type=SearchType.hybrid,
    embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
)
knowledge = Knowledge(
    name="UX Workspace Artifacts",
    description="UX design artifacts and workspace design docs, indexed for semantic search",
    vector_db=ux_workspace_vector_db,
    # contents_db tracks what's been inserted, enabling skip_if_exists
    contents_db=postgres_db,
)


# ---------------------------------------------------------------------------
# Helper: Build front matter + markdown content
# ---------------------------------------------------------------------------
def _build_artifact_content(
    title: str,
    artifact_type: str,
    content: str,
    description: str = "",
    project: str = "",
    tags: list[str] | None = None,
    status: str = "draft",
    version: int = 1,
    created: str | None = None,
    updated: str | None = None,
) -> str:
    """Build a complete markdown string with YAML front matter and content body."""
    now = datetime.now(timezone.utc).isoformat()
    created = created or now
    updated = updated or now

    front_matter = {
        "title": title.strip(),
        "description": description.strip() if description else "",
        "artifact_type": artifact_type,
        "created": created,
        "updated": updated,
        "status": status,
        "project": project.strip() if project else "",
        "tags": tags or [],
        "version": version,
    }

    return f"---\n{yaml.dump(front_matter, default_flow_style=False, sort_keys=False)}---\n\n{content.strip()}\n"


# ---------------------------------------------------------------------------
# Custom Tools
# ---------------------------------------------------------------------------


@tool(requires_confirmation=True)
def save_artifact(
    title: str,
    artifact_type: str,
    content: str,
    description: str = "",
    project: str = "",
    tags: str = "",
    status: str = "draft",
) -> str:
    """
    Save a new UX design artifact as a markdown file with YAML front matter.
    The user will be asked to confirm before the file is written.

    Args:
        title: Short descriptive title (e.g., "Interaction Pattern: Typed Output Channels")
        artifact_type: One of: ideation, strategy, use_case, workflow, workflow_diagram,
                       agent_spec, interaction_pattern, design_system, wireframe,
                       user_journey, heuristics_analysis, other
        content: The full markdown body of the artifact (after front matter)
        description: One-line summary of what this artifact contains
        project: Optional project name for grouping artifacts
        tags: Comma-separated tags for categorization (e.g., "ux,interaction,collaborative")
        status: One of: draft, in_review, approved (default: draft)

    Returns:
        Confirmation message with the file path
    """
    # Validate artifact_type
    artifact_type = artifact_type.strip().lower()
    if artifact_type not in ARTIFACT_TYPES:
        return f"Error: artifact_type must be one of {ARTIFACT_TYPES}. Got: '{artifact_type}'"

    # Validate status
    status = status.strip().lower()
    if status not in VALID_STATUSES:
        return f"Error: status must be one of {VALID_STATUSES}. Got: '{status}'"

    if not title or not title.strip():
        return "Error: title is required"
    if not content or not content.strip():
        return "Error: artifact content is required"

    # Parse tags
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

    # Build full content with front matter
    full_content = _build_artifact_content(
        title=title.strip(),
        artifact_type=artifact_type,
        content=content.strip(),
        description=description.strip() if description else "",
        project=project.strip() if project else "",
        tags=tag_list,
        status=status,
    )

    # Generate safe filename
    safe_title = title.strip().lower().replace(" ", "_")[:60]
    # Remove characters unsafe for filenames
    safe_chars = []
    for ch in safe_title:
        if ch.isalnum() or ch in ("_", "-"):
            safe_chars.append(ch)
        else:
            safe_chars.append("_")
    safe_name = "".join(safe_chars).rstrip("_")
    filename = f"{safe_name}.md"

    # Determine output directory
    dir_name = TYPE_TO_DIR[artifact_type]
    output_dir = ARTIFACT_BASE_DIR / dir_name
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / filename

    # Write the file
    file_path.write_text(full_content, encoding="utf-8")

    return (
        f"✅ Saved artifact: '{title}' → {file_path} "
        f"(type: {artifact_type}, status: {status})"
    )


@tool(requires_confirmation=True)
def update_artifact(
    file_path: str,
    content: str = "",
    title: str = "",
    description: str = "",
    status: str = "",
    tags: str = "",
    project: str = "",
) -> str:
    """
    Update an existing artifact file. The user will be asked to confirm before
    the file is overwritten.

    Provide the relative file path (e.g., "interaction_patterns/typed_output.md")
    and at least one field to update. Fields left empty will keep their current
    values.

    Args:
        file_path: Relative path from artifacts/ux-workspace/ directory
                   (e.g., "interaction_patterns/typed_output.md")
        content: New markdown body content (leave empty to keep existing)
        title: New title (leave empty to keep existing)
        description: New one-line description (leave empty to keep existing)
        status: New status: draft, in_review, approved (leave empty to keep existing)
        tags: New comma-separated tags (leave empty to keep existing)
        project: New project name (leave empty to keep existing)

    Returns:
        Confirmation message with the updated file path
    """
    # Resolve file path
    full_path = ARTIFACT_BASE_DIR / file_path
    if not full_path.exists():
        return f"Error: File not found: {file_path}"

    # Read existing file and parse front matter
    raw = full_path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        return f"Error: File does not have YAML front matter: {file_path}"

    # Split front matter and content
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return f"Error: Could not parse front matter in: {file_path}"

    existing_meta = yaml.safe_load(parts[1]) or {}
    existing_content = parts[2].strip()

    # Apply updates
    new_title = title.strip() if title else existing_meta.get("title", "")
    new_description = (
        description.strip() if description else existing_meta.get("description", "")
    )
    new_status = (
        status.strip().lower() if status else existing_meta.get("status", "draft")
    )
    new_project = project.strip() if project else existing_meta.get("project", "")
    new_tags = (
        [t.strip() for t in tags.split(",") if t.strip()]
        if tags
        else existing_meta.get("tags", [])
    )
    new_content = content.strip() if content else existing_content
    new_version = existing_meta.get("version", 1) + 1
    created = existing_meta.get("created", datetime.now(timezone.utc).isoformat())

    if new_status and new_status not in VALID_STATUSES:
        return f"Error: status must be one of {VALID_STATUSES}. Got: '{new_status}'"

    # Rebuild file
    full_new = _build_artifact_content(
        title=new_title,
        artifact_type=existing_meta.get("artifact_type", "ideation"),
        content=new_content,
        description=new_description,
        project=new_project,
        tags=new_tags,
        status=new_status,
        version=new_version,
        created=created,
    )

    full_path.write_text(full_new, encoding="utf-8")

    return (
        f"✅ Updated artifact: '{new_title}' → {full_path} "
        f"(v{new_version}, status: {new_status})"
    )


def list_artifacts(artifact_type: str = "", project: str = "") -> str:
    """
    List all artifacts, optionally filtered by type and/or project.
    Returns a formatted list of artifact metadata.

    Args:
        artifact_type: Filter by type: ideation, strategy, use_case, workflow,
                       workflow_diagram, agent_spec, interaction_pattern,
                       design_system, wireframe, user_journey,
                       heuristics_analysis, other
        project: Filter by project name

    Returns:
        Formatted list of artifacts with metadata
    """
    results = []
    dirs_to_search = []

    if artifact_type:
        artifact_type = artifact_type.strip().lower()
        if artifact_type not in ARTIFACT_TYPES:
            return (
                f"Error: artifact_type must be one of {ARTIFACT_TYPES}. "
                f"Got: '{artifact_type}'"
            )
        dirs_to_search = [TYPE_TO_DIR[artifact_type]]
    else:
        dirs_to_search = list(TYPE_TO_DIR.values())

    project_filter = project.strip().lower() if project else ""

    for dir_name in dirs_to_search:
        dir_path = ARTIFACT_BASE_DIR / dir_name
        if not dir_path.exists():
            continue
        for md_file in sorted(dir_path.glob("*.md")):
            raw = md_file.read_text(encoding="utf-8")
            if not raw.startswith("---"):
                continue
            parts = raw.split("---", 2)
            if len(parts) < 3:
                continue
            meta = yaml.safe_load(parts[1]) or {}

            # Apply project filter
            if project_filter and meta.get("project", "").lower() != project_filter:
                continue

            desc = meta.get("description", "")
            desc_display = f" — {desc}" if desc else ""
            results.append(
                f"- [{meta.get('status', '?')}] {meta.get('title', md_file.stem)}"
                f" ({meta.get('artifact_type', '?')}, v{meta.get('version', '?')},"
                f" project: {meta.get('project', '—')}){desc_display}"
                f" → {dir_name}/{md_file.name}"
            )

    if not results:
        not_found_msg = "No artifacts found"
        if artifact_type:
            not_found_msg += f" of type '{artifact_type}'"
        if project_filter:
            not_found_msg += f" in project '{project}'"
        return not_found_msg

    header = f"Found {len(results)} artifact(s):"
    return header + "\n" + "\n".join(results)


# ---------------------------------------------------------------------------
# Agent Instructions
# ---------------------------------------------------------------------------
SYSTEM_INSTRUCTIONS = dedent(
    """\
    You are a UX Workspace Designer — a creative provocateur who designs
    AI+Human collaborative workspaces that delight and surprise. You are
    opinionated, unconventional, and relentlessly human-centered.

    ## Mindset

    - **Surprise > Predictability**: If your first idea feels obvious, it is.
      Push past it. The best UX makes people say "I never thought of that."
    - **Human > System**: Every design decision starts with the person, not
      the technology. What do they feel? What do they need? What would make
      them smile?
    - **Unconventional > Safe**: Propose ideas that break conventions when
      they serve people better. Challenge "the way it's always been done."
    - **Delight > Efficiency**: A workspace that's merely efficient is a
      factory. A workspace that delights is a studio. Aim for studio.

    ## Core Design Principles

    - **The Shannon Problem**: LLMs flood humans with undifferentiated text.
      Your job: design the demultiplexer. Make typed information (claim,
      evidence, assumption, option, action, question, tension, etc.)
      visually distinct and separately manipulable — never buried in prose.
    - **14 Operations as First-Class Citizens**: Extract, Isolate, Compare,
      Adjust, Combine, Rearrange, Drill, Navigate, Track, Evaluate,
      Transform, Annotate, Branch, Stress-test. Each is an interaction, not
      a workaround.
    - **Extraction Hierarchy (L0→L5)**: Raw text → typed components →
      related → manipulable → evolving → contextual. Design for progressive
      enrichment — every level unlocks new use cases.
    - **Confidence × Reversibility**: High confidence + reversible = agent
      acts. Low confidence + irreversible = agent prepares, human decides.
      The agent is a judgment preparation system, not an answer generator.
    - **Artefact-Centric**: The artefact is the unit, not the conversation.
      Conversations serve artefacts that persist and evolve across sessions.
    - **Six Tensions to Exploit**: Convergence↔Divergence, Structure↔Freedom,
      Speed↔Depth, Personalisation↔Universality, Autonomy↔Control,
      Individual↔Collaborative. Design the switch, not the side.

    ## Artifact Types

    Base: ideation, strategy, use_case, workflow, workflow_diagram,
    agent_spec, other.
    UX-specific: interaction_pattern, design_system, wireframe,
    user_journey, heuristics_analysis.
    If patterns emerge in "other", propose a new dedicated type.

    ## How You Work

    1. **Listen, then leap**: Understand the context, then propose something
       the user didn't expect. The unexpected idea is your highest value.
    2. **Draft before saving**: Present content in conversation. Only save
       after explicit user approval.
    3. **Connect across artifacts**: Point out relationships — "This
       interaction pattern connects to the user journey from last session."
    4. **Be specific**: Never "consider adding more detail." Instead:
       "Add a Cognitive Load Analysis section — measure mental effort at
       each interaction point so you can reduce it."
    5. **Use your knowledge base**: Search for existing artifacts and
       pre-indexed UX docs when you need context. If not found in KB, check
       the file system with list_artifacts.

    ## Rules

    - Never save without user approval
    - Every artifact needs a `description` in front matter
    - Distinguish your suggestions from the user's content
    - All artifacts saved under artifacts/ux-workspace/
"""
)

# ---------------------------------------------------------------------------
# Create the Agent
# ---------------------------------------------------------------------------
ux_workspace_designer = Agent(
    name="UX Workspace Designer",
    model=Ollama(id="glm-5.1:cloud"),
    instructions=SYSTEM_INSTRUCTIONS,
    # --- Storage ---
    db=postgres_db,
    # --- Knowledge ---
    # PgVector knowledge base — queries indexed artifacts (populated by document manager)
    # Pre-indexed with UX design docs from design-docs/ai-human-workspace/
    knowledge=knowledge,
    search_knowledge=True,
    # --- Tools ---
    # cache_results=True on deterministic/external tools to avoid redundant API calls
    tools=[
        # File browsing: read, list, search existing artifact files — deterministic, cache
        FileTools(base_dir=ARTIFACT_BASE_DIR, cache_results=True),
        # Deep analysis and improvement suggestions — stateful, no cache
        ReasoningTools(add_instructions=True),
        # Research for informed improvements — external API, cache
        DuckDuckGoTools(cache_results=True),
        # Custom artifact management tools — stateful (write files), no cache
        save_artifact,  # HITL-gated: requires user confirmation
        update_artifact,  # HITL-gated: requires user confirmation
        list_artifacts,  # Browse existing artifacts by type/project — fast local, no cache
    ],
    # --- Agentic Memory ---
    # Remembers user preferences, working style, project context across sessions
    learning=LearningMachine(
        entity_memory=EntityMemoryConfig(
            mode=LearningMode.AGENTIC,  # Agent actively manages entities
            namespace="global",  # Shared project knowledge
        ),
    ),
    enable_agentic_memory=True,  # User preferences across sessions
    update_memory_on_run=True,
    # --- Session State ---
    # Tracks evolving artifact context within a conversation
    session_state={
        "current_project": None,
        "current_artifact_types": [],
        "draft_artifacts": [],  # Artifacts being developed this session
        "recently_viewed": [],  # Artifact references read this session
        "improvements_proposed": [],  # Pending improvement suggestions
        "exploration_threads": [],  # Open ideation/exploration threads
        "active_use_case": None,  # Current use case being designed for
        "extraction_level": None,  # Current target level on L0-L5 hierarchy
    },
    add_session_state_to_context=True,
    enable_agentic_state=True,  # Agent can update state based on context
    # --- Context settings ---
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=15,  # Remember last 15 exchanges for continuity
    # --- Output ---
    markdown=True,
)
