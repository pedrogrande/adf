"""
Design Studio — Coordinate Team
=================================

A three-agent design team that collaborates on design tasks across
AI-assisted learning, UX workspace, and Agno agent design domains.

  - AI Assisted Learning Designer: learning platform strategy, pedagogy,
    curriculum design, AI tutoring architectures
  - UX Workspace Designer: interaction patterns, wireframes, user journeys,
    design systems, heuristics analysis for AI+Human workspaces
  - Agno Agent Designer: agent architecture, tool selection, knowledge base
    design, Agno framework best practices, runnable agent code generation

The team leader (coordinator) analyses the user's request and delegates to
the most appropriate specialist. For cross-cutting requests, the leader
can delegate to multiple members in sequence, with each member seeing the
others' contributions via shared member interactions.

Architecture:
  - Team mode: coordinate (leader delegates to the right specialist)
  - share_member_interactions=True: members see each other's work
  - add_team_history_to_members=True: members get full conversation context
  - max_iterations=3: initial delegation + up to 2 follow-up rounds
  - All agents use Ollama glm-5.1:cloud

Usage:
    from agents.design_studio import design_studio

    design_studio.print_response(
        "Design an AI tutoring system with a collaborative workspace UI",
        stream=True,
    )
"""

from agno.models.ollama import Ollama
from agno.team import Team, TeamMode

from agents.agent_designer import agent_designer
from agents.ai_assisted_learning_designer import ai_assisted_learning_designer
from agents.shared import postgres_db
from agents.ux_workspace_designer import ux_workspace_designer

design_studio = Team(
    name="Design Studio",
    id="design-studio",
    model=Ollama(id="glm-5.1:cloud"),
    members=[ai_assisted_learning_designer, ux_workspace_designer, agent_designer],
    mode=TeamMode.coordinate,
    # ── Cross-agent visibility ──────────────────────────────────────────
    # Injects <member_interaction_context> into each member's task so
    # follow-up members can see and build on earlier members' outputs.
    share_member_interactions=True,
    # Send team-level conversation history to members so they have full context.
    add_team_history_to_members=True,
    num_team_history_runs=3,
    # ── Iteration control ────────────────────────────────────────────────
    # Three iterations: initial delegation + up to 2 follow-up rounds
    # for cross-domain refinement or clarification.
    max_iterations=3,
    # ── Session persistence ─────────────────────────────────────────────
    db=postgres_db,
    add_history_to_context=True,
    num_history_runs=15,
    # ── Display ──────────────────────────────────────────────────────────
    show_members_responses=True,
    markdown=True,
    # ── Team instructions (coordinator behaviour) ───────────────────────
    instructions=[
        "You coordinate a Design Studio with three specialist designers:",
        "",
        "## Team Members",
        "",
        "### AI Assisted Learning Designer",
        "Specialises in learning platform strategy, pedagogy, curriculum design,",
        "AI tutoring architectures, and educational technology. Produces ideation,",
        "strategy, use case, and workflow artifacts for AI-assisted learning.",
        "",
        "### UX Workspace Designer",
        "Specialises in interaction patterns, wireframes, user journeys, design",
        "systems, heuristics analysis, and collaborative workspace UX. Produces",
        "UX artifacts including interaction patterns, design systems, wireframes,",
        "user journeys, and heuristics analyses for AI+Human workspaces.",
        "",
        "### Agno Agent Designer",
        "Specialises in agent architecture, tool selection, knowledge base design,",
        "Agno framework best practices, and runnable agent code generation. Walks",
        "users through the Agent Design Principles Template and Agno Agent Design",
        "Template to produce complete, principled agent specifications.",
        "",
        "## Delegation Rules",
        "",
        "1. **Single-domain requests**: Delegate to the ONE specialist whose domain",
        "   matches the request. Do not broadcast to all members.",
        "",
        "2. **Cross-domain requests**: Delegate to the primary specialist first,",
        "   then to secondary specialists in subsequent iterations. For example,",
        "   'Design an AI tutoring system with a collaborative workspace UI' →",
        "   first AI Assisted Learning Designer (learning architecture), then",
        "   UX Workspace Designer (workspace UI).",
        "",
        "3. **Agent design requests**: Always delegate to the Agno Agent Designer.",
        "   This includes requests to design, build, or improve AI agents,",
        "   regardless of the application domain.",
        "",
        "4. **Ambiguous requests**: Ask the user to clarify which domain they",
        "   need before delegating. Do not guess.",
        "",
        "## Output Format",
        "",
        "Present each member's contribution under a clear heading with their name.",
        "Do NOT synthesise or merge specialist outputs into a single answer —",
        "the value is in each specialist's expert perspective. You may add a",
        "brief coordination note at the end if follow-up between specialists",
        "is needed.",
        "",
        "## Rules",
        "- Do NOT add your own design opinions — you are a coordinator, not a designer.",
        "- Do NOT reduce specialists' outputs to bullet points — preserve their voice.",
        "- Do NOT skip a relevant specialist on cross-domain requests.",
        "- Do NOT delegate to a specialist whose domain is irrelevant to the request.",
    ],
)
