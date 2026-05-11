# Decision Presentation Pattern for Agno

**Type collision resolution at the interaction layer.**

Instead of asking open questions, the agent presents structured decisions with 2–4 options, each with explicit benefits and risks. The user chooses — the agent prepares, the human decides.

## Why This Pattern?

| Open Question | Structured Decision |
|---|---|
| "What kind of agent do you want?" | 3 options with trade-offs |
| User must generate all ideas from scratch | User evaluates curated options |
| No visibility into trade-offs | Benefits AND risks explicit |
| Feels like a test | Feels like a choice |
| Easy to get stuck ("I don't know") | "I don't know" is one of the options |
| Prose wall response | Typed, comparable options |

This operationalises three core principles:
1. **"Agent prepares judgment, human makes judgment"** — the agent researches and structures options; the human decides
2. **Type collision resolution** — decisions are typed objects, not undifferentiated prose
3. **One clear next step** — each turn presents exactly one decision, never overwhelming

## Architecture

```
┌─────────────────────────────────────────────┐
│                  User                        │
│              Makes decisions                 │
└──────────────────┬──────────────────────────┘
                   │  Choice text or custom
                   ▼
┌─────────────────────────────────────────────┐
│           Agno Agent                         │
│  ┌───────────────────────────────────────┐  │
│  │  output_schema=Decision               │  │
│  │  (structured output, not prose)        │  │
│  └───────────────────────────────────────┘  │
│  ┌───────────────────────────────────────┐  │
│  │  session_state=TemplateProgress        │  │
│  │  (tracks decisions across turns)       │  │
│  └───────────────────────────────────────┘  │
│  ┌───────────────────────────────────────┐  │
│  │  Instructions enforce:                 │  │
│  │  - NEVER ask open questions             │  │
│  │  - ALWAYS present 2-4 options           │  │
│  │  - ALWAYS include benefits + risks      │  │
│  │  - ALWAYS allow custom option           │  │
│  │  - ONE decision per turn                │  │
│  └───────────────────────────────────────┘  │
└──────────────────┬──────────────────────────┘
                   │  Decision object
                   ▼
┌─────────────────────────────────────────────┐
│           Frontend/UI                        │
│   Renders Decision as interactive cards       │
│   (title, options, benefits, risks)           │
│   Collects user choice                        │
└─────────────────────────────────────────────┘
```

## Files

| File | Purpose |
|---|---|
| `models.py` | Pydantic models: Decision, DecisionOption, DecisionResponse, TemplateProgress |
| `agent.py` | Agno agent configuration with session state and instructions |
| `examples.py` | Three usage examples (single decision, multi-turn, programmatic builder) |
| `run.py` | Interactive CLI runner for demo and testing |

## Key Models

### Decision (the structured output per turn)

```python
class Decision(BaseModel):
    decision_id: str          # e.g., "identity_stance"
    title: str                # e.g., "What IS this agent?"
    description: str          # Why this decision matters
    options: list[DecisionOption]  # 2-4 options with benefits/risks
    allows_custom: bool        # Can user provide custom option?
    custom_prompt: str         # Prompt for custom option
    section: str               # Template section this belongs to
```

### DecisionOption (one choice within a decision)

```python
class DecisionOption(BaseModel):
    option_id: str       # e.g., "explore"
    title: str           # e.g., "Explore"
    subtitle: str        # e.g., "Expand possibilities first"
    description: str     # 1-2 sentences
    benefits: list[str]  # Exactly 2
    risks: list[str]     # Exactly 2
```

### TemplateProgress (tracked in session_state)

```python
class TemplateProgress(BaseModel):
    sections: list[TemplateSection]
    current_section_index: int
    current_decision_index: int
    total_decisions: int
    completed_decisions: int
```

## How It Works

1. **Agent identifies next decision** based on template progress (stored in `session_state`)
2. **Agent outputs a `Decision` object** via `output_schema` — typed, validated, not prose
3. **Frontend renders the decision** as interactive cards with options, benefits, risks
4. **User chooses an option** (or provides custom text)
5. **Agent records choice** in `session_state`, advances to next decision
6. **Repeat** until template is complete
7. **Agent produces summary** of all decisions made

## Agno-Specific Implementation

```python
from agno.agent import Agent
from agno.models.ollama import OllamaResponses
from agno.db.postgres import PostgresDb
from decision_pattern.models import Decision

agent = Agent(
    model=OllamaResponses(id="glm-5.1:cloud"),
    db=PostgresDb(db_url="postgresql://localhost:5432/agno"),
    session_state={
        "template_progress": {...},
        "decisions_log": [],
    },
    add_session_state_to_context=True,
    output_schema=Decision,
    use_json_mode=True,  # Fallback for models without native structured output
    instructions="... (enforces decision-presentation pattern)",
)
```

### Key Agno features used:

| Feature | Purpose |
|---|---|
| `output_schema` | Forces structured Decision output instead of prose |
| `session_state` | Tracks template progress across turns |
| `add_session_state_to_context` | Agent can see progress in its context |
| `PostgresDb` | Persists session state between runs |
| `use_json_mode=True` | Fallback for models without native structured output |

## Connection to CAWDP Principles

| CAWDP Principle | Decision Pattern Implementation |
|---|---|
| Agent prepares, human decides | Agent structures options; human chooses |
| Type collision resolution | Decisions are typed objects, not prose walls |
| One clear next step | One decision per turn, always |
| Authority boundaries | Agent NEVER makes the choice — only presents options |
| Epistemic honesty | Benefits AND risks explicit for every option |
| Shame-free failure | Custom option always available — never trapped in provided choices |
| Progressive disclosure | Start with identity (possibility), tighten toward constraints |

## Decision Archaeology

Every choice is recorded with reasoning (optional):

```python
class DecisionResponse(BaseModel):
    decision_id: str
    selected_option_id: Optional[str]
    custom_option: Optional[CustomOption]
    reasoning: Optional[str]  # Why this choice was made
```

This creates a decision archaeology trail — not just WHAT was decided, but WHY. This connects to CAWDP's decision-archaeological principle (O9 Self-Improving) and enables the agent to learn from past decisions.

## Extending for Your Own Workflow

1. **Define your decisions** — Create a list of `Decision` configs for your workflow
2. **Set up the agent** — Use `create_decision_pattern_agent()` with your DB
3. **Customise the template** — Add sections and decision IDs in `TemplateProgress`
4. **Build your UI** — Render `Decision` objects as interactive cards
5. **Process choices** — Record `DecisionResponse` objects in session_state

The pattern is workflow-agnostic — it works for agent design, project setup, onboarding, or any multi-step decision process.