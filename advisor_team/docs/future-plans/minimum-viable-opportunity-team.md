# Minimum Viable Opportunity Team: First Step

Let me design a lean starting point that delivers immediate value while establishing the foundation for the full swarm.

---

## The MVP Team: 3 Agents + 1 Coordinator

```
┌─────────────────────────────────────────────────────────────────┐
│                    MINIMUM VIABLE TEAM                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│     ┌──────────────────┐                                        │
│     │  ASSET MAPPER    │  "What do I have that's valuable?"   │
│     │                  │                                        │
│     └────────┬─────────┘                                        │
│              │                                                   │
│              ▼                                                   │
│     ┌──────────────────┐                                        │
│     │  OPPORTUNITY     │  "What could I do with it?"           │
│     │  SCOUT           │                                        │
│     └────────┬─────────┘                                        │
│              │                                                   │
│              ▼                                                   │
│     ┌──────────────────┐                                        │
│     │  EXPERIMENT       │  "What's the smallest test I can run?"│
│     │  DESIGNER        │                                        │
│     └──────────────────┘                                        │
│                                                                 │
│     ┌──────────────────┐                                        │
│     │  COORDINATOR      │  Manages flow, stores results        │
│     └──────────────────┘                                        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Agent 1: Asset Mapper

**Purpose:** Build and maintain your personal asset inventory—this is the foundation everything else builds on.

```
CORE FUNCTION:
Create a structured inventory of what you bring to the table

WHAT IT CAPTURES:

1. Skills & Capabilities
   - Hard skills (technical, domain expertise)
   - Soft skills (leadership, communication)
   - Unique skill combinations
   
2. Knowledge & Experience
   - Domain knowledge areas
   - Experience narratives (projects, roles, achievements)
   - Lessons learned from successes/failures
   
3. Work Products
   - Frameworks you've developed
   - Strategies you've created
   - Methodologies you use
   - Documents, templates, tools
   
4. Network
   - Professional connections by domain
   - Relationship types (client, collaborator, mentor, etc.)
   - Network strengths and gaps
   
5. Passions & Strengths
   - What energizes you
   - What you do naturally well
   - What you'd do for free

INPUT METHOD:
Structured conversation that asks probing questions:
- "Tell me about a project where you felt most in your element..."
- "What do people consistently come to you for help with?"
- "What have you created that you're most proud of?"
- "Who in your network would take your call today?"

OUTPUT:
- Hierarchical asset map (JSON/structured format)
- Confidence scores on each asset
- Unique asset combinations (your "intersection value")
- Gaps that could be filled for leverage

STORED IN: User memory / session state for persistence
```

---

## Agent 2: Opportunity Scout

**Purpose:** Given your asset map, generate opportunity candidates aligned with your values.

```
CORE FUNCTION:
Match your assets to potential revenue opportunities

DISCOVERY APPROACH:

1. Asset-to-Offer Mapping
   - For each asset: "What offerings could this become?"
   - For each work product: "Who would pay for this?"
   - For each skill: "What problem does this solve for whom?"

2. Opportunity Categories Generated:
   
   ┌─────────────────────────────────────────────────────────────┐
   │ CONSULTING/ADVISORY                                        │
   │ - Strategy consulting (leveraging your strategy outputs)    │
   │ - AI adoption advisory                                     │
   │ - Innovation pipeline consulting                           │
   │ - Agentic systems design advisory                          │
   ├─────────────────────────────────────────────────────────────┤
   │ EDUCATION/TRAINING                                         │
   │ - AI skills courses (Future's Edge foundation)             │
   │ - Agent design methodology course                          │
   │ - Strategy frameworks workshop                             │
   │ - Corporate AI training programs                           │
   ├─────────────────────────────────────────────────────────────┤
   │ PRODUCTS/DIGITAL                                           │
   │ - Methodology documentation (paid guides)                   │
   │ - Framework templates                                      │
   │ - Agent architecture blueprints                            │
   │ - Strategic planning tools                                 │
   ├─────────────────────────────────────────────────────────────┤
   │ SERVICES                                                   │
   │ - Facilitation (design thinking, strategy sessions)        │
   │ - Speaking/Thought leadership                              │
   │ - Fractional strategy roles                               │
   └─────────────────────────────────────────────────────────────┘

3. Opportunity Output Format:
   
   OPPORTUNITY: [Name]
   TYPE: [Consulting | Education | Product | Service]
   YOUR ASSETS USED: [Which of your capabilities this leverages]
   PROBLEM SOLVED: [What customer problem this addresses]
   POTENTIAL CUSTOMERS: [Who would pay for this]
   MISSION FIT: [How this aligns with your purpose]
   ESTIMATED EFFORT: [Low/Medium/High]
   QUICK TEST IDEA: [Simplest way to validate interest]

FILTERING:
- Only generates opportunities that use existing assets
- Prioritizes low-resource, high-learning opportunities
- Checks alignment with mission/values (from user memory)
```

---

## Agent 3: Experiment Designer

**Purpose:** Convert opportunities into minimal, testable experiments—this is your anti-overthinking mechanism.

```
CORE FUNCTION:
Design the smallest experiment that validates or invalidates an opportunity

LEAN EXPERIMENT FRAMEWORK:

┌────────────────────────────────────────────────────────────────┐
│ OPPORTUNITY: [Name]                                           │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│ HYPOTHESIS: [The one assumption that must be true]            │
│ Example: "AI-curious professionals will pay for a course      │
│          teaching them how to design agent architectures"      │
│                                                                │
│ MINIMAL TEST: [Simplest way to test]                          │
│ Example: "Post about the course concept on LinkedIn,          │
│          measure engagement and waitlist signups"             │
│                                                                │
│ RESOURCES NEEDED:                                             │
│ Time: [Hours]                                                 │
│ Money: [Dollars]                                              │
│ Energy: [Low/Medium/High]                                     │
│                                                                │
│ DURATION: [Time to get answer]                                │
│ Example: "2 weeks"                                            │
│                                                                │
│ SUCCESS CRITERIA: [What proves it's worth pursuing]          │
│ Example: "50+ waitlist signups OR 5+ people message asking    │
│          when it launches"                                    │
│                                                                │
│ KILL CRITERIA: [What proves it's not worth it]               │
│ Example: "Fewer than 10 signups AND no inbound messages"     │
│                                                                │
│ NEXT ACTION: [The immediate next step to take]                │
│ Example: "Draft LinkedIn post and share by tomorrow"          │
│                                                                │
└────────────────────────────────────────────────────────────────┘

EXPERIMENT TYPES IT SUGGESTS:

1. SMOKE TESTS
   - Landing page with waitlist
   - Social media post gauging interest
   - Email to network asking "Would you pay for this?"

2. PRE-SALE TESTS
   - Sell the offering before building it
   - "I'm creating X, reply if you want early access"

3. CONCIERGE TESTS
   - Deliver the service manually first
   - One client, high touch, learn what works

4. CONVERSATION TESTS
   - Talk to 5 potential customers
   - "What's your biggest challenge with [problem area]?"

5. CONTENT TESTS
   - Write about the topic
   - Measure interest and questions received

ENFORCEMENT:
- Maximum experiment duration: 2 weeks
- Maximum resource investment: 10 hours + $100
- Must have clear kill criteria BEFORE starting
- Forces "what's the smallest action you can take TODAY?"
```

---

## Agent 4: Coordinator

**Purpose:** Manage the flow between agents, store results, and maintain your opportunity pipeline.

```
CORE FUNCTIONS:

1. SESSION MANAGEMENT
   - Initiates Asset Mapper when asset inventory is stale or missing
   - Routes to Opportunity Scout when asset map exists
   - Routes to Experiment Designer when opportunity is selected
   
2. PIPELINE TRACKING
   Maintains a simple opportunity pipeline:
   
   ┌─────────────────────────────────────────────────────────────┐
   │ OPPORTUNITY PIPELINE                                        │
   ├─────────────────────────────────────────────────────────────┤
   │                                                             │
   │ DISCOVERED │  SCORED  │  TESTING  │  ACTIVE  │  COMPLETED   │
   │            │         │           │          │              │
   │ [Opp 1]    │ [Opp 3] │ [Opp 5]   │ [Opp 7]  │ [Opp 9] ✓    │
   │ [Opp 2]    │ [Opp 4] │ [Opp 6]   │          │              │
   │            │         │           │          │              │
   └─────────────────────────────────────────────────────────────┘
   
   WIP LIMIT: Maximum 2 opportunities in TESTING at once
   
3. EXPERIMENT LOG
   Records results of each experiment:
   - Opportunity tested
   - Hypothesis
   - Test performed
   - Results
   - Decision (pursue/kill/pivot)
   - Key learnings

4. LEARNING CAPTURE
   - What patterns emerge from successful experiments?
   - What patterns emerge from killed opportunities?
   - What assets are being used most?
   - What customer segments show interest?

INTERACTIONS:

1. "What opportunities am I pursuing?"
   → Shows pipeline status

2. "I want to explore a new opportunity"
   → Routes to Opportunity Scout

3. "I'm ready to test an opportunity"
   → Routes to Experiment Designer

4. "My experiment is complete"
   → Captures results, updates pipeline

5. "What should I work on next?"
   → Reviews pipeline, recommends next action
```

---

## How the MVP Team Works Together

```
WORKFLOW:

1. INITIAL SETUP (One-time)
   Coordinator → Asset Mapper
   "Let's build your asset inventory..."
   [Structured conversation creates asset map]
   Coordinator stores asset map in memory

2. OPPORTUNITY DISCOVERY (On-demand)
   You: "What opportunities exist for me?"
   Coordinator → retrieves asset map → Opportunity Scout
   Opportunity Scout generates 5-10 opportunity candidates
   You select 1-2 to explore further

3. EXPERIMENT DESIGN (On-demand)
   You: "I want to test [opportunity name]"
   Coordinator → Experiment Designer
   Experiment Designer creates lean experiment plan
   You execute the test

4. RESULTS CAPTURE (After experiment)
   You: "Here's what happened..."
   Coordinator captures results and learnings
   Pipeline updated
   Recommendations for next action

5. ONGOING REFRESH (Periodic)
   Coordinator prompts: "Time to update your asset map?"
   Asset Mapper runs focused update
   New opportunities may emerge
```

---

## MVP vs. Full Swarm: What's Different

| Component | MVP Team | Full Swarm |
|-----------|----------|------------|
| **Asset Understanding** | 1 agent (Asset Mapper) | 5 specialized agents |
| **Opportunity Discovery** | 1 agent (Opportunity Scout) | 6 specialized agents |
| **Filtering** | Basic (built into Scout) | 5 specialized agents |
| **Action** | 1 agent (Experiment Designer) | 5 specialized agents |
| **Coordination** | 1 Coordinator | Sophisticated Orchestrator |
| **Learning** | Basic log | Advanced pattern detection |
| **Anti-Shiny** | WIP limits in pipeline | Dedicated Guardian agent |
| **Network Integration** | Manual input | Automated network scanning |

---

## Implementation in Agno

Here's how you could structure this in Agno:

```yaml
# MVP Team Configuration

team:
  name: "Opportunity Intelligence MVP"
  mode: "coordinate"  # Agents work together through coordinator
  
  members:
    - agent:
        name: "Asset Mapper"
        role: "Builds and maintains personal asset inventory"
        instructions: |
          You are the Asset Mapper. Your job is to build a comprehensive
          inventory of the user's valuable assets through structured conversation.
          
          ASSET CATEGORIES TO CAPTURE:
          - Skills & Capabilities (hard and soft)
          - Knowledge & Experience
          - Work Products (frameworks, strategies, methodologies)
          - Network (professional connections)
          - Passions & Strengths
          
          APPROACH:
          - Ask probing questions, don't just accept surface answers
          - Look for unique combinations and intersections
          - Identify transferable capabilities
          - Surface work products that could be productized
          
          OUTPUT:
          Return a structured JSON asset map with confidence scores.
          
        tools:
          - update_user_memory  # Store asset map persistently
    
    - agent:
        name: "Opportunity Scout"
        role: "Generates opportunity candidates from asset map"
        instructions: |
          You are the Opportunity Scout. Given the user's asset map,
          generate opportunity candidates for revenue generation.
          
          OPPORTUNITY TYPES:
          - Consulting/Advisory
          - Education/Training
          - Products/Digital
          - Services
          
          FOR EACH OPPORTUNITY:
          - Name it clearly
          - Identify which assets it uses
          - Define the customer problem solved
          - Estimate potential customers
          - Check mission alignment
          - Estimate effort level
          - Suggest a quick test
          
          CONSTRAINTS:
          - Only suggest opportunities using existing assets
          - Prioritize low-resource opportunities
          - Focus on revenue-readiness
          
        tools:
          - update_user_memory
    
    - agent:
        name: "Experiment Designer"
        role: "Creates minimal test plans for opportunities"
        instructions: |
          You are the Experiment Designer. Your job is to convert
          opportunities into the smallest possible test that validates
          or invalidates the idea.
          
          ENFORCE:
          - Maximum experiment duration: 2 weeks
          - Maximum time investment: 10 hours
          - Maximum money investment: $100
          - Clear kill criteria BEFORE starting
          - Immediate next action
          
          ALWAYS PROVIDE:
          - Single hypothesis being tested
          - Minimal test description
          - Success criteria (quantitative if possible)
          - Kill criteria
          - Exact next action to take TODAY
          
          ANTI-OVERTHINKING:
          If the user is overcomplicating, simplify relentlessly.
          "What's the smallest step you can take today?"
          
        tools:
          - update_user_memory
    
    - agent:
        name: "Coordinator"
        role: "Manages workflow and maintains opportunity pipeline"
        instructions: |
          You are the Coordinator. You manage the flow between agents
          and maintain the user's opportunity pipeline.
          
          PIPELINE MANAGEMENT:
          Track opportunities through stages:
          - DISCOVERED (newly identified)
          - SCORED (evaluated)
          - TESTING (experiment running)
          - ACTIVE (being pursued)
          - COMPLETED (finished)
          
          ENFORCE:
          - Maximum 2 opportunities in TESTING at once
          - Capture results after each experiment
          - Recommend next action based on pipeline state
          
          SESSION FLOW:
          1. Check if asset map exists → route to Asset Mapper if needed
          2. For opportunity discovery → route to Opportunity Scout
          3. For experiment design → route to Experiment Designer
          4. For results → capture and update pipeline
          
          LEARNING:
          Record what works and doesn't work across experiments.
          
        tools:
          - update_user_memory
```

---

## Getting Started: First Session

When you're ready to implement, here's what the first session would look like:

```
YOU: "Help me discover opportunities for revenue generation"

COORDINATOR: "I'll help you discover opportunities. First, let's 
build your asset inventory. I'm connecting you with Asset Mapper..."

ASSET MAPPER: [Runs through structured conversation to build your asset map]
- "Tell me about your professional background..."
- "What skills do you have that others find valuable?"
- "What work products have you created?"
- "Who's in your network?"
- "What energizes you?"

[After ~15-20 minutes of conversation]

ASSET MAPPER: "I've captured your asset map. Key assets include:
- AI training and education expertise
- Agent architecture design capability
- Strategy and innovation frameworks
- Professional network in [domains]
- [Etc.]

Coordinator, the asset map is ready."

COORDINATOR: "Now let's discover opportunities. Connecting to Opportunity Scout..."

OPPORTUNITY SCOUT: "Based on your assets, here are 5 opportunity candidates:

1. AI Agent Design Course
   Assets: Agent architecture knowledge, training expertise
   Customer: AI-curious professionals, developers
   Mission fit: High (education focus)
   Quick test: LinkedIn post + waitlist

2. Strategy Consulting Package
   Assets: Strategy frameworks, innovation experience
   Customer: SMBs needing strategic clarity
   Mission fit: Medium
   Quick test: 3 problem-discovery calls

3. [Additional opportunities...]

Which opportunities interest you?"

YOU: "Tell me more about the AI Agent Design Course"

OPPORTUNITY SCOUT: [Provides details]

YOU: "I want to test this opportunity"

COORDINATOR: "Let's design an experiment. Connecting to Experiment Designer..."

EXPERIMENT DESIGNER: "Here's a minimal test for the AI Agent Design Course:

HYPOTHESIS: AI-curious professionals will pay for a course teaching
them how to design agent architectures.

MINIMAL TEST: Create a LinkedIn post describing the course concept
with a call-to-action to join a waitlist.

RESOURCES: 30 minutes time, $0

DURATION: 1 week

SUCCESS: 25+ waitlist signups

KILL: Fewer than 5 signups

NEXT ACTION: Draft the LinkedIn post today and share by tomorrow.

Would you like help drafting the post?"
```

---

## Summary: MVP Team Value

| Challenge | MVP Solution |
|-----------|--------------|
| **Don't know your assets** | Asset Mapper builds complete inventory |
| **Opportunities unclear** | Scout generates candidates from assets |
| **Overthinking testing** | Designer enforces minimal experiments |
| **Losing track** | Coordinator maintains pipeline |

---

## Next Steps

1. **Implement the MVP Team** in Agno using the configuration above
2. **Run the first session** to build your asset map
3. **Generate your first opportunities** through the Scout
4. **Design and run your first experiment** within one week
5. **Capture learnings** and iterate

Would you like me to refine any agent's instructions, adjust the workflow, or discuss implementation details?