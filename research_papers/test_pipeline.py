"""
Smoke test for the research papers pipeline.

Tests: parse → enrich → chunk (no DB required).
Run with: python -m research_papers.test_pipeline
"""

import tempfile
from pathlib import Path

from research_papers.metadata import extract_metadata_from_path
from research_papers.parse_paper import ParsedPaper
from research_papers.enrich import enrich_paper
from research_papers.chunker import chunk_paper


def test_metadata_extraction():
    """Test metadata extraction from filenames."""
    # Year in filename
    meta = extract_metadata_from_path(
        Path("papers/ml/2024-vaswani-attention-is-all-you-need.pdf")
    )
    assert meta.year == 2024, f"Expected year 2024, got {meta.year}"
    assert meta.domain == "ml", f"Expected domain 'ml', got '{meta.domain}'"
    assert meta.format == "pdf", f"Expected format 'pdf', got '{meta.format}'"
    assert (
        "vaswani" in meta.authors
    ), f"Expected 'vaswani' in authors, got {meta.authors}"
    print(
        f"✅ Metadata extraction: year={meta.year}, domain={meta.domain}, authors={meta.authors}"
    )

    # ArXiv ID in filename
    meta2 = extract_metadata_from_path(Path("papers/1706.03762.pdf"))
    assert (
        meta2.arxiv_id == "1706.03762"
    ), f"Expected arxiv_id '1706.03762', got '{meta2.arxiv_id}'"
    print(f"✅ ArXiv ID extraction: {meta2.arxiv_id}")

    # ePub file
    meta3 = extract_metadata_from_path(
        Path("papers/economics/2023-piketty-capital.epub")
    )
    assert meta3.format == "epub", f"Expected format 'epub', got '{meta3.format}'"
    assert (
        meta3.domain == "economics"
    ), f"Expected domain 'economics', got '{meta3.domain}'"
    print(f"✅ ePub metadata: format={meta3.format}, domain={meta3.domain}")


def test_enrich():
    """Test enrichment of a synthetic paper."""
    paper = ParsedPaper(
        filepath="/test/paper.md",
        title="Test Paper",
        content="# Test Paper\n\nHere is some text.\n\n```python\nprint('hello')\n```\n\n| Col1 | Col2 |\n|------|------|\n| A    | B    |\n\nFigure 1 shows the results.",
        metadata=extract_metadata_from_path(Path("test/paper.md")),
        file_size_bytes=100,
    )
    enrich_paper(paper)
    assert paper.metadata.has_code, "Expected has_code=True"
    assert paper.metadata.has_tables, "Expected has_tables=True"
    assert paper.metadata.has_figures, "Expected has_figures=True"
    assert paper.metadata.word_count > 0, "Expected word_count > 0"
    print(
        f"✅ Enrichment: has_code={paper.metadata.has_code}, "
        f"has_tables={paper.metadata.has_tables}, "
        f"has_figures={paper.metadata.has_figures}, "
        f"word_count={paper.metadata.word_count}"
    )


def test_chunk():
    """Test chunking of a synthetic paper."""
    # Create a paper with enough content to produce multiple chunks
    long_content = "# Introduction\n\n" + "This is a test paragraph. " * 200
    long_content += "\n\n# Methods\n\n" + "Here we describe our methods. " * 200
    long_content += "\n\n# Results\n\n" + "The results are shown. " * 200

    paper = ParsedPaper(
        filepath="/test/long-paper.pdf",
        title="Long Test Paper",
        content=long_content,
        metadata=extract_metadata_from_path(Path("test/2023-long-paper.pdf")),
        file_size_bytes=5000,
    )
    enrich_paper(paper)

    chunks = chunk_paper(paper, chunk_size=2000)
    assert len(chunks) > 1, f"Expected multiple chunks, got {len(chunks)}"
    assert chunks[0].paper_title == "Long Test Paper"
    assert chunks[0].year == 2023
    assert chunks[0].chunk_index == 0
    print(f"✅ Chunking: {len(chunks)} chunks from paper '{chunks[0].paper_title}'")
    print(
        f"   Chunk 0 metadata: year={chunks[0].year}, domain={chunks[0].domain}, "
        f"format={chunks[0].format}"
    )


if __name__ == "__main__":
    print("🧪 Running research papers pipeline smoke tests...\n")

    test_metadata_extraction()
    print()
    test_enrich()
    print()
    test_chunk()

    print("\n🎉 All pipeline steps pass!")
