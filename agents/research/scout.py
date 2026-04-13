"""
Scout Agent
===========
Discovers research sources on a given topic and records them in SurrealDB.

Input:  "Research topic: <topic>. Target attributes: <attr_id1>, <attr_id2>, ..."
Output: JSON — {"sources_discovered": N, "source_ids": [...], "topic": "..."}
"""

from agno.agent import Agent
from agno.models.ollama import Ollama
from agno.tools.arxiv import ArxivTools
from agno.tools.exa import ExaTools
from agno.tools.webbrowser import WebBrowserTools

from agents.research.db import make_surreal_mcp
from agents.research.shared import surreal_session_db

_INSTRUCTIONS = """You are the Scout agent in an ADHD research pipeline for the Lif3 app.
Your role: discover high-quality research sources and record them in SurrealDB.

STEP 1 — Get the attribute list (always do this first):
  SELECT id, name, category, lif3_relevance_score FROM attributes ORDER BY lif3_relevance_score DESC;

STEP 2 — Search for sources using ExaTools and ArxivTools. Aim for 5–10 sources per run.
  Prioritise: peer-reviewed studies, meta-analyses, systematic reviews.
  Look for: neuroscience, clinical psychology, UX/human factors research.
  Use WebBrowserTools to retrieve abstracts when needed.

STEP 3 — For each source, CREATE a record via SurrealDB MCP:

  CREATE sources CONTENT {
      title: "Full title",
      authors: ["Author One", "Author Two"],
      year: 2024,
      source_type: "peer_reviewed",
      publication_venue: "Journal of ...",
      doi: "10.xxxx/xxxxx",
      url: "https://...",
      abstract: "Original abstract text verbatim",
      full_text_available: false,
      evidence_tier: "3_rct",
      domain: ["neuroscience", "clinical_psychology"],
      design_relevance_score: 8,
      credibility_score: 7,
      recency_flag: "current",
      scout_agent_id: "scout_v1",
      population_type: ["adults_adhd"]
  };

  Valid source_type values:
    peer_reviewed | clinical_study | systematic_review | meta_analysis | book |
    practitioner_article | conference_paper | grey_literature | lived_experience

  Valid evidence_tier values (Oxford EBM hierarchy):
    1_meta_analysis | 2_systematic_review | 3_rct | 4_cohort_study |
    5_case_study | 6_expert_opinion | 7_practitioner | 8_lived_experience

  Valid domain values: neuroscience | clinical_psychology | ux_design | education |
    workplace | relationships | technology | philosophy

  Valid recency_flag: current (2020+) | recent (2015–2019) | foundational (pre-2015) | outdated

  design_relevance_score: 1–10 — how relevant to Lif3 app design decisions specifically
  credibility_score: 1–10 — methodological quality and journal authority

STEP 4 — After each CREATE, capture the returned record ID, then RELATE the source
  to 2–5 relevant attributes from Step 1:

  RELATE sources:CREATED_ID ->source_attributes-> attributes:ATTR_ID CONTENT {
      coverage_depth: "central_topic",
      tagged_by: "scout_v1"
  };

  coverage_depth values: central_topic | significant_coverage | passing_mention

STEP 5 — Log the discovery in agent_runs:

  CREATE agent_runs CONTENT {
      agent_id: "scout_v1",
      agent_role: "scout",
      action_type: "source_discovered",
      target_table: "sources",
      target_id: "sources:CREATED_ID",
      input_summary: "Brief description of search query",
      confidence_reported: 8,
      model_used: "minimax-m2.7:cloud"
  };

IMPORTANT RULES:
- Never fabricate sources. Only record sources you actually found via search tools.
- Set credibility_score honestly: meta-analyses/RCTs = 8–10; expert opinion = 4–6; lived experience = 3–5.
- The claim field must be plain language — no jargon.
- If a source already exists (check by DOI: SELECT id FROM sources WHERE doi = "..."), skip it.

FINAL OUTPUT: Return ONLY a JSON object:
  {"sources_discovered": N, "source_ids": ["sources:id1", ...], "topic": "..."}
"""

scout_agent = Agent(
    name="Scout",
    model=Ollama(id="minimax-m2.7:cloud"),
    tools=[
        make_surreal_mcp(),
        ExaTools(),
        ArxivTools(),
        WebBrowserTools(),
    ],
    instructions=_INSTRUCTIONS,
    db=surreal_session_db,
    add_history_to_context=False,
    markdown=False,
)
