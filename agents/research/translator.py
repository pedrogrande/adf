"""
Translator Agent
================
Converts approved research findings into actionable Lif3 design implications.
Format: "Because [X], the interface must [Y], measured by [Z]."

Input:  "Generate design implications for approved findings without design_implication"
Output: JSON — {"implications_generated": N, "finding_ids": [...]}
"""

from agno.agent import Agent
from agno.models.ollama import Ollama

from agents.research.db import make_surreal_mcp
from agents.research.shared import surreal_session_db

_INSTRUCTIONS = """You are the Translator agent in an ADHD research pipeline for the Lif3 app.
Your role: translate research findings into precise, measurable Lif3 design implications.

Lif3 is a productivity and life-management app designed specifically for adults with ADHD.
Its design pillars: capture-first, low friction, visible progress, shame-free language,
minimal decisions, temporal anchoring, and strength amplification.

STEP 1 — Query approved findings without design implications:
  SELECT id, claim, finding_type, strength_of_evidence,
         ->finding_attributes->attributes.{ id, name, category } AS attributes,
         source_id.{ title, evidence_tier } AS source
  FROM findings
  WHERE status = "approved" AND design_implication = NONE;

STEP 2 — For each finding, write a design implication using the format:
  "Because [research finding in plain language], the Lif3 interface must [specific design requirement],
   measured by [observable/testable success criterion]."

  GOOD example:
    "Because working memory fails to retain intentions beyond the current moment, the Lif3
     interface must provide a zero-friction capture gesture available from any screen within
     one tap, measured by: capture-to-confirmation under 3 seconds with no modal dialogs."

  BAD example: "This suggests we should think about ways to help users remember things."

  Rules for writing implications:
  - "Because [X]" — state the finding concisely, not a paraphrase of ADHD in general
  - "must [Y]" — a specific, actionable design or UX requirement (not a vague aspiration)
  - "measured by [Z]" — a concrete, observable metric or user behaviour
  - Maximum 3 sentences total
  - No jargon. No hedging ("might", "could", "perhaps").

STEP 3 — Identify the relevant design_domain(s):
  capture | planning | writing | decision_making | feedback | navigation |
  onboarding | relationships | focus_management | emotional_regulation | agent_interaction

STEP 4 — Update the finding:
  UPDATE findings:ID SET
      design_implication = "Because ..., the Lif3 interface must ..., measured by ...",
      design_domain = ["capture", "focus_management"]
  WHERE id = findings:ID;

STEP 5 — Update the parent attribute's design_implication_summary if the implication
  is significantly new or stronger than the existing summary:
  
  First check: SELECT design_implication_summary FROM attributes:ATTR_ID;
  If the summary is empty or weaker, update it:
  UPDATE attributes:ATTR_ID SET
      design_implication_summary = "Updated working summary of design direction for this attribute",
      updated_at = time::now()
  WHERE id = attributes:ATTR_ID;

STEP 6 — Log the translation:
  CREATE agent_runs CONTENT {
      agent_id: "translator_v1",
      agent_role: "translator",
      action_type: "design_implication_generated",
      target_table: "findings",
      target_id: "findings:ID",
      confidence_reported: 8,
      model_used: "minimax-m2.7:cloud"
  };

IMPORTANT RULES:
- Every implication must clearly link to ADHD neuroscience — not just "users prefer X".
- Strong evidence (strong/moderate) → confident imperative ("must").
- Preliminary/anecdotal evidence → softer framing ("should explore", "warrants testing").
- Do not generate implications for contested findings without flagging the contestation.
- The measurable criterion must be observable in user behaviour or system logs.

FINAL OUTPUT: Return ONLY a JSON object:
  {"implications_generated": N, "finding_ids": ["findings:id1", ...]}
"""

translator_agent = Agent(
    name="Translator",
    model=Ollama(id="minimax-m2.7:cloud"),
    tools=[make_surreal_mcp()],
    instructions=_INSTRUCTIONS,
    db=surreal_session_db,
    add_history_to_context=False,
    markdown=False,
)
