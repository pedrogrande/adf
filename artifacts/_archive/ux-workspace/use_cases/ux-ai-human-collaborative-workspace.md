---
title: 'Use Case Expansion: AI+Human Collaboration Workspace'
description: 16 use cases for AI+Human collaborative workspaces, analysing the Shannon
  Problem, sub-tasks, and extraction opportunities for each
artifact_type: use_case
created: 2025-04-28 10:00:00+00:00
updated: '2026-04-28T07:22:46.678164+00:00'
status: approved
project: AI+Human Collaborative Workspace
tags:
- ux
- use-cases
- shannon-problem
- collaborative-workspace
- extraction
version: 1
---

# Use Case Expansion: AI+Human Collaboration Workspace

## The Analysing Lens

Before expanding, I want to name the principle that guided this expansion, because it'll matter when we design the interaction paradigm:

> **The Shannon Problem**: LLMs transmit enormous bandwidth through a channel (text) that has no semantic encoding. The human receiver must decode signal from noise, decompose structure from prose, and extract actionability from narrative. Every use case below manifests this differently, and each manifestation tells us something about what the interaction model must support.

For each use case I've identified:
- **Sub-tasks** — the atomic operations within the category
- **The Wall of Text Problem** — how the Shannon Problem manifests specifically here
- **Extracting Value** — what it would look like to decompose the output into manipulable, valuable components
- **Uncommon Use Cases** — the edges where existing tools fail hardest and where novel interaction paradigms have the most room to innovate

---

## 1. Written Content Production

**Sub-tasks**: Drafting, editing, restructuring, tone adaptation, format translation (blog→thread→deck→script), sourcing evidence, fact-checking, generating variants, argument structuring, abstract/summary generation, critique and counter-argument generation

**The Wall of Text Problem**: AI generates full drafts that bury 3 brilliant insights in 2000 words of filler. You can't isolate the insights, can't keep section 2 while discarding section 4, and can't see the argument's skeleton separately from its prose.

**Extracting Value**:
- Argument skeleton as a separate, manipulable object from the prose
- Claims tagged separately from their supporting evidence
- Quotable phrases extracted as independent artefacts
- Tone as a layer that can be adjusted independently of substance
- The 3 insights surfaced as standalone, reusable components

**Uncommon Use Cases**:
- **Collaborative argument development** — not "write me an article" but "help me build an argument" where claims, evidence, counter-arguments, and reasoning chains are first-class objects you can rearrange
- **Style transfer on existing content** — change the voice without changing the substance
- **Meeting notes → structured artefacts** — raw notes decomposed into decisions, action items, open questions, and commitments as separate objects
- **Cross-medium translation** — same core content as blog post, Twitter thread, slide deck, and video script, with structure preserved across formats

---

## 2. Strategy Development

**Sub-tasks**: Vision articulation, goal decomposition, competitive analysis, scenario planning, strategic option generation, risk assessment, assumption mapping, stakeholder analysis, strategic narrative construction, strategy versioning

**The Wall of Text Problem**: Strategy documents are dense and interdependent. The valuable components — assumptions, risks, dependencies, options — are buried in prose. You can't "play" with a strategic option to see what happens. You can't isolate the assumption that, if wrong, collapses the whole strategy.

**Extracting Value**:
- Assumptions isolated and independently testable
- Strategic options as manipulable objects (select one and see cascading effects)
- Dependencies mapped separately from the narrative
- Knowns vs unknowns vs known-unknowns as distinct artefact types
- Confidence levels attached to each component

**Uncommon Use Cases**:
- **Strategy simulation** — "What happens to this strategy if assumption X changes?" — live, interactive
- **Strategic assumption stress-testing** — identify which assumptions the strategy is most fragile to
- **Alignment detection** — map where stakeholders agree, disagree, and have different mental models
- **Strategy versioning** — track how strategic thinking evolved over time, with explicit records of what changed and why

---

## 3. Problem Solving with Design Thinking

**Sub-tasks**: Problem framing, empathy mapping, ideation, prototyping, assumption reversal, constraint reframing, root cause analysis, solution evaluation, iteration design

**The Wall of Text Problem**: Design thinking outputs are inherently multi-modal — maps, sketches, matrices, journeys — but AI forces them into prose. The relational structure between insights, the tension between competing ideas, and the progression from problem to solution are all lost in the linearisation.

**Extracting Value**:
- Each insight as a manipulable card that can be moved, connected, grouped
- Connection mapping between insights visible separately from the insights themselves
- The problem frame separated from the solution ideas
- Tension points as standalone objects that can be examined
- "How Might We" questions as seeds that can each sprout their own exploration

**Uncommon Use Cases**:
- **Problem reframing service** — same problem, 5 different frames, each generating different solution spaces
- **Constraint-based ideation** — "Given these constraints, what's possible?" — constraints as interactive parameters
- **Anti-solution generation** — "What would make this problem worse?" — then invert to find solutions
- **Rapid assumption reversal** — "What if the opposite of this assumption were true?"

---

## 4. Data Analysis for Insights

**Sub-tasks**: Pattern recognition, anomaly detection, trend identification, correlation discovery, hypothesis generation, visualisation, narrative creation from data, statistical testing, outlier analysis

**The Wall of Text Problem**: AI narrates data but you can't drill into which data point supports which claim. The insight and the evidence are inseparable. You can't interact with the data directly or ask "show me what changes if we remove this outlier."

**Extracting Value**:
- Every claim linked to its supporting data evidence
- Anomalies as independent, clickable objects
- Methodology separated from findings
- Trends interactive, not just described
- Confidence intervals attached to each insight
- Counter-narratives surfaced alongside the primary narrative

**Uncommon Use Cases**:
- **Hypothesis-driven analysis** — start with explicit hypotheses, test them against data, show which survived
- **Counter-analysis** — "What would someone who disagrees with this finding argue?" — structural devil's advocate
- **Temporal comparison** — "How has this pattern changed over time?" — with the change isolated as its own artefact
- **Narrative vs. data separation** — the story the data tells vs. the data itself, so you can challenge either independently

---

## 5. Research and Learning

**Sub-tasks**: Literature review, concept exploration, knowledge gap identification, connection mapping, curriculum design, mental model building, evidence synthesis, source evaluation, claim verification

**The Wall of Text Problem**: Research summaries blend established knowledge with novel insights with contradictions. You can't distinguish "I knew this" from "this is new" from "this contradicts what I thought." The novelty signal is lost.

**Extracting Value**:
- Knowledge gap map — what don't I know yet?
- Consensus vs. controversy as distinct categories
- Mental models extracted as reusable, standalone frameworks
- Novelty tagging — new to me vs. new to field vs. new to world
- Source quality separated from claim quality
- Connections between concepts made explicit and navigable

**Uncommon Use Cases**:
- **Personal knowledge gap analysis** — given what you know, what should you learn next?
- **Concept lineage mapping** — how did this idea evolve? Who built on whom?
- **Contradiction detection** — "What do sources disagree about regarding this topic?" — the disagreements surfaced as primary output
- **Expertise progression tracking** — "What did I understand before this session vs. after?" — learning made visible
- **Mental model extraction** — not "explain this concept" but "build me a mental model I can reuse"

---

## 6. Planning and Scheduling

**Sub-tasks**: Task decomposition, dependency mapping, timeline creation, resource allocation, risk planning, priority sequencing, milestone definition, estimation, critical path analysis

**The Wall of Text Problem**: Plans in prose hide the structure. Dependencies are invisible. The critical path is buried. Adjusting one task requires re-reading everything. You can't see what happens when one assumption changes.

**Extracting Value**:
- Tasks, dependencies, resources, and milestones as distinct object types
- Critical path as its own extractable artefact
- Assumptions the plan rests on, isolated and testable
- Each task as a manipulable object that can be dragged, reordered, reassigned
- Risk factors as adjustable parameters that cascade through the plan

**Uncommon Use Cases**:
- **Plan stress-testing** — "What happens to the timeline if this assumption is wrong?"
- **Multi-scenario planning** — optimistic, realistic, pessimistic as parallel, comparable artefacts
- **Plan comparison** — "How does Plan A differ from Plan B?" — differences surfaced as a primary output
- **Dependency-first planning** — start from what depends on what, then fill in details

---

## 7. Creating Charts and Diagrams

**Sub-tasks**: Concept mapping, process flow design, system architecture, relationship visualisation, comparison matrices, timeline diagrams, decision trees, stakeholder maps, causal loop diagrams

**The Wall of Text Problem**: AI describes diagrams in prose. The spatial and relational information — which is the *entire point* of a diagram — is trapped in linear text. You can't interact with nodes and edges.

**Extracting Value**:
- Structured data for any visualisation: nodes, edges, and properties as first-class, manipulable objects
- The data separated from the visual presentation layer
- Every element in a diagram interactive, editable, and reconnectable
- Layout as an independent concern — same data, multiple visual forms
- Annotations and evidence attached to specific nodes/edges

**Uncommon Use Cases**:
- **Live diagram evolution** — start with a concept, the diagram grows as understanding deepens
- **Diagram-to-knowledge extraction** — "What does this diagram reveal that prose couldn't?"
- **Multi-layer diagrams** — same structure, different overlays (risk, cost, ownership, priority)
- **Diagram comparison** — "What changed between version 1 and version 2?" — structural diffs, not textual diffs

---

## 8. Life Management

**Sub-tasks**: Goal tracking, habit formation, decision logging, relationship management, idea capture, energy management, priority management, value alignment, commitment tracking, reflection practice

**The Wall of Text Problem**: Life advice is generic. AI can't distinguish what's already working for you from what's a new suggestion. The same output could apply to anyone. Your specific patterns, history, and context are invisible in the response.

**Extracting Value**:
- Universal principles separated from personal applications
- Action items extracted independently from insights
- Start/stop/continue classification as distinct categories
- Energy patterns separated from time commitments
- Recurring personal patterns surfaced as standalone observations

**Uncommon Use Cases**:
- **Decision quality review** — "How did past decisions turn out? What can I learn from my decision patterns?"
- **Energy-pattern-aware scheduling** — match commitments to energy levels, not just calendar availability
- **Value-alignment audit** — "Are my actions matching my stated values?" — with the gaps surfaced as primary output
- **Personal pattern recognition** — "What patterns keep showing up in my life?" — across decisions, relationships, energy, commitments
- **Idea graveyard management** — ideas you've considered and decided against, with reasoning preserved, so you don't keep revisiting them

---

## New Categories: Beyond the Original Eight

These are use cases that don't fit neatly into any of the above, and where the wall of text problem creates particularly acute pain.

---

## 9. Decision-Making and Judgment Support

**Why it's distinct from strategy**: Strategy is about direction and positioning. Decision-making is about specific choices under uncertainty with real consequences — "Do we hire this person?", "Do we take this deal?", "Do we pivot now?"

**Sub-tasks**: Option enumeration, criteria definition, weighted evaluation, risk assessment, reversibility classification, decision logging, bias detection, regret minimisation, second-order effect analysis

**The Wall of Text Problem**: AI gives you a recommendation buried in prose. You can't see the options, criteria, and evidence separately. You can't adjust one criterion's weight and see how the recommendation changes.

**Extracting Value**:
- Options as cards that can be compared side by side
- Criteria as adjustable weights with live recalculation
- Evidence as linked objects attached to specific claims
- Confidence and reversibility as visual, not textual, indicators
- Decision trail — every decision with its inputs, reasoning, and outcome tracked

**Uncommon Use Cases**:
- **Reversibility-first decision framing** — "Can this be undone? If so, decide fast. If not, decide slow."
- **Bias detection** — "What cognitive biases might be affecting this decision?"
- **Second-order effect mapping** — "What happens as a consequence of this consequence?"
- **Regret minimisation** — "Which option would I regret NOT taking?"

---

## 10. Creative Exploration and Ideation

**Why it's distinct from problem-solving**: Problem-solving converges on a solution. Creative exploration diverges — generating possibilities, making unexpected connections, playing with "what if" without needing an answer.

**Sub-tasks**: Brainstorming, lateral thinking, combinatory play, analogy generation, constraint-based creativity, "what if" scenarios, random stimulus association, SCAMPER operations, cross-domain inspiration

**The Wall of Text Problem**: AI generates lists that are linear, sequential, and forgettable. You can't riff on individual ideas. You can't combine two ideas to see what emerges. You can't mark one idea as "interesting" and have the system generate more in that direction.

**Extracting Value**:
- Each idea as a seed that can grow, branch, and combine with others
- Idea genealogy — "Where did this idea come from? What inspired it?"
- Mutation operations — "What if we changed this one thing about this idea?"
- Combination operations — "What if we merged these two ideas?"
- Idea quality signals separated from idea novelty signals

**Uncommon Use Cases**:
- **Idea breeding** — take two ideas, generate their offspring
- **Constraint-based creativity** — add constraints, see what emerges
- **Cross-domain pollination** — "What would a biologist/a musician/a chef see in this problem?"
- **Idea maturation tracking** — ideas start as seeds, grow over sessions, connect to other ideas, get pruned or cultivated

---

## 11. Communication and Relationship Management

**Why it's distinct from content production**: Content production is about the message. Communication management is about the *relationship* — understanding dynamics, calibrating tone for specific audiences, navigating conflict.

**Sub-tasks**: Tone calibration, audience adaptation, conflict resolution preparation, stakeholder mapping, communication timing, follow-up tracking, difficult conversation preparation, trust building, expectation management

**The Wall of Text Problem**: AI writes an email, but you can't separate what you say from how you say it. You can't see how different audiences might receive the same message. The relational context — history, dynamics, power — is invisible in the output.

**Extracting Value**:
- Content separated from tone — adjust one independently of the other
- Relationship dynamics extracted from interaction history
- Audience reception previews — "How might Person A vs Person B receive this?"
- Escalation signals as separate from the message content
- Follow-up actions extracted and trackable

**Uncommon Use Cases**:
- **Difficult conversation simulation** — practice the conversation before having it, with the agent playing the other person
- **Stakeholder empathy mapping** — "What does this person care about? What are they worried about? What would make them say yes?"
- **Communication pattern analysis** — "How has my communication style changed over the past month? Am I more defensive? More collaborative?"
- **Timing optimisation** — "When is the best time to send this message given the relationship context?"

---

## 12. System Design and Architecture

**Why it's distinct from strategy or planning**: This is about designing *systems* — software, organisational, conceptual — where components have defined interfaces, constraints, and trade-offs.

**Sub-tasks**: Requirements gathering, component design, interface definition, constraint mapping, trade-off analysis, iteration design, dependency analysis, failure mode analysis, integration design

**The Wall of Text Problem**: AI describes architecture in prose. You can't see components, relationships, and boundaries separately. You can't isolate a trade-off and examine its implications independently.

**Extracting Value**:
- Components as objects with defined interfaces and responsibilities
- Trade-offs as explicit decision records (we chose X over Y because Z)
- Constraints as testable, adjustable properties
- Boundaries as visible demarcations
- Failure modes as separate artefacts linked to the components they affect

**Uncommon Use Cases**:
- **Constraint-first design** — define what's not possible, then find the space of what is
- **Failure mode pre-mortem** — "How would this system fail?" before building it
- **Trade-off explorer** — "What happens to the system if we change this constraint?"
- **Architecture evolution** — "How does this architecture need to change as requirements change?"

---

## 13. Knowledge Management and Sensemaking

**Why it's distinct from research**: Research is about discovering new information. Sensemaking is about making sense of information you already have — finding patterns, contradictions, and gaps across what you know.

**Sub-tasks**: Synthesis, contradiction detection, thematic clustering, gap identification, provenance tracking, mental model construction, narrative weaving, uncertainty mapping

**The Wall of Text Problem**: AI summarises everything into a flat narrative. You lose the structure, the disagreements, and the nuances. "Some experts believe X, others Y" becomes "X and Y are perspectives."

**Extracting Value**:
- Established facts separated from emerging theories from open questions
- Who believes what and why — mapped and navigable
- Contradictions surfaced as primary output, not smoothed over
- Gaps in understanding made explicit and prioritised
- Provenance attached to every claim

**Uncommon Use Cases**:
- **Contradiction mapping** — "Where do my sources disagree, and what would resolve the disagreement?"
- **Knowledge frontier detection** — "What's the edge of what I know? What's just beyond it?"
- **Belief evolution tracking** — "How has my understanding of this topic changed over time?"
- **Unknown unknowns surfacing** — "What am I not even aware I should be asking about?"

---

## 14. Financial and Business Modelling

**Sub-tasks**: Revenue modelling, cost estimation, scenario testing, sensitivity analysis, unit economics, funding strategy, financial projection, break-even analysis, valuation

**The Wall of Text Problem**: AI gives you a business plan but you can't interact with the assumptions separately from the conclusions. Change one assumption and you need to regenerate everything.

**Extracting Value**:
- Every assumption as an adjustable parameter with live recalculation
- Sensitivity analysis visible at a glance — which assumptions matter most?
- The model separated from the narrative — change the numbers, the story updates
- Scenario comparison as a primary interface, not an afterthought

**Uncommon Use Cases**:
- **Assumption stress-testing** — "Which assumptions, if wrong, would change the conclusion?"
- **Scenario playground** — drag sliders, see cascading effects in real time
- **Break-even explorer** — "How many customers do we need at what price point?"
- **Model version comparison** — "How has our financial model evolved? What changed and why?"

---

## 15. Personal Development and Coaching

**Why it's distinct from life management**: Life management is about running your life. Personal development is about growing — building self-awareness, developing skills, expanding capability.

**Sub-tasks**: Pattern recognition in behaviour, blind spot identification, strength mapping, feedback integration, development plan creation, progress tracking, cognitive bias awareness, emotional intelligence development

**The Wall of Text Problem**: AI gives generic coaching advice. It can't connect to your specific patterns, history, and growth trajectory. The same advice applies to anyone.

**Extracting Value**:
- Universal advice separated from personally relevant insights
- Recurring personal patterns surfaced and tracked over time
- Strengths vs. development areas as a living, evolving map
- Progress visible — "What have I actually improved at?"
- Specific, contextual feedback distinct from general principles

**Uncommon Use Cases**:
- **Pattern mirroring** — "You tend to do X when Y happens. Here are three recent examples."
- **Blind spot surfacing** — "You've never mentioned Z, but it appears in 40% of your situations."
- **Growth tracking** — "How has your thinking about this topic changed over the past 6 months?"
- **Strength amplification** — not just fixing weaknesses, but deliberately leveraging identified strengths

---

## 16. Monitoring and Sensemaking of Ongoing Situations

**Why it's distinct**: This is about *ongoing* tracking, not one-time analysis. Markets evolve, projects change, stories develop. The value is in what's *new* and what's *changed*, not what's the same.

**Sub-tasks**: Signal detection, pattern change notification, trend tracking, alert generation, synthesis across sources, anomaly flagging, significance assessment

**The Wall of Text Problem**: AI gives you a daily digest. You can't see what changed, what's new, what's escalating. The signal — what's different — is buried in the noise of what's the same.

**Extracting Value**:
- Change detection as a first-class output type — "What's different since last time?"
- The new separated from the ongoing
- Signals escalated by importance and urgency independently
- Trend direction visible at a glance, not buried in prose
- Anomalies surfaced as primary artefacts

**Uncommon Use Cases**:
- **Pattern shift detection** — "This market has been trending up for 3 months. This week, the pattern changed. Here's what's different."
- **Signal vs. noise separation** — "Out of 50 things that happened, these 3 matter. Here's why."
- **Narrative drift tracking** — "How has the story about this topic changed over the past month?"
- **Early warning systems** — "This indicator is approaching a threshold. No action needed yet, but worth watching."

---

## Cross-Cutting Patterns

Looking across all 16 categories, several patterns emerge that directly inform what the interaction paradigm must support:

1. **Decomposition is universal** — Every use case benefits from breaking outputs into their constituent parts (claims, evidence, assumptions, actions, questions) and making those parts independently manipulable.

2. **Structure is more valuable than prose** — The same information, structured rather than narrativised, is more useful. The narrative is one view of the data, not the data itself.

3. **The same content needs multiple views** — A strategy needs to be viewable as a narrative, as a set of assumptions, as a dependency map, as a risk matrix. The content is the same; the view changes.

4. **Interactivity is not a feature — it's the paradigm** — Every use case benefits from being able to adjust, compare, combine, and explore rather than just receive.

5. **Context and personalisation matter** — Generic advice is the least valuable output. The same framework applied to your specific context, history, and patterns is where the value lives.

6. **Time adds a dimension that current tools ignore** — Strategies evolve, decisions have outcomes, patterns emerge over time. Current tools treat every interaction as stateless.

These patterns are the raw material for designing a fundamentally different interaction model.
