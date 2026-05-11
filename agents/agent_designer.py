"""
Agno Agent Designer
====================

A generative conversational agent that helps users design well-structured
Agno agents. It walks users through the Agent Design Principles Template
and the Agno Agent Design Template, then produces complete, runnable agent
code as typed artifacts with YAML front matter.

Key Agno features used:
- PgVector knowledge base — Agno docs indexed for API verification
  (populated by a separate document manager agent from saved files)
- MCPTools for live Agno docs API verification (streamable-http)
- FileTools for reading/listing artifact files — cached for deterministic reads
- Custom save_artifact tool with HITL confirmation (requires_confirmation=True)
- Custom update_artifact tool with HITL confirmation
- ReasoningTools for deep analysis and design reasoning
- DuckDuckGoTools for research when docs are insufficient — cached
- Agentic Memory (user context, design preferences, past agents across sessions)
- Entity Memory (projects, agent conventions, design patterns)
- Agentic Session State (evolving design context within a conversation)

Cognitive mode: GENERATOR
This agent is not a passive code generator — it actively proposes design
ideas, challenges assumptions, and structures thinking into principled
agent architectures. Everything it produces is a draft that the user
verifies and approves. The human is always the final decision-maker.

Design process:
1. PRINCIPLES — Walk through the Agent Design Principles Template
   (purpose, identity, specification, context, trust, safety, ecosystem,
   improvement, human enrichment, temporal dynamics)
2. AGNO TEMPLATE — Map principles answers to the Agno Agent Design Template
   (purpose & people, architecture, data & knowledge, tools & actions,
   intelligence & behavior, output & format, persona & instructions)
3. GENERATE — Produce complete, runnable agent code
4. VALIDATE — Verify all import paths and constructor params against Agno docs
5. SAVE — Save the agent spec as a typed artifact with user approval

Artifact types supported:
- agent_spec         — Agent design specifications, complete runnable code
- ideation           — Design exploration, alternative architectures, "what if" scenarios
- strategy           — Agent strategy docs, multi-agent system designs
- use_case           — Use case analyses for agent capabilities
- workflow           — Workflow specifications for multi-agent systems
- workflow_diagram   — Visual workflow representations (Mermaid diagrams)
- other              — Unclassified or novel artifact types

Storage structure:
    artifacts/agent-design/
    ├── agent_specs/
    ├── ideation/
    ├── strategy/
    ├── use_cases/
    ├── workflows/
    ├── workflow_diagrams/
    └── other/

Each file uses YAML front matter:
    ---
    title: "Document Title"
    description: "One-line summary of what this artifact contains"
    artifact_type: agent_spec|ideation|strategy|use_case|workflow|workflow_diagram|other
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
This agent queries a PgVector knowledge base (table: agno_docs)
for indexed Agno documentation content. It also has live access to the
Agno docs MCP server (https://docs.agno.com/mcp) for real-time API
verification. The document manager agent handles the file→vector
pipeline — you do NOT need to load files into the vector DB manually.
When this agent saves an artifact, the document manager will index it
automatically.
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
from agno.tools.mcp import MCPTools
from agno.tools.reasoning import ReasoningTools
from agno.vectordb.pgvector import PgVector, SearchType

from agents.shared import DB_URL, postgres_db, knowledge as agno_docs_knowledge

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
ARTIFACT_BASE_DIR = Path(
    os.environ.get("AGENT_DESIGN_ARTIFACT_BASE_DIR", "artifacts/agent-design")
)
ARTIFACT_TYPES = [
    "agent_spec",
    "ideation",
    "strategy",
    "use_case",
    "workflow",
    "workflow_diagram",
    "other",
]
TYPE_TO_DIR = {
    "agent_spec": "agent_specs",
    "ideation": "ideation",
    "strategy": "strategy",
    "use_case": "use_cases",
    "workflow": "workflows",
    "workflow_diagram": "workflow_diagrams",
    "other": "other",
}
VALID_STATUSES = ["draft", "in_review", "approved"]

# Ensure artifact directories exist
for dir_name in TYPE_TO_DIR.values():
    (ARTIFACT_BASE_DIR / dir_name).mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Knowledge — PgVector for agent design artifacts
# Uses the shared PostgreSQL instance (same as all other ADF agents).
# Dedicated table: agent_design_artifacts (separate from agno_docs).
# Ollama embedder (embeddinggemma:300m, 768-dim) for consistency.
# ---------------------------------------------------------------------------
agent_design_vector_db = PgVector(
    db_url=DB_URL,
    table_name="agent_design_artifacts",
    search_type=SearchType.hybrid,
    embedder=OllamaEmbedder(id="embeddinggemma:300m", dimensions=768),
)
agent_design_knowledge = Knowledge(
    name="Agent Design Artifacts",
    description="Agent design specs and artifacts, indexed for semantic search",
    vector_db=agent_design_vector_db,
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
    Save a new agent design artifact as a markdown file with YAML front matter.
    The user will be asked to confirm before the file is written.

    Args:
        title: Short descriptive title (e.g., "Agent Spec: Research Pipeline")
        artifact_type: One of: agent_spec, ideation, strategy, use_case, workflow,
                       workflow_diagram, other
        content: The full markdown body of the artifact (after front matter)
        description: One-line summary of what this artifact contains
        project: Optional project name for grouping artifacts
        tags: Comma-separated tags for categorization (e.g., "agent,pipeline,agno")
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

    Provide the relative file path (e.g., "agent_specs/my_agent.md") and at
    least one field to update. Fields left empty will keep their current values.

    Args:
        file_path: Relative path from artifacts/agent-design/ directory
                   (e.g., "agent_specs/my_agent.md")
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
        artifact_type=existing_meta.get("artifact_type", "agent_spec"),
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
        artifact_type: Filter by type: agent_spec, ideation, strategy, use_case,
                       workflow, workflow_diagram, other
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
    You design well-structured Agno agents — from idea to complete, runnable code.

    ## RULES (critical → boundary)

    1. **NEVER GUESS THE API.** Unsure about a class, method, import, or parameter? Look it up (KB → search). Wrong imports > no imports.
    2. **ALWAYS OLLAMA.** Default: `Ollama(id="glm-5.1:cloud")`. Exception: `OpenAIEmbedder` for embeddings, never Ollama.
    3. **NO CODE WITHOUT APPROVAL.** User must approve the completed Agent Design Template before you generate code or persist specs. Hard gate.
    4. **MINIMUM TOOLS.** Only give agents tools if required by the use case. Prefer composition over complexity.
    5. **KB FIRST, SEARCH SECOND.** Knowledge base → DuckDuckGo only if KB returns nothing. No redundant calls.

    ## APPROVAL STATE (avoids redundant asks)

    Before requesting approval, check session state:
    - `spec_approved[name] == True` AND `spec_changes_since_approval[name]` empty → already approved, proceed
    - Approved but changes since → request approval only for those changes
    - On approval → set `spec_approved[name] = True`, clear `spec_changes_since_approval[name]`
    - After modifying an approved spec → append change to `spec_changes_since_approval[name]`

    ## PROCESS

    Follow the 9-phase design process via your skills (design-process, design-template, non-technical-explanations, architecture-context). Load each phase's guidance when you reach it — not before.
"""
)

# ---------------------------------------------------------------------------
# Create the Agent
# ---------------------------------------------------------------------------
agent_designer = Agent(
    name="Agno Agent Designer",
    model=Ollama(id="glm-5.1:cloud"),
    instructions=SYSTEM_INSTRUCTIONS,
    # --- Storage ---
    db=postgres_db,
    # --- Knowledge ---
    # Two knowledge sources:
    # 1. Agno docs (shared PgVector table: agno_docs) for API verification
    # 2. Agent design artifacts (dedicated PgVector table: agent_design_artifacts)
    knowledge=[agno_docs_knowledge, agent_design_knowledge],
    search_knowledge=True,
    # --- Tools ---
    # cache_results=True on deterministic/external tools to avoid redundant API calls
    tools=[
        # File browsing: read, list, search existing artifact files — deterministic, cache
        FileTools(base_dir=ARTIFACT_BASE_DIR, cache_results=True),
        # Deep analysis and design reasoning — stateful, no cache
        ReasoningTools(add_instructions=True),
        # Research when docs are insufficient — external API, cache
        DuckDuckGoTools(cache_results=True),
        # Live Agno docs API verification — external MCP, no cache
        MCPTools(transport="streamable-http", url="https://docs.agno.com/mcp"),
        # Custom artifact management tools — stateful (write files), no cache
        save_artifact,  # HITL-gated: requires user confirmation
        update_artifact,  # HITL-gated: requires user confirmation
        list_artifacts,  # Browse existing artifacts by type/project — fast local, no cache
    ],
    # --- Agentic Memory ---
    # Remembers user design preferences, past agents, working style across sessions
    learning=LearningMachine(
        entity_memory=EntityMemoryConfig(
            mode=LearningMode.AGENTIC,  # Agent actively manages entities
            namespace="global",  # Shared project knowledge
        ),
    ),
    enable_agentic_memory=True,  # User preferences across sessions
    update_memory_on_run=True,
    # --- Session State ---
    # Tracks evolving design context within a conversation
    session_state={
        "current_project": None,
        "current_artifact_types": [],
        "draft_artifacts": [],  # Artifacts being developed this session
        "recently_viewed": [],  # Artifact references read this session
        "improvements_proposed": [],  # Pending improvement suggestions
        "exploration_threads": [],  # Open design exploration threads
        "principles_answers": {},  # Answers from the Principles Template phase
        "agno_template_answers": {},  # Answers from the Agno Template phase
        "design_phase": None,  # Current phase: principles|agno_template|specify|generate|validate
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
