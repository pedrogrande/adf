"""
Enrich parsed threads with additional metadata.

Phase 1 enrichment: frontmatter + filesystem + computed content stats.
Phase 2 (deferred): LLM-derived topic_tags and dominant_entities.

This module provides functions to add computed metadata to ParsedThread
objects before they are chunked and ingested.
"""

import re
from typing import Optional

from chat_analysis.parse_export import ParsedThread


def enrich_thread(thread: ParsedThread) -> ParsedThread:
    """Enrich a ParsedThread with additional computed metadata.

    Phase 1: All metadata is derived from frontmatter and content analysis.
    No LLM calls — fast, deterministic, and free.

    Args:
        thread: A parsed Perplexity thread.

    Returns:
        The same thread object with enriched fields.
    """
    # Content-derived stats (already computed in ParsedThread.from_file,
    # but recalculate in case content was modified)
    content = thread.content

    thread.word_count = len(content.split())
    thread.turn_count = _count_turns(content)
    thread.has_code_blocks = bool(re.search(r"```\w*\n", content))
    thread.has_tables = bool(re.search(r"\|.*\|.*\|", content))
    thread.external_sources_count = _count_citations(content)

    # Derived fields
    thread.reading_time_mins = max(1, round(thread.word_count / 200))
    thread.avg_response_length = _avg_response_length(content)
    thread.question_count = _count_questions(content)

    return thread


def enrich_threads(threads: list[ParsedThread]) -> list[ParsedThread]:
    """Enrich multiple threads with computed metadata."""
    return [enrich_thread(t) for t in threads]


# ── Private helpers ─────────────────────────────────────────────────────────


def _count_turns(content: str) -> int:
    """Count conversation turns (reused from parse_export for consistency)."""
    you_markers = len(re.findall(r"\*\*You:\*\*", content))
    if you_markers > 0:
        return you_markers

    headings = re.findall(r"^##\s+", content, re.MULTILINE)
    if headings:
        return len(headings)

    paragraphs = [p for p in content.split("\n\n") if p.strip()]
    return max(1, len(paragraphs) // 2)


def _count_citations(content: str) -> int:
    """Count external source citations."""
    web_citations = len(re.findall(r"\[web:", content))
    numbered_citations = len(re.findall(r"\[\d+\]", content))
    return max(web_citations, numbered_citations)


def _avg_response_length(content: str) -> int:
    """Calculate average word count per AI response.

    Splits on **Assistant:** markers and averages the word counts.
    """
    # Split on Assistant markers
    responses = re.split(r"\*\*Assistant:\*\*", content)
    if len(responses) <= 1:
        # No explicit markers — estimate from total content
        return len(content.split()) // max(1, _count_turns(content))

    # Skip the first part (before first Assistant marker)
    response_texts = responses[1:]
    if not response_texts:
        return 0

    word_counts = [len(r.split()) for r in response_texts]
    return sum(word_counts) // len(word_counts)


def _count_questions(content: str) -> int:
    """Count question marks in user turns (curiosity density proxy)."""
    # Extract user turns
    user_sections = re.findall(
        r"\*\*You:\*\*(.*?)(?=\*\*(?:You|Assistant):\*\*|$)", content, re.DOTALL
    )
    if not user_sections:
        # Fallback: count all question marks
        return content.count("?")

    total_questions = sum(section.count("?") for section in user_sections)
    return total_questions


# ── Phase 2 (deferred): LLM enrichment ──────────────────────────────────────
# These will be implemented as a separate pass after initial ingestion,
# using the analysis agent itself to derive topic tags and entities.

# def enrich_with_llm(thread: ParsedThread, agent: Agent) -> ParsedThread:
#     """Use an LLM to extract topic_tags and dominant_entities."""
#     response = agent.run(
#         f"Analyze this conversation and extract: "
#         f"1. 3-5 topic tags (short phrases) "
#         f"2. Named entities mentioned (people, tools, frameworks) "
#         f"3. A one-sentence summary of the key insight "
#         f"\n\n{thread.content[:3000]}"
#     )
#     # Parse response and update thread metadata
#     # thread.topic_tags = [...]
#     # thread.dominant_entities = [...]
#     return thread


if __name__ == "__main__":
    from pathlib import Path

    from chat_analysis.parse_export import parse_directory

    directory = Path(input("Enter directory path: ").strip())
    threads = parse_directory(directory)
    enriched = enrich_threads(threads)
    print(f"Enriched {len(enriched)} threads")
    for t in enriched[:3]:
        print(
            f"  {t.title[:50]}... "
            f"({t.word_count} words, {t.turn_count} turns, "
            f"questions: {getattr(t, 'question_count', '?')}, "
            f"code: {t.has_code_blocks}, "
            f"sources: {t.external_sources_count})"
        )
