"""
Paper chunking — split parsed papers into sections for vector embedding.

Uses Agno's DocumentChunking for section-aware splitting. Each chunk inherits
the paper's metadata (title, authors, year, domain) plus a chunk_index for
position tracking within the paper.
"""

from dataclasses import dataclass

from agno.knowledge.chunking.document import DocumentChunking
from agno.knowledge.document.base import Document

from research_papers.metadata import PaperMetadata
from research_papers.parse_paper import ParsedPaper


@dataclass
class Chunk:
    """A single chunk of a research paper, ready for embedding."""

    paper_title: str
    chunk_index: int  # position within the paper (0-based)
    text: str  # the chunk content

    # Inherited metadata from the paper
    authors: str = ""  # comma-joined for Agno metadata
    year: int = 0
    domain: str = "unknown"
    format: str = ""  # "pdf" or "epub"
    filename: str = ""
    arxiv_id: str = ""
    doi: str = ""
    has_code: bool = False
    has_tables: bool = False
    has_figures: bool = False
    word_count: int = 0
    page_count: int = 0

    def to_metadata(self) -> dict:
        """Convert to Agno-compatible metadata dict for Knowledge.insert()."""
        return {
            "paper_title": self.paper_title,
            "chunk_index": self.chunk_index,
            "authors": self.authors,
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


def chunk_paper(paper: ParsedPaper, chunk_size: int = 5000) -> list[Chunk]:
    """Split a parsed paper into chunks using DocumentChunking.

    Args:
        paper: A ParsedPaper with content and metadata.
        chunk_size: Target chunk size in characters (default 5000).

    Returns:
        List of Chunk objects, each inheriting paper metadata.
    """
    if not paper.content.strip():
        return []

    # Use Agno's DocumentChunking for section-aware splitting
    chunker = DocumentChunking(chunk_size=chunk_size)
    doc = Document(
        name=paper.title,
        content=paper.content,
    )
    chunked_docs = chunker.chunk(doc)

    # Build Chunk objects with inherited metadata
    meta = paper.metadata
    chunks: list[Chunk] = []
    for i, chunked_doc in enumerate(chunked_docs):
        chunks.append(
            Chunk(
                paper_title=paper.title,
                chunk_index=i,
                text=chunked_doc.content,
                authors=", ".join(meta.authors) if meta.authors else "",
                year=meta.year,
                domain=meta.domain,
                format=meta.format,
                filename=meta.filename,
                arxiv_id=meta.arxiv_id,
                doi=meta.doi,
                has_code=meta.has_code,
                has_tables=meta.has_tables,
                has_figures=meta.has_figures,
                word_count=meta.word_count,
                page_count=meta.page_count,
            )
        )

    return chunks


def chunk_papers(papers: list[ParsedPaper], chunk_size: int = 5000) -> list[Chunk]:
    """Chunk multiple papers.

    Args:
        papers: List of ParsedPaper objects.
        chunk_size: Target chunk size in characters.

    Returns:
        List of all chunks across all papers.
    """
    all_chunks: list[Chunk] = []
    for paper in papers:
        all_chunks.extend(chunk_paper(paper, chunk_size=chunk_size))
    return all_chunks
