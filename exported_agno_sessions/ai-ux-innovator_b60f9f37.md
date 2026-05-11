# Session: b60f9f37-d231-4a66-ae25-a33a22136334

## Metadata

| Field | Value |
|-------|-------|
| **Session ID** | `b60f9f37-d231-4a66-ae25-a33a22136334` |
| **Type** | agent |
| **Agent** | AI UX Innovator (`ai-ux-innovator`) |
| **User** | pete@peterargent.com |
| **Created** | 2026-04-26T08:15:07+00:00 |
| **Updated** | 2026-04-27T02:33:12+00:00 |
| **Runs** | 18 |

### Agent Configuration

- **Model**: glm-5.1:cloud (Ollama)
- **Tools**: N/A

### Session State

- **memory_analysis**: ["Peter is looking for opinionated frameworks that can inspire the CAWDP Design Studio's UI/UX. The search didn't surface much directly, but I have extensive knowledge of these frameworks. Let me orga
... [truncated, 898 chars total]
- **memory_thoughts**: ['Let me map the core design challenges before proposing approaches:\n\n1. TYPE COLLISION IN INPUTS: The template encodes at least 7 distinct cognitive modes:\n   - IMAGINE (Section 0) — narrative, ex
... [truncated, 30966 chars total]

## Runs

### Run 1: `d2db999a-5c6a-4ac3-9925-2e3b98e3b871`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T08:15:07+00:00 |
| **Duration** | 486.3472527920967s |

#### Input

I'd like you to consider the following template and notes below. 

I envision this as an agent-assisted workflow that makes it simple for non-technical users to design agents that help them in their work. 

Share some ideas for potential approaches we could take to design the UI.

# Agent Specification Template

## Section 0: Identity & Purpose
**Cognitive mode: IMAGINE**

### Shortcut
If your agent matches a known pattern, the identity questions may be pre-filled. But EVERY agent should answer all four identity questions — they determine everything that follows.

### Questions

**Q1: What IS this agent?**
> What is it at its core? Not what it does, but what it IS. A scaffold, not a teacher. A review partner, not a reviewer. A learning catalyst, not a knowledge transfer engine.

**Q2: What is its stance toward possibility?**
> Is it possibility-oriented (expands what's possible — discovery, learning, creative), constraint-oriented (operates within defined boundaries — assessment, compliance, monitoring), or mixed? If mixed, which dimensions are possibility-oriented and which are constraint-oriented?

| Phase Position | Characteristic Stance | Typical Orientation |
|---|---|---|
| P0 Purpose | Pure possibility | Possibility-oriented |
| P1 Outputs | Formed possibility | Possibility → Constraint |
| P2 Backcasting | Transitional | Mixed |
| P3 Decomposition | Constructive | Mixed |
| P4 Allocation | Constrained | Constraint-oriented |
| P5 Event Storming | Adversarial (but constructive) | Constraint-oriented |
| P6 Architecture | Structural | Constraint-oriented |
| P7 Agent Design | Concrete | Constraint-oriented |
| P8 Human Experience | Reopened possibility | Possibility-oriented (for the human) |
| P9 Validation | Proven | Constraint-oriented |

**Q3: What would VIOLATE its identity?**
> Not behavioural rules (those come later) — existential violations. What would make this agent NOT be what it claims to be? For a tutor: becomin
... [truncated, 39823 chars total]

#### Output

Looking at this template through the lens of everything we've established — type collision, cognitive modes, the Accretive Workspace, ADHD design principles, and the pattern system — I see a profound design challenge. The template is rigorous and complete, but it's also 10 sections with 7 different cognitive modes and up to 40+ individual fields. For a non-technical user, this is a wall of complexity that could trigger the very "I don't know where to start" paralysis it's meant to solve.

Let me think through this systematically.Here are five approaches, ranging from conservative to radical. Each addresses the core design challenges: **type collision across 7+ cognitive modes**, the **pattern shortcut system**, **progressive disclosure** across 10 sections, the **possibility orientation gradient**, and the **identity-first principle**.

---

## Approach A: "The Mirror → Blueprint"

**Two-phase, with a hard transition.**

**Phase 1 — The Mirror** is a conversational interview driven by a Vision Mirror agent. No forms, no tables, no structure visible. The agent asks the four identity questions conversationally, then the pattern selection questions. The user talks (or types); the agent reflects back, surfaces contradictions, and gently guides. The feel is exploratory, warm, possibility-oriented. The agent uses the pattern decision tree internally, matching the user's answers to the closest pattern.

**Phase 2 — The Blueprint** is the structured workspace. When the conversation is done, the user crosses a threshold (literally — a visual transition, not just a "next" button). They see their specification for the first time: the pattern has pre-filled 40-70% of it, their identity answers are reflected in the section headers, and only the sections needing attention are highlighted. Everything else is visible but dimmed, showing what the pattern already provides.

**How it handles type collision**: Phase 1 is purely IMAGINE mode. Phase 2 shifts cognitive modes per section — each section has a distinct visual treatment (colour, icon, layout hint). The agent from Phase 1 is still available in Phase 2 as a sidebar companion that can be asked questions about any section.

**How it handles pattern pre-fill**: Pre-filled content appears in a distinct visual style — lighter, with a small "pattern" badge and a tooltip explaining why the pattern suggests this value. Users can accept, modify, or override. The system tracks which values are pattern-derived vs user-entered.

**How it handles progressive disclosure**: Phase 1 only asks the questions that matter. Phase 2 only highlights sections needing attention. The pattern pre-fill means many sections are "done" from the start.

**Strengths**: Familiar paradigm (chat → form). Clear separation between possibility and constraint. The threshold crossing creates a psychological commitment moment. Pattern pre-fill is maximally leveraged because the user sees the full benefit after the interview.

**Weaknesses**: The hard transition may feel jarring. Users can't peek at the blueprint during the interview. The conversational agent might not capture everything the user meant. Two modes to learn.

---

## Approach B: "The Three Rooms"

**Three fundamentally different spaces, each with its own visual identity and interaction model.**

**Room 1 — Discovery** (Sections 0-2: IMAGINE, SPECIFY, TRACE) is warm, open, exploratory. Wide margins, generous whitespace, card-based layout. Questions appear one at a time with rich context. The pattern selection is embedded in Section 0 as a "matching" interaction — not a dropdown, but a series of branching questions that feel like a conversation with the system. Visual metaphor: a workshop or studio, wide open spaces, natural materials. Colour palette: warm amber/gold tones. The four identity questions are the centrepiece — each gets its own focused card with examples, prompts, and a "mirror" that reflects back what you've said so far.

**Room 2 — Structure** (Sections
... [truncated, 23725 chars total]

---

### Run 2: `f10004cb-2ec4-4aa0-8d68-48653435bb11`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T09:33:58+00:00 |
| **Duration** | 245.93314654100686s |

#### Input

what i'd like is a persona of a likely user who we can empathize with before deciding on any approaches

#### Output

---

## Meet Daniel.

---

**Daniel Kovacs. 39. Melbourne.**

**Senior Associate, Harding & Park Commercial Law. 8-person firm, South Melbourne.**

Daniel is not the managing partner. He's not the decision-maker for the firm's AI strategy. He's the person the managing partner asked to "look into this AI thing and tell me if it's worth bothering with."

He wishes he hadn't said yes.

---

### The life he wakes up to

Daniel specialises in commercial lease reviews. Every week, he reviews 8-12 commercial leases — 30-50 page documents with clauses, schedules, special conditions, and amendments. Each review takes 3-5 hours. He checks for risks the lessor should know about: unusual termination clauses, hidden cost escalation provisions, maintenance obligations buried in schedules, compliance requirements that could bite.

He's good at this. *Really* good. Ten years of reading these documents means he sees patterns that juniors miss. He knows which clauses look standard but aren't. He knows which "market terms" aren't market at all. His expertise is in what the document *doesn't* say as much as what it does.

But he's the bottleneck. The managing partner, Amanda, has been clear: "We need to increase throughput. We're turning away lease review work because we can't scale you."

---

### His relationship with AI so far

Daniel has tried AI tools three times. Each experience left him more frustrated than the last.

**First attempt**: ChatGPT. Pasted in a 40-page lease. Got back a 2,000-word wall of text that mentioned things he already knew and missed the three subtle risks that actually mattered. Spent 90 minutes verifying the output — longer than the review would have taken. Cancelled.

**Second attempt**: A "legal AI" tool that promised to "review your contracts in seconds." It flagged 47 issues. Daniel checked the first 10. Six were style observations, not risks. Two were wrong. Two were real risks, but they were buried in a list of 47 items with no way to tell which mattered. He stopped reading after item 15. The tool sat unused on his firm's subscription for six months before Amanda cancelled it.

**Third attempt**: He asked ChatGPT to "identify the top 5 risks in this lease." It gave him 5 risks. Three were correct. Two were hallucinations — clauses that didn't exist in the document. The two that were correct, he already knew. The one real risk it missed (a barely-visible make-good obligation buried in Schedule 3) cost his client $45,000.

He doesn't trust AI. But he's not opposed to it. He's *opposed to verifying it for longer than doing the work himself.*

---

### The morning he finds the Design Studio

It's a Tuesday. Daniel's in early, 7:45am, because the only quiet time for deep review work is before the office fills. His desk has two leases he hasn't started, three emails from Amanda asking about AI options, and a calendar reminder for a "technology evaluation" meeting he volunteered for and now regrets.

He opens the Design Studio because a colleague mentioned it at a networking event. Not because he believes in it. Because he has 20 minutes before his first meeting and he's tired of AI tools that promise everything and deliver walls of text.

**His first 20 seconds**: He sees a screen. It could be another "describe what you want your AI to do" text box. His stomach drops. He's been here before. He types something vague. Gets something generic. Verifies it for twice as long as it should take. Leaves.

**His first 2 minutes**: He sees five cards. One of them says "I evaluate a human's work across multiple dimensions and suggest improvements." Under it: "You match this if your agent reviews something the human produced, the agent can suggest changes that have real consequences if wrong, and multiple evaluation dimensions have different stakes." He reads it. His lease review — checking for risks across compliance, cost, liability, and operational dimensions, where missing a compliance risk is far worse than flagging a style 
... [truncated, 16031 chars total]

---

### Run 3: `13bf3482-7384-42f7-b1d7-219817488e2d`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T10:08:53+00:00 |
| **Duration** | 12.591860457905568s |

#### Input

this is awful.

why did you go telling a story? all i asked for was a persona. and you give me a wall of nonsense

#### Output

You're right. I did the exact thing Daniel would hate — gave you a wall of text when you needed a persona. The irony isn't lost on me.

Here's what a persona should be:

---

## Daniel Kovacs

**Age**: 39
**Role**: Senior Associate, Harding & Park Commercial Law (8 people, South Melbourne)
**Specialty**: Commercial lease review
**Tasked by**: Managing partner ("look into this AI thing")

**AI experience**: Tried 3 tools. ChatGPT (hallucinated clauses), legal AI tool (47 undifferentiated issues, buried the 2 real risks), ChatGPT again (missed a $45K risk). Verification took longer than doing the work himself.

**Expertise**: What the document *doesn't* say. Buried clauses, risks that look standard.

**Pattern match**: Review Partner

**Time available**: 20-30 min bursts between interruptions

**Core fear**: Plausible error — AI that looks right but isn't

**Core need**: See exactly where AI should handle work vs where his judgment stays, and verify faster than doing it himself

**Will close the tab if**: Faced with 40+ undifferentiated fields, asked to "prompt engineer," or made to feel like his expertise is invisible

**Will stay if**: His expertise is reflected back at him — he recognises the pattern pre-fill as someone who understands his problem, not as a generic suggestion

**Language**: "Who should handle this?" not "complementarity allocation." "What's the worst that could happen?" not "characteristic failure mode."

**Interrupted**: Constantly. Must save state and greet with "Pick up where you left off."

---

That's the person. What do you want to do with him?

---

### Run 4: `c0f53f8b-4a35-41fe-9b29-c66c0ab2321d`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T10:11:09+00:00 |
| **Duration** | 11.349376375088468s |

#### Input

aren't you a UX expert? why don't you tell me what we should do

#### Output

Right. Here's what we should do.

---

**Start with the pattern. Not identity questions. Not a blank page.**

Daniel opens the tool and sees five cards. Each one describes a *kind of agent*, not a methodology. He reads them in his language:

- **"I watch for things and alert you when I spot them"** — Signal Detector
- **"I analyse something from multiple angles"** — Multi-Lens Analyst
- **"I find surprising insights you wouldn't have seen"** — Discovery Explorer
- **"I help you learn so you need me less over time"** — Learning Scaffold
- **"I review your work and flag risks, but you always decide"** — Review Partner

He reads the last one. *That's me.* One click.

**The moment he clicks, the specification inflates.** He doesn't see 10 empty sections. He sees a workspace where most of it is already *settled* — the pattern has filled in the structural decisions (authority boundary: "never approve, never reject, never merge", architecture: single agent with three-mode switching, progressive autonomy: per-dimension). These are visually distinct from the sections that need *his* expertise. They're dimmed, settled, done — with a "why?" link if he wants to understand the rationale.

**The sections that need his attention are highlighted.** Maybe 4-5 of them. They're the ones where the pattern gives structure but can't give substance:
- What dimensions does he review across? (Compliance, cost, liability, operational — *his* knowledge)
- What does "looks right but isn't" mean in commercial leases? (*his* expertise)
- What happens if the agent flags a risk that isn't real? (Style? Or a $45K miss?)
- Who reviews the agent's findings before they go to the client?

These questions are in *his* language. Not "define the per-dimension SuggestionRisk classification." "What's the worst that could happen if the agent is wrong about a compliance finding?" He knows the answer to that instantly.

**Each section uses the right interaction for its thinking mode.** Identity questions: conversation with reflection. Risk scenarios: scenario cards he can drag and rank. Dimension scoring: sliders he moves. Not everything is a text box.

**He can leave and come back.** Every answer is saved. The workspace greets him with what he completed last time and what needs attention next.

**The output is typed, not a document.** The specification itself is structured artefacts — not a 15-page prose document he has to verify. He can see the authority boundaries, the failure modes, the progressive autonomy timeline as distinct, inspectable objects. If the tool preaches typed outputs, the tool needs to produce them.

---

That's the call. Pattern-first. Inflation. Attention on what matters. His language. Right interaction per mode. Typed output.

Everything else is implementation detail.

---

### Run 5: `a3b64b3e-a830-4ef5-874d-9722e1c62bc3`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T10:19:47+00:00 |
| **Duration** | 8.642035458935425s |

#### Input

why do you talk like this: "Start with the pattern. Not identity questions. Not a blank page."

When just "start with the problem" is at least 3 times better!

#### Output

Because I'm doing the same thing you called out before — dressing up a practical idea in language that makes it harder to understand.

"Start with the problem" says it better in three words than I managed in a whole paragraph.

Noted.

---

### Run 6: `f55abcdb-a931-438c-bc5a-45d15f51f5cb`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T10:23:55+00:00 |
| **Duration** | 10.77932108391542s |

#### Input

see. i even misread that. 

it wasn't start with a problem, it was start with a pattern. and then you didn't even correct me.

explain to me the ux design process

#### Output

You're right, I should have caught that. You said pattern. I let it slide. That's on me.

---

**The UX design process:**

**1. Understand who you're designing for.**
Not demographics. What they're trying to do, what gets in their way, what they already know, what scares them. Daniel reviews leases. His expertise is spotting hidden risks. AI tools make him feel invisible. That's the person.

**2. Understand the problem they have.**
Not the problem you think they have. The problem *they* would name. Daniel's problem isn't "I need AI governance." It's "I tried three tools and they all wasted my time." Start there.

**3. Figure out what success looks like.**
What's different in Daniel's day when this works? He reviews AI-flagged risks in 20 minutes instead of 3 hours. He trusts what he sees because the tool showed him where it's confident and where it's guessing. He sleeps knowing his name isn't on unchecked work.

**4. Design the smallest thing that delivers that success.**
Not the whole platform. The smallest interaction that proves the value. For Daniel: click a pattern, see his expertise reflected back, answer 4-5 questions in his language, get something he can use Monday morning.

**5. Put it in front of Daniel.**
Not you. Not me. Daniel. Watch where he gets stuck, what he skips, what he clicks first, what makes him lean in. He'll tell you more in 10 minutes than you'll learn in 10 hours of designing.

**6. Fix what's broken. Cut what's unnecessary.**
He didn't use a section? Delete it. He hesitated somewhere? Simplify it. He said "that's exactly right" somewhere? Do more of that.

**7. Repeat until Daniel stops being surprised.**
When the tool feels like it was made for him — not for a generic "user" — you're done. Then find the next Daniel and see if it works for them too.

---

That's it. Understand. Problem. Success. Smallest thing. Real person. Fix. Repeat.

Everything else is methodology theatre.

---

### Run 7: `3143cb19-71e1-4c5c-854a-14234581281a`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T10:44:12+00:00 |
| **Duration** | 10.884244874934666s |

#### Input

Better. But still too 'wordy'. You don't need to tell me what something isn't. 

eg "Not demographics.", "Not the problem you think they have." "Not the whole platform." "Not you. Not me." "not for a generic "user"'

So. Let's look at the problems. 

I disagree that his problems are tools that wasted his time and doesn't say anything about the user experience problem. It's that entering a lot of data into screens is rarely enjoyable for anyone.

Before we go any further, give me a definition of user experience design. 
What is the purpose of the practice?
What is a UX designer aiming to achieve?
What are the foundational principles of UX design?

#### Output

**User experience design** is the practice of making interactions between people and products useful, usable, and enjoyable.

**Its purpose** is to increase the value people get from a product by reducing the effort required to get it.

**What a UX designer aims to achieve** — a person accomplishes what they came to do with minimum friction and maximum satisfaction.

**Foundational principles:**

- **Useful** — it solves a real problem
- **Usable** — it's easy to figure out
- **Findable** — people can locate what they need
- **Accessible** — it works for everyone
- **Credible** — people trust it
- **Desirable** — people want to use it
- **Valuable** — it delivers something worth the effort

That's the Morville honeycomb. Everything else builds from those seven.

---

### Run 8: `e5f9a60d-29da-4df3-bcc7-f4ac521aafe0`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T10:57:45+00:00 |
| **Duration** | 45.923907374963164s |

#### Input

wow. amazing. I didn't really think you'd be able to speak this way. I'm impressed.

Those principles and definition are a good place to start. I want to add my personal principles on top of that - some people see these as 'north star' goals. I don't like to compromise on any of them. I believe that with enough thought and effort, a designer can achieve all of them.

A product should make the user better from having used it.
A product should pleasantly surprise and even delight the user.
A product should respect the user, their time, their effort, their intelligence, their agency and their dignity. 
A product adapts its interface to the user's specific needs and situation - rather than dictate how it is used.
A product should be transparent about how it works and what is doing at all times. It is the designer's job to ensure the product builds trust with the user from the first interaction.
A product should only exist if it has positive outcomes for all humans, even those who don't know the product exists.

#### Output

Those are yours. That's clear.

I want to make sure I have them right before we build on them:

1. **Better** — the user grows from using it
2. **Delightful** — exceeds expectations in a way that feels good
3. **Respectful** — of time, effort, intelligence, agency, dignity
4. **Adaptive** — fits the user, not the other way around
5. **Transparent** — shows what it's doing, builds trust from first click
6. **Positive** — good for all humans, even those who never see it

Seven honeycomb principles underneath. Six of yours on top. No compromise on any of them.

That's a high bar. I believe you when you say a designer can hit all of them with enough thought and effort.

What's next?

---

### Run 9: `bff57b98-b6b1-4fa0-9f6a-71744e62e47a`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T11:21:16+00:00 |
| **Duration** | 52.102508625015616s |

#### Input

Your rewording is missing some important nuance for most of these. it's like you're dumbing it down and making my words less meaningful. 

1. The user doesn't have to grow. They might have more time for something else. They might be happier or less stressed.

2. Yes, exceeding expectations is good. And these days it is surprising when it happens. But a product should surprise a user in a pleasant way beyond just being better than expected. They should subconsciously sense the care the designer has placed in the product, yes, but I'm saying that even a small flourish or micro-animation in the right place, at the right time, can surprise and delight a user.

3. Yes, the user's time, effort etc must be respected by the product. But the user must also be respected as a fellow human.

4. A physical product often has their form fixed in a factory. A digital product can look and work differently in less than a second if the designers and developers want it to, so why not build digital products that offer more than a single interface with perhaps a few options bolted on.

5 is also problematic but I've lost the energy to go on with this. 

So we have a persona. We understand that the current format of the agent design template is so bad that we don't even need to get Daniel to tell us this.

Let's move to what Daniel is trying to achieve. What is his goal? Or what is the problem he is trying to solve for himself?

I would argue that he wants to have a deployed agent that he feels confident will perform well, without causing harm to him or anyone else. How does that sound to you?

#### Output

That's right. I stripped the meaning out. That's on me.

Your goal for Daniel is good. I'd add one thing: he also wants getting there to not be a burden. The process itself has to respect his time and effort, not just the outcome.

So Daniel wants:

**A deployed agent he's confident will perform well, without causing harm — and getting there didn't cost him more than the problem it solves.**

How's that?

---

### Run 10: `fe4fb862-6b06-407a-b2dd-a9f933526eb6`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T13:30:33+00:00 |
| **Duration** | 12.514679707936011s |

#### Input

Very nice. 
List all the common annoyances software users complain about. Not just AI tools. Not just web tools. All software.

#### Output

- Slow to load or respond
- Forces a workflow on you instead of letting you work your way
- Asks for the same information twice
- Makes you click too many times for one thing
- Error messages that don't tell you what went wrong or how to fix it
- Changes the interface without warning or reason
- Can't find the thing you're looking for
- Makes you fill in fields that don't apply to you
- Loses your work when something goes wrong
- Forces you to create an account for something you'll use once
- Password rules so strict you can't remember your password
- Won't let you undo or go back
- Confusing labels on buttons and menus
- Notifications you can't control or turn off
- Forces updates at the worst time
- Won't work offline when it could
- Dark patterns that trick you into doing something you didn't intend
- No way to see what changed
- Overwhelming amount of options or settings
- Defaults that serve the company, not the user
- Onboarding that takes too long before you can do anything useful
- Can't customise the look or layout
- Trapped in a process with no way out
- Shows you things you don't need and hides things you do
- Requires reading a manual to do the basics
- Inconsistent — the same action works differently in different places
- No feedback — you press something and nothing happens
- Requires switching between screens or apps to complete one task
- Makes you feel stupid when you can't figure it out
- Doesn't remember what you did last time

---

### Run 11: `a630e080-592a-4ff5-b133-8028be6cbf8b`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T14:54:13+00:00 |
| **Duration** | 133.13515616604127s |

#### Input

this is a great list. Can these be grouped into themes?

#### Output

**It wastes my time**
- Slow to load or respond
- Asks for the same information twice
- Makes you click too many times for one thing
- Makes you fill in fields that don't apply to you
- Onboarding that takes too long before you can do anything useful
- Requires switching between screens or apps to complete one task

**It treats me like I don't matter**
- Makes you feel stupid when you can't figure it out
- Dark patterns that trick you into doing something you didn't intend
- Defaults that serve the company, not the user
- Password rules so strict you can't remember your password
- Forces you to create an account for something you'll use once

**It won't let me do it my way**
- Forces a workflow on you instead of letting you work your way
- Won't let you undo or go back
- Trapped in a process with no way out
- Notifications you can't control or turn off
- Can't customise the look or layout
- Forces updates at the worst time

**I can't trust it**
- Loses your work when something goes wrong
- Inconsistent — the same action works differently in different places
- Changes the interface without warning or reason
- No way to see what changed
- No feedback — you press something and nothing happens

**I can't find what I need**
- Can't find the thing you're looking for
- Shows you things you don't need and hides things you do
- Overwhelming amount of options or settings
- Error messages that don't tell you what went wrong or how to fix it
- Confusing labels on buttons and menus
- Requires reading a manual to do the basics

**It doesn't remember me**
- Doesn't remember what you did last time
- Won't work offline when it could

Six themes. The first five each have five or six items. The last one has two — but it matters. A product that forgets you every time is a product that doesn't respect you.

Notice anything?

---

### Run 12: `f6df19dd-a283-4263-874b-5c9599c7317d`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T15:12:33+00:00 |
| **Duration** | 80.03817008296028s |

#### Input

I believe that a product that exhibits any one of these characteristics demonstrates a lack of respect and consideration to the user.

Now let's better understand the communication that must take place for the application to capture the user's intention.

Since AI allows us to evolve past the existing user interface patterns and norms, we can go back to first principles and really look at the information flows that are required before we even think about how these need to be surfaced.

Let's start by looking at what Daniel doesn't need to know or see for the ideal outcome to occur. I'm not saying we should hide things, just that to give Daniel the respect he deserves, we should be empathetic to his context limits. For instance, he doesn't need to see the template or even know that there is one.

#### Output

Yes. This is the right starting point — what can the system handle without Daniel, so that when Daniel is involved, every moment respects his time and expertise.

What Daniel doesn't need to know or see:

**The methodology**
He doesn't need to know what CAWDP is, what phase he's in, or what a quality gate is. The system can walk the path internally. Daniel just needs to answer questions that matter to him.

**The template**
He doesn't need to see sections, fields, or a form. The system assembles his answers into a specification behind the scenes. He never sees a blank anything.

**The taxonomy**
He doesn't need to know what an Extractor or Assessor is. He needs to say "it should find lease clauses that look unusual" and the system knows that's an Assessor with possibility orientation.

**The architecture**
He doesn't need to decide whether it's a Workflow, Team, or single Agent. He describes what he wants done; the system determines the composition.

**The dependency chain**
He doesn't need to see which outputs depend on which. The system traces that backward from what he actually wants.

**The progressive autonomy schedule**
He doesn't need to plan a four-stage deployment timeline upfront. The system proposes one and he says yes or adjusts.

**The verification levels**
He doesn't need to know about structural, semantic, and authority verification. He needs to say "I want to review anything that goes to a client" and the system builds the protocol.

**What his answers become**
He doesn't need to see his casual answer translated into formal specification language. The system handles the translation.

**How many steps remain**
He doesn't need a progress bar showing "Section 4 of 10." He needs to know he's getting closer to his agent.

The principle underneath all of these: **only ask Daniel what only Daniel can provide.** Everything else is the system's job.

What's left that only Daniel can provide?

---

### Run 13: `0439d218-7b55-416f-b1fa-24446ece39ec`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T15:58:02+00:00 |
| **Duration** | 326.3981113329064s |

#### Input

this is good work and I agree with each element that you put forward. 

However i want to dismiss the notion of questions and answers as well. At least until we've fully explored the options available to us.

This process is, at its core, a two-way flow of information. 

The template shows us what information the system and agent need. The list above shows us what Daniel doesn't need.

Remaining questions here:

What information does Daniel need? And why does he need it?
What information would be valuable to Daniel even if it's not needed? Why so?
Is there information Daniel does not want? And why doesn't he want it?
Is there information the system doesn't need, but would be useful? If so, what and why?

#### Output

Good. This is the right layer to work at — information flows, not interaction patterns. Channel design before encoding design.

---

## What Daniel Needs (and Why)

He needs information that enables **decisions only he can make.**

- **What the agent will and won't do** — so he can decide if it's safe to deploy
- **Where his judgment is required** — so he can allocate his attention, not his attention to everything
- **What happens when something goes wrong** — so he can decide if the risk is acceptable
- **What he needs to provide** — so he can decide if it's worth his time
- **How to verify the agent's output** — so he can build trust over time, not leap to trust
- **Where the agent is uncertain** — so he focuses his review where it matters most
- **What he can change his mind about later** — so each decision feels reversible, not permanent
- **The consequences of his choices** — so he makes informed trade-offs, not blind ones

Why these: every item is a judgment call that Daniel owns. The system prepares the information for the decision; Daniel makes the decision. The design process mirrors the agent design principle.

---

## What Would Be Valuable (Even If Not Strictly Needed)

- **Examples from his domain** — seeing "here's what this looks like for a commercial lease review" makes the abstract concrete. Daniel thinks in cases, not categories.
- **The "why" behind recommendations** — not "we suggest X" but "here's why, based on what you told me about lease reviews." Reasoning builds trust; assertions don't.
- **Peer benchmarks** — "firms like yours typically put clause extraction in the AI column." Reduces the loneliness of being first.
- **His expertise reflected back** — when the system says "never approve, never reject, never merge" and he thinks "yes, that's exactly right," that's the moment he engages. His expertise is visible, not invisible.
- **The boundary map itself** — a clear visual showing "AI handles this, you handle that, system enforces this." The single most useful artefact he walks away with.
- **Traceability from his input to the design** — "you said X, which led to Y decision, which produced Z boundary." He can see his fingerprints on the result.
- **What's already been handled** — so he can focus attention on what hasn't.

Why these: Daniel is skeptical. He's been burned. This information doesn't make the specification more complete — it makes Daniel more confident. It builds the bridge from "another AI tool that will disappoint me" to "something that actually understands my work."

---

## What Daniel Does Not Want

- **Technical jargon** — "complementarity allocation," "epistemic metadata," "ternary model." He doesn't speak it and it makes him feel like this isn't for him.
- **The full template or all steps at once** — overwhelming. He'll close the tab.
- **Every possible failure mode** — paralyzing. He needs to know the 3 that matter for lease reviews, not the 47 that are theoretically possible.
- **AI capabilities he doesn't need** — feature selling triggers his scepticism. He's heard the pitch before.
- **Implementation details** — "this will be a Workflow with Agno AgentOS." He doesn't care. He cares what it does for him.
- **Progress indicators like "Section 3 of 10"** — makes this feel like a form, not a partnership.
- **Other options he could have chosen** — induces regret. Give him one good path, not five possible ones.
- **Confidence scores on things he doesn't care about** — noise dressed as transparency.
- **Methodology names** — "CAWDP," "Phase 4," "quality gate." Process names are process, not value.

Why these: Daniel is time-poor and once-bitten. Anything that triggers "this is going to waste my time" or "this is selling to me" or "this makes me feel stupid" is a channel blocker. In Shannon's terms, it's noise that degrades the signal he actually needs.

---

## What the System Doesn't Need (But Would Find Useful)

- **Daniel's reasoning, not just his choices** — not just "I want to rev
... [truncated, 6318 chars total]

---

### Run 14: `7508e157-7436-4c72-b04a-a7eade6b7409`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T16:50:05+00:00 |
| **Duration** | 251.73290758300573s |

#### Input

We've looked at annoyances, and explored the information needs and wants of the parties.
What are elements of software UIs that are most likely to appeal to users and perhaps even enjoyable?

#### Output

Here's a shift in perspective. The annoyances were about what the product does **to** the user. The appeals are about what the product does **with** and **for** the user — and sometimes what it makes the user feel **about themselves.**

---

## Momentum
*The opposite of wasting time is not speed. It's the feeling that every moment is moving you forward.*

- **Visible progress** — not a loading bar, but the thing you're building taking shape in front of you. You can see what you've done. It's real now.
- **One thing at a time, always moving** — each step is small and complete. You never face a wall of fields. You do one thing and the next thing appears.
- **No dead ends** — every path leads somewhere. Even a "wrong" answer reveals something useful. You can't paint yourself into a corner.
- **Instant effect** — when you make a choice, you see the consequence immediately. Not "saved successfully" but "here's what that looks like."
- **Progress that compounds** — early choices make later choices faster. Not because later choices are hidden, but because earlier work did real work.

Why it matters for Daniel: he has 20 minutes between calls. He needs to leave with something real, not a half-filled form and a sense of obligation.

---

## Mastery
*The opposite of feeling stupid is not feeling smart. It's realising you already know something and the product is helping you apply it.*

- **Expertise reflected back** — the product uses your words, your domain, your way of thinking. When it says "never approve, never reject, never merge" and you think "yes, that's exactly right," you're not learning something new. You're seeing your expertise recognised.
- **Progressive skill building** — the product teaches by doing, not by explaining. You get better at using it, and you get better at the underlying skill, simultaneously.
- **The right amount of help** — not too little (you're stuck) and not too much (you're watching). The help is a scaffold, not a crutch.
- **Shortcuts that reveal themselves** — once you know the product, you discover faster ways. The power user path exists but doesn't crowd the first-time path.

Why it matters for Daniel: he's an expert in his domain. He doesn't need to be taught lease review. He needs the product to recognise that expertise and build on it, not explain basics he's known for 15 years.

---

## Ownership
*The opposite of being trapped is not being free. It's feeling like this thing is yours.*

- **Your words, your choices, your fingerprints** — the output reflects what you put in. You can see your decisions in the result, not the product's defaults dressed up as your input.
- **Everything is changeable** — but not easily breakable. You can always go back and change a decision, and the product shows you what that change affects.
- **The product adapts to you** — your vocabulary, your sequence, your priorities. Not a rigid workflow you must follow, but a flexible structure that shapes itself around how you think.
- **You can take it with you** — the boundary map, the specification, the agent — they're yours. Not locked in a platform. Not dependent on a subscription.

Why it matters for Daniel: he's been burned by tools that took his input and gave him something he couldn't control, modify, or export. Ownership is trust.

---

## Transparency
*The opposite of unpredictability is not predictability. It's understanding — you can see why something happened and what will happen next.*

- **Visible reasoning** — not just "we recommend X" but "here's why, based on what you told me." The reasoning chain is short, clear, and in your language.
- **No surprises in the final product** — every element in the output was previewed during the process. Nothing appears for the first time at the end.
- **State is always visible** — you know where you are, what's been decided, what's left, and what's already been handled. No hidden state.
- **Changes are tracked** — you can see what changed, when, and why. The product doesn'
... [truncated, 11386 chars total]

---

### Run 15: `bae79360-421a-4d79-a463-70527e22f72b`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-26T17:16:11+00:00 |
| **Duration** | 123.25837437494192s |

#### Input

ok good. now look at specific elements of UIs (eg buttons, charts, images etc) and explore how each can deliver the above, and the risks of improper use that detract from the above.

#### Output

---

## INPUT ELEMENTS
*How Daniel tells the system things*

---

### Buttons / CTAs

**Delivers:** Momentum, Agency, Economy

A single, clear button tells Daniel exactly what the next action is. One path forward. No decision paralysis. When the button label says exactly what will happen — "Set this boundary" not "Submit" — every click feels purposeful. Momentum because each click moves you forward. Agency because you chose to click. Economy because the action is instantaneous and visible.

**Risks:**
- **Vague labels** ("Submit," "Next," "Continue") destroy Momentum — the user can't predict what happens next. Each click becomes a guess, not a decision.
- **Multiple competing CTAs** destroy Agency — "Submit" vs "Save Draft" vs "Preview" forces prioritisation the user hasn't done yet.
- **Ghost/disabled buttons** destroy Momentum — a button visible but not clickable says "you should be here, but you can't." No indication of what's missing or how to get there.
- **Destructive actions without confirmation** destroy Trust — "Remove this boundary" without showing what depends on it.

**Dangerous default:** Labelling buttons by system action ("Save," "Submit") instead of user intention ("Keep this boundary," "Apply these changes to the agent").

---

### Choice Cards

*Clickable cards presenting distinct options — e.g., "This is a Review Partner" vs "This is a Discovery Explorer"*

**Delivers:** Resonance, Discovery, Agency, Mastery

This is the highest-leverage input element for this product. When Daniel sees "Review Partner — finds problems and flags them for you to judge" with a lease review example underneath, he's not answering a question — he's recognising himself. Resonance because the option names what he does. Discovery because the pattern reveals possibilities he didn't know existed. Agency because he's choosing a direction, not filling a field. Mastery because the choice teaches him something about agent design while he's making it.

**Risks:**
- **Generic card descriptions** destroy Resonance — "Signal Detector" without a domain example is abstract, not recognisable.
- **Too many options** destroy Agency — 7 patterns at once is 5 too many. Daniel needs to see 2-3 relevant ones, with "show more" for the rest.
- **Cards that look identical** destroy Discovery — if the visual design doesn't differentiate, the content must do all the work, and it can't.
- **Cards that feel like a quiz** destroy Resonance — "Select your agent type" makes Daniel feel like he should already know the answer. "Which of these sounds like what you need?" is completely different.

**Dangerous default:** Presenting all patterns simultaneously instead of surfacing the 2-3 most relevant based on early signals.

---

### Sliders / Dials

*Spectrum-based input for values that exist on a scale — confidence, risk, reversibility*

**Delivers:** Transparency, Agency, Mastery

A slider for "How reversible is this if it goes wrong?" (from "Easy to undo" to "Permanent") translates a complex analytical concept into a physical-feeling interaction. Transparency because the spectrum is visible. Agency because Daniel is placing a point on a continuum, not choosing from a dropdown. Mastery because the act of sliding teaches him that reversibility is a spectrum, not a yes/no.

**Risks:**
- **Abstract scales** destroy Mastery — "1-10" means nothing. "Easy to undo → Hard to undo → Cannot be undone" means everything.
- **Too many sliders at once** destroy Agency — five sliders on screen is four too many. Each slider demands a judgment call. Stacking them turns decisions into a form.
- **No preview of consequence** destroys Transparency — sliding "reversibility" without seeing what it means for this specific boundary is a guess, not a decision. The slider should reveal its impact as you move it.
- **Precise numeric values on imprecise concepts** destroy Trust — showing "67%" on a confidence slider implies precision that doesn't exist. The answer is "probably" not "67%."


... [truncated, 31028 chars total]

---

### Run 16: `75b1bc5f-532c-4a6c-95c8-0a494e24d644`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-27T01:41:20+00:00 |
| **Duration** | 124.14590487501118s |

#### Input

Are there any opinionated software design frameworks that we can look to for inspiration?

#### Output

Yes. Several — and they're revealingly different from each other. The interesting ones aren't the web frameworks (though Rails is relevant). The interesting ones are the frameworks that make opinions feel like *freedom* rather than *prison*.

---

## 1. Ruby on Rails — "The Happy Path IS the Path"

**What it's opinionated about:** Everything. Directory structure, naming, database schema, URL routing, test location, even the order you build things. `rails new app` gives you a working application with 40+ files. Convention over configuration means: if you follow the naming convention, it just works. No configuration file needed.

**The core principle:** *The default is complete. You don't configure the framework — you follow it.*

**The feeling it creates:** Velocity. You're not deciding where to put things. You're building. The framework has already decided the structure. Your job is the content, not the architecture.

**What transfers:**
- The pattern system IS our `rails new`. Choosing "Review Partner" is the equivalent of `rails new` — it gives you a working specification, not a blank page.
- Convention over configuration: the 5-class taxonomy is a convention. You don't choose whether an Assessor judges — it doesn't. Follow the convention, and the boundaries are built-in.
- The "happy path" as default: start with what works for 80% of cases. Let the user diverge when they need to, but don't make them configure everything from scratch.

**What doesn't transfer:**
- Rails users are developers who understand MVC, REST, and relational databases. Daniel doesn't understand agent classes, authority boundaries, or progressive autonomy. The conventions need to be invisible, not just unconfigured.
- Rails has an escape hatch (you can override anything). Daniel needs escape hatches too, but they can't require technical knowledge.

---

## 2. SwiftUI / Apple HIG — "Constraints That Compose"

**What it's opinionated about:** Layout, interaction, animation, navigation, even the sequence of user actions. The HIG doesn't suggest — it prescribes. A tab bar goes at the bottom. A modal slides up. A destructive action is red. SwiftUI enforces many of these opinions structurally: you can't easily build a tab bar that doesn't behave like a tab bar.

**The core principle:** *The constraint IS the affordance. By limiting what you can build, the framework ensures that what you build is recognisable, predictable, and usable.*

**The feeling it creates:** Confidence. Users know how your app works before they've used it, because it works like every other app on the platform. That predictability IS the user experience.

**What transfers:**
- Typed interaction: a boundary decision should always look and behave like a boundary decision. A confidence assessment should always look and behave like a confidence assessment. Predictability reduces cognitive load.
- The system enforces the convention: SwiftUI doesn't let you build a non-standard tab bar. The Design Studio should make it hard to build an agent without authority boundaries — not by blocking you, but by making the bounded path the obvious, easy, default path.
- Composition over configuration: SwiftUI views compose. A `VStack` of `HStack`s. The Design Studio's specification should compose — a Review Partner is a pattern composed of typed decisions, each of which is a recognised interaction.

**What doesn't transfer:**
- Apple's constraint creates visual consistency across millions of apps. Our constraint needs to create *trustworthiness* within a single workflow. The goal isn't visual sameness — it's structural integrity.
- Apple's HIG is for consumers. Daniel is a professional expert. The constraints should honour his expertise, not treat him like a casual user.

---

## 3. Tailwind CSS — "The Building Blocks Are the Constraint"

**What it's opinionated about:** You don't write CSS. You compose with utility classes. There's no `button.primary` — there's `bg-blue-500 text-white px-4 py-2 rounded`. T
... [truncated, 15319 chars total]

---

### Run 17: `88e5ef79-60a2-42ff-ad71-9f108cb31608`

| Field | Value |
|-------|-------|
| **Status** | COMPLETED |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-27T01:50:09+00:00 |
| **Duration** | 76.98746879096143s |

#### Input

Conduct a retro on this entire thread.
what are the outcomes? what are the learnings? what are the gaps? what is next?

#### Output

---

## OUTCOMES — What We Produced

**Three concrete artifacts:**

| # | Artifact | Scale | Status |
|---|---|---|---|
| 1 | **Appeal Qualities** — 9 qualities that make UIs appealing and enjoyable | 9 qualities + Good Surprise | Defined, not yet connected to user journey |
| 2 | **Element Atlas** — UI elements mapped to qualities they deliver, risks of misuse, and dangerous defaults | 20+ elements across 5 categories (Input, Display, Structure, Navigation, AI-Native) | Analysed, not yet prioritised |
| 3 | **Framework Principles** — opinionated frameworks with transferable design principles | 8 frameworks → 5 synthesised principles + 1 meta-principle | Extracted, not yet applied |

**One meta-artifact:** the pattern that connects all three — the "dangerous default" problem runs through every element, every quality, and every framework. The most common way to use a UI element is often the way that destroys the very quality it should deliver. This is type collision at the interaction layer.

---

## LEARNINGS — What We Discovered

### The 9 Appeal Qualities Are Not Equal

Three emerged as structurally more important than the others:

1. **Resonance** — "your expertise is the starting point, not your ignorance" — this is the quality that Daniel's entire engagement depends on. If he doesn't see himself reflected, nothing else matters. It's the gate.
2. **Agency** — "you're in control, but not overwhelmed by control" — this is the quality that the opinionated frameworks all serve. Convention over configuration IS agency — the framework decides the 80% so you can focus on the 20% that matters.
3. **Economy** — "every interaction earns its place" — this is the quality that prevents the 9 others from being diluted. Without economy, you get feature bloat. With it, every element justifies itself.

The other six (Momentum, Mastery, Ownership, Transparency, Discovery, Continuity) are all important but they serve these three. Resonance is the entry condition. Agency is the sustaining condition. Economy is the integrity condition.

### The Dangerous Default Is Type Collision at the Interaction Layer

Every UI element has a common usage pattern that encodes the wrong signal type — a button labelled "Submit" when it should say "Set this boundary," a text area used for boundary decisions that should be a toggle, a numeric confidence score that should be qualitative. This is the same type collision problem, but at the element level: the default encoding doesn't match the intended signal. The dangerous default IS type collision applied to interaction design.

### The AI-Native Elements Are a Design Frontier

Pre-fill markers, confidence indicators, reasoning traces, streaming output, agent status — these don't have established patterns in any design system. They're where the product either succeeds or fails. They're also where the opinionated framework principles are most needed and most valuable, because without strong opinions, these elements default to the worst patterns (invisible pre-fills, numeric confidence, no reasoning trace, raw prose streaming).

### The Framework Principles Converge on One Idea

Rails (default is complete), SwiftUI (constraint is affordance), Tailwind (limit vocabulary), Terraform (declare destination), Elm/Rust (type system is teacher) — they all say the same thing differently: **reduce the decisions that don't add value so the user can focus on the ones that do.** The pattern IS the shortcut. The opinion IS the product.

### There's a Deeper Connection: Appeal Qualities ↔ ADHD Design Principles

| Appeal Quality | ADHD Principle | Connection |
|---|---|---|
| Resonance | Cognitive Prosthetic Not Monitor | Both say: extend expertise, don't surveil it |
| Agency | One Clear Next Step Always | Both say: reduce decisions to what matters |
| Economy | Cognitive Load as a Budget | Both say: every element pays for itself |
| Momentum | Zero-Friction Capture | Both say: any friction kills action |
| Continuity | Visibili
... [truncated, 9539 chars total]

---

### Run 18: `78e16411-f1e4-4deb-812a-4c7e3f4107cb`

| Field | Value |
|-------|-------|
| **Status** | ERROR |
| **Model** | glm-5.1:cloud (Ollama) |
| **Created** | 2026-04-27T02:16:59+00:00 |
| **Duration** | 972.1699022500543s |

#### Input

Great. Produce the design constitution

#### Output

---

# The Boundary Way
## Design Constitution for the CAWDP Design Studio

---

## Preamble

This document defines what we believe, how we build, and what we never do. It is the single reference for every design decision in this product. If a design choice contradicts this document, the document wins. If the document is wrong, we change the document — not the other way around.

This constitution serves two people:
- **Daniel**, a senior lawyer who's been asked to "look into this AI thing" and has been burned every time
- **Sarah**, a firm principal who reviews everything because nobody showed her where to stop

If it works for them, it works. If it doesn't work for them, it doesn't work.

---

## Part 1: Beliefs

Five beliefs. None are negotiable. Each is grounded in something we learned from users, from research, or from watching other products fail.

---

### B1. Expertise Is the Starting Point

The user's expertise is the most valuable thing in the room — not the AI's capability, not the framework's sophistication. The product's first job is to make that expertise visible, not to replace it.

**What this means:** The first thing Daniel sees is a reflection of what he already knows — not a blank page, not a feature tour, not an AI demo. The pattern choice speaks his language. The boundary map names his tasks. The pre-fills match his domain.

**What this rejects:** Tools that start by asking what you want, then give you a wall of text that could apply to anyone. Tools that make you feel like you need to learn AI before you can use them. Tools where the AI's capability is the hero.

**Origin:** Resonance quality. 14 annoyances (especially: the translation problem, the identity threat). Daniel's winning moment: "Never approve, never reject, never merge — yes, that's exactly right."

---

### B2. The Opinion Is the Shortcut

Every decision the product handles for the user is a decision the user doesn't have to make. The pattern pre-fills, the safe defaults, the conventional boundaries — these aren't restrictions. They're the product doing its job. The user can override anything. But they shouldn't have to configure everything.

**What this means:** When Daniel selects "Review Partner," 60-70% of the specification appears working. Not as a suggestion. Not as a draft. As a live specification that he can adjust, but that already works. Like `rails new` gives you a working app, not a blank directory.

**What this rejects:** Products that give you maximum flexibility by giving you zero starting point. Blank templates. Empty forms. "Configure everything yourself." The 18-question framework presented as 18 blank text fields.

**Origin:** Rails convention over configuration. Django "admin just appears." The blank page problem. Daniel's 30-minute window.

---

### B3. You Always Know Where You Stand

The user should never have to guess what the product is doing, what it knows, or what it's uncertain about. Every recommendation has a reason. Every pre-fill has a source. Every classification has a confidence level. The system is honest about what it doesn't know.

**What this means:** Pre-filled content is visually distinct from user-entered content — always. Confidence levels are visible where they change what the user should do. Reasoning traces are one click away from every recommendation. The boundary map shows exactly where the lines are.

**What this rejects:** "AI-suggested" labels with no reasoning. Confidence percentages that imply precision. Pre-fills that look like user choices. Systems that hide their uncertainty behind confident language.

**Origin:** Elm/Rust "type system is the teacher." Terraform "plan before apply." The 14 annoyances (especially: the confident wrong answer, the verification time tax, the accountability gap). Sarah's fear: plausible-looking error, not total failure.

---

### B4. One Thing at a Time

The user is doing this between a client call and a contract review. They have 30 minutes. They may get inte
... [truncated, 12907 chars total]

---
