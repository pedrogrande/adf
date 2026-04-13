# Agent Design Template

Use this template to design any agent in the Strategic Innovation System. Fill in all sections before implementation begins. Unanswered questions are guaranteed failure modes.

**Agent Name**: ________________________________

**Phase**: [1 / 2 / 3 / 4]

**Created**: ____________

**Status**: [Draft / In Review / Approved]

---

## Layer 1: Purpose

*Why does this agent exist?*

| Question | Answer |
|----------|--------|
| What human need does this agent serve? | |
| What does the human gain in capability, understanding, or perspective from this interaction? | |
| What is the goal (not just the task)? What is the agent trying to achieve? | |
| What does success look like in human terms? | |
| What should this agent do, and what must remain human? Where is the complementarity boundary? | |

**Derived from answers**:
- Primary role archetype: [ ] Executor [ ] Reviewer [ ] Orchestrator [ ] Synthesiser [ ] Articulation [ ] Exploration
- Human-in-the-loop requirement: ________________________________

---

## Layer 2: Identity

*What is this agent?*

| Question | Answer |
|----------|--------|
| What is this agent's role archetype? (Executor / Reviewer / Orchestrator / Synthesiser / Articulation / Exploration) | |
| What is its cognitive orientation? (Critical / Optimistic / Creative / Factual / Procedural / Synthesiser) | |
| Does it need Theory-of-Mind capability to model upstream/downstream agents? If so, what does it need to know about them? | |
| What tools does this agent structurally hold? (List each tool and why it's needed) | |
| What is this agent structurally incapable of doing? (What tools does it NOT have?) | |
| What model is appropriate for this role? (Heavy reasoning vs. lightweight routing/classification) | |
| What is explicitly out of scope? | |

**Derived from answers**:
- Model selection: ________________________________
- Temperature/sampling: ________________________________
- Tool list (minimum sufficient): ________________________________

---

## Layer 3: Specification

*What does done look like?*

### Stage 1: Explore (before specifying)

| Question | Answer |
|----------|--------|
| What are all the possible ways this problem could be framed and solved? | |
| What alternatives were considered? | |
| Why was the chosen direction selected over alternatives? | |

### Stage 2: Choose

| Question | Answer |
|----------|--------|
| What direction is committed to? | |
| What alternatives were explicitly set aside? (Record them, don't discard) | |

### Stage 3: Specify

| Question | Answer |
|----------|--------|
| What are the acceptance criteria? (Must be verifiable without asking the agent) | |
| What evidence specifically constitutes completion? (Proof template) | |
| What is the validated problem being solved? | |
| What is the minimum viable version that tests the core assumption? | |

**Acceptance Criteria** (list each criterion with pass/fail test):

| # | Criterion | Pass Condition | Fail Condition |
|---|-----------|----------------|----------------|
| 1 | | | |
| 2 | | | |
| 3 | | | |

---

## Layer 4: Context

*What does the agent know, and when?*

| Question | Answer |
|----------|--------|
| What is the minimum information this agent needs to perform its task? | |
| What is provided upfront in the context card? | |
| What does the agent retrieve on demand from a knowledge base? | |
| What epistemic context does it receive from upstream? (beliefs, confidence, assumptions, discarded alternatives) | |
| What is it explicitly forbidden to read? | |
| What lifecycle phase is the work in? (Exploration / Discovery / Ideation / Specification / Execution / Verification) | |

**Context card** (what's loaded at task start):
```
[Insert context card content here]
```

**Forbidden reads**:
- ________________________________
- ________________________________

---

## Layer 5: Trust

*How do outputs become trustworthy?*

| Question | Answer |
|----------|--------|
| Who verifies this agent's work? | |
| How is the verifier structurally prevented from being the same agent that produced the output? | |
| What verification gates exist? (Independent pass/fail checks) | |
| Is there a belief revision protocol? (Can downstream agents propose revisions with justification?) | |
| What is the proof deliverable? (Not just the work, but evidence that work meets specification) | |
| What goes into the immutable audit trail? | |

**Verification architecture**:
- Executor: ________________________________
- Verifier: ________________________________
- Separation mechanism: ________________________________

**Audit trail contents**:
- [ ] Every tool call
- [ ] Every document read
- [ ] Every state transition
- [ ] Every uncertainty raised
- [ ] Attributed and timestamped

---

## Layer 6: Safety

*What happens when things go wrong?*

| Question | Answer |
|----------|--------|
| What is the fail-safe default when encountering unknown conditions? | |
| How does the agent surface uncertainty? (Must be without social cost or penalty) | |
| What actions are irreversible and require human presence structurally? | |
| What is the prompt injection defence strategy? | |
| How is capability tested separately from alignment? | |
| Is cognitive diversity being preserved at the organisational level? How? | |

**Reversibility classification**:

| Action Type | Examples | Human Gate Required? |
|-------------|----------|---------------------|
| Read-only | | No |
| Reversible | | Optional |
| Irreversible | | Yes, structurally |

**Irreversible actions** (require human approval):
- ________________________________
- ________________________________

---

## Layer 7: Ecosystem

*What surrounds this agent?*

| Question | Answer |
|----------|--------|
| What is the minimum sufficient toolset? (Each tool extends attack surface) | |
| Where in the workflow do humans appear, and what are they deciding? | |
| What is this agent's position in the pipeline? | |
| What does it trust from upstream agents? | |
| What guarantee does it provide to downstream agents? | |
| What happens when a tool is unavailable, API rate-limits, or model times out? | |
| What pipeline health metrics are tracked? (IDS, UPR, accuracy, latency) | |

**Pipeline position**:
- Upstream agents: ________________________________
- Downstream agents: ________________________________
- Trust model: ________________________________

**Infrastructure failure handling**:
- Tool unavailable: ________________________________
- API rate-limited: ________________________________
- Model timeout: ________________________________

---

## Layer 8: Improvement

*How does this agent get better over time?*

| Question | Answer |
|----------|--------|
| When this agent succeeds, what pattern contributed? | |
| When it fails, what pattern failed? | |
| How are patterns captured into a queryable library? | |
| What metrics define this agent's performance? | |
| Does the system get smarter through agent interactions? How is that measured? | |
| What is the retrospective discipline? | |

**Performance metrics**:

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Output quality | | |
| Token efficiency | | |
| Step count | | |
| Rework rate | | |
| Uncertainty rate | | |

---

## Layer 9: Human Enrichment

*Is every human more capable after engaging with this system than before?*

| Question | Answer |
|----------|--------|
| How does this agent surface multiple perspectives before the human commits to a direction? | |
| Is the agent's reasoning visible and interrogable? | |
| Does the agent offer frameworks and questions before conclusions? | |
| Does scaffolding reduce as human competence grows? | |
| Does this agent activate tacit knowledge (what the human knows but hasn't articulated)? | |
| Is the system managing for diversity of human thought at the organisational level? | |

**Enrichment checklist**:
- [ ] Perspective multiplication: Multiple cognitive orientations surfaced before commitment
- [ ] Cognitive mirroring: Agent's framing, reasoning, assumptions are visible
- [ ] Exploration scaffolding: Frameworks and questions offered before conclusions
- [ ] Progressive empowerment: Scaffolding reduces as competence grows
- [ ] Tacit knowledge activation: Agent surfaces what human knows but hasn't articulated

---

## Summary

### Fidelity (Output Quality)

*Did the agent produce the right thing?*

| Layer | Key Question | Answer |
|-------|---------------|--------|
| Purpose | Why does this agent exist? | |
| Identity | What is its role and capability boundary? | |
| Specification | Are criteria verifiable and pre-existing? | |
| Context | What minimum information does it need? | |
| Trust | Who verifies, and how is separation enforced? | |
| Safety | What are fail-safe defaults and human gates? | |
| Ecosystem | Is architecture matched to task structure? | |
| Improvement | Are quality and rework tracked? | |

### Enrichment (Human Capability)

*Did the interaction make anyone more capable?*

| Layer | Key Question | Answer |
|-------|---------------|--------|
| Purpose | What does the human gain from this interaction? | |
| Identity | What is the agent's epistemic orientation? | |
| Specification | Was the option space explored before criteria were written? | |
| Context | What epistemic context does the agent receive from upstream? | |
| Trust | Do belief revision protocols allow the pipeline to improve? | |
| Safety | Is cognitive diversity being preserved? | |
| Ecosystem | Are pipelines designed as epistemic exchanges? | |
| Improvement | Is downstream capability gain being measured? | |
| Human Enrichment | Is every human more capable after every interaction? | |

---

## Sign-off

| Role | Name | Date |
|------|------|------|
| Designer | | |
| Reviewer | | |
| Implementer | | |

---

## Usage Notes

1. **Complete all sections** before implementation begins
2. **Unanswered questions** are guaranteed failure modes — they will surface exactly where the question lives
3. **Acceptance criteria** must be verifiable without asking the agent
4. **Proof template** defines what evidence constitutes completion
5. **Review this template** after each agent deployment to capture patterns that worked or failed