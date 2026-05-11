"""
Parse Perplexity markdown exports into structured thread data.

Each export file has YAML frontmatter with:
  - title: the search query or thread name
  - url: Perplexity thread URL (contains UUID thread_id)
  - last_updated: timestamp of last interaction
  - exported_at: bulk export timestamp (consistent across all files)

The body contains the conversation in markdown format with turn markers
like **You:** and **Assistant:** or ## headings.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import frontmatter


@dataclass
class ParsedThread:
    """A single parsed Perplexity thread with frontmatter and content."""

    filepath: str
    title: str
    url: str
    thread_id: str
    last_updated: str
    exported_at: str
    content: str
    file_size_bytes: int = 0
    filename_slug: str = ""

    # Derived from last_updated
    year: int = 0
    month: int = 0

    # Derived from content
    word_count: int = 0
    turn_count: int = 0
    has_code_blocks: bool = False
    has_tables: bool = False
    external_sources_count: int = 0
    reading_time_mins: int = 0
    avg_response_length: int = 0
    question_count: int = 0

    @classmethod
    def from_file(cls, filepath: Path) -> "ParsedThread":
        """Parse a single markdown file into a ParsedThread."""
        post = frontmatter.load(filepath)

        # Extract frontmatter fields with defaults
        title = post.get("title", filepath.stem)
        url = post.get("url", "")
        last_updated = post.get("last_updated", "")
        exported_at = post.get("exported_at", "")

        # Derive thread_id from URL UUID
        thread_id = _extract_thread_id(url)

        # Derive year/month from last_updated
        year, month = _parse_year_month(last_updated)

        # Filesystem metadata
        stat = filepath.stat()
        file_size_bytes = stat.st_size
        filename_slug = filepath.stem

        # Content
        content = post.content

        # Content-derived metadata
        word_count = len(content.split())
        turn_count = _count_turns(content)
        has_code_blocks = bool(re.search(r"```\w*\n", content))
        has_tables = bool(re.search(r"\|.*\|.*\|", content))
        external_sources_count = _count_citations(content)

        return cls(
            filepath=str(filepath),
            title=title,
            url=url,
            thread_id=thread_id,
            last_updated=last_updated,
            exported_at=exported_at,
            content=content,
            file_size_bytes=file_size_bytes,
            filename_slug=filename_slug,
            year=year,
            month=month,
            word_count=word_count,
            turn_count=turn_count,
            has_code_blocks=has_code_blocks,
            has_tables=has_tables,
            external_sources_count=external_sources_count,
        )


def parse_directory(directory: Path) -> list[ParsedThread]:
    """Parse all .md files in a directory into ParsedThread objects."""
    threads = []
    for filepath in sorted(directory.glob("*.md")):
        try:
            thread = ParsedThread.from_file(filepath)
            threads.append(thread)
        except Exception as e:
            print(f"Warning: Failed to parse {filepath}: {e}")
    return threads


def _extract_thread_id(url: str) -> str:
    """Extract the UUID thread_id from a Perplexity URL.

    Examples:
        https://www.perplexity.ai/search/thread-abc123 → thread-abc123
        https://perplexity.ai/search/01f0f48d-f049-4ed1-8ba6-a2300f316a71 → 01f0f48d-f049-4ed1-8ba6-a2300f316a71
    """
    if not url:
        return ""
    # Get the last path segment
    parts = url.rstrip("/").split("/")
    return parts[-1] if parts else ""


def _parse_year_month(last_updated: str) -> tuple[int, int]:
    """Parse year and month integers from a last_updated timestamp.

    Handles formats like:
        - 2025-03-15T10:30:00Z
        - 2025-03-15
        - 2025-03
        - March 2025
    """
    if not last_updated:
        return (0, 0)

    # Try ISO format first
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d", "%Y-%m"):
        try:
            dt = datetime.strptime(last_updated, fmt)
            return (dt.year, dt.month)
        except ValueError:
            continue

    # Try "Month Year" format
    try:
        dt = datetime.strptime(last_updated, "%B %Y")
        return (dt.year, dt.month)
    except ValueError:
        pass

    # Fallback: extract 4-digit year and 2-digit month with regex
    year_match = re.search(r"(\d{4})", last_updated)
    month_match = re.search(r"-(\d{2})-", last_updated) or re.search(
        r"-(\d{2})$", last_updated
    )
    year = int(year_match.group(1)) if year_match else 0
    month = int(month_match.group(1)) if month_match else 0
    return (year, month)


def _count_turns(content: str) -> int:
    """Count conversation turns in a Perplexity export.

    Looks for common turn markers: **You:**, **Assistant:**, ## headings,
    or numbered sections.
    """
    # Primary: explicit turn markers
    you_markers = len(re.findall(r"\*\*You:\*\*", content))
    if you_markers > 0:
        return you_markers

    # Fallback: ## headings (excluding the title)
    headings = re.findall(r"^##\s+", content, re.MULTILINE)
    if headings:
        return len(headings)

    # Last resort: count paragraphs
    paragraphs = [p for p in content.split("\n\n") if p.strip()]
    return max(1, len(paragraphs) // 2)


def _count_citations(content: str) -> int:
    """Count external source citations in the content.

    Looks for patterns like [web: ...], [1], or numbered citation links.
    """
    # Perplexity-style citations: [web: URL] or [1], [2], etc.
    web_citations = len(re.findall(r"\[web:", content))
    numbered_citations = len(re.findall(r"\[\d+\]", content))
    # Avoid double-counting
    return max(web_citations, numbered_citations)


if __name__ == "__main__":
    import sys

    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    threads = parse_directory(directory)
    print(f"Parsed {len(threads)} threads")
    for t in threads[:3]:
        print(
            f"  {t.title} ({t.year}-{t.month:02d}) — {t.word_count} words, {t.turn_count} turns"
        )
