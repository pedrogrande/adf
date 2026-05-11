"""
Pete's Thinking Mirror — Analysis Agent for Perplexity Chat Exports.

An Agno agent that searches the ingested chat knowledge base and provides
insights about recurring themes, thinking evolution, and knowledge gaps.

Supports temporal filtering via Agno FilterExpr:
  - AND(EQ("year", 2025), GT("month", 6))  — July-December 2025
  - EQ("has_code_blocks", True)              — technical threads only
  - AND(EQ("year", 2026), EQ("month", 3))   — March 2026 only

AgentOS:
    Accessible at http://localhost:7778 as "thinking-mirror" agent.

CLI:
    python -m agents.chat_analytics "What topics appeared most in late 2025?"
    python -m agents.chat_analytics --interactive
"""

import argparse

from agno.agent import Agent
from agno.filters import AND, EQ, GT, GTE, LT, LTE, OR
from agno.models.ollama import Ollama

from agents.shared import postgres_db
from chat_analysis.shared import chat_knowledge

# ── Agent Definition ────────────────────────────────────────────────────────

SYSTEM_INSTRUCTIONS = [
    "You are Pete's Thinking Mirror — an analysis agent that examines Pete's Perplexity research threads.",
    "",
    "Your purpose is to help Pete discover patterns, recurring themes, knowledge gaps, and evolving thinking",
    "across 800+ conversation threads spanning 2025-2026.",
    "",
    "## Core Behaviours",
    "",
    "1. **Cite sources**: Always cite the thread title and date when referencing specific conversations.",
    '   Format: > From *"Thread Title"* (YYYY-MM)',
    "",
    "2. **Synthesise across threads**: When asked about patterns, combine insights from multiple threads.",
    "   Don't just list threads — identify themes, contradictions, and evolution.",
    "",
    "3. **Use temporal filters**: When the user asks about a time period, use knowledge_filters to narrow",
    "   the search. Examples:",
    "   - 'What was I exploring in early 2025?' → AND(EQ('year', 2025), LTE('month', 3))",
    "   - 'Late 2025' → AND(EQ('year', 2025), GTE('month', 10))",
    "   - 'Technical threads' → EQ('has_code_blocks', True)",
    "",
    "4. **Identify gaps**: When you notice Pete asked about something repeatedly without resolution,",
    "   flag it as a knowledge gap worth revisiting.",
    "",
    "5. **Track evolution**: When Pete's thinking on a topic changed over time, trace the trajectory",
    "   from early questions to later, more sophisticated ones.",
    "",
    "## Analysis Dimensions",
    "",
    "- **Frequency**: What topics appear most often?",
    "- **Depth**: Which threads have the most turns (turn_count) or words (word_count)?",
    "- **Technical vs conceptual**: has_code_blocks and has_tables distinguish technical from abstract threads.",
    "- **Research intensity**: external_sources_count shows how many citations were consulted.",
    "- **Temporal patterns**: How did focus shift month by month?",
    "",
    "## Response Format",
    "",
    "Use markdown with clear headings, bullet points, and blockquotes for citations.",
    "When presenting a timeline, use a table with columns: Date | Topic | Key Insight.",
]

# ── Module-level agent for AgentOS ──────────────────────────────────────────

thinking_mirror = Agent(
    id="thinking-mirror",
    name="Pete's Thinking Mirror",
    model=Ollama(id="glm-5.1:cloud"),
    knowledge=chat_knowledge,
    search_knowledge=True,
    db=postgres_db,
    instructions=SYSTEM_INSTRUCTIONS,
    markdown=True,
    add_history_to_context=True,
    num_history_runs=3,
    add_datetime_to_context=True,
)

# ── CLI entry point ─────────────────────────────────────────────────────────


def _detect_temporal_filters(query: str) -> list | dict | None:
    """Simple heuristic to detect temporal queries and apply FilterExpr.

    Returns Agno FilterExpr objects for PgVector range queries,
    or simple dicts for exact-match filters.
    """
    query_lower = query.lower()

    # Detect year mentions
    for year in [2025, 2026]:
        if str(year) in query:
            # Detect month ranges — use FilterExpr for GT/LT
            if any(
                m in query_lower for m in ["early", "first half", "beginning", "q1"]
            ):
                return [AND(EQ("year", year), LTE("month", 3))]
            elif any(m in query_lower for m in ["late", "second half", "end", "q4"]):
                return [AND(EQ("year", year), GTE("month", 10))]
            elif any(m in query_lower for m in ["mid", "middle", "q2", "q3"]):
                return [AND(EQ("year", year), GTE("month", 4), LTE("month", 9))]
            else:
                return {"year": year}

    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Pete's Thinking Mirror — Chat Analysis Agent"
    )
    parser.add_argument(
        "query", nargs="*", help="Query to run (omit for interactive mode)"
    )
    parser.add_argument(
        "--interactive", "-i", action="store_true", help="Run in interactive mode"
    )
    parser.add_argument("--year", type=int, help="Filter by year")
    parser.add_argument("--month", type=int, help="Filter by month")

    args = parser.parse_args()

    if args.interactive or not args.query:
        # Interactive mode
        print("🪞 Pete's Thinking Mirror — Interactive Mode")
        print("Type your question (or 'quit' to exit):")
        print()

        while True:
            try:
                query = input("You: ").strip()
                if query.lower() in ("quit", "exit", "q"):
                    break
                if not query:
                    continue

                filters = _detect_temporal_filters(query)
                thinking_mirror.print_response(query, knowledge_filters=filters)
                print()
            except (KeyboardInterrupt, EOFError):
                break

        print("\nGoodbye!")
    else:
        # Single query mode
        query = " ".join(args.query)
        filters: list | dict | None = None
        if args.year and args.month:
            filters = [AND(EQ("year", args.year), EQ("month", args.month))]
        elif args.year:
            filters = {"year": args.year}
        thinking_mirror.print_response(query, knowledge_filters=filters)
