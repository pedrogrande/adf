# Strategic Innovation System: Phased Implementation Plan

**Document Purpose**: Practical roadmap for incrementally building a 7-agent strategic innovation system, with critical decisions identified before implementation begins.

**Last Updated**: 7 April 2026 — All pre-Phase 1 decisions locked. Ready to build.

---

## Section 1: Phased Implementation Plan

### Phase 1 — Foundation Agents (Weeks 1-3)
**Goal**: Establish immediate value with two standalone agents that operate independently and prove the pattern.

**Agents to Build**:
1. **Opportunity Scout Agent**
   - *Why first*: Standalone operation, no dependencies, immediate value from day 1
   - *Scope*: Exa web search (native Agno tool), structured `Opportunity` output proposed via Telegram for human approval before DB write
   - *Value proof*: User receives daily Telegram digest of surfaced opportunities within first week
   
2. **Focus Guardian Agent**
   - *Why first*: Standalone, addresses immediate pain (priority drift), high user engagement
   - *Scope*: Reads `priorities` table (advisory only — human populates priorities), generates focus assessment, sends to Telegram for review
   - *Value proof*: Weekly Telegram focus drift report with actionable recommendations

**Infrastructure Built**:
- PostgreSQL as the single database: Agno session storage + all business data
- Domain tables: `opportunities`, `focus_assessments`, `priorities` — all with `user_id` column
- `advisor_team/shared.py`: `make_storage()` factory, `memory_db`, `session_db`
- Telegram bot: daily digest + inline approve/reject buttons
- Per-agent daily tool-call budget enforcement
- Structured audit logging (agent ID, timestamp, input hash, output summary, success)
- `.env` for all credentials; tool outputs passed as labelled `<sources>` block (never in system prompt)

**Dependencies**: ✓ All pre-Phase 1 decisions made — see Section 5 Decisions Log

**Value Delivered**: 
- Continuous opportunity scanning creating tangible opportunity pipeline
- Weekly focus check preventing strategic drift
- Proof of agent pattern, user learns interaction model
- Foundation for agent-to-agent communication tested

**Complexity**: **Low**  
Two simple Agno `Agent` primitives, minimal tool integration, no inter-agent coordination.

---

### Phase 2 — Analysis & Synthesis Layer (Weeks 4-6)
**Goal**: Add agents that transform raw inputs (from Phase 1 and human) into strategic outputs.

**Agents to Build**:
1. **Strategy Synthesis Agent**
   - *Why now*: Needs opportunity inputs from Scout (Phase 1 dependency)
   - *Scope*: Reads opportunities + human context, generates strategic recommendations across 7 decision domains
   - *Integration*: Consumes `Opportunity` records, writes `Strategy` records
   
2. **Monetization Analyst Agent**
   - *Why now*: Operates on strategies/opportunities, provides reality check early in pipeline
   - *Scope*: Financial modeling, revenue viability assessment per opportunity or strategy
   - *Integration*: Reads `Opportunity` + `Strategy`, writes `MonetizationAssessment`

**Infrastructure Enhanced**:
- New PostgreSQL tables: `strategies`, `monetization_assessments` (both with `user_id`)
- Agent-to-agent data contracts: Scout writes `opportunities` → Synthesis reads and writes `strategies` → Monetization reads both
- Telegram notifications: alert when synthesis or assessment is ready for review
- Approve/reject workflow extended: strategy cards sent to Telegram with inline buttons before committing to DB

**Dependencies**:
- Phase 1 agents operational and generating data
- Shared memory schemas stabilized
- Human review workflow defined

**Value Delivered**:
- Raw opportunities become actionable strategies
- Every strategy has monetization reality check before commitment
- User makes better-informed decisions with agent-assisted analysis
- First experience of multi-agent pipeline (Scout → Synthesis → Monetization)

**Complexity**: **Medium**  
More sophisticated prompts, data transformation between agents, structured output schemas required.

---

### Phase 3 — Process & Pipeline Management (Weeks 7-9)
**Goal**: Add process discipline — manage idea flow, apply design rigor, prevent pipeline stagnation.

**Agents to Build**:
1. **Innovation Pipeline Manager Agent**
   - *Why now*: Phase 2 creates flow of strategies/opportunities; now need pipeline management
   - *Scope*: Track ideas through stages (Scout → Assess → Validate → Pilot → Scale), recommend kills, monitor velocity
   - *Integration*: Reads all `Opportunity`, `Strategy`, writes `PipelineStatus`, triggers kill-decision workflows
   
2. **Design Thinking Facilitator Agent**
   - *Why now*: Validates opportunities/strategies are human-centered before heavy investment
   - *Scope*: Apply design thinking phases, track assumptions, generate prototype/test recommendations
   - *Integration*: Reads `Opportunity` + `Strategy`, writes `AssumptionBacklog`, `PrototypeRecommendation`

**Infrastructure Enhanced**:
- New PostgreSQL tables: `pipeline_items` (stage, age, `user_id`), `assumption_backlogs`, `prototype_recommendations`
- Pipeline stage state machine: status transitions always triggered by Telegram button-press (advisory model)
- Kill decision framework: agent recommends kill via Telegram; human presses confirm
- Assumption tracking linked to parent `opportunity_id` / `strategy_id`
- Web dashboard planning begins (Astro frontend) — read-only views of pipeline state

**Dependencies**:
- Sufficient throughput from Phase 1-2 agents (pipeline has content to manage)
- Kill criteria defined (business rules for when to stop)
- Design thinking process templates established

**Value Delivered**:
- Pipeline doesn't clog: old ideas get killed, new ideas flow
- Systematic application of design rigor to all initiatives
- User sees clear pipeline health metrics
- Resource allocation becomes data-informed (pipeline stage distribution)

**Complexity**: **Medium-High**  
State management across pipeline, kill-decision logic, integrating human feedback loops.

---

### Phase 4 — Orchestration & Full Automation (Weeks 10-12)
**Goal**: Meta-layer coordination for autonomous operation, intelligent routing, workflow automation.

**Agents to Build**:
1. **Orchestrator Agent (Meta-Agent)**
   - *Why last*: Requires all other agents operational to orchestrate effectively
   - *Scope*: Route work to appropriate agents, manage workflow state, escalate to human when needed
   - *Pattern*: Agno `Workflow` or `Team` with conditional routing logic
   - *Integration*: Invokes all 6 specialist agents, manages execution order, handles errors

**Infrastructure Enhanced**:
- Agno `Team` or `Workflow` coordinating all 6 specialist agents within a single orchestrated run
- Agent registry table in PostgreSQL (capability metadata, last-run timestamp)
- Priority queue: PostgreSQL-backed, ordered by signal strength + user-set priority
- Escalation rules engine: 3–5 explicit rules defined before build (e.g. conflicting agent outputs, confidence below threshold)
- Web dashboard (Astro frontend) upgraded to full approval UI — Telegram becomes backup notification channel
- Advanced monitoring: per-agent success rate, pipeline throughput, human override rate

**Dependencies**:
- All Phase 1-3 agents stable and tested
- Workflow patterns defined (which agent sequences are common)
- Human escalation criteria clear

**Value Delivered**:
- Near-autonomous operation: user wakes up to processed insights, not raw data
- Intelligent routing: right work goes to right agent automatically
- System self-monitors and escalates when stuck
- User transitions from operator to decision-maker

**Complexity**: **High**  
Multi-agent coordination, conditional logic, error handling, state recovery, complex Agno `Workflow` or `Team` patterns.

---

## Section 2: Questions & Decisions Required

### A. Architecture Decisions

| # | Decision | Status | Choice / Notes |
|---|----------|--------|----------------|
| A1 | Primary Agno primitive per agent | Open | `Agent` primitives for Phase 1–3; `Team`/`Workflow` in Phase 4 |
| A2 | Orchestrator pattern | Open (Phase 4) | Decide after Phase 3 complete — `Workflow` vs `Team` vs coordinator `Agent` |
| A3 | Agent-to-agent communication | ✓ **Decided** | Shared database pull model (see Decision 2) |
| A4 | Multi-tenancy design | ✓ **Decided** | Single-user now, `user_id` in all domain tables (see Decision 7) |
| A5 | Deployment model | Open (Phase 2) | Single process initially; revisit at Phase 2 |

---

### B. Memory & Storage Design

| # | Question | Status | Choice / Notes |
|---|----------|--------|----------------|
| B1 | Shared memory technology? | ✓ **Decided** | PostgreSQL only (see Decision 1). `advisor_team/shared.py` created. |
| B2 | What's shared vs agent-private? | ✓ **Decided** | Shared domain tables; agent-private session tables via `make_storage(table_name)` |
| B3 | Memory retention policy? | Open (Phase 1) | Default: keep all history; add 90-day expiry policy in Phase 1 if storage becomes a concern |
| B4 | Knowledge base (RAG) required? | Open (Phase 2) | Defer; PostgreSQL already supports `pgvector` if needed |
| B5 | User memory vs system memory? | ✓ **Decided** | Single user; `user_id` column in all domain tables for future isolation |

---

### C. Tool Integration Strategy

| # | Decision | Status | Choice / Notes |
|---|----------|--------|----------------|
| C1 | Tool integration depth | ✓ **Decided** | Native Agno tools by default; MCP only when shared across 3+ agents or needs isolation (see Decision 3) |
| C2 | Which tools are Phase 1 MVP? | ✓ **Decided** | Scout: Exa web search only. Guardian: reads `priorities` table. 1-2 tools per agent, expand in Phase 2. |
| C3 | Tool cost management | Open (Phase 1) | Per-agent daily call budget enforced in code (see Decision 6c) |
| C4 | Tool failure handling | Open (Phase 1) | Build retry + timeout logic from day 1 |
| C5 | Tool output caching | Open (Phase 2) | Defer; add Exa result caching in Phase 2 to reduce redundant calls |

---

### D. Agent Scope Boundaries

| # | Question | Status | Choice / Notes |
|---|----------|--------|----------------|
| D1 | Can Scout write opportunities to DB? | ✓ **Decided** | Proposes only — sends to Telegram for human approval before any write (see Decision 5) |
| D2 | Can Synthesis invoke Scout for more data? | Open (Phase 2) | Passive read for now; active invocation in Phase 4 Orchestrator |
| D3 | Focus Guardian authority? | ✓ **Decided** | Advisory only — recommends, never blocks (see Decision 5) |
| D4 | Can Monetization Analyst kill ideas? | ✓ **Decided** | Recommend only — human approves all state changes via Telegram |
| D5 | Pipeline Manager: can it auto-kill? | ✓ **Decided** | Always human-approved via Telegram; revisit in Phase 4 |

---

### E. Orchestration Strategy (Required: Pre-Phase 4)

| # | Decision | Impact | Decide By |
|---|----------|--------|-----------|
| E1 | Trigger model | Event-driven (new opportunity → auto-trigger pipeline) vs scheduled (daily batch) vs human-initiated | Responsiveness vs resource control | Phase 3 |
| E2 | Parallelization strategy | Which agents can run in parallel? (e.g., Synthesis + Monetization on same opportunity) | Throughput vs consistency | Phase 3 |
| E3 | Error recovery | Retry failed agent calls? Manual intervention? Partial results acceptable? | Reliability vs operational overhead | Phase 2 |
| E4 | Workflow versioning | Can workflows change while in-flight, or version-lock per execution? | Flexibility vs debugging complexity | Phase 4 |
| E5 | Human escalation thresholds | When does orchestrator stop and wait for human? (confidence < X%, conflicting agent outputs, etc.) | Autonomy vs safety | Phase 4 |

**Recommendation**: Start with scheduled daily batch (Phase 1-2), move to event-driven in Phase 3, build retry logic early, define 3-5 explicit escalation rules before Phase 4.

---

### F. Human-in-Loop Design

| # | Question | Status | Choice / Notes |
|---|----------|--------|----------------|
| F1 | Primary interaction mode? | ✓ **Decided** | Telegram bot (Mac + phone); Astro web dashboard in Phase 3+ (see Decision 4) |
| F2 | Notification volume control | Open (Phase 1) | Start with all outputs sent; add user-configurable filters in Phase 2 if fatigue occurs |
| F3 | Decision approval UI | ✓ **Decided** | Telegram inline buttons from Phase 1; web portal in Phase 3+ |
| F4 | Agent transparency | Open (Phase 1) | Show reasoning and sources by default (builds trust); add toggle in Phase 2 |
| F5 | Feedback loop | Open (Phase 3) | In-app corrections deferred to Phase 3 |

---

### G. Security & Safety

| # | Risk | Status | Choice / Notes |
|---|------|--------|----------------|
| G1 | Prompt injection via web-scraped content | ✓ **Decided** | Structural separation: tool outputs go in labelled `<sources>` block, never in system prompt (see Decision 6b) |
| G2 | Sensitive data in shared memory | Open (Phase 1) | No PII in domain tables initially; add field-level encryption if sensitive strategy data is stored |
| G3 | Tool credential management | ✓ **Decided** | `.env` + `python-dotenv`; per-agent env var namespacing (see Decision 6a) |
| G4 | Runaway costs | ✓ **Decided** | Per-agent daily call budget enforced in code (see Decision 6c) |
| G5 | Agent impersonation | Open (Phase 1) | Add `agent_id` column to all DB writes as audit trail in Phase 1 |

---

### H. Monitoring & Improvement (Required: Ongoing)

| # | Metric / Question | Why Track This | Implement By |
|---|-------------------|----------------|--------------|
| H1 | Agent invocation success rate | Detect failing tools or prompt brittleness | Phase 1 |
| H2 | Opportunity → Strategy → Launch funnel | Measure pipeline efficiency, identify bottlenecks | Phase 3 |
| H3 | Human override rate | If user rejects 80% of recommendations, agent needs tuning | Phase 2 |
| H4 | Time-to-value per opportunity | How fast does pipeline process new inputs? | Phase 3 |
| H5 | Agent output quality scoring | Can users rate outputs? Self-assessment by agents? | Phase 2 |
| H6 | Pattern capture mechanism | How do agents learn from past decisions? | Phase 4 |

**Recommendation**: Implement structured logging (agent ID, timestamp, input hash, output summary, success boolean) in Phase 1, build analytics dashboard in Phase 3.

---

## Section 3: Pre-Phase 1 Decisions Summary

**All decisions locked. ✓**

1. **Memory technology**: ✓ PostgreSQL only
2. **Communication model**: ✓ Shared database (pull model)
3. **Tool integration approach**: ✓ Native Agno tools by default; Exa for web search
4. **Human interface**: ✓ Telegram bot now; Astro web dashboard in Phase 3+
5. **Agent authority model**: ✓ Advisory only — all DB writes require Telegram approval
6. **Security baseline**: ✓ `.env` creds / structural prompt separation / per-agent call budgets
7. **Multi-tenancy**: ✓ Single-user now, `user_id` in all domain tables

## Section 5: Decisions Log

| # | Decision | Choice Made | Date | Notes |
|---|----------|-------------|------|-------|
| 1 | Memory technology | **PostgreSQL only** | 7 Apr 2026 | Consolidates to single service. SurrealDB not used for this team. Agno session/user memory + all business data (opportunities, strategies, pipeline) in PostgreSQL. `advisor_team/shared.py` created. |
| 2 | Agent-to-agent communication | **Shared database (pull model)** | 7 Apr 2026 | Agents write/read PostgreSQL records independently. No direct coupling. Agents run on separate schedules. Phase 4 Orchestrator may layer a Team/Workflow on top for within-session chaining. |
| 3 | Tool integration approach | **Native Agno tools by default** | 7 Apr 2026 | Use MCP only when a tool is shared across 3+ agents or needs process isolation. Web search: Exa (user has API key) over DuckDuckGo. MCP for external integrations (Notion, Linear). Custom wrappers as last resort. |
| 4 | Human interface | **Telegram bot (Phase 1), web dashboard (later)** | 7 Apr 2026 | Telegram for alerts, digests, and approve/reject actions. User has Telegram on Mac + phone and prior bot experience. Existing Astro frontend to become dashboard in Phase 3+. |
| 5 | Agent authority model | **Advisory only** | 7 Apr 2026 | No agent writes to the database without explicit Telegram button-press approval. Revisit after Phase 1 to promote low-risk actions to auto-execute. |
| 6 | Security baseline | **6a: `.env` + python-dotenv / 6b: structural separation / 6c: per-agent daily call budget** | 7 Apr 2026 | API keys in `.env` (never committed). Tool outputs always in labelled `<sources>` block, never injected into system prompt. Each agent has a configurable daily tool-call budget enforced in code. |
| 7 | Multi-tenancy | **Single-user now, `user_id` in schema from the start** | 7 Apr 2026 | Build for one user (hardcoded Telegram chat ID, no auth). All domain tables include a `user_id` column from day one for a smooth future migration if system is opened up. |

---

## Section 4: Expected Timeline

| Phase | Duration | Cumulative Weeks | Gate Criteria |
|-------|----------|------------------|---------------|
| **Pre-work** (decisions) | 1 week | Week 0 | ✓ All Section 3 decisions made. Next: schema design + Telegram bot setup. |
| **Phase 1** | 2-3 weeks | Weeks 1-3 | Scout + Guardian running daily, user receiving reports |
| **Phase 2** | 2-3 weeks | Weeks 4-6 | Strategy + Monetization agents operational, first full pipeline run (Scout → Synthesis → Assessment) |
| **Phase 3** | 2-3 weeks | Weeks 7-9 | Pipeline manager tracking ideas, design facilitator applied to ≥3 opportunities |
| **Phase 4** | 2-3 weeks | Weeks 10-12 | Orchestrator managing ≥5 automated workflows, human escalation working |
| **Stabilization** | 2 weeks | Weeks 13-14 | Bug fixes, performance tuning, documentation |

**Total**: ~14 weeks from decision to production-ready system (assuming part-time development).

---

## Section 5: Risk Flags

1. **Scope creep risk**: Each agent spec lists 10+ tools; building full tool suite per agent in one phase guarantees delay. Mitigation: 1-2 tools per agent Phase 1, expand incrementally.

2. **Memory schema churn**: If data models aren't stable by end of Phase 1, Phase 2-4 will require constant refactoring. Mitigation: Spend extra time on schema design in pre-Phase 1; use migration tooling (Agentia project suggests you have this).

3. **Agent prompt brittleness**: Complex prompts with many constraints fail unpredictably. Mitigation: Start with simple single-responsibility prompts, add constraints iteratively based on observed failures.

4. **Human-in-loop friction**: If approving every agent output takes 20 minutes/day, user will abandon system. Mitigation: Batch approvals, default-approve with audit trail, or increase agent autonomy where reversible.

5. **Inter-agent dependency deadlock**: If agents wait on each other circularly, system stalls. Mitigation: Draw dependency graph before Phase 2, ensure acyclic workflow paths.

---

## Next Steps

1. **Schedule decision session**: Block 2-3 hours to answer all "Pre-Phase 1" questions in Section 2
2. **Environment setup**: Provision SurrealDB (or chosen memory store), create Agno project scaffold
3. **Design Phase 1 agents**: Read `agent-design-principles-v0.2.md`, write design plans for Scout + Guardian using Agno Agent Designer mode
4. **Build Phase 1**: Implement, test, deploy first two agents
5. **User feedback loop**: Run Phase 1 for 1-2 weeks, collect observations before starting Phase 2

---

**Document Owner**: Pete Argent  
**Status**: Draft recommendation — requires decision session before implementation**
