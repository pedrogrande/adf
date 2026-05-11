"""
Ingest parsed, enriched, and chunked research papers into PgVector.

Usage:
    python -m research_papers.ingest /path/to/papers [--limit 10] [--domain ml]

This script:
1. Parses all PDF and ePub files in the given directory (via MarkItDown)
2. Enriches them with computed metadata (word_count, has_code, etc.)
3. Chunks them into section-aware segments (DocumentChunking)
4. Inserts them into PgVector via Agno Knowledge

Idempotent: uses skip_if_exists=True to avoid duplicates on re-run.
"""

import argparse
import asyncio
import logging
from pathlib import Path

# Suppress noisy pdfminer warnings (FontBBox etc.) — harmless but floods output
logging.getLogger("pdfminer").setLevel(logging.ERROR)

from research_papers.chunker import Chunk, chunk_papers
from research_papers.enrich import enrich_papers
from research_papers.parse_paper import parse_directory
from research_papers.shared import research_knowledge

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
        name = f"{chunk.paper_title} — chunk #{chunk.chunk_index}"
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


async def aingest(
    directory: Path,
    domain: str = "",
    limit: int = 0,
    chunk_size: int = 5000,
) -> None:
    """Async ingestion pipeline.

    Args:
        directory: Path to directory containing PDF/ePub files.
        domain: Explicit domain for all papers (overrides directory inference).
        limit: Maximum number of files to process (0 = all).
        chunk_size: Target chunk size in characters.
    """
    print(f"📂 Parsing files from {directory}...")
    papers = parse_directory(directory, domain_override=domain, limit=limit)
    print(f"   Found {len(papers)} papers")

    if not papers:
        print("No papers found. Exiting.")
        return

    print(f"🔧 Enriching with metadata...")
    papers = enrich_papers(papers)

    print(f"✂️  Chunking with DocumentChunking (chunk_size={chunk_size})...")
    chunks = chunk_papers(papers, chunk_size=chunk_size)
    print(f"   Created {len(chunks)} chunks")

    print(f"📥 Inserting into PgVector (skip_if_exists=True)...")
    print(f"   Embedding each chunk via local Ollama — this may take a while...")
    insert_data = chunks_to_insert_data(chunks)

    # Insert in batches to avoid overwhelming the local embedder
    batch_size = 20
    total_inserted = 0
    total_skipped = 0

    for i in range(0, len(insert_data), batch_size):
        batch = insert_data[i : i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(insert_data) + batch_size - 1) // batch_size
        print(
            f"   Batch {batch_num}/{total_batches} — embedding {len(batch)} chunks...",
            end="",
            flush=True,
        )
        try:
            await research_knowledge.ainsert_many(batch, skip_if_exists=True)
            total_inserted += len(batch)
            print(f" ✅")
        except Exception as e:
            print(f" ⚠️  Batch failed: {e}")
            # Try inserting one by one to isolate failures
            for item in batch:
                try:
                    await research_knowledge.ainsert(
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

    print(f"\n✅ Done! Inserted {total_inserted}/{len(insert_data)} chunks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest research papers (PDF + ePub) into PgVector"
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="Directory containing PDF and/or ePub files",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maximum number of files to process (0 = all)",
    )
    parser.add_argument(
        "--domain",
        type=str,
        default="",
        help="Explicit domain for all papers (overrides directory inference)",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=5000,
        help="Target chunk size in characters (default: 5000)",
    )

    args = parser.parse_args()

    asyncio.run(
        aingest(
            directory=args.directory,
            domain=args.domain,
            limit=args.limit,
            chunk_size=args.chunk_size,
        )
    )
