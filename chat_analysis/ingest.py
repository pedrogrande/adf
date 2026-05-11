"""
Ingest parsed, chunked, and enriched Perplexity threads into PgVector.

Usage:
    python -m chat_analysis.ingest /path/to/export/directory [--strategy turn_pair] [--limit 10]

This script:
1. Parses all .md files in the given directory
2. Enriches them with computed metadata
3. Chunks them into turn-pairs (or chosen strategy)
4. Inserts them into PgVector via Agno Knowledge

Idempotent: uses skip_if_exists=True to avoid duplicates on re-run.
"""

import argparse
import asyncio
import sys
from pathlib import Path

from chat_analysis.chunker import Chunk, chunk_threads
from chat_analysis.enrich import enrich_threads
from chat_analysis.parse_export import parse_directory
from chat_analysis.shared import chat_knowledge

# Small delay between batches to avoid overwhelming local Ollama
BATCH_DELAY_SECS = 0.5


def chunks_to_insert_data(chunks: list[Chunk]) -> list[dict]:
    """Convert Chunk objects to Agno Knowledge.insert_many() format.

    Each chunk becomes a dict with:
      - name: human-readable identifier
      - text_content: the chunk text for embedding
      - metadata: all filterable fields
    """
    insert_data = []
    for chunk in chunks:
        name = f"{chunk.title} — {chunk.chunk_type} #{chunk.chunk_index}"
        # Truncate name to 200 chars for safety
        name = name[:200]

        insert_data.append(
            {
                "name": name,
                "text_content": chunk.text,
                "metadata": chunk.to_metadata(),
            }
        )
    return insert_data


async def aingest(directory: Path, strategy: str = "turn_pair", limit: int = 0) -> None:
    """Async ingestion pipeline.

    Args:
        directory: Path to directory containing .md export files.
        strategy: Chunking strategy — "turn_pair", "thread_summary", or "hybrid".
        limit: Maximum number of files to process (0 = all).
    """
    print(f"📂 Parsing files from {directory}...")
    threads = parse_directory(directory)
    print(f"   Found {len(threads)} threads")

    if limit > 0:
        threads = threads[:limit]
        print(f"   Limited to {limit} threads")

    print(f"🔧 Enriching with metadata...")
    threads = enrich_threads(threads)

    print(f"✂️  Chunking with strategy: {strategy}")
    chunks = chunk_threads(threads, strategy=strategy)
    print(f"   Created {len(chunks)} chunks")

    print(f"📥 Inserting into PgVector (skip_if_exists=True)...")
    insert_data = chunks_to_insert_data(chunks)

    # Insert in batches to avoid overwhelming the local embedder
    batch_size = 20
    total_inserted = 0

    for i in range(0, len(insert_data), batch_size):
        batch = insert_data[i : i + batch_size]
        try:
            await chat_knowledge.ainsert_many(batch, skip_if_exists=True)
            total_inserted += len(batch)
            print(f"   Inserted {total_inserted}/{len(insert_data)} chunks")
        except Exception as e:
            print(f"   ⚠️  Batch {i // batch_size + 1} failed: {e}")
            # Try inserting one by one to isolate failures
            for item in batch:
                try:
                    await chat_knowledge.ainsert(
                        name=item["name"],
                        text_content=item["text_content"],
                        metadata=item["metadata"],
                        skip_if_exists=True,
                    )
                    total_inserted += 1
                except Exception as inner_e:
                    print(f"      Failed: {item['name'][:60]}... — {inner_e}")

        # Small delay between batches for local embedder
        if BATCH_DELAY_SECS > 0 and i + batch_size < len(insert_data):
            await asyncio.sleep(BATCH_DELAY_SECS)

    print(f"✅ Done! Inserted {total_inserted} chunks into PgVector")


def ingest(directory: Path, strategy: str = "turn_pair", limit: int = 0) -> None:
    """Synchronous wrapper for the async ingestion pipeline."""
    asyncio.run(aingest(directory, strategy=strategy, limit=limit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest Perplexity chat exports into PgVector"
    )
    parser.add_argument(
        "directory", type=Path, help="Path to directory containing .md export files"
    )
    parser.add_argument(
        "--strategy",
        choices=["turn_pair", "thread_summary", "hybrid"],
        default="turn_pair",
        help="Chunking strategy (default: turn_pair)",
    )
    parser.add_argument(
        "--limit", type=int, default=0, help="Max files to process (0 = all)"
    )

    args = parser.parse_args()

    if not args.directory.is_dir():
        print(f"Error: {args.directory} is not a directory")
        sys.exit(1)

    ingest(args.directory, strategy=args.strategy, limit=args.limit)
