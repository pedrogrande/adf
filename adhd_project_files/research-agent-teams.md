# Overall Architecture

The three stages map to a single top-level `Workflow` with three sequential phases, where each phase is either a single `Step` or a `Parallel` block:

```
Workflow
├── Step 1: Scout Agent         → writes to `sources` table
├── Step 2: Parallel Assessment → Critic + domain Specialists update `sources`
└── Step 3: Parallel Extraction → domain Specialists write to `findings` + `finding_attributes`
```

The `Workflow` manages state between steps, and each `Step` receives the output of the previous one as its input.

Agents should be provided with Ollama models as per this list (some agents aren't specced yet):

GLM-5 → Critic + Adversary,
Qwen3.5:397b → Connector + Mirror
MiniMax-M2.7 → Scout + all Specialists + Translator + Archivis

## Stage 1 — Scout Agent

The Scout is a single `Agent` with web + academic search tools. Use `output_schema` with a Pydantic model that mirrors your `sources` table to force structured output:

```python
from pydantic import BaseModel
from agno.agent import Agent
from agno.workflow import Step

class SourceRecord(BaseModel):
    title: str
    authors: list[str]
    year: int | None
    source_type: str        # matches your ENUM
    doi: str | None
    url: str | None
    abstract: str | None
    evidence_tier: str      # Oxford EBM hierarchy
    domain: list[str]
    design_relevance_score: int   # Scout's initial estimate
    recency_flag: str

scout = Agent(
    name="Scout",
    agent_id="scout_v1",
    tools=[DuckDuckGoTools(), ArxivTools()],
    output_schema=SourceRecord,
    description="Find and record academic sources on the given topic."
)
scout_step = Step(name="Source Discovery", agent=scout)
```

Your DB writer runs as a `Function` step after Scout, or as a tool the Scout calls directly. The `scout_agent_id` column in your schema is designed exactly for this.

## Stage 2 — Parallel Assessment Team

Your schema separates Scout's initial `design_relevance_score` from the Critic's `credibility_score` and `critic_notes` — meaning these are naturally parallel tasks. Use `Parallel` with a domain-specific `Agent` per `domain` ENUM value, plus a dedicated Critic:

```python
from agno.workflow.parallel import Parallel

critic = Agent(name="Critic", agent_id="critic_v1",
    description="Assess methodological quality. Assign credibility_score and limitations_noted.")

neuroscience_specialist = Agent(name="Neuroscience Specialist",
    description="Assess relevance to neuroscience domain and ADHD mechanisms.")

ux_specialist = Agent(name="UX Specialist",
    description="Assess relevance to UX design and interface decisions for Lif3.")

# ... one per domain in your schema

assessment_step = Parallel(
    Step(agent=critic),
    Step(agent=neuroscience_specialist),
    Step(agent=ux_specialist),
    name="Source Assessment"
)
```

Each agent reads the source record and outputs a partial update — `credibility_score`, `status` (`approved` / `rejected`), `critic_notes` — which gets merged back to `sources`. Use `broadcast` Team mode if you'd rather wrap these in a `Team` instead of raw `Parallel` steps.

## Stage 3 — Parallel Findings Extraction

Once a source has `status = approved`, the findings extraction phase runs. Each specialist targets a different `finding_type` or `design_domain` from your schema:

```python
class FindingRecord(BaseModel):
    source_id: str
    finding_type: str     # mechanism | prevalence_statistic | design_principle | etc.
    claim: str            # single falsifiable claim, max 3 sentences
    direct_quote: str | None
    page_or_section: str | None
    strength_of_evidence: str
    design_implication: str | None
    lif3_relevance_score: int
    population_applicability: list[str]

mechanism_extractor = Agent(name="Mechanism Specialist",
    output_schema=FindingRecord,
    description="Extract neurological mechanism findings only.")

design_extractor = Agent(name="Design Principles Specialist",
    output_schema=FindingRecord,
    description="Extract design_principle and intervention_outcome findings.")

findings_step = Parallel(
    Step(agent=mechanism_extractor),
    Step(agent=design_extractor),
    name="Findings Extraction"
)
```

The `specialist_agent_id` field in your `findings` table and `agent_runs` audit log are already designed to capture which agent extracted each finding.

## Assembling the Full Workflow

```python
from agno.workflow import Workflow

pipeline = Workflow(
    name="Lif3 Research Pipeline",
    steps=[
        scout_step,
        assessment_step,   # Parallel
        findings_step,     # Parallel
    ]
)

pipeline.run("Working memory deficits in adults with ADHD")
```


## Key Cookbook References

These are the most directly applicable examples for your build:


| Cookbook example | What it demonstrates |
| :-- | :-- |
| `workflows/parallel_steps_workflow.py` | `Parallel()` block with independent research agents |
| `workflows/sequential` | `StepOutput` passing structured data between steps |
| `examples/basic_workflow_team` | Research team → downstream agent pipeline |
| `models/openai/structured_output.py` | `output_schema=` with Pydantic for DB-ready output |

## One Important Design Decision

Your `findings` table has `contradicts_finding_ids` and `supports_finding_ids` — these require a Critic or Connector agent that has **read access to the full findings table** to cross-reference claims as they're added. This is your Stage 4 Connector pattern and should be a separate `Workflow` triggered after a batch of findings are approved, not inline with extraction. This keeps your extraction agents stateless and fast.