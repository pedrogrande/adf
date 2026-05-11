"""
Paper enrichment — compute derived metadata from paper content.

Adds computed fields to PaperMetadata: word_count, has_code, has_tables,
has_figures. These are used for FilterExpr queries like EQ("has_code", True).

No LLM calls — all heuristic/regex-based. Fast and free.
"""

import re

from research_papers.parse_paper import ParsedPaper

# ── Detection patterns ──────────────────────────────────────────────────────
CODE_BLOCK_RE = re.compile(r"```\w*[\s\S]*?```", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`]+`")
TABLE_RE = re.compile(r"\|[-:| ]+\|[-:| ]+\|", re.MULTILINE)
FIGURE_RE = re.compile(r"(?:figure|fig\.?|figs\.?)\s*\d+", re.IGNORECASE)


def enrich_paper(paper: ParsedPaper) -> ParsedPaper:
    """Enrich a parsed paper with computed metadata.

    Updates paper.metadata in-place with:
      - word_count: total words in the paper
      - has_code: True if code blocks or inline code detected
      - has_tables: True if markdown tables detected
      - has_figures: True if figure references detected

    Args:
        paper: A ParsedPaper to enrich.

    Returns:
        The same ParsedPaper with updated metadata.
    """
    content = paper.content
    meta = paper.metadata

    # Word count
    words = content.split()
    meta.word_count = len(words)

    # Code detection
    meta.has_code = bool(
        CODE_BLOCK_RE.search(content) or INLINE_CODE_RE.search(content)
    )

    # Table detection
    meta.has_tables = bool(TABLE_RE.search(content))

    # Figure detection
    meta.has_figures = bool(FIGURE_RE.search(content))

    return paper


def enrich_papers(papers: list[ParsedPaper]) -> list[ParsedPaper]:
    """Enrich multiple papers with computed metadata.

    Args:
        papers: List of ParsedPaper objects.

    Returns:
        The same list with updated metadata.
    """
    return [enrich_paper(p) for p in papers]
