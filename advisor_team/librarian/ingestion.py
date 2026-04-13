"""
Librarian Ingestion Workflow.

Processes files from the ingestion_queue and registers them in document_registry.
5-step workflow: Parse Path → Parse Frontmatter → Classify → Extract Metadata → Index → Register
"""

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

import psycopg
import yaml
from agno.agent import Agent
from agno.db.postgres import PostgresDb
from agno.knowledge.reader.markdown_reader import MarkdownReader
from agno.knowledge.reader.pdf_reader import PDFReader
from agno.models.ollama import Ollama
from agno.tools.local_file_system import LocalFileSystemTools
from agno.workflow.step import Step, StepInput, StepOutput
from agno.workflow.workflow import Workflow

from advisor_team.librarian.models import (
    AIInvolvementLevel,
    AuthorType,
    ContentType,
    DocumentRecord,
    EpistemicStatus,
    IngestionResult,
    LifecycleState,
)
from advisor_team.shared import DB_URL, librarian_knowledge

# ── Configuration ──────────────────────────────────────────────────────────────

KNOWLEDGE_ROOT = os.getenv("LIBRARIAN_WATCH_ROOT", "/Users/peteargent/knowledge")
DB_URL_PSYCOPG = DB_URL.replace("postgresql+psycopg://", "postgresql://")

# ── Database Helpers ─────────────────────────────────────────────────────────────


def get_connection():
    """Get a database connection."""
    return psycopg.connect(DB_URL_PSYCOPG)


def get_pending_files() -> list[dict]:
    """Fetch all pending files from the ingestion queue."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, file_path, event_type
                FROM ingestion_queue
                WHERE status = 'pending'
                ORDER BY enqueued_at ASC
                """
            )
            columns = [desc[0] for desc in cur.description]
            return [dict(zip(columns, row)) for row in cur.fetchall()]


def mark_processing(queue_id: str) -> None:
    """Mark a queue item as processing."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE ingestion_queue SET status = 'processing' WHERE id = %s",
                (queue_id,),
            )
            conn.commit()


def mark_completed(queue_id: str, doc_id: str) -> None:
    """Mark a queue item as completed."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ingestion_queue
                SET status = 'completed', doc_id = %s, processed_at = NOW()
                WHERE id = %s
                """,
                (doc_id, queue_id),
            )
            conn.commit()


def mark_failed(queue_id: str, error_message: str) -> None:
    """Mark a queue item as failed."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ingestion_queue
                SET status = 'failed', error_message = %s
                WHERE id = %s
                """,
                (error_message, queue_id),
            )
            conn.commit()


def upsert_document(record: dict) -> str:
    """Insert or update a document record, returning the doc_id."""
    doc_id = str(uuid4())
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO document_registry (
                    doc_id, title, file_path, author_type, ai_involvement_level,
                    ai_involvement_description, ai_session_log, ai_involvement_score,
                    epistemic_status, content_type, lifecycle_state, tags, description,
                    author, source_url, retrieval_date, discovery_context, agent_id,
                    model, run_id, reviewed_by, review_outcome, freshness_policy,
                    superseded_by, supersedes, related_to, vector_indexed,
                    frontmatter_present, frontmatter_fields_inferred
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (file_path) DO UPDATE SET
                    title = EXCLUDED.title,
                    author_type = EXCLUDED.author_type,
                    ai_involvement_level = EXCLUDED.ai_involvement_level,
                    ai_involvement_description = EXCLUDED.ai_involvement_description,
                    ai_session_log = EXCLUDED.ai_session_log,
                    ai_involvement_score = EXCLUDED.ai_involvement_score,
                    epistemic_status = EXCLUDED.epistemic_status,
                    content_type = EXCLUDED.content_type,
                    lifecycle_state = EXCLUDED.lifecycle_state,
                    tags = EXCLUDED.tags,
                    description = EXCLUDED.description,
                    author = EXCLUDED.author,
                    source_url = EXCLUDED.source_url,
                    retrieval_date = EXCLUDED.retrieval_date,
                    discovery_context = EXCLUDED.discovery_context,
                    agent_id = EXCLUDED.agent_id,
                    model = EXCLUDED.model,
                    run_id = EXCLUDED.run_id,
                    reviewed_by = EXCLUDED.reviewed_by,
                    review_outcome = EXCLUDED.review_outcome,
                    freshness_policy = EXCLUDED.freshness_policy,
                    superseded_by = EXCLUDED.superseded_by,
                    supersedes = EXCLUDED.supersedes,
                    related_to = EXCLUDED.related_to,
                    vector_indexed = EXCLUDED.vector_indexed,
                    frontmatter_present = EXCLUDED.frontmatter_present,
                    frontmatter_fields_inferred = EXCLUDED.frontmatter_fields_inferred,
                    last_indexed_at = NOW()
                RETURNING doc_id
                """,
                (
                    doc_id,
                    record.get("title"),
                    record.get("file_path"),
                    record.get("author_type"),
                    record.get("ai_involvement_level"),
                    record.get("ai_involvement_description"),
                    record.get("ai_session_log"),
                    record.get("ai_involvement_score"),
                    record.get("epistemic_status"),
                    record.get("content_type"),
                    record.get("lifecycle_state", "draft"),
                    record.get("tags", []),
                    record.get("description"),
                    record.get("author"),
                    record.get("source_url"),
                    record.get("retrieval_date"),
                    record.get("discovery_context"),
                    record.get("agent_id"),
                    record.get("model"),
                    record.get("run_id"),
                    record.get("reviewed_by"),
                    record.get("review_outcome", "not_reviewed"),
                    record.get("freshness_policy", "permanent"),
                    record.get("superseded_by"),
                    record.get("supersedes"),
                    record.get("related_to", []),
                    record.get("vector_indexed", False),
                    record.get("frontmatter_present", False),
                    record.get("frontmatter_fields_inferred", []),
                ),
            )
            result = cur.fetchone()
            conn.commit()
            return str(result[0]) if result else doc_id


# ── Step 0a: Parse Path ──────────────────────────────────────────────────────────


def parse_path(step_input: StepInput) -> StepOutput:
    """
    Extract top_dir and subdir from file path.
    Apply path inference rules.
    """
    file_path = step_input.input.get("file_path")
    if not file_path:
        return StepOutput(content={"error": "No file_path provided"}, success=False)

    path = Path(file_path)
    relative_path = path.relative_to(KNOWLEDGE_ROOT) if path.is_absolute() else path
    parts = relative_path.parts

    # Default values
    author_type_hint: str = "ai_collaborated"  # Default for work-product
    default_epistemic_status: str = "draft"
    is_external: bool = False
    is_pdf: bool = path.suffix.lower() == ".pdf"

    # Parse path
    if len(parts) >= 2:
        top_dir = parts[0]  # 'external' or 'work-product'
        subdir = parts[1]  # 'exploratory', 'draft', 'working', 'reference'

        # External directory
        if top_dir == "external":
            is_external = True
            author_type_hint = "external"

        # Epistemic status from subdir
        epistemic_map = {
            "exploratory": "exploratory",
            "draft": "draft",
            "working": "working",
            "reference": "reference" if is_external else "established",
        }
        default_epistemic_status = epistemic_map.get(subdir, "draft")

    # PDF files are always external
    if is_pdf:
        is_external = True
        author_type_hint = "external"

    return StepOutput(
        content={
            "file_path": file_path,
            "author_type_hint": author_type_hint,
            "default_epistemic_status": default_epistemic_status,
            "is_external": is_external,
            "is_pdf": is_pdf,
        }
    )


# ── Step 0b: Parse Frontmatter ───────────────────────────────────────────────────


def parse_frontmatter(step_input: StepInput) -> StepOutput:
    """
    Read file and extract YAML frontmatter.
    Merge with path hints; frontmatter wins on conflicts.
    """
    previous = step_input.previous_step_content
    file_path = previous.get("file_path")

    if not file_path:
        return StepOutput(
            content={"error": "No file_path from previous step"}, success=False
        )

    try:
        with open(file_path, "rb") as f:
            content = f.read().decode("utf-8", errors="replace")
    except Exception as e:
        return StepOutput(content={"error": f"Failed to read file: {e}"}, success=False)

    # Extract frontmatter
    frontmatter: dict[str, Any] = {}
    remaining_content = content
    frontmatter_present = False

    frontmatter_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
    if frontmatter_match:
        frontmatter_present = True
        try:
            frontmatter = yaml.safe_load(frontmatter_match.group(1)) or {}
            remaining_content = content[frontmatter_match.end() :]
        except yaml.YAMLError:
            pass  # Invalid frontmatter, treat as no frontmatter

    # Merge with path hints (frontmatter wins)
    merged = {
        "author_type": previous.get("author_type_hint"),
        "epistemic_status": previous.get("default_epistemic_status"),
        "is_external": previous.get("is_external"),
        "is_pdf": previous.get("is_pdf"),
        "file_path": file_path,
        "frontmatter_present": frontmatter_present,
        "frontmatter_fields_inferred": [],
    }

    # Track which fields were inferred (not from frontmatter)
    inferred_fields = ["author_type", "epistemic_status"]

    # Apply frontmatter overrides
    for key in [
        "title",
        "ai_involvement_level",
        "ai_involvement_description",
        "ai_session_log",
        "ai_involvement_score",
        "content_type",
        "tags",
        "description",
        "author",
        "source_url",
        "retrieval_date",
        "discovery_context",
        "agent_id",
        "model",
        "run_id",
        "freshness_policy",
        "supersedes",
        "related_to",
    ]:
        if key in frontmatter:
            merged[key] = frontmatter[key]
            if key in inferred_fields:
                inferred_fields.remove(key)

    # Handle ai_involvement_level mapping to author_type for work-product
    if "ai_involvement_level" in frontmatter and not merged.get("is_external"):
        level = frontmatter["ai_involvement_level"]
        level_to_author = {
            5: "human",
            4: "ai_verified",
            3: "ai_assisted",
            2: "ai_collaborated",
            1: "ai_curated",
        }
        merged["author_type"] = level_to_author.get(level, "ai_collaborated")
        if "author_type" in inferred_fields:
            inferred_fields.remove("author_type")

    merged["frontmatter_fields_inferred"] = inferred_fields
    merged["remaining_content"] = remaining_content[
        :2000
    ]  # First 2000 chars for classification
    merged["content_preview"] = remaining_content[
        :500
    ]  # First 500 chars for metadata extraction

    return StepOutput(content=merged)


# ── Ingestion Agent ───────────────────────────────────────────────────────────────

ingestion_agent = Agent(
    name="Ingestion Agent",
    id="ingestion_agent",
    model=Ollama(id="minimax-m2.7:cloud"),
    tools=[
        LocalFileSystemTools(target_directory=KNOWLEDGE_ROOT, enable_write_file=False)
    ],
    instructions=[
        "You are a document classification and metadata extraction agent.",
        "Analyze document content and metadata to classify and extract structured information.",
        "Always respond with valid JSON matching the requested schema.",
        "Be conservative: if uncertain, use default values and note uncertainty in tags.",
    ],
    markdown=False,
)


# ── Step 1: Classify ─────────────────────────────────────────────────────────────


def classify_document(step_input: StepInput) -> StepOutput:
    """
    Classify document: author_type, ai_involvement_level, epistemic_status,
    content_type, lifecycle_state, tags.
    """
    previous = step_input.previous_step_content

    if previous.get("error"):
        return StepOutput(content=previous, success=False)

    prompt = f"""
Classify this document and respond with a JSON object containing:
- author_type: one of {["human", "ai_verified", "ai_assisted", "ai_collaborated", "ai_curated", "agent_autonomous", "external"]}
- ai_involvement_level: integer 1-5 (only for work-product, null for external)
- epistemic_status: one of {["exploratory", "draft", "working", "established", "reference"]}
- content_type: one of {["design_doc", "implementation_plan", "test_plan", "test_report", "research_summary", "opportunity_card", "strategy_doc", "meeting_notes", "personal_notes", "ideas_log", "decision_log", "agent_output", "chat_history", "retrospective", "external_article", "academic_paper", "industry_report", "template", "reference_doc", "schema_doc", "readme"]}
- lifecycle_state: one of {["draft", "in_progress", "active", "under_review", "archived", "superseded", "evergreen"]}
- tags: array of relevant tags

Context from path inference:
- author_type_hint: {previous.get("author_type")}
- epistemic_status_hint: {previous.get("epistemic_status")}
- is_external: {previous.get("is_external")}
- frontmatter_present: {previous.get("frontmatter_present")}
- frontmatter_ai_involvement_level: {previous.get("ai_involvement_level")}

Document content (first 2000 chars):
{previous.get("remaining_content", "")}

Rules:
1. If work-product and no ai_involvement_level detected, default to 2 and add "ai_involvement_unconfirmed" to tags
2. Trust frontmatter values over inferred values
3. Respond ONLY with the JSON object, no other text
"""

    try:
        response = ingestion_agent.run(prompt)
        import json

        classification = json.loads(response.content)

        # Apply rule: work-product without ai_involvement_level
        if (
            not previous.get("is_external")
            and classification.get("ai_involvement_level") is None
        ):
            classification["ai_involvement_level"] = 2
            tags = classification.get("tags", [])
            if "ai_involvement_unconfirmed" not in tags:
                tags.append("ai_involvement_unconfirmed")
            classification["tags"] = tags

        # Merge with previous step data
        result = {**previous, **classification}
        return StepOutput(content=result)

    except Exception as e:
        return StepOutput(
            content={**previous, "error": f"Classification failed: {e}"}, success=False
        )


# ── Step 2: Extract Metadata ───────────────────────────────────────────────────────


def extract_metadata(step_input: StepInput) -> StepOutput:
    """
    Extract metadata: title, source_url, retrieval_date, discovery_context,
    author, agent_id, model, run_id, freshness_policy.
    """
    previous = step_input.previous_step_content

    if previous.get("error"):
        return StepOutput(content=previous, success=False)

    prompt = f"""
Extract metadata from this document and respond with a JSON object containing:
- title: document title (inferred from content if not in frontmatter)
- source_url: source URL for external documents (null for work-product)
- retrieval_date: ISO date when document was retrieved/imported
- discovery_context: why/how this document was found
- author: author name (defaults to 'user' for human work-product)
- agent_id: ID of producing agent (for agent_autonomous only)
- model: model used to generate (for agent_autonomous only)
- run_id: session/run ID (for agent_autonomous only)
- freshness_policy: one of {["permanent", "review_after_30_days", "review_after_90_days", "review_after_1_year"]}

Context:
- author_type: {previous.get("author_type")}
- is_external: {previous.get("is_external")}
- frontmatter_title: {previous.get("title")}
- frontmatter_source_url: {previous.get("source_url")}
- frontmatter_author: {previous.get("author")}

Document content (first 500 chars):
{previous.get("content_preview", "")}

Rules:
1. For external documents without source_url, set source_url to "unknown" and add "source_url_unknown" to ingestion_notes
2. Respond ONLY with the JSON object, no other text
"""

    try:
        response = ingestion_agent.run(prompt)
        import json

        metadata = json.loads(response.content)

        # Apply rule: external without source_url
        ingestion_notes = previous.get("ingestion_notes", "")
        if previous.get("is_external") and not metadata.get("source_url"):
            metadata["source_url"] = "unknown"
            ingestion_notes += "source_url_unknown; "

        metadata["ingestion_notes"] = ingestion_notes.strip()

        # Merge with previous step data
        result = {**previous, **metadata}
        return StepOutput(content=result)

    except Exception as e:
        return StepOutput(
            content={**previous, "error": f"Metadata extraction failed: {e}"},
            success=False,
        )


# ── Step 3: Index ───────────────────────────────────────────────────────────────────


def index_document(step_input: StepInput) -> StepOutput:
    """
    Index document content in vector database.
    .md files: MarkdownReader
    .pdf files: PDFReader
    """
    previous = step_input.previous_step_content

    if previous.get("error"):
        return StepOutput(content=previous, success=False)

    file_path = previous.get("file_path")
    is_pdf = previous.get("is_pdf", False)
    vector_indexed = False

    try:
        if is_pdf:
            librarian_knowledge.insert(path=Path(file_path), reader=PDFReader())
        else:
            librarian_knowledge.insert(path=Path(file_path), reader=MarkdownReader())
        vector_indexed = True
    except Exception as e:
        # Log failure but don't fail the workflow
        print(f"[ingestion] Indexing failed for {file_path}: {e}")

    result = {**previous, "vector_indexed": vector_indexed}
    return StepOutput(content=result)


# ── Step 4: Register ───────────────────────────────────────────────────────────────


def register_document(step_input: StepInput) -> StepOutput:
    """
    Construct IngestionResult, validate via Pydantic, and write to database.
    """
    previous = step_input.previous_step_content

    if previous.get("error"):
        return StepOutput(content=previous, success=False)

    try:
        # Build record for database
        record = {
            "title": previous.get("title", Path(previous["file_path"]).stem),
            "file_path": previous["file_path"],
            "author_type": previous.get("author_type", "ai_collaborated"),
            "ai_involvement_level": previous.get("ai_involvement_level"),
            "ai_involvement_description": previous.get("ai_involvement_description"),
            "ai_session_log": previous.get("ai_session_log"),
            "ai_involvement_score": previous.get("ai_involvement_score"),
            "epistemic_status": previous.get("epistemic_status", "draft"),
            "content_type": previous.get("content_type", "personal_notes"),
            "lifecycle_state": previous.get("lifecycle_state", "draft"),
            "tags": previous.get("tags", []),
            "description": previous.get("description"),
            "author": previous.get("author"),
            "source_url": previous.get("source_url"),
            "retrieval_date": previous.get("retrieval_date"),
            "discovery_context": previous.get("discovery_context"),
            "agent_id": previous.get("agent_id"),
            "model": previous.get("model"),
            "run_id": previous.get("run_id"),
            "freshness_policy": previous.get("freshness_policy", "permanent"),
            "vector_indexed": previous.get("vector_indexed", False),
            "frontmatter_present": previous.get("frontmatter_present", False),
            "frontmatter_fields_inferred": previous.get(
                "frontmatter_fields_inferred", []
            ),
        }

        # Validate via Pydantic
        ingestion_result = IngestionResult(
            doc_id=str(uuid4()),  # Temporary, will be replaced by DB
            file_path=record["file_path"],
            author_type=record["author_type"],
            ai_involvement_level=record.get("ai_involvement_level"),
            epistemic_status=record["epistemic_status"],
            content_type=record["content_type"],
            lifecycle_state=record["lifecycle_state"],
            tags=record["tags"],
            source_url=record.get("source_url"),
            discovery_context=record.get("discovery_context"),
            vector_indexed=record["vector_indexed"],
            frontmatter_present=record["frontmatter_present"],
            frontmatter_fields_inferred=record["frontmatter_fields_inferred"],
            ingestion_notes=previous.get("ingestion_notes", "Successfully ingested"),
        )

        # Write to database
        doc_id = upsert_document(record)

        result = {
            **previous,
            "doc_id": doc_id,
            "ingestion_result": ingestion_result.model_dump(),
        }
        return StepOutput(content=result)

    except Exception as e:
        return StepOutput(
            content={**previous, "error": f"Registration failed: {e}"}, success=False
        )


# ── Workflow Definition ───────────────────────────────────────────────────────────────

ingestion_workflow = Workflow(
    name="Librarian Ingestion Pipeline",
    description="5-step workflow to ingest, classify, and register documents",
    db=PostgresDb(db_url=DB_URL),
    steps=[
        Step(name="parse_path", executor=parse_path),
        Step(name="parse_frontmatter", executor=parse_frontmatter),
        Step(name="classify", executor=classify_document),
        Step(name="extract_metadata", executor=extract_metadata),
        Step(name="index", executor=index_document),
        Step(name="register", executor=register_document),
    ],
)


# ── Main Entry Point ───────────────────────────────────────────────────────────────


def process_queue():
    """Process all pending files in the ingestion queue."""
    pending = get_pending_files()

    if not pending:
        print("[ingestion] No pending files in queue")
        return

    print(f"[ingestion] Processing {len(pending)} pending files")

    for item in pending:
        queue_id = item["id"]
        file_path = item["file_path"]

        print(f"[ingestion] Processing: {file_path}")
        mark_processing(queue_id)

        try:
            result = ingestion_workflow.run(input={"file_path": file_path})

            # WorkflowRunOutput — get content from the last completed step
            step_results = result.step_results or []
            output = {}
            if step_results:
                last = step_results[-1]
                output = last.content if isinstance(last.content, dict) else {}

            if output.get("error"):
                mark_failed(queue_id, output["error"])
                print(f"[ingestion] Failed: {output['error']}")
            else:
                doc_id = output.get("doc_id")
                mark_completed(queue_id, doc_id)
                print(f"[ingestion] Completed: {doc_id}")

        except Exception as e:
            mark_failed(queue_id, str(e))
            print(f"[ingestion] Error: {e}")


if __name__ == "__main__":
    process_queue()
