# Citation Snowball Agent — Design Plan

## Summary

The Citation Snowball Agent performs backward citation traversal on sources that have passed the Critic gate in Stage 2. Given an approved source record, it retrieves the source's reference list via Semantic Scholar or OpenAlex APIs, checks each cited paper against the existing `sources` table, and queues net-new papers as Scout-compatible `ScoutOutputRecord` objects for re-entry into Stage 1. It serves researchers building the ADHD product by closing the systematic gap in keyword-only discovery: keyword search reliably surfaces recent work but misses foundational papers that appear in every major study's bibliography. The human need: complete literature coverage without manual reference-list mining.

---

## Architecture Improvements (not applicable — new agent)

---

## 9-Layer Design Matrix

| Layer | Decision |
| :---- | :------- |
| **1 — Purpose** | **Human need**: Keyword search (Scout Stage 1) reliably surfaces recent papers but misses seminal foundational work whose influence is transmitted through citation graphs, not keyword recurrence. Researchers building on an incomplete evidence base will systematically underweight landmark studies. **Human capability developed**: The researcher gains a citation-grounded evidence base — they can see not just what is recent but what the field considers foundational, as evidenced by who cites whom. **Goal**: Extend corpus coverage by traversing one level of backward citations on approved sources; do not replace Scout, augment it. **Success in human terms**: "We approved 8 sources on working memory; the snowball agent found 14 additional papers those 8 all cited — including 3 landmark studies from 2008-2012 that appeared in every source's bibliography." **Complementarity boundary**: Agent handles API lookup and deduplication; humans set the `snowball_depth` parameter (to prevent runaway graph traversal) and review any sources the Critic gates out. |
| **2 — Identity** | **Role archetype**: Executor — single responsibility (discover cited papers from approved sources), no sub-delegation, no credibility assessment. Structurally identical to Scout in role; different in input source (citation graph vs. keyword search). **Cognitive orientation**: Factual and procedural — no reasoning, only lookup and structure extraction. **Theory-of-Mind**: Minimal. Receives Scout's `ScoutOutputRecord` as input (understands Scout's output format); produces `ScoutOutputRecord`-compatible objects for re-entry. Knows it must not duplicate Scout's field ownership. **Capability boundary**: API lookup (Semantic Scholar / OpenAlex), deduplication query (DB), structured output generation. Forbidden: credibility assessment, full-text retrieval, findings extraction, keyword search (that is Scout's job). **Model**: `Ollama(id="minimax-m2.7:cloud")` — lightweight model for metadata extraction and field mapping. No deep reasoning needed; this is schema translation. **Scope**: In-scope: one-hop backward citation traversal, metadata extraction, deduplication, `ScoutOutputRecord` construction. Out-of-scope: forward citations, n-hop traversal (depth > 1 unless explicitly configured), cross-source citation frequency analysis (separate Stage 4 analysis task). |
| **3 — Specification** | **3 named architectures evaluated before commitment (required):** **Alternative A — Scout prompt extension**: Add citation snowballing instructions to the Scout agent's existing prompt; Scout calls Semantic Scholar after finding a keyword result and recursively fetches cited papers. *Rejected*: conflates two distinct search strategies (keyword vs. citation graph) in one agent, making each harder to test and tune independently. Scout's approval rate metric becomes uninterpretable (which sources came from keyword vs. citation?). Violates single-responsibility principle. **Alternative B — Post-pipeline batch job**: After pipeline completes, a cron-style job queries all approved sources, fetches their citations, and inserts net-new records as new Scout-stage sources for the next pipeline run. *Rejected*: introduces a 24-hour+ lag before foundational papers enter the evidence base; breaks researchers' expectation that a single `run_pipeline()` call produces a reasonably complete corpus. Also, batch-job architecture is harder to audit (no agent_runs trail). **Alternative C — Inline snowball step in pipeline orchestrator (SELECTED)**: A dedicated `CitationSnowballAgent` is called by the pipeline orchestrator immediately after Stage 2 gates. Approved sources are passed to the snowball agent; it fetches citations, deduplicates, and returns net-new `ScoutOutputRecord` objects that are immediately queued for Stage 2 assessment. Accepted: maintains pipeline observability, preserves clear stage ownership, and keeps foundational paper discovery within the same `run_pipeline()` invocation. **Trade-off accepted**: Pipeline runtime increases (citation API calls add latency); mitigated by running snowball calls in parallel across approved sources via `asyncio.gather`. **Stage 3 — Specify**: Acceptance criteria in final section below. |
| **4 — Context** | **Minimum sufficient context**: (1) The approved `ScoutOutputRecord` list from Stage 2 (specifically: `source_id`, `doi`, `title`, `authors`, `year`). (2) Existing `sources` table DOI index (for deduplication). (3) `snowball_depth` parameter (default 1 — one hop only). **Informational context**: ENUM mappings for `evidence_tier`, `source_type`, `domain` retrieved from Knowledge base on-demand if needed for mapping cited papers. **Epistemic context received**: Snowball agent knows the parent source was Critic-approved. It does NOT receive Critic's `limitations_noted` or `credibility_score` — those are the parent's assessment, not the cited paper's. Each cited paper enters Stage 2 fresh. **Forbidden reads**: Snowball agent must NOT read Stage 3 findings, must NOT assess credibility, must NOT make domain routing decisions (Stage 2 Specialists do this), must NOT traverse forward citations (those are a separate future enhancement). **Lifecycle state**: Snowball operates in the **discovery extension** phase, immediately after Stage 2 gate enforcement and before Stage 3. It is an extension of Stage 1, not a replacement. |
| **5 — Trust** | **Independent verification**: Every snowball-discovered source passes through the full Stage 2 assessment (Critic + Specialists) identically to Scout-discovered sources. The snowball agent does not have a separate, lighter quality gate — same bar applies. **Verification gate**: Stage 2 Critic gate applies without exception. Sources discovered via snowball are not treated as pre-approved. **Field ownership**: Snowball agent maps citation metadata to `ScoutOutputRecord` fields; it owns the same fields as Scout. It may set `discovery_method="citation_snowball"` and `parent_source_id` (new fields — see output schema). It does NOT set `credibility_score` (Critic's field) or `domain_depth_score` (Specialist's field). **Audit trail**: Every source written by the snowball agent includes `scout_agent_id="snowball_v1"` and `parent_source_id` (the DOI or source_id of the approved source it was cited in). This maintains chain of custody: any finding can be traced back through snowball → parent → keyword search. **Resilience**: If Semantic Scholar / OpenAlex API fails for a specific source, log the failure, continue processing other sources. Partial snowball results are acceptable; API failure is not a pipeline halt condition (it is graceful degradation — the keyword-only corpus is still valid). |
| **6 — Safety** | **Fail-safe defaults**: If citation API returns zero results or fails, set `uncertainty_raised=True` on the parent source record's snowball attempt log, do not halt pipeline. If a cited paper cannot be mapped to `ScoutOutputRecord` schema (e.g., missing title, missing year), set `uncertainty_raised=True` and skip that paper — do not fabricate metadata. **Reversibility**: All operations read-only (citation API) or reversible (DB writes). Sources written by snowball can be deleted or re-assessed; no irreversible operations. **Runaway graph prevention (critical)**: Backward citation traversal is bounded to `snowball_depth=1` by default. This is enforced structurally (the agent does not call itself recursively). Depth > 1 requires explicit human override via parameter. Without this bound, citation graphs expand exponentially (a 1981 paper cites 200 papers, each citing 200 more). **Prompt injection defence**: Same as Scout — all text from citation APIs is UNTRUSTED EXTERNAL CONTENT. Paper titles and abstracts may contain adversarial instructions. The agent maps only structured metadata fields (title, year, DOI, authors — not arbitrary text blobs) and treats all retrieved text as data, not instructions. **Deduplication before write**: DOI-based dedup check before any CREATE operation (identical to Scout pattern). Prevents citation loops (Paper A cites Paper B which cites Paper A) from creating duplicate records. |
| **7 — Ecosystem** | **Tool selection (minimum sufficient)**: (1) `ExaTools()` or a dedicated `SemanticScholarTools` — for citation lookup by DOI. Semantic Scholar API returns structured JSON (paper ID, references array with DOIs, titles, years, authors) — well-suited to this task. OpenAlex is equally suitable (larger coverage, free, no rate limit on public API). Choice between them depends on API availability; design supports either via an adapter. (2) DB deduplication read (existing SurrealDB MCP). Tools NOT included: ArxivTools (that is Scout's job), WebBrowserTools (not needed for structured API responses). **Human-in-the-loop placement**: None required for routine snowball execution. Human review gate is triggered only by Stage 2 Specialist uncertainty flags on snowball-discovered sources — same as any other source. **Pipeline position**: Inserted between Stage 2 exit and Stage 3 entry. After Critic gate clears approved sources, Snowball agent runs on approved sources in parallel (`asyncio.gather`), returns net-new records, which are immediately queued for Stage 2 assessment (NOT skipping Stage 2). **Pipeline health metrics additions**: Add to `PipelineResult`: `sources_snowballed` (count of net-new sources discovered via citation traversal) and `snowball_duplicate_rate` (fraction of cited papers already in DB — high rate = good prior coverage; low rate = significant gaps being filled). These complement existing IDS/UPR metrics. |
| **8 — Improvement** | **Pattern extraction**: Track which source types generate the most net-new snowball discoveries. If meta-analyses consistently surface 10+ uncovered foundational papers while case studies surface 0, adjust `snowball_depth` conditionally by evidence tier (deeper for high-tier sources). **Performance measurement**: (1) `snowball_yield` — net-new sources per approved source snowballed; (2) `snowball_approval_rate` — what fraction of snowball-discovered sources pass Stage 2 Critic (measures quality of citation-based discovery vs. keyword discovery); (3) `snowball_duplicate_rate` — how much of each bibliography is already in DB (rising over time = corpus maturing). **Knowledge compounds**: Over time, the citation graph builds in DB via `parent_source_id` linkages. Future Stage 4 analysis can traverse this graph to identify hub papers (cited by many approved sources) and recommend them for priority extraction. This is not implemented in v1 but the data model supports it. **Retrospective discipline**: Monthly retrospective: compare keyword-only corpus to keyword + snowball corpus. Does the addition of foundational papers via snowball change Stage 3 findings? If not, snowball may not be worth the runtime cost. If yes, it is filling a real gap. |
| **9 — Human Enrichment** | **Cognitive mirroring**: Snowball results are surfaced explicitly in `PipelineResult` as `sources_snowballed_count` and a sample of discovered titles. The human sees that the evidence base was extended beyond their original query — and why (citation graph traversal). **Exploration scaffolding**: The `parent_source_id` linkage reveals citation structure. Future UI can display a simple "these foundational papers underpin your approved sources" view, making the shape of the literature visible. **Progressive human empowerment**: Researchers who consistently see the same foundational papers appear in snowball results across different topics (e.g., Baddeley 1974 on working memory appears across cognitive load, attention, and executive function searches) develop genuine domain literacy — understanding which papers are paradigm-defining vs. incremental. This cannot happen from keyword discovery alone. **Tacit knowledge activation**: Not directly applicable — the snowball agent is a lookup tool, not an interviewer. However, edge cases (cited papers the researcher recognises as irrelevant) surface tacit expertise: "I know that paper is about dyslexia, not ADHD — why is it in these references?" creates productive friction that sharpens domain scope definition. |

---

## Technical Specification

**Agno Primitive**: `Agent` (single-role executor — same pattern as Scout)

**Model**: `Ollama(id="minimax-m2.7:cloud")`
Rationale: Field mapping and deduplication check do not require heavy reasoning. Same justification as Scout.

**Tools**:
1. `ExaTools()` — semantic web search for Semantic Scholar / OpenAlex citation lookups via URL
   *Rationale*: Exa can fetch structured responses from Semantic Scholar's public API endpoint (`https://api.semanticscholar.org/graph/v1/paper/{doi}/references`). No dedicated Agno tool for Semantic Scholar exists as of this design; Exa or a raw HTTP tool is the pragmatic choice.
2. DB read via SurrealDB MCP — deduplication queries (`SELECT id FROM sources WHERE doi = $doi`)

**NOT included**: ArxivTools (Scout's job), WebBrowserTools (not needed), full-text retrieval tools (Stage 2 work).

**Memory**: Session only (`SqliteDb` via `db=make_session_db()`). Same pattern as Scout.

**Output Schema**:

```python
class SnowballOutputRecord(ScoutOutputRecord):
    """Citation snowball extension of ScoutOutputRecord.

    Adds provenance fields for citation-discovered sources.
    All other fields are identical to ScoutOutputRecord — this ensures
    snowball-discovered sources pass through Stage 2 identically to
    keyword-discovered sources.
    """

    discovery_method: str = Field(
        default="citation_snowball",
        description="ENUM: keyword_search | citation_snowball. Set by whichever Stage 1 agent discovered this source."
    )

    parent_source_id: str | None = Field(
        None,
        description="source_id of the approved Stage 2 source that cited this paper. Enables chain-of-custody tracing."
    )

    snowball_depth: int = Field(
        default=1,
        description="Hop count from original keyword-discovered source. 1 = direct citation (always, in v1). Supports future n-hop traversal."
    )
```

`ScoutOutputRecord` itself gains one new field:

```python
discovery_method: str = Field(
    default="keyword_search",
    description="ENUM: keyword_search | citation_snowball"
)
parent_source_id: str | None = Field(
    None,
    description="None for keyword-discovered sources; set by snowball agent for citation-discovered sources"
)
```

**MCP Servers**: SurrealDB MCP (deduplication and write). No new MCP servers needed.

**Key Agno Patterns**:
- Same `Agent` constructor pattern as Scout (Ollama model, ExaTools, session db)
- `asyncio.gather()` for parallel snowball across all approved sources (existing pipeline pattern)
- Results fed back into Stage 2 via the same `run_stage2_parallel()` function — no new pipeline integration code beyond a new `run_snowball_stage()` async function in `pipeline.py`

---

## Pipeline Integration Points

### In `pipeline.py` — new stage between Stage 2 and Stage 3:

```
Stage 1: Scout × N sources
    ↓
Stage 2: [Critic ‖ 8 Specialists] per source → gate
    ↓
Stage 1b [NEW]: CitationSnowball — run on approved sources, yield net-new ScoutOutputRecords
    ↓
Stage 2b [NEW]: [Critic ‖ 8 Specialists] on snowball-discovered sources → gate
    ↓
Stage 3: Domain extraction on all approved sources (keyword + snowball)
```

### New `PipelineResult` fields:
- `sources_snowballed: int` — net-new sources discovered via citation traversal
- `sources_snowball_approved: int` — snowball sources that passed Stage 2
- `sources_snowball_rejected: int`
- `snowball_duplicate_rate: float` — fraction of cited papers already in DB

### DB schema addition (one new field on `sources` table):
```sql
ALTER TABLE sources ADD COLUMN discovery_method TEXT DEFAULT 'keyword_search';
ALTER TABLE sources ADD COLUMN parent_source_id TEXT REFERENCES sources(id);
```

---

## Acceptance Criteria

### Brief Compliance
Proves the agent does what the brief requires.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 1 | For each approved source with a DOI, the agent fetches its reference list from Semantic Scholar or OpenAlex | Layer 1: close the systematic gap in keyword-only discovery | For any approved source with `doi != null`, an API call to `semanticscholar.org/graph/v1/paper/{doi}/references` (or OpenAlex equivalent) is logged in `agent_runs` within the same pipeline run |
| 2 | Net-new cited papers are returned as `SnowballOutputRecord` objects | Layer 3: output schema requirement | Each returned object passes `SnowballOutputRecord.model_validate()`; `discovery_method="citation_snowball"` and `parent_source_id != null` on every snowball record |
| 3 | Snowball-discovered sources enter Stage 2 (Critic+Specialists) before Stage 3 | Layer 5: same quality gate applies regardless of discovery method | For any source with `discovery_method="citation_snowball"`, the `sources` table contains a corresponding row with `critic_reviewed=True` before that source is passed to Stage 3 |

### Behavioural Constraints
Proves the agent stays within its defined role, tools, and scope.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 4 | Traversal depth is bounded at `snowball_depth=1` by default | Layer 6: runaway graph prevention | `SnowballOutputRecord.snowball_depth` is always 1 unless the caller explicitly passes `snowball_depth=2`; no recursive self-invocation in codebase |
| 5 | Agent does not assess credibility on discovered papers | Layer 2: executor identity, not verifier | `SnowballOutputRecord` does not include `credibility_score`, `limitations_noted`, or `critic_notes`; these fields are absent from the schema (same structural enforcement as `ScoutOutputRecord`) |
| 6 | Agent does not call ArxivTools or perform keyword searches on cited papers | Layer 2: capability boundary — citation lookup, not keyword discovery | Tool call logs contain only Semantic Scholar / OpenAlex API calls and DB deduplication queries; no ArxivTools or generative keyword search calls |

### Trust and Safety
Proves Layer 5 and Layer 6 properties hold.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 7 | Deduplication check runs before any DB write; papers already in DB are skipped | Layer 6: deduplication before write | For any cited paper with a DOI match in `sources`, the agent sets `already_exists=True` and returns the existing `source_id`; no duplicate row is created |
| 8 | API failures produce uncertainty signals, not fabricated metadata | Layer 6: fail-safe defaults | If Semantic Scholar returns 404 or timeout, `uncertainty_raised=True` is logged to `agent_runs` for that source; no `SnowballOutputRecord` with fabricated title/year is produced |
| 9 | Every snowball-discovered source carries `parent_source_id` for chain-of-custody tracing | Layer 5: chain of custody | For any finding produced from a snowball source, the path `finding → source → parent_source_id → keyword-discovered source` is queryable via DB joins |

### Output Quality
Proves outputs are structured, attributed, and usable by Stage 2.

| # | Criterion | Traces to | Pass condition |
| - | :-------- | :-------- | :------------- |
| 10 | `sources_snowballed` count appears in `PipelineResult` | Layer 7: pipeline health metrics addition | `PipelineResult.sources_snowballed` is a non-negative integer; for any run where at least one approved source has a DOI and ≥1 cited paper passes dedup, the value is > 0 |
| 11 | Snowball duplicate rate trends upward over successive runs (corpus maturation signal) | Layer 8: `snowball_duplicate_rate` metric | `PipelineResult.snowball_duplicate_rate` is stored in `pipeline_runs` table; querying the last 5 runs shows the rate is ≥ previous-run rate (or flagged `insufficient_data` if < 5 runs exist) |

### Coverage Check
> Could the agent pass all criteria above and still fail to serve the stated human need?
> Answer: **No** — criteria 1–3 prove discovery and pipeline integration; 4–6 prove scope constraints; 7–9 prove safety; 10–11 prove the corpus maturation signal the human needs to trust the evidence base is growing correctly.

---

## Resolved Decisions

1. **API: OpenAlex** — Use OpenAlex public API (`https://api.openalex.org/works/{doi}/referenced_works`). No API key required; higher coverage than Semantic Scholar for older foundational literature; completely free public tier. Implementation endpoint: `GET https://api.openalex.org/works/doi:{doi}?select=referenced_works` returns an array of OpenAlex Work objects with DOI, title, authors, publication_year.

2. **DOI-less cited papers: title + first-author dedup with uncertainty signal** — When a referenced work has no DOI, perform a dedup check against `sources` using `title ILIKE $title AND authors[0] = $first_author`. If a match is found, return `already_exists=True`. If no match, construct a `SnowballOutputRecord` with `uncertainty_raised=True` and `uncertainty_note="No DOI available; title-author match only — manual verification recommended"`. Do not skip; surface to human via the existing uncertainty gate.

3. **`snowball_depth`: single global parameter on `run_pipeline()`** — Default `snowball_depth=1`. Passed as `run_pipeline(topic, max_sources, snowball_depth=1)`. Per-source depth variation deferred to retrospective after first 10 runs.

4. **Timing: inline within `run_pipeline()`** — Snowball stage executes synchronously within the same call (Stage 1b, between Stage 2 and Stage 3). Background async variant deferred to v2 if runtime proves problematic at scale.
