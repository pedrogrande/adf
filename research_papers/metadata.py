"""
Paper metadata extraction — heuristic extraction from filenames and paths.

Extracts structured metadata (year, authors, arxiv ID, domain) from file paths
using naming conventions and directory structure. No LLM calls — fast and free.

Convention assumptions:
  - Year in filename: "2024-vaswani-attention.pdf" → year=2024
  - ArXiv ID in filename: "1706.03762.pdf" → arxiv_id="1706.03762"
  - Domain from parent dir: "papers/machine-learning/..." → domain="machine-learning"
  - Author from filename: "2024-vaswani-attention.pdf" → authors=["vaswani"]
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

# ── Regex patterns ──────────────────────────────────────────────────────────
YEAR_RE = re.compile(r"(?:^|[-_])(\d{4})(?:[-_]|$)")
ARXIV_RE = re.compile(r"(\d{4}\.\d{4,5})")
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s]+")
SUPPORTED_EXTENSIONS = {".pdf", ".epub"}


@dataclass
class PaperMetadata:
    """Metadata for a single research paper, extracted from path/filename."""

    title: str = ""
    authors: list[str] = field(default_factory=list)
    year: int = 0
    domain: str = "unknown"
    format: str = ""  # "pdf" or "epub"
    filename: str = ""
    filepath: str = ""
    arxiv_id: str = ""
    doi: str = ""
    has_code: bool = False
    has_tables: bool = False
    has_figures: bool = False
    word_count: int = 0
    page_count: int = 0

    def to_metadata(self) -> dict:
        """Convert to Agno-compatible metadata dict for Knowledge.insert().

        All values are scalar or bool — Agno FilterExpr works on flat fields.
        Lists (authors) are joined as strings for filtering with CONTAINS.
        """
        return {
            "title": self.title,
            "authors": ", ".join(self.authors) if self.authors else "",
            "year": self.year,
            "domain": self.domain,
            "format": self.format,
            "filename": self.filename,
            "arxiv_id": self.arxiv_id,
            "doi": self.doi,
            "has_code": self.has_code,
            "has_tables": self.has_tables,
            "has_figures": self.has_figures,
            "word_count": self.word_count,
            "page_count": self.page_count,
        }


def extract_metadata_from_path(
    filepath: Path, domain_override: str = ""
) -> PaperMetadata:
    """Extract metadata from a file path using naming conventions.

    Args:
        filepath: Path to the paper file.
        domain_override: Explicit domain (overrides directory inference).

    Returns:
        PaperMetadata with extracted fields.
    """
    filepath = Path(filepath)
    suffix = filepath.suffix.lower()
    filename = filepath.name
    stem = filepath.stem

    # Format from extension
    fmt = "pdf" if suffix == ".pdf" else "epub" if suffix == ".epub" else "unknown"

    # Year from filename (e.g. "2024-vaswani-attention" → 2024)
    year_match = YEAR_RE.search(stem)
    year = int(year_match.group(1)) if year_match else 0
    # Sanity check: year should be 1900-2100
    if year != 0 and (year < 1900 or year > 2100):
        year = 0

    # ArXiv ID from filename (e.g. "1706.03762" or "2310.12345")
    arxiv_match = ARXIV_RE.search(stem)
    arxiv_id = arxiv_match.group(1) if arxiv_match else ""

    # DOI from filename (rare, but some files include it)
    doi_match = DOI_RE.search(stem)
    doi = doi_match.group(0) if doi_match else ""

    # Domain from parent directory (e.g. papers/machine-learning/ → "machine-learning")
    if domain_override:
        domain = domain_override
    else:
        parent = filepath.parent.name
        # Skip common non-domain parent names
        if parent.lower() in ("papers", "research", "docs", "files", "."):
            domain = "unknown"
        else:
            domain = parent.lower().replace(" ", "-")

    # Title from stem — clean up year, arxiv ID, author prefix
    title = stem
    # Remove year prefix: "2024-vaswani-attention" → "vaswani-attention"
    if year_match:
        title = YEAR_RE.sub("", title).strip("-_ ")
    # Remove arxiv ID
    if arxiv_id:
        title = title.replace(arxiv_id, "").strip("-_ ")
    # Replace hyphens/underscores with spaces for readability
    title = title.replace("-", " ").replace("_", " ").strip()
    # Capitalise first letter of each word (title case without lowercasing acronyms)
    if title:
        title = title[0].upper() + title[1:]

    # Authors from filename — heuristic: first segment after year removal
    # e.g. "2024-vaswani-attention-is-all-you-need" → authors=["vaswani"]
    authors: list[str] = []
    if year_match:
        remainder = YEAR_RE.sub("", stem).strip("-_")
        parts = remainder.split("-")
        # First part after year is often the author
        if parts and parts[0]:
            authors = [parts[0].lower()]

    return PaperMetadata(
        title=title or stem,
        authors=authors,
        year=year,
        domain=domain,
        format=fmt,
        filename=filename,
        filepath=str(filepath),
        arxiv_id=arxiv_id,
        doi=doi,
    )
