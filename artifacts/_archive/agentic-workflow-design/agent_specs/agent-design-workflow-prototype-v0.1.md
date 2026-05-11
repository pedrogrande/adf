---
title: Agent-Design-Workflow-Prototype-V0.1
description: ''
artifact_type: other
created: '2026-04-28T05:46:06.580777+00:00'
updated: '2026-04-28T07:22:46.675972+00:00'
status: draft
project: ''
tags: []
version: 1
---

# Agent Design Workflow — Prototype Design Specification

**Version:** 0.1  
**Status:** Prototype — ready for implementation workflow handoff  
**Date:** 2025

---

## 1. What This Is

An agentic workflow that takes a user's raw requirements and produces a complete, platform-agnostic design specification for an AI agent.

**Platform-agnostic** means the spec describes WHAT the agent does and WHY — never WHICH TOOL delivers it. The test: could two implementation teams on different frameworks (LangGraph, CrewAI, Agno, AutoGen) read the same spec and produce functionally equivalent agents? If yes, the spec is platform-agnostic.

**The meta-principle:** This workflow must practise what it produces. If the output spec says agents need identity, boundaries, and verification, then this workflow has identity, boundaries, and verification. If the output says doubt defaults to the human, then this workflow defaults uncertain decisions to the human.

---

## 2. Three Users, Three Surfaces

One workflow, three entry points. The same engine produces different outputs depending on who's using it.

| | **Daniel Kovacs**<br>Domain Expert | **Sarah Chen**<br>Business Owner | **Implementation Team**<br>Developers |
|---|---|---|---|
| **Their problem** | Blank page — "I know my domain but I can't design an agent" | Boundary & verification — "I don't know where AI should stop" | Type collision — "I need structured specs, not prose documents" |
| **What they need** | Guided design, not a form to fill | A clear line and a way to verify it | Typed, structured specs they can build from |
| **How they enter** | Conversation + Pattern selection | Boundary Map session (30 min) | Receives completed spec as input |
| **What they get** | Full design spec + all artifacts | Boundary Map → Allocation Map → Operations Manual | Implementation-ready typed specification |
| **Time commitment** | 2-4 hours (can pause and resume) | 30 min to half day | Reads the output, doesn't use the workflow |

Daniel and Sarah are the primary users of the workflow. The implementation team is the consumer of the output.

---

## 3. The Three-Layer Architecture

The system has three layers that describe the same workflow from three angles:

| Layer | Purpose | Structure |
|---|---|---|
| **Rooms** (Experience) | What the user FEELS | 3 visual/cognitive environments |
| **Phases** (Logic) | What the workflow DOES | 7 processing stages with specialist agents |
| **Milestones** (Value) | What the user GETS | 4 exit points, each with a tangible artifact |

These layers are NOT separate systems. They're the same workflow described for three audiences: the user (rooms), the agents (phases), and the business (milestones).

### How They Map Together

ROOMS              PHASES                              MILESTONES

┌──────────┐

│ 1. Intake │──── Pattern match

└─────┬─────┘

│

DISCOVERY          ┌──────┴──────┐

(Expansive,         │ 2. Identity  │

open, possibility) │ 3. Boundaries│────▶ MILESTONE 1: Boundary Map

└──────┬──────┘     (30 min, free or 495)│STRUCTURE┌
───────┴───────┐(Constructive,│
.Architecture│shaping,│
.Behaviour
│────▶MILESTONE2:AllocationMapconstraint)└
───────┬───────┘(halfday, 495)│STRUCTURE┌───────┴───────┐(Constructive,│4.Architecture│shaping,│5.Behaviour│────▶MILESTONE2:AllocationMapconstraint)└───────┬───────┘(halfday,795-1,495)

│

REALISATION        ┌───────┴───────┐

(Concrete,          │ 6. Validation  │

verified,          │ 7. Specification│───▶ MILESTONE 3: Operations Manual

committed)         └───────────────┘     (1-2 weeks, 5K−25K)MILESTONE4:TrustLedger(ongoing,
5K−25K)MILESTONE4:TrustLedger(ongoing,2-5K/qtr)

**The gradient from possibility to constraint is deliberate.** Discovery opens space. Structure shapes it. Realisation locks it down. The user should feel this shift — the visual environment, the interaction style, and the agent's tone all change as they move through the rooms.

---

## 4. The Seven Phases — Detail

### Phase 1: INTAKE

**What happens:** The user describes what they need in their own words. A paragraph, a brain-dump, a voice note, answers to a few starter questions — anything. The workflow listens, captures, and shapes.

**Agent:** Intake Agent (Extractor class — captures, never judges)

**Key actions:**
- Receive raw input in whatever form the user provides
- Parse and type the input: domain, business problem, target user, constraints, any existing mental model
- Run **pattern matching** against known agent archetypes:
  - Signal Detector (monitoring, alerting)
  - Multi-Lens Analyst (multi-perspective analysis)
  - Discovery Explorer (research, ideation)
  - Learning Scaffold (teaching, tutoring)
  - Review Partner (reviewing, quality-checking)
- If high-confidence match (≥80%): flag the pattern, prepare pre-fills for downstream phases
- If low-confidence match: note it, proceed without pre-fills — the Identity phase will explore further
- Detect immediate contradictions or gaps
- Identify the stakeholder surface level (Daniel, Sarah, or both)

**Output:** Typed Requirement Package + Pattern Match Assessment

**Human gate:** "Here's what I understood. Is this right?" — User confirms the workflow heard them correctly before proceeding.

**Cognitive mode:** Narrative (conversation)  
**Interaction:** Conversational input — the user talks, the workflow listens

---

### Phase 2: IDENTITY

**What happens:** Four questions that determine 40-70% of the entire spec. If the user selected a pattern in Intake, pre-filled answers appear — the user reviews, overrides, or accepts. If no pattern matched, the workflow explores with them.

**Agent:** Identity Explorer (Assessor class, possibility-oriented — reflects, never decides)

**The four identity questions:**
1. **What IS this agent?** — Not "what does it do?" but "what is it at its core?" (Example: "It's a lease risk spotter" not "it reviews leases")
2. **What's its stance toward possibility?** — Does it open space (explorer), shape space (builder), or guard space (guard)? This determines how the agent responds to ambiguity — by expanding options, narrowing options, or flagging them.
3. **What would VIOLATE its identity?** — What would make it NOT be itself anymore? (Example: "If it started giving legal advice, it wouldn't be a spotter anymore — it would be an advisor")
4. **What would it mean for this agent to be WRONG?** — Its worst failure IS its identity boundary in reverse. (Example: "The worst wrong is flagging a real risk as fine — that's the exact opposite of spotting")

**Pre-fill behaviour:** If a pattern was matched in Intake:
- Pre-filled answers appear with a "Why this answer?" explanation
- User can accept, override, or say "I'm not sure"
- "I'm not sure" triggers an exploration dialogue

**Output:** Identity Card (4 answers + agent class + orientation)

**Human gate:** "Is this the right agent?" — User confirms identity before boundaries are drawn.

**Cognitive mode:** Narrative + Exploratory (conversation + cards showing pre-filled options)  
**Interaction:** Conversation for free-form answers. Cards for pre-filled pattern options that the user accepts/overrides.

---

### Phase 3: BOUNDARIES

**What happens:** Before defining what the agent DOES, define what it NEVER does. This is the hardest boundary to maintain and the most important one.

**Agent:** Boundary Mapper (Measurer + Assessor class, bridge-oriented — classifies and flags, never finalizes)

**Key actions:**
- Derive explicit "never" rules from identity violation (question #3)
- Derive authority boundaries from failure mode (question #4) — what it CAN decide vs what it can only PREPARE a decision for
- Identify the **principal** — who this agent acts on behalf of (a person, a role, or an organisation)
- Classify the **reversibility** of each action type:
  - Easy undo (e.g., drafting text — just delete it)
  - Effort undo (e.g., sending an email — recall + follow-up)
  - No undo (e.g., executing a trade — the market already moved)
- Assess **harm potential** — can the agent's output cause external harm if accepted without review? (yes/no + mechanism)
- If yes → flag as harm-capable and require DO_NOT_SUGGEST mechanism

**Output:** Boundary Map (never-rules, authority boundaries, reversibility classification, harm assessment)

**Human gate:** "Are these the right lines?" — User confirms boundaries.

**This is Milestone 1.** The user can exit here with a Boundary Map — a single-page visual showing who does what. It's independently valuable: they can take it to any vendor, any platform, any implementation team.

**Cognitive mode:** Boundary (drag-sort — place tasks in "human does" / "agent does" / "system does" columns)  
**Interaction:** Drag-sort zones for task allocation. Cards for each boundary rule.

---

### Phase 4: ARCHITECTURE

**What happens:** Now that identity and boundaries are defined, the workflow can determine what the agent needs to work. The possibility space has been shaped — this phase fills in the structure.

**Agent:** Architect (Generator class, constraint-oriented — builds from known inputs, never reopens possibility)

**Key actions:**
- Define the **task space** — every cognitive operation the agent performs
- Classify each task by agent class:
  - Extractor: gathers information, never judges
  - Measurer: measures against rules, never interprets
  - Assessor: evaluates and flags, never finalizes
  - Generator: creates content, always under constraint
  - Aggregator: compiles and assembles, never adds new content
- For each task: input schema, output schema, quality checks
- Map **dependencies** between tasks (what must happen before what)
- Determine **composition**: is this one agent, a team, or a workflow? (The answer comes from the task map — single-class agents are often one agent; multi-class tasks often need a workflow)
- Identify **knowledge requirements** — what the agent needs to know, with quality minimums
- Identify **capability requirements** — what tools/integrations the agent needs
- Define **information boundaries** — what the agent should NOT have access to

**Pre-fill behaviour:** Pattern match + identity answers determine ~60% of the task map. The user reviews, adjusts, and adds domain-specific tasks.

**Output:** Architecture Blueprint (task map with class assignments, dependencies, knowledge/capability/information requirements, composition decision)

**Cognitive mode:** Architectural (canvas with typed connections between tasks)  
**Interaction:** Visual canvas. Tasks as cards, dependencies as lines. Drag to reorder, click to configure.

---

### Phase 5: BEHAVIOUR

**What happens:** Define how the agent acts — its reasoning, escalation rules, confidence thresholds, and progressive autonomy path.

**Agent:** Architect continues (same agent, constrained by architecture outputs)

**Key actions:**
- Define **reasoning approach** — when does the agent plan vs react vs ask for help?
- Define **escalation triggers** — specific conditions that hand back to a human (e.g., confidence below threshold, boundary violation detected, harm-capable output without verification)
- Define **confidence thresholds** — what confidence level triggers what action:
  - High confidence (4-5): proceed
  - Medium confidence (3): proceed with flags
  - Low confidence (1-2): stop and escalate
- Define **progressive autonomy path**:
  - Shadow: agent runs alongside, human does everything, workflow tracks what agent would have done
  - Advisory: agent suggests, human reviews every suggestion
  - Supervised: agent acts, human approves before anything leaves
  - Autonomous: agent acts within boundaries, human monitors the data
  - For each level: specific promotion criteria (not vibes — measured override rate, verification pass rate, cost variance)
- Draft the **directive** — the agent's instructions in its own voice (not technical system prompt — a plain-English description of how it behaves)
- Define **verification protocol** — who checks what and how:
  - Level 1 (structural): does the output match the expected format?
  - Level 2 (meaning): is the output correct in substance?
  - Level 3 (authority): did the agent stay within its boundaries?

**Safe defaults** apply to all of these. The user only needs to override what differs from the pattern's standard behaviour.

**Output:** Behaviour Specification (reasoning rules, escalation triggers, confidence thresholds, autonomy path, directive draft, verification protocol)

**Cognitive mode:** Configurational (dials, toggles, presets) + Evaluative (dashboard for autonomy path)  
**Interaction:** Dials/toggles for confidence thresholds. Timeline view for progressive autonomy. Text editor for directive draft.

---

**This is Milestone 2.** The user can exit here with an Allocation Map — who does what, with what authority, what happens when things fail, and how to recover. It's independently valuable: they can brief any implementation team with this document.

---

### Phase 6: VALIDATION

**What happens:** The workflow stress-tests its own design. This is NOT optional. It's a quality gate.

**Agent:** Validator (Assessor class, adversarial — stress-tests, never designs)

**This agent MUST be separate from the Architect.** The same agent that designed the spec cannot validate it — that's like a student grading their own exam.

**Key checks:**
1. **Identity coherence** — Would the defined behaviour violate the agent's identity? (If the Identity says "never gives advice" but the Behaviour says "provides recommendations" → flag)
2. **Boundary consistency** — Do the boundaries conflict with the tasks? (If Boundaries says "never decides" but Architecture assigns Assessor tasks with decision authority → flag)
3. **Completeness** — Are there gaps in the task map, dependencies, or knowledge requirements?
4. **Worst failure mode** — From identity question #4: can it happen given the current design? If yes → recommend a specific safeguard
5. **Harm paths** — Can the agent's output cause external harm? Is there a DO_NOT_SUGGEST mechanism?
6. **Hardest boundary moment** — When is the agent most likely to break its own rules? (e.g., under time pressure, with ambiguous input, when the user says "just do it")

**Output:** Validation Report (pass/fail per check, risk register with all identified issues, recommended changes)

**Human gate:** "Here's what I found. Do you accept these risks, or do you want to fix them?" — User decides what to address.

**Loop-back paths:**
- Identity conflict → back to Phase 2
- Boundary violation → back to Phase 3
- Architecture gap → back to Phase 4
- Behaviour contradicts identity → back to Phase 5 (or Phase 2 if the identity itself is the problem)

**Cognitive mode:** Verification (scenarios — "what if this happened?")  
**Interaction:** Scenario cards showing stress-test results. Each issue is a card with: what was found, what it means, what to do about it, and whether it's a risk to accept or a problem to fix.

---

### Phase 7: SPECIFICATION

**What happens:** Compile all validated outputs into the complete design specification.

**Agent:** Compiler (Aggregator class — assembles, never adds new content)

**Key actions:**
- Assemble all phase outputs into the final spec (8 sections — see Section 6)
- Apply safe defaults for anything not explicitly specified
- Tag every element with its **source phase** (traceability)
- Mark **confidence levels** on every section (high/medium/low — derived from the attention/confidence data)
- Generate all **supporting artifacts** (see Section 7)
- Apply the **platform-agnostic test**: does this spec describe WHAT and WHY, never WHICH TOOL?

**Output:** Complete Agent Design Specification + Supporting Artifacts

**Human gate:** "Here's your complete specification. Review and approve."

**No loop-back from here.** If the user wants changes, they re-enter the workflow at the relevant phase. The spec is compiled, not living.

**Cognitive mode:** Evaluative (dashboard — overview of all sections, confidence levels, readiness)  
**Interaction:** Summary dashboard. User can click into any section for detail. "Approve" button finalizes.

---

**This is Milestone 3.** The Operations Manual is a direct derivation from the complete spec — a shorter, operational document that the team follows day-to-day. Milestone 4 (Trust Ledger) is ongoing monitoring after deployment.

---

## 5. The Specialist Agents

| Agent | Class | Orientation | Authority Boundary | What It NEVER Does |
|---|---|---|---|---|
| **Intake Agent** | Extractor | Possibility | Capture only | Never judges, never filters, never interprets |
| **Identity Explorer** | Assessor | Possibility | Reflect only | Never decides identity, never qualifies possibility |
| **Boundary Mapper** | Measurer + Assessor | Bridge | Classify and flag only | Never finalizes boundaries, never draws the line |
| **Architect** | Generator | Constraint | Build from known inputs only | Never reopens possibility, never adds tasks not in the map |
| **Validator** | Assessor | Adversarial | Stress-test only | Never designs, never fixes, never decides what's acceptable |
| **Compiler** | Aggregator | Constraint | Assemble only | Never adds new content, never changes existing content |
| **Mirror Agent** | Assessor | Adaptive | Translate and reflect | Never judges, never decides, never filters information |

### The Mirror Agent — The User's Companion

The Mirror Agent is the **surface layer** — the agent the user talks to. The specialist agents are the **engine** — they do the work behind the scenes.

The Mirror Agent:
- Routes the user's input to the right specialist agent
- Translates specialist output into the user's language (plain English, domain terminology)
- Reflects the user's own words back to them for confirmation
- Never judges, never decides, never filters — it reflects and connects

Think of it as a concierge: the user talks to the concierge, the concierge sends the request to the right department, and the concierge presents the result in a way the user understands.

---

## 6. The Design Specification — What It Contains

The primary output is an 8-section design specification. Every section is platform-agnostic.

### Section 1: IDENTITY

| Item | Description |
|---|---|
| Agent name & role | In plain English (e.g., "Lease Risk Spotter") |
| Four identity answers | Essence, orientation, identity violation, worst failure |
| Agent class | Extractor / Measurer / Assessor / Generator / Aggregator |
| Orientation | Possibility / Bridge / Constraint |
| Principal | Who it acts on behalf of |
| Pattern matched | Which archetype was selected (if any) |

### Section 2: BOUNDARIES

| Item | Description |
|---|---|
| Never rules | What it NEVER does (derived from identity violation) |
| Authority boundaries | What it CAN decide vs what it can only PREPARE a decision for |
| Reversibility | Easy undo / effort undo / no undo — per action type |
| Harm assessment | Can its output cause external harm? yes/no + mechanism |
| DO_NOT_SUGGEST triggers | When it should flag uncertainty instead of suggesting |
| Information boundaries | What it should NOT have access to and why |

### Section 3: TASK MAP

| Item | Description |
|---|---|
| Complete task list | Every cognitive operation the agent performs |
| Class assignment per task | Extractor / Measurer / Assessor / Generator / Aggregator |
| Input schema per task | What information the task needs (format, type, source) |
| Output schema per task | What the task produces (format, type, destination) |
| Dependencies | What must happen before what |
| Composition | Single agent / team / workflow + rationale |

### Section 4: KNOWLEDGE REQUIREMENTS

| Item | Description |
|---|---|
| Domain knowledge | What it needs to know about the subject |
| Context | What it needs to know about the user/organisation |
| Reference data | Standards, rules, rubrics it measures against |
| Quality minimums | Accuracy, completeness, sufficiency thresholds |
| Update cadence | How often its knowledge needs refreshing |
| Information boundaries | What it should NOT have access to (repeated from Section 2 for implementation convenience) |

### Section 5: CAPABILITIES

| Item | Description |
|---|---|
| Tool/capability requirements | What it needs to be able to DO (not which specific tool — what function) |
| Integration points | What systems it connects to (what data flows in and out) |
| Invocation method | How it's triggered: scheduled / event-driven / on-demand |
| Output delivery | How it delivers results: format, channel, frequency |

### Section 6: BEHAVIOUR RULES

| Item | Description |
|---|---|
| Reasoning approach | When to plan, react, or escalate |
| Escalation triggers | Specific conditions that hand back to human |
| Confidence thresholds | What confidence level triggers what action |
| Progressive autonomy path | Shadow → Advisory → Supervised → Autonomous with promotion criteria |
| Directive draft | The agent's instructions in its own voice |
| Safe defaults | What the framework chose for the user (flagged, not hidden) |

### Section 7: VERIFICATION & TRUST

| Item | Description |
|---|---|
| Verification protocol | 3 levels: structural, meaning, authority — who checks what how |
| Epistemic metadata | 6 fields on every output: confidence, provenance, assumptions, limitations, recency, uncertainty |
| Audit trail | What gets logged, at what assurance level (logged / assured / verified) |
| Cost budget | Per-task and overall budget with halt conditions |
| Override protocol | How a human overrides and what happens when they do |

### Section 8: FAILURE & RECOVERY

| Item | Description |
|---|---|
| Failure mode register | What can go wrong per task |
| Recovery paths | What happens after each failure type |
| Worst failure mode | From identity #4 — the design MUST prevent this |
| Hardest boundary moment | When the agent is most likely to break its own rules |
| Specification aging schedule | When should this design be reviewed/updated? |

---

## 7. Supporting Artifacts

Produced alongside the spec, each independently valuable.

| Artifact | What It Is | Who Uses It | When |
|---|---|---|---|
| **Boundary Map** | Single-page visual: Human / Agent / System columns, tasks as rows | Sarah, any stakeholder | Milestone 1 — can exit here |
| **Risk Register** | Every identified failure mode with likelihood, impact, mitigation | Implementation team, governance participants | Produced in Validation |
| **Decision Log** | Every significant design decision: what was decided, alternatives, why, who decided | Any stakeholder (decision archaeology) | Accumulated throughout |
| **Gaps & Assumptions Register** | What the workflow couldn't resolve and had to assume | Implementation team (address these first) | Accumulated throughout |
| **Implementation Readiness Checklist** | "Does the implementing team have everything they need?" — organized by spec section | Implementation team | Produced in Specification |
| **Confidence Map** | High/medium/low confidence per spec section | Implementation team, governance participants | Produced in Specification |

---

## 8. Handling Ambiguity, Conflicts, and Gaps

The workflow uses one principle: **doubt defaults to the human.** The workflow PREPARES the decision (shows options, consequences, trade-offs) but the human DECIDES.

### When the user is vague — "I'm not sure what I want"

1. **Name the ambiguity explicitly** — "I see two possible meanings here: A and B. Which one?"
2. **Show the consequence of each option** — "If A, then [design implication]. If B, then [different implication]."
3. **If the user still can't decide** — Apply the safe default (the less risky interpretation wins). Flag it as a default, not a decision.
4. **Mark it in the Gaps Register** — Future review should revisit this.

**Never:** Silently pick one path and not tell the user.

### When requirements conflict — "I want it fast AND thorough AND cheap"

1. **Name the conflict** — "You've asked for X and Y, but they trade off because [reason]."
2. **Show the trade-off spectrum** — "More X means less Y. Here's what different positions look like."
3. **Ask for priority** — "If you had to rank these, what matters most?"
4. **If unresolvable** — Document as a design tension. Some conflicts are real. They're not bugs — they're constraints the implementation must manage.

### When information is missing — "The user didn't mention X"

1. **Distinguish required gaps from optional gaps:**
   - **Required gaps** (no identity, no boundaries) → pause the workflow, work with the user to fill them
   - **Optional gaps** (no tool preference, no knowledge source) → apply safe defaults, flag them
2. **Apply safe defaults for optional gaps** — The pattern system provides these. A "Review Partner" pattern has a default verification protocol, default confidence thresholds, default escalation rules.
3. **Flag every default** — In the spec, defaults are visually distinct from user decisions. The confidence map marks them as lower confidence.
4. **Required gaps pause the workflow** — "I need to know who this agent acts on behalf of before I can design its authority boundaries. Let's figure this out together."

---

## 9. State Machine
