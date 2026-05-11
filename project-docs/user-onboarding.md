Great question! This spans business strategy, UX design, and agentic architecture — so let me pull in the full team to get a well-rounded answer. I'll create tasks for each specialist to weigh in from their domain, then synthesize the results.All three tasks are independent — let me run them in parallel to get each perspective simultaneously.All three experts have delivered rich, detailed perspectives. Let me synthesize these into a unified framework.Here's the **synthesized framework** — what information about a user is useful for an agent to have when designing an agent or agentic workflow:

---

# User Context for Agent Design: A Unified Framework

The three perspectives (business strategy, UX/interaction, and agentic architecture) converge on a critical insight: **the agent doesn't need a flat user profile — it needs typed calibration parameters, each of which changes a specific aspect of its behavior.** Below is the consolidated taxonomy, organized into **8 domains**, each with a clear purpose and priority tier.

---

## 1. 🧑 WHO THEY ARE — Identity & Authority

> **What it calibrates:** Where the human authority boundary sits, what the agent can decide vs. escalate, and how the agent speaks.

| What to Know | Why It Matters |
|---|---|
| **Role & decision authority** | Can they approve budget? Deployment? Tool changes? If not, who can? Wrong assumption = designing for someone who can't implement. |
| **Domain expertise depth** | What they know deeply (years of judgment, pattern recognition) = what agents should **NOT** replace. Defines the human side of complementarity. |
| **Technical fluency** | "Pydantic schema" vs. "a structured form." Determines specification surface, vocabulary, and whether to expose implementation details. |
| **Cognitive style** | Big-picture vs. step-by-step? Framework-first vs. example-first? Changes entire interaction mode, session structure, and disclosure sequence. |
| **AI/automation experience** | First-time users need possibility expansion; experienced users need boundary calibration. Past failures create justified caution. |
| **Identity threat level** | How much of their professional identity is tied to the work being automated? High threat → design as amplification, not replacement. |

---

## 2. 🏢 WHERE THEY WORK — Organizational & Environmental Context

> **What it calibrates:** Governance complexity, integration requirements, stakeholder landscape, and how much verification infrastructure is needed.

| What to Know | Why It Matters |
|---|---|
| **Industry & domain** | A law firm's risk tolerance and regulatory environment are fundamentally different from a marketing agency's. Failure modes are domain-specific. |
| **Organization size & structure** | 3-person firm vs. 500-person enterprise — different governance, deployment complexity, and team structures. |
| **Team composition & reporting** | Who does what now? Who would interact with the agent? Who verifies output? Complementarity allocation depends on knowing who the humans are. |
| **Organizational culture** | "Move fast" vs. "everything reviewed twice" — determines how much verification infrastructure is needed. |
| **Stakeholder landscape** | Who else is affected? Who reviews output? Who bears liability? The agent must serve the full human ecosystem, not just the primary user. |
| **Approval chain** | How many layers of sign-off? Determines where human checkpoints must exist. |
| **Client expectations** | Do clients require human-only work? Must AI involvement be disclosed? Affects whether agents can be used at all. |

---

## 3. 🔄 WHAT THEY DO NOW — Current Workflows

> **What it calibrates:** Task decomposition, complementarity analysis, and where agents create the most value.

| What to Know | Why It Matters |
|---|---|
| **End-to-end task map** | The starting point for complementarity analysis. You can't allocate work without knowing what the work IS. |
| **Time distribution per task** | Where does time go? 8 hours of mechanical review is a different target than 30 minutes of nuanced judgment. |
| **Current bottlenecks** | Where work piles up = highest-value target for agent assistance. |
| **Variation patterns** | High variation needs more human judgment; low variation is ripe for full agent handling. Maps to confidence × reversibility governor. |
| **Volume & frequency** | Determines ROI — high volume justifies infrastructure investment; low volume may not. |
| **Current failure modes** | Where does the workflow break today? Agent design should fix existing failures, not introduce new ones. |
| **What's been tried & abandoned** | Previous AI attempts that failed — why? These are the specific problems the design must avoid recreating. |

---

## 4. 🛠️ WHERE IT LIVES — Tools, Systems & Data

> **What it calibrates:** Architecture constraints, integration design, output schemas, and what's technically feasible.

| What to Know | Why It Matters |
|---|---|
| **Current tool stack** | Agents must integrate with existing systems (LEAP, Salesforce, Outlook, etc.), not create parallel workflows. |
| **Data sources** | Where does information come from? Determines what agents can access automatically vs. what needs manual input. |
| **Data sinks & formats** | Where does output go? PDF, DOCX, JSON? Downstream systems dictate output schema. |
| **Integration points** | What connects to what? Which systems talk, and which don't but should? Identifies bridging opportunities and hard constraints. |
| **Network & access constraints** | VPN, firewalls, air-gapped systems — determines whether agents can use external APIs or must operate locally. |
| **Skill ceiling for maintenance** | Who maintains this after deployment? An agent needing a developer is useless if the team doesn't have one. |

---

## 5. 🚧 WHAT STOPS THEM — Constraints & Boundaries

> **What it calibrates:** Hard boundaries that gate design — these are non-negotiable, not preferences.

| What to Know | Why It Matters |
|---|---|
| **Compliance obligations** | The hardest constraint. If the law requires a qualified person to review X, the agent can prepare but never finalize X. |
| **Security & privacy requirements** | Data classification, encryption, residency rules. Determines what agents can see, process, and store. May block cloud-based agents entirely. |
| **Contractual constraints** | Client contracts prohibiting third-party data processing. Common dealbreaker for agent deployment. |
| **Budget** | $500/month vs. $50,000/month — fundamentally different design scope. |
| **Timeline & urgency** | "Needed yesterday" vs. "planning for next quarter" — time pressure restructures oversight, it doesn't eliminate it. |
| **Non-negotiables** | What must NEVER change regardless of efficiency gains. Hard boundaries the design cannot cross. |

---

## 6. 💥 WHAT BREAKS — Failure, Risk & Stakes

> **What it calibrates:** Verification intensity, progressive autonomy speed, and how much to invest in safety infrastructure.

| What to Know | Why It Matters |
|---|---|
| **Reversibility of outcomes** | The single most important variable for autonomy decisions. Fully reversible → autonomy faster; irreversible → human-supervised longer. |
| **Cost of failure** | Financial, legal, reputational impact of worst-case error. High cost = more verification layers, slower autonomy. |
| **Error tolerance** | What's acceptable? 99% accuracy means different things for marketing emails vs. medical diagnoses. |
| **Who bears the risk** | Who gets sued if it's wrong? If the user bears all risk, the spec needs stronger verification and human-judgment gates. |
| **Current error-handling process** | What happens when something goes wrong today? Agent verification must be at least as good. |
| **Escalation paths** | Who gets called? What requires human intervention? The design must define this if it doesn't exist. |
| **Past AI failures** | What went wrong before? Specific failures create specific trust barriers and resistance patterns. |

---

## 7. 🤝 HOW THEY INTERACT — Trust, Cognition & Communication

> **What it calibrates:** The interaction surface — how often the agent explains reasoning, how it signals uncertainty, output format, session rhythm.

| What to Know | Why It Matters |
|---|---|
| **Baseline trust level** | "Trust until proven otherwise" vs. "trust nothing until earned." Changes entire interaction model — verification-first vs. boundary-first design. |
| **Automation tolerance** | "I approve everything" vs. "tell me when something needs attention." Starting point for progressive autonomy. |
| **Control preference** | Need to feel in charge, or comfortable delegating? High control = more checkpoints, more transparency. |
| **Cognitive load budget** | Not capacity — current load. 30 contracts in review = different information density than strategic planning. |
| **Abstraction preference** | Frameworks & patterns vs. concrete examples & stories. Maps to which interaction modality the agent uses. |
| **Decision fatigue pattern** | When does decision quality drop? Front-load or back-load critical decisions accordingly. |
| **Communication preferences** | Prose vs. structured vs. visual. "One sentence with a yes or no" vs. "show me the reasoning." |
| **Uncertainty signal preference** | Confidence %, verbal hedges, explicit flags, or structured metadata? |
| **Verification instinct** | Does the user naturally verify, or does the agent need to prompt it? Low instinct = forced checkpoints. |
| **Accessibility needs** | Language proficiency, screen reader compatibility, visual processing needs, attention differences, motor constraints. |

---

## 8. 🎯 WHAT THEY WANT — Goals & Success Criteria

> **What it calibrates:** What the agent optimizes for, how it frames trade-offs, what it prioritizes.

| What to Know | Why It Matters |
|---|---|
| **Primary motivation** | Efficiency, quality, capability, or compliance? Different motivations = fundamentally different agent designs. |
| **Desired outcome (not "agent that does X")** | "Spend 70% of my time on judgment work instead of 30%" vs. "handle 20 more clients without hiring." The outcome determines the spec. |
| **Success metrics** | Time saved, error rate, override rate, cost reduction? The agent can't optimize what it can't measure. |
| **Acceptable accuracy threshold** | What error rate is tolerable? Determines verification intensity and progressive autonomy ceiling. |
| **Progressive autonomy target** | Full autonomy eventually, or always human-in-the-loop? Determines the autonomy path length and endpoint. |
| **Desired future state** | What does their ideal workday look like? The design should move them toward this, not just away from current pain. |
| **Exit criteria** | What would make them abandon the agent and go back to manual? Defines the trust failure threshold. |
| **Willingness to invest** | Time for design, time for shadow mode, budget, training capacity. Determines realistic scope. |

---

## 🔑 Three Critical Meta-Principles

### 1. Boundary Information Gates Design; Capability Information Only Refines It
The agent needs to know where the **lines** are — what it can't do, what the human must keep, what compliance demands — far more than a list of features. Never-rules before what-it-does.

### 2. Capture Progressively, Not All at Once
Don't ask everything in minute one. The intake phase needs ~20% of this — role, problem, stakes, and trust level. The rest emerges through the design process as it becomes relevant. Some things (cognitive style, trust level, technical fluency) are better **observed** than asked.

### 3. This Is a Type Collision Problem
These 40+ variables are **typed calibration parameters**, not a flat user profile. Trust variables change verification behavior; cognitive variables change interaction modality; expertise variables change vocabulary. They should be stored as **typed, structured, metadata-rich objects** (with confidence, provenance, and recency) — not stuffed into a single context window.

---

## 📊 Priority Tiers

**🔴 Must have before designing anything** (gates the design):
- Role & decision authority
- End-to-end task map
- Compliance & security constraints
- Reversibility of outcomes
- Primary goal
- Non-negotiables

**🟡 Should have during design** (shapes quality):
- Tool stack & integration points
- Failure modes & error tolerance
- Automation tolerance & trust calibration
- Stakeholders & approval chain
- Budget & time constraints
- Domain expertise & tacit knowledge

**🟢 Nice to have / emergent** (refines over time):
- Cognitive style & communication preferences
- Past AI experiences
- Seasonal/peak patterns
- Desired future state
- Exit criteriaThe framework above is the full synthesis. If you'd like, I can also:
- **Map each variable to specific agent behavior changes** (e.g., "if trust is low → increase verification frequency by X, surface uncertainty explicitly, use confidence scores")
- **Design a progressive intake protocol** — what to ask first, what to observe, what to derive, and when
- **Create a typed schema** for storing these as structured knowledge objects rather than a flat profile