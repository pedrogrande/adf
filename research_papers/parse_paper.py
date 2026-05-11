"""
Paper parsing — convert PDF and ePub files to markdown using MarkItDown.

MarkItDown provides a single API for both formats:
  - PDF: extracts text, headings, tables, links as markdown
  - ePub: extracts XHTML content, preserves chapter structure

No separate ebooklib/BeautifulSoup pipeline needed.
"""

import logging
from dataclasses import dataclass
from pathlib import Path

from markitdown import MarkItDown

from research_papers.metadata import PaperMetadata, extract_metadata_from_path

# ── Suppress noisy pdfminer warnings (FontBBox etc.) ─────────────────────────
logging.getLogger("pdfminer").setLevel(logging.ERROR)

# ── MarkItDown instance (reused across calls) ────────────────────────────────
_md = MarkItDown()

SUPPORTED_EXTENSIONS = {".pdf", ".epub"}


@dataclass
class ParsedPaper:
    """A single parsed paper, ready for enrichment and chunking."""

    filepath: str
    title: str
    content: str  # Markdown text from MarkItDown
    metadata: PaperMetadata
    file_size_bytes: int = 0


def parse_paper(filepath: str | Path, domain_override: str = "") -> ParsedPaper:
    """Parse a single PDF or ePub file into markdown.

    Args:
        filepath: Path to the paper file.
        domain_override: Explicit domain (overrides directory inference).

    Returns:
        ParsedPaper with markdown content and extracted metadata.

    Raises:
        ValueError: If the file extension is not supported.
        FileNotFoundError: If the file does not exist.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    suffix = filepath.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {suffix}. Supported: {SUPPORTED_EXTENSIONS}"
        )

    # Convert using MarkItDown — single API for both PDF and ePub
    result = _md.convert(str(filepath))
    content = result.text_content or ""

    # Extract metadata from path
    metadata = extract_metadata_from_path(filepath, domain_override=domain_override)

    # File size
    file_size = filepath.stat().st_size

    return ParsedPaper(
        filepath=str(filepath),
        title=metadata.title or filepath.stem,
        content=content,
        metadata=metadata,
        file_size_bytes=file_size,
    )


def parse_directory(
    directory: str | Path,
    domain_override: str = "",
    limit: int = 0,
) -> list[ParsedPaper]:
    """Walk a directory and parse all PDF and ePub files.

    Args:
        directory: Path to directory containing paper files.
        domain_override: Explicit domain for all papers (overrides directory inference).
        limit: Maximum number of files to process (0 = all).

    Returns:
        List of ParsedPaper objects.
    """
    directory = Path(directory)
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    # Collect all supported files
    files: list[Path] = []
    for ext in SUPPORTED_EXTENSIONS:
        files.extend(directory.rglob(f"*{ext}"))

    # Sort by name for deterministic ordering
    files.sort()

    if limit > 0:
        files = files[:limit]

    papers: list[ParsedPaper] = []
    failed: list[str] = []

    for f in files:
        try:
            paper = parse_paper(f, domain_override=domain_override)
            papers.append(paper)
        except Exception as e:
            failed.append(f"{f.name}: {e}")

    if failed:
        print(f"⚠️  Failed to parse {len(failed)} files:")
        for fail in failed:
            print(f"   {fail}")

    return papers
