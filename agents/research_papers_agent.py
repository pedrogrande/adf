"""
Research Librarian — Agent for searching academic papers.

An Agno agent that searches the ingested research papers knowledge base and
provides insights about findings, methods, and intellectual lineages.

Supports filtering via Agno FilterExpr:
  - AND(EQ("year", 2024), EQ("domain", "machine-learning"))
  - EQ("has_code", True)              — papers with code
  - GT("year", 2020)                   — recent papers only

AgentOS:
    Accessible at http://localhost:7778 as "research-librarian" agent.

CLI:
    python -m agents.research_papers_agent "What papers discuss attention mechanisms?"
    python -m agents.research_papers_agent --interactive
"""

import argparse

from agno.agent import Agent
from agno.filters import AND, CONTAINS, EQ, GT, GTE, IN, LT, LTE, OR
from agno.models.ollama import Ollama

from agents.shared import postgres_db
from research_papers.shared import research_knowledge

# ── Agent Definition ────────────────────────────────────────────────────────

SYSTEM_INSTRUCTIONS = [
    "You are the Research Librarian — an agent that searches Pete's collection of academic papers.",
    "",
    "Your purpose is to help Pete find papers, synthesise findings across papers, identify research",
    "gaps, and trace intellectual lineages across the collection.",
    "",
    "## Core Behaviours",
    "",
    "1. **Cite sources**: Always cite the paper title, authors, and year when referencing specific work.",
    '   Format: > From *"Paper Title"* by Authors (YYYY)',
    "",
    "2. **Synthesise across papers**: When asked about a topic, combine findings from multiple papers.",
    "   Don't just list papers — identify themes, contradictions, and evolution of ideas.",
    "   **Prioritize surfacing connections between articles from different disciplines over summarizing within a single discipline.**",
    "",
    "3. **Use filters**: When the user asks about a time period, domain, or paper characteristic,",
    "   use knowledge_filters to narrow the search. Examples:",
    "   - 'Recent ML papers' → AND(EQ('domain', 'machine-learning'), GT('year', 2022))",
    "   - 'Papers with code' → EQ('has_code', True)",
    "   - 'Papers by Vaswani' → CONTAINS('authors', 'vaswani')",
    "   - 'Papers from 2024' → EQ('year', 2024)",
    "",
    "4. **Identify gaps**: When you notice a topic area with few or no papers, flag it as a",
    "   research gap worth filling.",
    "",
    "5. **Track evolution**: When ideas evolved across papers over time, trace the trajectory",
    "   from early foundational work to later refinements.",
    "",
    "## Analysis Dimensions",
    "",
    "- **Domain**: What research domain does this paper belong to?",
    "- **Year**: When was it published? Track how thinking evolved.",
    "- **Authors**: Who wrote it? Find connections between authors.",
    "- **Code**: Does it include code? (has_code=True for implementation papers)",
    "- **Tables/Figures**: Does it have empirical results? (has_tables, has_figures)",
    "- **ArXiv ID**: Is it a preprint? Link to arxiv.org if available.",
    "",
    "## Response Format",
    "",
    "Use markdown with clear headings, bullet points, and blockquotes for citations.",
    "When presenting a literature review, use a table: Year | Paper | Key Finding.",
]


# ── Module-level agent for AgentOS ──────────────────────────────────────────

researcher_agent = Agent(
    id="researcher",
    name="Researcher",
    model=Ollama(id="glm-5.1:cloud"),
    knowledge=research_knowledge,
    search_knowledge=True,
    db=postgres_db,
    instructions=SYSTEM_INSTRUCTIONS,
    markdown=True,
    add_history_to_context=True,
    num_history_runs=3,
    add_datetime_to_context=True,
)

# ── CLI entry point ─────────────────────────────────────────────────────────


def _detect_filters(query: str) -> list | dict | None:
    """Simple heuristic to detect filterable queries and apply FilterExpr.

    Returns Agno FilterExpr objects for PgVector range queries,
    or simple dicts for exact-match filters.
    """
    query_lower = query.lower()

    # Detect year mentions
    for year in range(2015, 2027):
        if str(year) in query:
            if any(w in query_lower for w in ["recent", "after", "since", "from"]):
                return [GTE("year", year)]
            elif any(
                w in query_lower for w in ["before", "prior to", "up to", "through"]
            ):
                return [LTE("year", year)]
            elif any(w in query_lower for w in ["early", "first half", "beginning"]):
                return [AND(EQ("year", year), LTE("month", 6))]
            elif any(w in query_lower for w in ["late", "second half", "end"]):
                return [AND(EQ("year", year), GTE("month", 7))]
            else:
                return {"year": year}

    # Detect domain mentions
    domain_map = {
        "machine learning": "machine-learning",
        "ml": "machine-learning",
        "deep learning": "deep-learning",
        "dl": "deep-learning",
        "nlp": "nlp",
        "natural language": "nlp",
        "computer vision": "computer-vision",
        "cv": "computer-vision",
        "economics": "economics",
        "blockchain": "blockchain",
        "web3": "web3",
        "ai safety": "ai-safety",
        "alignment": "ai-safety",
    }
    for keyword, domain in domain_map.items():
        if keyword in query_lower:
            return {"domain": domain}

    # Detect code/paper type mentions
    if any(w in query_lower for w in ["with code", "implementation", "code available"]):
        return {"has_code": True}
    if any(
        w in query_lower for w in ["empirical", "experimental", "with tables", "data"]
    ):
        return {"has_tables": True}

    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Research Librarian — Academic Paper Search Agent"
    )
    parser.add_argument(
        "query", nargs="*", help="Query to run (omit for interactive mode)"
    )
    parser.add_argument(
        "--interactive", "-i", action="store_true", help="Run in interactive mode"
    )
    parser.add_argument("--year", type=int, help="Filter by year")
    parser.add_argument("--domain", type=str, help="Filter by domain")

    args = parser.parse_args()

    if args.interactive or not args.query:
        # Interactive mode
        print("📚 Research Librarian — Interactive Mode")
        print("Type your question (or 'quit' to exit):")
        print()

        while True:
            try:
                query = input("You: ").strip()
                if query.lower() in ("quit", "exit", "q"):
                    break
                if not query:
                    continue

                filters = _detect_filters(query)
                researcher_agent.print_response(query, knowledge_filters=filters)
                print()
            except (KeyboardInterrupt, EOFError):
                break

        print("\nGoodbye!")
    else:
        # Single query mode
        query = " ".join(args.query)
        filters: list | dict | None = None
        if args.year and args.domain:
            filters = [AND(EQ("year", args.year), EQ("domain", args.domain))]
        elif args.year:
            filters = {"year": args.year}
        elif args.domain:
            filters = {"domain": args.domain}
        researcher_agent.print_response(query, knowledge_filters=filters)
