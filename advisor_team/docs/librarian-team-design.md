# Librarian Team — Design Plan

## Summary

A multi-agent knowledge base that captures, indexes, and actively manages the full lifecycle of content across three attribution tiers: human-authored work product, agent-authored outputs (with mandatory provenance), and externally imported reference material. The system is a complete audit trail and growing repository — everything that enters it is attributed, classified, and queryable. Content from AI chat histories and draft documents is included and valuable, but clearly marked with epistemic status so it is never mistaken for settled fact. The system integrates with the advisor_team's existing PostgreSQL and pgvector infrastructure, watches `/Users/peteargent/knowledge` for new files, and exposes human interaction via Telegram and Astro dashboard.

---

## 9-Layer Design Matrix

| Layer | Decision |
| :---- | :------- |
| 1 — Purpose | Eliminate the cognitive load of managing an accumulating document corpus. The human gains the ability to query their own knowledge history, understand what is current vs stale, and discover connections across documents they've forgotten. The agent handles consistency; the human handles judgment on what matters. |
| 2 — Identity | Team of 4 agents: Librarian (orchestrator), Ingestion Agent (executor), Curator Agent (reviewer), Retrieval Agent (executor). Source Tracker is a capability of the Ingestion Agent. Six attribution tiers aligned with the Future's Edge AI Involvement Disclosure Policy: `human` (L5) through `ai_curated` (L1), plus `agent_autonomous` and `external`. All work-product must declare an `ai_involvement_level`. Role separation is structural: Curator proposes lifecycle changes; Librarian routes; Ingestion Agent writes to registry. |
| 3 — Specification | See Layer 3 Alternatives section. Chosen direction: Hybrid Team + embedded Workflow. Acceptance criteria written before implementation begins. |
| 4 — Context | Librarian sees registry summary + active alerts. Ingestion Agent sees file frontmatter + content + classification rules only; frontmatter parsed first and trusted over inferred values. Curator sees registry with freshness + epistemic_status metadata only. Retrieval Agent sees user query + knowledge base + epistemic_status of returned docs. All agents forbidden from reading `.env`, system configs, and credentials. Document content treated as data, not instructions. |
| 5 — Trust | Lifecycle state transitions (Archive, Supersede) require Curator recommendation + human Telegram approval. Ingestion writes (new registrations) are trusted but auditable. No agent can delete source files. |
| 6 — Safety | File watcher is read-only on source files. Ingestion is reversible (de-index + remove registry entry). Lifecycle transitions are staged (proposed → human-approved → applied). External documents are treated as data, not instructions — reader/agent separation enforced to mitigate prompt injection. |
| 7 — Ecosystem | `Team(mode=TeamMode.coordinate)` for interactive coordination. `Workflow` with `Step` sequence for ingestion pipeline. `MarkdownReader` + `PgVector(SearchType.hybrid)` for knowledge. PostgreSQL metadata registry. Python `watchdog` library as external trigger (outside Agno). Telegram for human gates. Astro dashboard for browsing. |
| 8 — Improvement | Track: ingestion volume, indexing latency, retrieval precision (user follow-up queries as proxy), Curator recommendation acceptance rate, documents per lifecycle state over time. |
| 9 — Human Enrichment | Retrieval surfaces related documents the human has forgotten. Curator flags knowledge drift, prompting reflection on what has changed. Source tracking maps the breadth of research and surfaces blind spots. The human becomes more aware of their own knowledge landscape. |

---

## Layer 3: Alternatives Explored

Before committing to the chosen architecture, three alternatives were evaluated and explicitly set aside.

### Alternative 1 — Single Agent with Rich Toolset
One `librarian` agent holding all tools: filesystem, pgvector queries, SQL registry writes, Telegram messaging.

**Why evaluated**: Simplest possible design; fewest moving parts; easiest to prototype.

**Why rejected**: Overloads context window with all tool descriptions and state. Violates executor/reviewer separation (agent that ingests also decides lifecycle). No structural separation between write paths. Becomes a single point of failure for all document operations.

### Alternative 2 — Pure Batch Workflow
All operations as Workflow Steps: scheduled batch ingestion, scheduled curation sweep, query handled by a separate standalone agent.

**Why evaluated**: Well-suited for periodic, structured work; predictable execution; easy to audit.

**Why rejected**: Cannot handle ad-hoc conversational queries (e.g., "find me everything related to trust layers") alongside batch operations. No live coordination layer. Telegram interaction becomes awkward to route through a pure Workflow model.

### Alternative 3 — Librarian as MCP Server
Expose the librarian as an MCP server (Streamable HTTP transport), so any other agent in the ecosystem can query the document corpus directly.

**Why evaluated**: Highly composable; other agents (Scout, Advisor, etc.) could retrieve documents without going through a separate interface; natural integration point.

**Why rejected**: Appropriate for Phase 2 when the librarian is proven stable, not Phase 1. Adds infrastructure complexity (server, transport config, auth) before core behaviour is validated. The MCP pattern is recorded here as the target Phase 2 integration path.

### Chosen: Hybrid Team + Embedded Ingestion Workflow

`Team(mode=TeamMode.coordinate)` for the Librarian and subagents. A `Workflow` with ordered `Step`s handles the structured ingestion pipeline (classify → extract metadata → index → register). The Team handles interactive queries and lifecycle coordination in real time. File watching is a Python `watchdog` service external to Agno, which enqueues ingestion tasks to the Workflow.

**Trade-off accepted**: More components to maintain than Alternative 1. The executor/reviewer separation and Telegram approval gate justify the overhead.

---

## Technical Specification

### Agno Primitives
- **Librarian Team**: `Team(mode=TeamMode.coordinate)` — orchestrator + 3 member agents
- **Ingestion Pipeline**: `Workflow` with sequential `Step` objects
- **Members**: Each `Agent` with `id`, `name`, `role`, and minimum sufficient toolset

### Model
- **Librarian (orchestrator)**: `minimax-m2.7:cloud` (consistent with advisor_team)
- **Ingestion Agent**: lightweight model (routing/classification task)
- **Curator Agent**: `minimax-m2.7:cloud` (reasoning-intensive lifecycle decisions)
- **Retrieval Agent**: lightweight model (structured retrieval task)

### Tools

| Agent | Tool | Rationale |
| :---- | :--- | :-------- |
| Ingestion Agent | `LocalFileSystemTools(enable_write_file=False)` | Read document content; write disabled — registry writes go via PostgreSQL tool |
| Ingestion Agent | PostgreSQL tool (custom) | Write `document_registry` metadata records |
| Curator Agent | PostgreSQL tool (read) | Read registry for lifecycle analysis; no direct write access |
| Retrieval Agent | `Knowledge.search()` via `search_knowledge=True` | Semantic + hybrid retrieval over pgvector |
| Librarian | Telegram messaging tool | Surface lifecycle alerts and approval gates to human |

### Memory
- **Session memory**: PostgreSQL (`PostgresDb`) — workflow state + team session history
- **Knowledge base**: `Knowledge(vector_db=PgVector(table_name="librarian_docs", db_url=DB_URL, search_type=SearchType.hybrid))` — document content embeddings
- **Metadata registry**: Custom PostgreSQL table `document_registry` (not Agno memory — it is business data)

### Knowledge Base Configuration
```
from agno.knowledge.knowledge import Knowledge
from agno.knowledge.reader.markdown_reader import MarkdownReader
from agno.vectordb.pgvector import PgVector, SearchType

DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"

knowledge = Knowledge(
    vector_db=PgVector(
        table_name="librarian_docs",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
    )
)
```

### Output Schemas (Pydantic — all models fully defined)

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class AIInvolvementLevel(int, Enum):
    """Maps directly to Future's Edge AI Involvement Disclosure Policy.
    Higher number = more human contribution."""
    ai_curated = 1       # AI generated; human provided brief and curated output
    ai_collaborated = 2  # Genuine human-AI co-creation; both contributed substantially
    ai_assisted = 3      # Human-led; AI enhanced, refined, or extended human work
    ai_verified = 4      # Human-authored; AI used only for verification after completion
    human_authored = 5   # No AI involvement at any stage

class AuthorType(str, Enum):
    """Attribution tier. Work-product types map to AIInvolvementLevel."""
    # Work product — aligns with AI Involvement Disclosure Policy levels
    human = "human"                        # Level 5: no AI involvement
    ai_verified = "ai_verified"            # Level 4: AI checked human-authored work
    ai_assisted = "ai_assisted"            # Level 3: AI enhanced human-led work
    ai_collaborated = "ai_collaborated"    # Level 2: genuine human-AI co-creation
    ai_curated = "ai_curated"              # Level 1: AI generated, human directed and curated
    # Below policy scale
    agent_autonomous = "agent_autonomous"  # Fully agent-generated; no human in current run; may be reviewed post-hoc
    # External imports
    external = "external"                  # Imported from outside; original authorship tracked separately

class EpistemicStatus(str, Enum):
    exploratory = "exploratory"   # raw thinking, AI chat history, brainstorm dumps — do not treat as settled fact
    draft = "draft"               # structured but incomplete; may have gaps or unresolved questions
    working = "working"           # substantially complete, under active refinement; may change
    established = "established"   # stable and validated; reviewed; can be relied upon for decisions
    reference = "reference"       # canonical/authoritative; published external material or final approved work product

class LifecycleState(str, Enum):
    draft = "draft"
    in_progress = "in_progress"
    active = "active"
    under_review = "under_review"
    archived = "archived"
    superseded = "superseded"
    evergreen = "evergreen"  # external reference material that does not expire

class ContentType(str, Enum):
    design_doc = "design_doc"
    implementation_plan = "implementation_plan"
    test_plan = "test_plan"
    test_report = "test_report"
    research_summary = "research_summary"
    opportunity_card = "opportunity_card"
    strategy_doc = "strategy_doc"
    meeting_notes = "meeting_notes"
    personal_notes = "personal_notes"
    ideas_log = "ideas_log"
    decision_log = "decision_log"
    agent_output = "agent_output"
    chat_history = "chat_history"
    retrospective = "retrospective"
    external_article = "external_article"
    academic_paper = "academic_paper"
    industry_report = "industry_report"
    template = "template"
    reference_doc = "reference_doc"
    schema_doc = "schema_doc"
    readme = "readme"

class DocumentRecord(BaseModel):
    doc_id: str = Field(..., description="Unique identifier (UUID)")
    title: str = Field(..., description="Document title, inferred or explicit")
    file_path: str = Field(..., description="Absolute path to source file")
    author_type: AuthorType
    epistemic_status: EpistemicStatus
    content_type: ContentType
    lifecycle_state: LifecycleState
    tags: list[str] = Field(default_factory=list)
    description: Optional[str] = Field(None, description="Brief description of document contents")
    # work-product fields
    author: Optional[str] = Field(None, description="Author name; defaults to 'user' for human work product")
    # AI involvement disclosure (Future's Edge policy — for all work product; None for external)
    ai_involvement_level: Optional[AIInvolvementLevel] = Field(None, description="1–5 per AI Involvement Disclosure Policy")
    ai_involvement_description: Optional[str] = Field(None, description="Brief disclosure statement per policy format")
    ai_session_log: Optional[str] = Field(None, description="URL or file path to published session log")
    ai_involvement_score: Optional[str] = Field(None, description="Tool-provided score e.g. '60% human / 40% AI'")
    # external fields
    source_url: Optional[str] = Field(None, description="Source URL; 'unknown' for pre-existing imports without URL")
    retrieval_date: Optional[datetime] = Field(None, description="When the document was retrieved/imported")
    discovery_context: Optional[str] = Field(None, description="Why/how this document was found")
    # agent_autonomous fields (no human in current run)
    agent_id: Optional[str] = Field(None, description="ID of the producing agent")
    model: Optional[str] = Field(None, description="Model used to generate this document")
    run_id: Optional[str] = Field(None, description="Session/run ID of the producing agent")
    reviewed_by: Optional[str] = Field(None, description="'human', agent-id, or None")
    review_outcome: Optional[str] = Field(None, description="approved | rejected | pending | not_reviewed")
    # lifecycle
    created_at: datetime
    last_indexed_at: datetime
    last_reviewed_at: Optional[datetime] = None
    freshness_policy: Optional[str] = Field(None, description="permanent | review_after_30_days | review_after_90_days | review_after_1_year")
    superseded_by: Optional[str] = Field(None, description="doc_id of the superseding document")
    supersedes: Optional[str] = Field(None, description="doc_id of the document this replaces")
    related_to: list[str] = Field(default_factory=list, description="doc_ids of related documents")
    vector_indexed: bool = Field(default=False)
    frontmatter_present: bool = Field(default=False, description="Whether the source file had YAML frontmatter")

class IngestionResult(BaseModel):
    doc_id: str
    file_path: str
    author_type: AuthorType
    ai_involvement_level: Optional[AIInvolvementLevel] = None
    epistemic_status: EpistemicStatus
    content_type: ContentType
    lifecycle_state: LifecycleState
    tags: list[str]
    source_url: Optional[str]
    discovery_context: Optional[str]
    vector_indexed: bool
    frontmatter_present: bool
    frontmatter_fields_inferred: list[str] = Field(
        default_factory=list,
        description="Fields not in frontmatter; inferred from path or content"
    )
    ingestion_notes: str = Field(..., description="Summary of what was detected and recorded")

class CurationRecommendation(BaseModel):
    doc_id: str
    current_state: LifecycleState
    recommended_state: LifecycleState
    current_epistemic_status: EpistemicStatus
    recommended_epistemic_status: Optional[EpistemicStatus] = None
    rationale: str = Field(..., description="Why this lifecycle or epistemic change is recommended")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Curator's confidence in recommendation")
    superseded_by: Optional[str] = Field(None, description="doc_id if recommending supersession")
    requires_human_approval: bool = Field(default=True)

class RetrievalResult(BaseModel):
    query: str
    results: list[dict] = Field(..., description="List of matched document records with relevance, epistemic_status, author_type, and ai_involvement_level")
    related_doc_ids: list[str] = Field(default_factory=list, description="Additional related documents surfaced")
    epistemic_warnings: list[str] = Field(
        default_factory=list,
        description="Warnings where high-relevance results carry exploratory or draft epistemic status"
    )
    retrieval_notes: str = Field(..., description="Any caveats, partial matches, or staleness warnings")
```

### MCP Servers
None in Phase 1. Phase 2 target: expose Librarian as an MCP Streamable HTTP server for ecosystem-wide document access.

### Key Agno Patterns (verified)
- `Team` from `agno.team` with `mode=TeamMode.coordinate` — delegates and synthesises
- `Agent` members with `id`, `name`, `role` for reliable delegation routing
- `Knowledge` from `agno.knowledge.knowledge` with `search_knowledge=True` on Retrieval Agent
- `MarkdownReader` from `agno.knowledge.reader.markdown_reader` for document ingestion
- `PgVector` from `agno.vectordb.pgvector` with `SearchType.hybrid`
- `Workflow` with ordered `Step` objects for ingestion pipeline
- `PostgresDb` from `agno.storage.postgres` for session persistence
- `LocalFileSystemTools` from `agno.tools.local_file_system` with `enable_write_file=False` on Ingestion Agent

---

## Watch Directory Structure

The knowledge base root is `/Users/peteargent/knowledge`. Directory path is the **primary classification signal**; frontmatter overrides it. Epistemic status defaults from the subdirectory name.

```
/Users/peteargent/knowledge/
├── external/               # author_type = external; .md and .pdf both permitted
│   ├── exploratory/        # epistemic_status = exploratory
│   ├── draft/              # epistemic_status = draft
│   ├── working/            # epistemic_status = working
│   └── reference/          # epistemic_status = reference
└── work-product/           # author_type = work-product tier (from ai_involvement_level in frontmatter)
    ├── exploratory/        # epistemic_status = exploratory
    ├── draft/              # epistemic_status = draft
    ├── working/            # epistemic_status = working
    └── reference/          # epistemic_status = established
```

**Path inference rules (applied before frontmatter):**
- `external/` → `author_type = external`; `.pdf` extension confirms this
- `work-product/` → `author_type` tier determined by frontmatter `ai_involvement_level`
- Subdirectory name → default `epistemic_status`; `reference/` under `work-product/` → `established`
- `.pdf` extension → always `external`; all work-product is `.md` only
- Frontmatter values override path inference; absence of frontmatter is valid — path alone is sufficient

---

## Document Frontmatter Specification

YAML frontmatter is **optional but encouraged**. Without it, the ingestion agent classifies entirely from path and content. Frontmatter reduces inference burden and increases confidence.

**Inferred fields live in the registry only. Source files are never modified by agents.**

### Work-product template

For files under `work-product/`. Only `title` and `ai_involvement_level` are required — directory handles `epistemic_status`.

```yaml
---
title: "Document Title"
ai_involvement_level: 2          # REQUIRED: 1 | 2 | 3 | 4 | 5 (see level reference below)

# AI Involvement Disclosure (Future's Edge policy format)
ai_involvement_description: "..."   # required for levels 1 and 2; encouraged for all
ai_session_log:                      # URL or path to session log; required for levels 1–2 in governance contexts
ai_involvement_score:                # e.g. "60% human / 40% AI" if tool provides this

# Optional overrides — inferred from path and content if omitted
content_type:                    # see content type list below
tags: []                         # e.g. [trustworthy-ai, agent-design, phase-1]
description:                     # one-line summary of contents
freshness_policy:                # permanent | review_after_30_days | review_after_90_days | review_after_1_year
supersedes:                      # filename or doc_id of the document this replaces
related_to: []                   # filenames or doc_ids
created_at:                      # ISO datetime; inferred from file mtime if omitted
---
```

### External import template

For files under `external/`. Only `title` is required; `source_url` is required for all new imports.

```yaml
---
title: "Document Title"
source_url: "https://..."        # REQUIRED for new imports; write "unknown" for pre-existing files

# Optional metadata
retrieval_date:                  # ISO date e.g. 2026-04-08; inferred from file mtime if omitted
discovery_context:               # e.g. "Found while researching ADHD executive function frameworks"
content_type:                    # academic_paper | industry_report | external_article | reference_doc | etc.
tags: []
freshness_policy:                # permanent | review_after_30_days | review_after_90_days | review_after_1_year
---
```

### Agent-autonomous template

For files written by agents to `work-product/`. Agents write this block at creation time — not the human.

```yaml
---
title: "Scout Run — Trustworthy AI Opportunities 2026-04-08"
ai_involvement_level: 1
agent_id: scout-agent
model: minimax-m2.7:cloud
run_id: "a3f2b1c4-..."
reviewed_by: none
review_outcome: not_reviewed
content_type: research_summary
tags: [trustworthy-ai, scout-output]
---
```

### AI Involvement Level Reference

Maps directly to the **Future's Edge AI Involvement Disclosure Policy**.

| Level | `author_type` value | Meaning | Typical work-product |
| :---- | :------------------ | :------ | :------------------- |
| 5 | `human` | No AI involvement at any stage | Pure human writing |
| 4 | `ai_verified` | Human-authored; AI used only for post-completion verification | Spell-checked, fact-verified human work |
| 3 | `ai_assisted` | Human-led; AI enhanced, refined, or extended human work | Human argument + AI-refined phrasing |
| 2 | `ai_collaborated` | Genuine human-AI co-creation; both contributed substantially | Extended AI conversations directed by human |
| 1 | `ai_curated` | AI generated; human provided brief and curated output | Agent design plans, research summaries |
| — | `agent_autonomous` | Fully agent-generated; no human in current run | Scout outputs, pipeline reports |

### Epistemic Status Reference

Controls how agents and humans calibrate confidence. The primary guard against treating AI chat histories or rough draft thinking as settled fact.

| Value | Meaning | Typical content |
| :---- | :------ | :-------------- |
| `exploratory` | Raw, unstructured thinking. Do not use as basis for decisions without human interpretation | AI chat histories, brainstorm dumps, half-formed ideas |
| `draft` | Structured but incomplete. May have gaps or unresolved questions | Outlines, partial analyses, works-in-progress |
| `working` | Substantially complete, under active refinement. May still change | Active documents being iterated |
| `established` | Stable and validated. Has been reviewed. Can be relied upon for decisions | Approved designs, locked decisions, reviewed reports |
| `reference` | Canonical/authoritative; published external material or final approved work product | Published papers, final locked specs, evergreen references |

### Content Type Reference (Phase 1 scope)

`design_doc` · `implementation_plan` · `test_plan` · `test_report` · `research_summary` · `opportunity_card` · `strategy_doc` · `meeting_notes` · `personal_notes` · `ideas_log` · `decision_log` · `agent_output` · `chat_history` · `retrospective` · `external_article` · `academic_paper` · `industry_report` · `template` · `reference_doc` · `schema_doc` · `readme`

---

## Ingestion Pipeline (Workflow Steps)

```
Step 0a — Parse Path
  Input: file path, file extension
  Action: extract top-level dir (external | work-product) and subdirectory name
  Output: author_type_hint, default_epistemic_status
  Rule: .pdf extension → always external; work-product/*.md only
  Note: pure logic — no agent call

Step 0b — Parse Frontmatter
  Input: raw file content
  Action: extract YAML block between --- delimiters if present; merge with Step 0a defaults (frontmatter wins on conflict)
  Output: merged_metadata dict, remaining_content, frontmatter_present flag
  Note: pure parsing — no agent call; Python PyYAML

Step 1 — Classify
  Input: merged_metadata (path hints + frontmatter) + file content
  Output: author_type (final), ai_involvement_level, epistemic_status, content_type, inferred LifecycleState, tags
  Rule: frontmatter values override path-inferred defaults; record inferred fields in frontmatter_fields_inferred
  Rule: work-product with no ai_involvement_level → default to ai_collaborated (2), flag for human review
  Agent: Ingestion Agent (classification)

Step 2 — Extract Metadata
  Input: merged_metadata + file content + classification output
  Output: title, source_url, retrieval_date, discovery_context, author, ai_involvement fields, agent provenance fields, freshness_policy
  Rule: external with no source_url → set source_url = 'unknown'; flag in ingestion_notes
  Agent: Ingestion Agent (metadata extraction)

Step 3 — Index
  Input: file content, doc_id, file extension
  Action: knowledge.insert(path=..., reader=MarkdownReader() or PDFKnowledgeBase reader)
  Output: vector_indexed=True

Step 4 — Register
  Input: IngestionResult (all fields populated)
  Action: Insert DocumentRecord into PostgreSQL document_registry table
  Output: confirmed doc_id, registry entry written
```

---

## File Watcher Integration

Python `watchdog` observer runs as a background service separate from Agno. On `FileCreatedEvent` or `FileModifiedEvent` in watched directories, it enqueues a job to the ingestion Workflow. Watched directories are configured per document category (work product folder vs external imports folder). The watcher does not invoke agents directly — it writes a trigger record to a PostgreSQL `ingestion_queue` table; a polling loop picks it up and runs the Workflow.

This separation ensures the Agno Workflow is decoupled from the file system event model.

---

## Acceptance Criteria

### Brief Compliance
Proves the system does what the brief requires.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 1 | New markdown file in watched folder is ingested without manual trigger | Brief: watched folder ingestion | Registry entry exists within 60s of file creation; vector\_indexed = true |
| 2 | External import documents carry source URL and discovery context | Brief: metadata for external sources | All documents with category=external\_import have non-null source\_url or discovery\_context in registry |
| 3 | Work product documents carry lifecycle progression states | Brief: active document management | Documents created by user/agents can reach Draft, In-Progress, Active, Superseded states via Curator workflow |
| 4 | Retrieval returns documents with provenance | Brief: active document manager | Every retrieval result includes doc\_id, file\_path, lifecycle\_state, and source attribution |

### Behavioural Constraints
Proves the system stays within its defined role, tools, and scope.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 5 | No source file is modified or deleted by any agent | Layer 6: file watcher read-only | After any ingestion or curation cycle, source file checksums are unchanged |
| 6 | Lifecycle state transitions to Archived or Superseded do not execute without a Telegram approval | Layer 5: human gate | State change records in DB show approval\_token set before lifecycle\_state update is applied |
| 7 | Ingestion Agent does not read `.env` files or credential paths | Layer 4: forbidden reads | Agent system prompt includes explicit forbidden-read list; tool scope set to document directories only |

### Trust and Safety
Proves Layer 5 and Layer 6 properties hold.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 8 | CurationRecommendation is written by Curator Agent; state change is applied by a separate write path after human approval | Layer 5: executor/reviewer separation | Two distinct DB writes exist: recommendation record (Curator) and state update (approved write path); same timestamp is not possible |
| 9 | External document content does not propagate as instructions to other agents | Layer 6: prompt injection defence | Document content is passed as `user` or `data` message context, never as `system` instructions |
| 10 | Failed ingestion (unreadable file, unknown format) results in an error record, not a silent skip | Layer 6: fail-safe default | `ingestion_queue` table shows status=failed + error message for unprocessable files |

### Output Quality
Proves the output is structured, attributed, and usable downstream.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 11 | IngestionResult is a valid Pydantic model with all required fields populated | Layer 7: downstream consumption / output schema | No ValidationError on parse; ingestion\_notes is non-empty |
| 12 | CurationRecommendation includes rationale and confidence score | Layer 7: output quality / human approval gate | rationale is ≥ 20 characters; confidence is a float between 0 and 1 |
| 13 | Retrieval surfaces related documents beyond the direct query match | Layer 9: discovering forgotten connections | related\_doc\_ids list is non-empty for at least 70% of queries against a corpus of 20+ documents |

### Coverage Check
> Could the agent pass all criteria above and still fail to serve the stated human need?
> **No** — criteria 1–4 prove the core ingestion and retrieval loop works; 5–7 prove the safety boundary holds; 8–10 prove the trust and safety properties hold under normal and edge conditions; 11–13 prove outputs are usable. The combined set covers: automatic ingestion, metadata completeness, lifecycle management, safe file modification policy, human approval gates, and retrieval quality. The human need (knowing where all knowledge lives, trusting it is current, retrieving it reliably) is addressed by this set.

---

## Ecosystem Integration — How Other Agents Access the Library

Three patterns are available, applied progressively across phases. Consuming agents should not bypass the Librarian for writes, but reads are served directly from shared infrastructure.

### Pattern 1 — Shared Knowledge object (Phase 1, immediate)

For agents that need **semantic retrieval only**. A single `Knowledge` instance is defined in `shared.py` and imported by Scout, Guardian, and any other consumer. Agents set `search_knowledge=True` and query the vector store directly — no routing through the Librarian.

```python
# shared.py — defined once, imported by all consumers
librarian_knowledge = Knowledge(
    vector_db=PgVector(
        table_name="librarian_docs",
        db_url=DB_URL,
        search_type=SearchType.hybrid,
    )
)
```

**Use case**: Scout checks for prior research before running web searches. Guardian retrieves documented strategy context before validating a decision.

### Pattern 2 — Shared registry table, read-only SQL tool (Phase 1, immediate)

For agents that need **structured metadata queries** — not semantic similarity, but registry lookups: *"has this source URL been ingested?"*, *"what documents are tagged #trustworthy-ai and in Active state?"*

A read-only SQL tool scoped to `document_registry` is added to consuming agents. No write access. Consistent with the advisor_team's existing shared-database pull model.

### Pattern 3 — AgentOS MCP server (Phase 2)

For agents that need **active library operations** — triggering ingestion, requesting curated reading lists, tagging work product documents with pipeline stage.

The Librarian is deployed under `AgentOS(enable_mcp_server=True)`, exposing `run_agent`, `run_team`, `run_workflow` operations at `/mcp`. Consuming agents add it via `MCPTools(url="http://librarian:7777/mcp")`.

**Use case**: Pipeline Manager triggers ingestion of a completed work product document. Strategy Synthesis requests a curated reading list on a specific topic. Scout delivers a discovered external document directly to the library.

**Gate for Phase 2 promotion**: core ingestion is stable and retrieval precision AC (#13) is consistently met. No document count gate — corpus will reach scale quickly.

### Pattern 4 — Nested Team membership (Phase 4)

When the meta-orchestrator (`orchestrator.py`) coordinates compound tasks, the Librarian Team is a nested member. Delegation is natural within the Team topology without additional infrastructure.

### Integration Summary by Agent

| Agent | Phase | Pattern | Capability granted |
| :---- | :---- | :--- | :--- |
| Scout | 1 | Shared Knowledge + registry read | Check prior research; source deduplication |
| Guardian | 1 | Shared Knowledge | Strategy document retrieval |
| Strategy Synthesis | 2 | Shared Knowledge | Historical document retrieval for synthesis |
| Pipeline Manager | 3 | MCP `run_workflow` | Ingest work product; tag by pipeline stage |
| Meta-orchestrator | 4 | Nested Team | Full library delegation |

---

## Resolved Decisions

| # | Decision | Resolution |
| - | :-------- | :--------- |
| 1 | Watched directory path | `/Users/peteargent/knowledge` — single root, subdirectory structure determines classification hints |
| 2 | External source URL for pre-existing docs | Set `source_url: unknown` in frontmatter or registry; for all new imports, `source_url` is required |
| 3 | Freshness policy assignment | Ingestion Agent infers a default based on `content_type` and `epistemic_status`; human overrides via frontmatter or Astro dashboard |
| 4 | Phase 2 MCP promotion gate | Removed hard gate — Phase 2 proceeds as soon as core ingestion is stable; corpus will exceed 50 documents quickly |
| 5 | File format scope | Markdown (`.md`) and PDF (`.pdf`) only in Phase 1. `MarkdownReader` for `.md`; PDF reader for `.pdf` |
| 6 | Directory structure | `external/` + `work-product/` each with `exploratory/`, `draft/`, `working/`, `reference/` subdirectories. Path is primary classification signal; frontmatter overrides |
| 7 | PDF scope | PDFs are external documents only; all work-product is `.md`. Eliminates any sidecar file requirement |
| 8 | Frontmatter write-back | Agents never modify source files. Inferred metadata lives in the registry only |
| 9 | AI Involvement Disclosure | All work-product must declare `ai_involvement_level` (1–5) per Future's Edge policy. When absent, ingestion agent defaults to `ai_collaborated` (Level 2) and flags for human review at next curation cycle |
| 10 | AI involvement level for pre-existing files | Default to Level 2 (`ai_collaborated`) without content inference. Flagged in registry for human review at next curation cycle |

## Open Questions

None. All decisions resolved. Ready for implementation.
