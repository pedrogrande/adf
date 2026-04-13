# ADHD Research Pipeline

A multi-agent research system that discovers, evaluates, and synthesises ADHD research into actionable design implications for the Lif3 app.

Built with [Agno](https://docs.agno.com) and [SurrealDB](https://surrealdb.com).

---

## Architecture

```
Scout → Critic → Specialist → Critic (findings) → Connector → Translator ‖ Adversary
```

Six specialised agents operate in sequence, each writing to SurrealDB via the official [surrealmcp](https://github.com/surrealdb/surrealmcp) MCP server.

| Agent | Role |
|---|---|
| **Scout** | Discovers sources via Exa, ArXiv, and web search. INSERTs into `sources`, RELATEs to `attributes`. |
| **Critic** | Quality gates. Assigns `credibility_score` and `strength_of_evidence`. Approves or rejects. |
| **Specialist** | Extracts discrete findings from approved sources. Creates graph edges for contradictions and support. |
| **Connector** | Synthesises findings per ADHD attribute. Identifies clusters, tensions, and compound effects. |
| **Translator** | Converts findings to `"Because [X], the interface must [Y], measured by [Z]"` design implications. |
| **Adversary** | Challenges synthesis outputs. Can downgrade `research_confidence`. Flags overreach. |

---

## Database

**SurrealDB** running locally via Docker. Namespace: `adhd_research`, Database: `research`.

### Tables

| Table | Type | Description |
|---|---|---|
| `sources` | Document | Bibliographic records found by Scout |
| `attributes` | Document | The 59 ADHD attributes (seeded, stable IDs) |
| `findings` | Document | Discrete citable claims extracted from sources |
| `source_attributes` | **Graph edge** | `sources → attributes` (replaces junction table) |
| `finding_attributes` | **Graph edge** | `findings → attributes` |
| `finding_contradicts` | **Graph edge** | `findings → findings` (tension map) |
| `finding_supports` | **Graph edge** | `findings → findings` (corroboration) |
| `synthesis_runs` | Document | Versioned synthesis outputs from Connector |
| `agent_runs` | Document | Immutable audit log (UPDATE/DELETE blocked at schema level) |

Native SurrealDB graph relations are used throughout — no UUID junction arrays. Query example:

```surql
-- All findings for an attribute
SELECT <-finding_attributes<-findings.* FROM attributes:`working_memory_deficit`;

-- What attributes does a source cover?
SELECT ->source_attributes->attributes.{ name, category } FROM sources:some_id;

-- Tension map for a finding
SELECT ->finding_contradicts->findings.{ id, claim } FROM findings:some_id;
```

---

## Files

```
adhd_project_files/
    schema.surql          SurrealQL DDL definitions
    apply_schema.py       Applies schema.surql via Python SDK (run once)
    seed_attributes.py    Seeds the 59 ADHD attributes (idempotent)
    adhd_attributes.csv   Source data for the seed
    research_db_schema.json  Original schema specification

agents/research/
    db.py                 Connection factories (session DB, vector store, MCP tools)
    shared.py             Shared session DB instance
    scout.py              Scout agent
    critic.py             Critic agent
    specialist.py         Specialist agent
    connector.py          Connector agent
    translator.py         Translator agent
    adversary.py          Adversary agent
    workflow.py           Pipeline orchestration + Workflow registration
    __init__.py           Package exports
```

---

## Setup

### 1. Start SurrealDB

```bash
docker compose up -d surrealdb
```

> `docker-compose.yml` pins SurrealDB to `v2.4.1` to match the local `surreal` CLI (2.4.1).
> If you upgrade the CLI, update the image tag in `docker-compose.yml` to match.

### 2. Apply the schema

```bash
python adhd_project_files/apply_schema.py
# → 115 statements applied, 0 errors.
```

> The `surreal sql` CLI reads stdin line-by-line, which breaks multi-line `ASSERT` statements.
> `apply_schema.py` connects via the Python SDK and executes each statement correctly.

### 3. Seed the 59 ADHD attributes

```bash
python adhd_project_files/seed_attributes.py
# → Seeded 59 attributes, skipped 0 (already exist).
```

### 4. Pull the SurrealDB MCP server image

```bash
docker pull surrealdb/surrealmcp:latest
```

This is used by every agent as a stdio MCP tool — they spawn Docker containers on demand.

### 5. Verify

```bash
surreal sql --conn ws://localhost:8000 --user root --pass root --ns adhd_research --db research
> INFO FOR DB;
> SELECT count() FROM attributes GROUP ALL;
```

---

## Running the Pipeline

### Prerequisites

1. **Start SurrealDB** (Docker must be running):

```bash
docker compose up -d surrealdb
```

2. **Apply the schema** (first time only, or after wiping the DB):

```bash
cd adhd_project_files
python apply_schema.py
```

3. **Set environment variables** — create a `.env` file in the project root (or export in shell):

```
export EXA_API_KEY=your_exa_api_key_here SURREALDB_URL=ws://localhost:8000 SURREALDB_USER=root SURREALDB_PASS=root SURREALDB_NS=adhd_research SURREALDB_DB=research
```

The `EXA_API_KEY` is required — Scout uses Exa for semantic web search. Get one at https://exa.ai.

### Run the pipeline

```bash
python run_pipeline.py --topic "working memory deficits in ADHD adults"
```

With a custom source count:

```bash
python run_pipeline.py --topic "task switching difficulties in ADHD" --max-sources 8
```

### Checking results in SurrealDB

Connect to the live DB to inspect what was written:

```bash
surreal sql --conn ws://localhost:8000 --user root --pass root --ns adhd_research --db research
```

Useful queries:

```surql
-- All sources written this session
SELECT id, title, credibility_score, status, created_at FROM sources ORDER BY created_at DESC;

-- Pipeline run log
SELECT id, topic, sources_discovered, sources_approved, started_at, runtime_seconds FROM pipeline_runs ORDER BY started_at DESC;

-- Agent action audit log
SELECT agent_id, action_type, created_at FROM agent_runs ORDER BY created_at DESC LIMIT 20;
```

---

## Embeddings (Vector Search)

Source abstracts and finding claims can be embedded for semantic retrieval using the local Ollama model `embeddinggemma:300m` — no OpenAI dependency.

```python
from agents.research.db import make_research_knowledge

knowledge = make_research_knowledge()  # requires SurrealDB to be running
knowledge.insert(text="ADHD and working memory...")
```

---

## Environment Variables

Set in `.env` at the project root:

```
EXA_API_KEY=your_exa_api_key_here
SURREALDB_URL=ws://localhost:8000
SURREALDB_USER=root
SURREALDB_PASS=root
SURREALDB_NS=adhd_research
SURREALDB_DB=research
```

---

## Human Review Gate

Synthesis runs are not considered final until `human_approved = true`. Query pending runs:

```surql
SELECT id, connector_agent_id, adversary_notes, created_at
FROM synthesis_runs
WHERE human_approved = false AND adversary_reviewed = true;
```

Approve a run after review:

```surql
UPDATE synthesis_runs:run_id SET human_approved = true;
```

---

## Attribute IDs

All 59 attributes use stable slug IDs derived from their names, e.g.:

| Attribute name | Record ID |
|---|---|
| Working Memory Deficit | `attributes:working_memory_deficit` |
| Rejection Sensitive Dysphoria | `attributes:rejection_sensitive_dysphoria` |
| Time Blindness | `attributes:time_blindness` |
| Hyperfocus | `attributes:hyperfocus` |

Query all attributes by category:

```surql
SELECT id, name, lif3_relevance_score, research_confidence
FROM attributes WHERE category = "cognitive_challenge"
ORDER BY lif3_relevance_score DESC;
```
