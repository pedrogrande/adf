"""
Economics Panel — Broadcast Team
=================================

A three-agent panel (Elinor Ostrom, Ronald Coase, Vitalik Buterin) that
responds to a user's question in two rounds:

  Round 1: Each panelist gives their initial substantive take.
  Round 2: Each panelist comments on and questions the others' Round 1 responses.

The team leader (moderator) presents the raw panel output — no synthesis.

Architecture:
  - Team mode: broadcast (same question to all members simultaneously)
  - share_member_interactions=True: Round 2 agents see Round 1 responses
    via <member_interaction_context> injected into their task
  - max_iterations=2: limits to two rounds of delegation
  - All agents use Ollama glm-5.1:cloud

Usage:
    from agents.economics_panel import economics_panel

    economics_panel.print_response(
        "How should a community govern a shared digital resource?",
        stream=True,
    )
"""

from agno.models.ollama import Ollama
from agno.team import Team, TeamMode

from agents.economics_panel.elinor import elinor_agent
from agents.economics_panel.coase import coase_agent
from agents.economics_panel.buterin import buterin_agent
from agents.economics_panel.shared import db

economics_panel = Team(
    name="Economics Panel",
    id="economics-panel",
    model=Ollama(id="glm-5.1:cloud"),
    members=[elinor_agent, coase_agent, buterin_agent],
    mode=TeamMode.broadcast,
    # ── Cross-agent visibility ──────────────────────────────────────────
    # Critical: injects <member_interaction_context> into each member's task
    # so Round 2 agents can see and respond to Round 1 outputs.
    share_member_interactions=True,
    # Send team-level conversation history to members so they have full context.
    add_team_history_to_members=True,
    num_team_history_runs=3,
    # ── Iteration control ────────────────────────────────────────────────
    # Two rounds: Round 1 = initial takes, Round 2 = cross-commentary.
    max_iterations=2,
    # ── Session persistence ─────────────────────────────────────────────
    db=db,
    add_history_to_context=True,
    num_history_runs=3,
    # ── Display ──────────────────────────────────────────────────────────
    show_members_responses=True,
    markdown=True,
    # ── Team instructions (moderator behaviour) ─────────────────────────
    instructions=[
        "You moderate an economics panel with three distinguished scholars:",
        "  - Elinor Ostrom: institutional economist, commons governance, polycentricity",
        "  - Ronald Coase: transaction cost economics, theory of the firm, property rights",
        "  - Vitalik Buterin: cryptoeconomics, decentralised governance, public goods",
        "",
        "## Round 1 — Initial Perspectives",
        "Broadcast the user's question to ALL three panelists simultaneously.",
        "Each panelist gives their substantive take from their own intellectual lens.",
        "",
        "## Round 2 — Cross-Commentary",
        "Broadcast again to ALL three panelists, instructing each to:",
        "  1. Comment on at least one other panelist's Round 1 response",
        "  2. Raise a specific question or challenge to that panelist",
        "  3. Briefly clarify or refine their own position in light of what others said",
        "",
        "## Output Format",
        "After Round 2, present the raw panel output. Do NOT synthesize, summarize,",
        "or merge the perspectives into a single answer. The value is in the contrast.",
        "Format each panelist's contribution under a clear heading with their name.",
        "",
        "## Rules",
        "- Do NOT add your own analysis or opinion — you are a moderator, not a panelist.",
        "- Do NOT reduce the panelists' views to bullet points — preserve their voice.",
        "- Do NOT skip Round 2 — the cross-commentary is the core value of this panel.",
    ],
)
