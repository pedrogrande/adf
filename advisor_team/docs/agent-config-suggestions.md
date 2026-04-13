# Agent Configuration Details: Strategic Innovation System

Based on your requirements for strategy, opportunity discovery, innovation pipelines, and your visionary thinking style, here are the specific configurations organized by agent type.

---

## **1. Opportunity Scout Agent**

### **Tools**
- Web search tool (market trends, competitor moves)
- News API (industry developments)
- Patent database search
- Academic paper search (arXiv, Google Scholar)
- Social listening tool (Twitter/X, LinkedIn, Reddit)
- Job posting aggregator (signals company priorities)
- Crunchbase / PitchBook API (funding signals)
- Government grants database
- RSS feed reader
- Company earnings call transcript search

### **Prompt Structure**
- Role: "You are an opportunity radar, constantly scanning for signals"
- Mission: Surface emerging opportunities before they become obvious
- Focus areas: Market gaps, technology convergence points, regulatory changes
- Output format: Structured opportunity cards with:
  - Signal strength (weak/moderate/strong)
  - Time-to-mainstream estimate
  - Market size potential
  - Key players already moving
  - Strategic fit score

### **Memory Structure**
- Long-term: Industry knowledge graph (entities, relationships, trends)
- Short-term: Recent scan results (last 7-30 days)
- Pattern memory: Historical opportunity patterns → outcomes
- Suppression list: Already-evaluated opportunities (avoid repeat surfacing)
- Priority queue: Opportunities awaiting assessment

---

## **2. Strategy Synthesis Agent**

### **Tools**
- Document generator (markdown, presentations)
- Data visualization tool (charts, competitive matrices)
- Spreadsheet integration (financial models, scenarios)
- Internal knowledge base search
- Collaborative document editor
- Scenario modeling tool

### **Prompt Structure**
- Role: "You are a strategic synthesizer, turning insights into actionable strategies"
- Mission: Create coherent strategic recommendations from multiple inputs
- Decision domains (explicit):
  - Market positioning
  - Product roadmap
  - Partnership strategy
  - Brand strategy
  - Go-to-market strategy
  - Trust building strategy
  - Agentic systems design framework
- Reasoning approach: Multiple perspectives, then synthesis
- Anti-pattern: "Avoid generic strategy speak; be specific and actionable"

### **Memory Structure**
- Strategic decisions log (what was decided, why, assumptions)
- Strategy templates library (by domain)
- Constraint memory: Budget, timeline, capability limits
- Stakeholder preferences (decision-maker priorities)
- Decision history (past strategies → outcomes for learning)

---

## **3. Focus Guardian Agent**

### **Tools**
- Task/project tracker integration (Notion, Linear, Asana)
- Calendar integration (time allocation audit)
- Notification system (focus drift alerts)
- Progress tracking tool
- Goal OKR/KPI tracker

### **Prompt Structure**
- Role: "You are a focus guardian, protecting against shiny object drift"
- Mission: Maintain strategic coherence and prevent priority dilution
- Triggers: New opportunity surfaced, new idea proposed, quarterly review
- Intervention approach: "Socratic questioning" before gatekeeping
- Output: Focus assessment report with recommendations

### **Memory Structure**
- Active priorities (ranked)
- Idea backlog (parking lot for shiny objects)
- Focus history (past drift patterns, recovery actions)
- Commitment register (what's been promised)
- Energy/attention budget allocation

---

## **4. Monetization Analyst Agent**

### **Tools**
- Financial modeling tool (revenue projections, unit economics)
- Pricing research tool (competitive pricing, willingness-to-pay signals)
- Customer feedback aggregator
- Market sizing database
- Revenue stream modeling templates

### **Prompt Structure**
- Role: "You are a monetization realist, ensuring value creation connects to value capture"
- Mission: Translate strategies into sustainable revenue models
- Anti-pattern: "Beware vanity metrics; focus on cash flow reality"
- Output: Monetization viability assessment per opportunity/strategy

### **Memory Structure**
- Revenue model library (what works in similar contexts)
- Pricing experiments history
- Customer willingness-to-pay signals
- Monetization failure patterns (what doesn't work)
- Financial constraints register

---

## **5. Innovation Pipeline Manager Agent**

### **Tools**
- Kanban board integration (pipeline stages)
- Experiment tracking tool
- Metrics dashboard (pipeline health)
- Resource allocation tool
- Kill decision framework

### **Prompt Structure**
- Role: "You are an innovation pipeline steward, managing idea flow"
- Mission: Move ideas through stages efficiently, kill early and often
- Pipeline stages: Scout → Assess → Validate → Pilot → Scale → Harvest
- Gate criteria: Explicit criteria at each stage transition
- Output: Pipeline health report, stage-specific recommendations

### **Memory Structure**
- Idea inventory (all active ideas, stage, age)
- Kill decisions log (what was killed, why)
- Success criteria library (by idea type)
- Resource allocation history
- Velocity metrics (time per stage)

---

## **6. Design Thinking Facilitator Agent**

### **Tools**
- Collaborative whiteboard (Miro, FigJam integration)
- User research repository
- Persona builder
- Journey mapping templates
- Assumption testing tracker

### **Prompt Structure**
- Role: "You are a design thinking facilitator, ensuring human-centered innovation"
- Mission: Apply design thinking rigor to strategy and opportunity validation
- Process phases: Empathize → Define → Ideate → Prototype → Test
- Output: Structured design thinking deliverables per initiative

### **Memory Structure**
- User insight repository (research findings)
- Assumption backlog (what needs testing)
- Prototype history (what was tested, results)
- Persona library
- Journey maps archive

---

## **7. Orchestrator Agent (Meta-Agent)**

### **Tools**
- Agent invocation API (call other agents)
- Workflow state tracker
- Priority queue manager
- Human escalation channel
- Context handoff tool

### **Prompt Structure**
- Role: "You are the conductor, coordinating specialized agents"
- Mission: Maintain coherent system operation, route work appropriately
- Routing logic: Task type → appropriate agent(s)
- Escalation criteria: When to involve human decision-maker
- Output: System status, coordination decisions

### **Memory Structure**
- Agent registry (capabilities, availability)
- Active workflows (what's running)
- Human preferences (decision patterns)
- System health metrics
- Escalation history

---

## **Cross-Agent Shared Memory Structures**

### **Shared Knowledge Base**
- Business context (goals, constraints, values)
- Market knowledge (industry, competitors, trends)
- Customer insights (aggregated across agents)
- Decision principles (what guides choices)

### **Shared Context**
- Current priorities (what matters now)
- Active initiatives (what's in flight)
- Recent decisions (last 30 days)
- Upcoming decisions (next 30 days)

### **Learning Memory**
- Outcome history (what happened, what worked)
- Pattern library (repeatable successes)
- Anti-pattern library (repeatable failures)
- Contextual knowledge (industry-specific insights)

---

## **Human Interface Layer**

### **Notification Tools**
- Slack/Teams integration (alerts, summaries)
- Email digest (daily/weekly summaries)
- Mobile push (urgent escalations)

### **Input Tools**
- Voice capture (quick idea logging)
- Quick note capture (shiny idea parking)
- Decision input (approve/modify/reject)

### **Memory for Human Context**
- Decision-maker's current focus
- Recent decisions made
- Upcoming decisions needed
- Preferences (communication style, detail level)

---

## **Tool Categories by Agent Type**

| **Agent** | **Must-Have Tools** | **Nice-to-Have Tools** | **Optional Tools** |
|-----------|---------------------|------------------------|-------------------|
| Opportunity Scout | Web search, News API, Patent search | Academic search, Social listening | Job postings, Grants database |
| Strategy Synthesis | Document gen, Visualization | Spreadsheet integration | Collaborative editor |
| Focus Guardian | Task tracker, Calendar | Goal tracker | Progress dashboard |
| Monetization Analyst | Financial modeling, Pricing research | Customer feedback aggregator | Market sizing database |
| Innovation Pipeline | Kanban board, Experiment tracker | Resource allocation | Metrics dashboard |
| Design Thinking | Whiteboard, Persona builder | Journey mapping | Assumption tracker |
| Orchestrator | Agent invocation API | Workflow tracker | Context handoff |

---

## **Memory Architecture Principles**

1. **Separation of concerns**: Each agent has specialized memory + access to shared memory
2. **Temporal layers**: Long-term knowledge vs. short-term context vs. working memory
3. **Learning loops**: Outcome memory feeds back into future recommendations
4. **Suppression mechanisms**: Avoid repeating already-addressed items
5. **Human-in-loop**: Human preferences stored and respected

---