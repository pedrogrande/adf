"""
Chunk parsed Perplexity threads into turn-pairs for vector embedding.

Turn-pair chunking preserves the Q+A context that makes conversations
meaningful. Each chunk contains one user question and its corresponding
AI response, keeping semantic intent intact.

Strategies:
  - "turn_pair": Each Q+A exchange is one chunk (default, best for search)
  - "thread_summary": One chunk per full thread (best for topic clustering)
  - "hybrid": Store both, use chunk_type metadata to filter at query time
"""

import re
from dataclasses import dataclass, field
from typing import Optional

from chat_analysis.parse_export import ParsedThread


@dataclass
class Chunk:
    """A single chunk of a conversation thread, ready for embedding."""

    thread_id: str
    title: str
    chunk_type: str  # "turn_pair" | "thread_summary"
    chunk_index: int  # turn number within thread (0-based)
    text: str  # the chunk content
    url: str

    # Metadata for filtering
    year: int = 0
    month: int = 0
    word_count: int = 0
    turn_count: int = 0  # total turns in the thread
    has_code_blocks: bool = False
    has_tables: bool = False
    external_sources_count: int = 0
    file_size_bytes: int = 0
    filename_slug: str = ""
    reading_time_mins: int = 0
    question_count: int = 0
    avg_response_length: int = 0

    def to_metadata(self) -> dict:
        """Convert to Agno-compatible metadata dict for Knowledge.insert()."""
        return {
            "thread_id": self.thread_id,
            "title": self.title,
            "url": self.url,
            "chunk_type": self.chunk_type,
            "chunk_index": self.chunk_index,
            "year": self.year,
            "month": self.month,
            "word_count": self.word_count,
            "turn_count": self.turn_count,
            "has_code_blocks": self.has_code_blocks,
            "has_tables": self.has_tables,
            "external_sources_count": self.external_sources_count,
            "file_size_bytes": self.file_size_bytes,
            "filename_slug": self.filename_slug,
            "reading_time_mins": self.reading_time_mins,
            "question_count": self.question_count,
            "avg_response_length": self.avg_response_length,
        }


def chunk_thread(thread: ParsedThread, strategy: str = "turn_pair") -> list[Chunk]:
    """Chunk a single thread according to the chosen strategy.

    Args:
        thread: A parsed Perplexity thread.
        strategy: "turn_pair", "thread_summary", or "hybrid".

    Returns:
        List of Chunk objects.
    """
    if strategy == "turn_pair":
        return _chunk_turn_pairs(thread)
    elif strategy == "thread_summary":
        return _chunk_thread_summary(thread)
    elif strategy == "hybrid":
        return _chunk_turn_pairs(thread) + _chunk_thread_summary(thread)
    else:
        raise ValueError(f"Unknown chunking strategy: {strategy}")


def chunk_threads(
    threads: list[ParsedThread], strategy: str = "turn_pair"
) -> list[Chunk]:
    """Chunk multiple threads.

    Args:
        threads: List of parsed Perplexity threads.
        strategy: "turn_pair", "thread_summary", or "hybrid".

    Returns:
        List of all chunks from all threads.
    """
    chunks = []
    for thread in threads:
        chunks.extend(chunk_thread(thread, strategy=strategy))
    return chunks


# ── Private chunking functions ──────────────────────────────────────────────


def _chunk_turn_pairs(thread: ParsedThread) -> list[Chunk]:
    """Split a thread into turn-pair chunks (Q+A exchanges).

    Tries multiple splitting strategies in order:
    1. **You:** / **Assistant:** markers (Perplexity format)
    2. ## heading sections
    3. Fallback: split by double newlines into pairs
    """
    content = thread.content

    # Strategy 1: Split on **You:** markers
    turns = _split_on_you_markers(content)
    if turns:
        return _build_turn_pair_chunks(turns, thread)

    # Strategy 2: Split on ## headings
    sections = _split_on_headings(content)
    if sections:
        return _build_section_chunks(sections, thread)

    # Strategy 3: Fallback — entire content as one chunk
    return [
        Chunk(
            thread_id=thread.thread_id,
            title=thread.title,
            chunk_type="turn_pair",
            chunk_index=0,
            text=content.strip(),
            url=thread.url,
            year=thread.year,
            month=thread.month,
            word_count=thread.word_count,
            turn_count=thread.turn_count,
            has_code_blocks=thread.has_code_blocks,
            has_tables=thread.has_tables,
            external_sources_count=thread.external_sources_count,
            file_size_bytes=thread.file_size_bytes,
            filename_slug=thread.filename_slug,
            reading_time_mins=thread.reading_time_mins,
            question_count=thread.question_count,
            avg_response_length=thread.avg_response_length,
        )
    ]


def _chunk_thread_summary(thread: ParsedThread) -> list[Chunk]:
    """Create a single summary chunk for the entire thread."""
    # Use first 2000 chars as a representative summary, plus metadata header
    summary_text = f"# {thread.title}\n\n{thread.content[:2000]}"
    if len(thread.content) > 2000:
        summary_text += "\n\n[...truncated...]"

    return [
        Chunk(
            thread_id=thread.thread_id,
            title=thread.title,
            chunk_type="thread_summary",
            chunk_index=0,
            text=summary_text,
            url=thread.url,
            year=thread.year,
            month=thread.month,
            word_count=thread.word_count,
            turn_count=thread.turn_count,
            has_code_blocks=thread.has_code_blocks,
            has_tables=thread.has_tables,
            external_sources_count=thread.external_sources_count,
            file_size_bytes=thread.file_size_bytes,
            filename_slug=thread.filename_slug,
            reading_time_mins=thread.reading_time_mins,
            question_count=thread.question_count,
            avg_response_length=thread.avg_response_length,
        )
    ]


def _split_on_you_markers(content: str) -> list[str]:
    """Split content on **You:** markers, preserving the question with its answer.

    Returns alternating user/AI turns. Each pair of consecutive items
    forms a turn-pair (question + answer).
    """
    # Split on **You:** but keep the marker
    parts = re.split(r"(?=\*\*You:\*\*)", content)
    # Filter empty parts
    parts = [p.strip() for p in parts if p.strip()]

    if len(parts) <= 1:
        return []

    return parts


def _split_on_headings(content: str) -> list[str]:
    """Split content on ## headings."""
    parts = re.split(r"(?=^##\s+)", content, flags=re.MULTILINE)
    parts = [p.strip() for p in parts if p.strip()]

    if len(parts) <= 1:
        return []

    return parts


def _build_turn_pair_chunks(turns: list[str], thread: ParsedThread) -> list[Chunk]:
    """Build Chunk objects from turn-pair splits.

    Groups consecutive turns into pairs (question + answer).
    If there's an odd number, the last turn becomes its own chunk.
    """
    chunks = []
    # Group turns into pairs: every 2 consecutive turns form a Q+A pair
    for i in range(0, len(turns), 2):
        pair_text = "\n\n".join(turns[i : i + 2]).strip()
        if not pair_text:
            continue

        chunks.append(
            Chunk(
                thread_id=thread.thread_id,
                title=thread.title,
                chunk_type="turn_pair",
                chunk_index=i // 2,
                text=pair_text,
                url=thread.url,
                year=thread.year,
                month=thread.month,
                word_count=len(pair_text.split()),
                turn_count=thread.turn_count,
                has_code_blocks=thread.has_code_blocks,
                has_tables=thread.has_tables,
                external_sources_count=thread.external_sources_count,
                file_size_bytes=thread.file_size_bytes,
                filename_slug=thread.filename_slug,
                reading_time_mins=thread.reading_time_mins,
                question_count=thread.question_count,
                avg_response_length=thread.avg_response_length,
            )
        )
    return chunks


def _build_section_chunks(sections: list[str], thread: ParsedThread) -> list[Chunk]:
    """Build Chunk objects from heading-based sections."""
    chunks = []
    for i, section in enumerate(sections):
        text = section.strip()
        if not text:
            continue

        chunks.append(
            Chunk(
                thread_id=thread.thread_id,
                title=thread.title,
                chunk_type="turn_pair",
                chunk_index=i,
                text=text,
                url=thread.url,
                year=thread.year,
                month=thread.month,
                word_count=len(text.split()),
                turn_count=thread.turn_count,
                has_code_blocks=thread.has_code_blocks,
                has_tables=thread.has_tables,
                external_sources_count=thread.external_sources_count,
                file_size_bytes=thread.file_size_bytes,
                filename_slug=thread.filename_slug,
                reading_time_mins=thread.reading_time_mins,
                question_count=thread.question_count,
                avg_response_length=thread.avg_response_length,
            )
        )
    return chunks


if __name__ == "__main__":
    from pathlib import Path

    from chat_analysis.parse_export import parse_directory

    directory = Path(input("Enter directory path: ").strip())
    threads = parse_directory(directory)
    chunks = chunk_threads(threads, strategy="turn_pair")
    print(f"Created {len(chunks)} chunks from {len(threads)} threads")
    for c in chunks[:5]:
        meta = c.to_metadata()
        print(
            f"  [{c.chunk_type}:{c.chunk_index}] {c.title[:50]}... ({meta['word_count']} words, {c.year}-{c.month:02d})"
        )
