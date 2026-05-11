"""Quick smoke test for the chat analysis pipeline.

Creates a temporary .md file with Perplexity-style frontmatter,
then runs parse → enrich → chunk to verify the pipeline works.
Does NOT test ingestion (requires running PostgreSQL + OpenAI API key).
"""

import tempfile
from pathlib import Path

from chat_analysis.parse_export import ParsedThread, parse_directory
from chat_analysis.chunker import chunk_threads
from chat_analysis.enrich import enrich_threads


def test_full_pipeline():
    # Create a temp directory with a sample Perplexity export
    with tempfile.TemporaryDirectory() as tmpdir:
        sample = Path(tmpdir) / "test-thread.md"
        sample.write_text(
            """---
title: "Agent environment design v0.1"
url: "https://www.perplexity.ai/search/01f0f48d-f049-4ed1-8ba6-a2300f316a71"
last_updated: "2026-03-15T10:30:00Z"
exported_at: "2026-04-20"
---

## Initial Question

**You:**

How should I design the environment for an AI agent system? I want to separate concerns between the agent, its tools, and its memory.

**Assistant:**

Great question! Here are the key principles for agent environment design:

1. **Separation of concerns** — The agent, tools, and memory should be independent modules
2. **Communication via shared database** — Agents write/read independently
3. **Tool isolation** — Each tool should be self-contained

```python
class AgentEnvironment:
    def __init__(self, agent, tools, memory):
        self.agent = agent
        self.tools = tools
        self.memory = memory
```

**You:**

What about security boundaries between agents?

**Assistant:**

Security boundaries are critical. You should implement:

- Per-agent call budgets
- No DB writes without human approval
- Structural separation of credentials

| Boundary | Mechanism |
|----------|-----------|
| Tool access | Whitelist per agent |
| DB writes | Human approval gate |
| API keys | .env per agent |

[web: https://docs.example.com/agent-security]
"""
        )
        # Step 1: Parse
        threads = parse_directory(Path(tmpdir))
        assert len(threads) == 1, f"Expected 1 thread, got {len(threads)}"

        t = threads[0]
        print(f"✅ Parse OK: '{t.title}' ({t.year}-{t.month:02d})")
        assert t.title == "Agent environment design v0.1"
        assert t.thread_id == "01f0f48d-f049-4ed1-8ba6-a2300f316a71"
        assert t.year == 2026
        assert t.month == 3
        assert t.word_count > 0
        assert t.turn_count >= 2  # At least 2 You: markers

        # Step 2: Enrich
        enriched = enrich_threads(threads)
        e = enriched[0]
        print(
            f"✅ Enrich OK: {e.word_count} words, {e.turn_count} turns, "
            f"code={e.has_code_blocks}, tables={e.has_tables}, "
            f"sources={e.external_sources_count}, "
            f"questions={e.question_count}, "
            f"reading_time={e.reading_time_mins}min"
        )
        assert e.has_code_blocks is True
        assert e.has_tables is True
        assert e.external_sources_count >= 1
        assert e.question_count >= 1

        # Step 3: Chunk
        chunks = chunk_threads(enriched, strategy="turn_pair")
        print(f"✅ Chunk OK: {len(chunks)} turn-pair chunks")
        assert len(chunks) >= 2, f"Expected >= 2 chunks, got {len(chunks)}"

        # Verify chunk metadata
        c0 = chunks[0]
        meta = c0.to_metadata()
        print(
            f"   Chunk 0 metadata: chunk_type={meta['chunk_type']}, "
            f"year={meta['year']}, month={meta['month']}, "
            f"has_code_blocks={meta['has_code_blocks']}"
        )
        assert meta["chunk_type"] == "turn_pair"
        assert meta["year"] == 2026
        assert meta["month"] == 3
        assert meta["thread_id"] == "01f0f48d-f049-4ed1-8ba6-a2300f316a71"

        # Step 4: Test hybrid strategy
        hybrid_chunks = chunk_threads(enriched, strategy="hybrid")
        summary_chunks = [c for c in hybrid_chunks if c.chunk_type == "thread_summary"]
        turn_chunks = [c for c in hybrid_chunks if c.chunk_type == "turn_pair"]
        print(
            f"✅ Hybrid OK: {len(turn_chunks)} turn-pair + {len(summary_chunks)} summary = {len(hybrid_chunks)} total"
        )
        assert len(hybrid_chunks) == len(chunks) + 1  # turn-pairs + 1 summary

        print("\n🎉 All pipeline steps pass!")


if __name__ == "__main__":
    test_full_pipeline()
