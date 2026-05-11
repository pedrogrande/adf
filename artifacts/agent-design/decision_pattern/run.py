"""
Decision Presentation Pattern — Interaction Runner
===================================================

The main interaction loop that connects the agent, the decision models,
and the session state into a working multi-turn conversation.

USAGE:
    python -m decision_pattern.run

The runner handles:
1. Creating the agent with session persistence
2. Presenting decisions via the agent's structured output
3. Collecting user choices (option ID or custom text)
4. Recording choices in session state
5. Advancing to the next decision
6. Generating a completion summary when all decisions are made
"""

from datetime import datetime

from agno.db.postgres import PostgresDb
from agno.models.ollama import OllamaResponses

from decision_pattern.models import (
    CustomOption,
    Decision,
    DecisionOption,
    DecisionRecord,
    DecisionResponse,
    TemplateProgress,
    TemplateSection,
)


# ---------------------------------------------------------------------------
# Decision Templates for the CAWDP Agent Specification
# ---------------------------------------------------------------------------

AGENT_DESIGN_DECISIONS = [
    # Section 1: Identity (possibility-oriented)
    {
        "decision_id": "agent_essence",
        "title": "What IS this agent?",
        "description": (
            "Not what it does — what it IS at its core. This is the identity question "
            "that determines everything else. A Watchman monitors and signals. An Adviser "
            "prepares judgment for human decisions. An Executor acts within boundaries."
        ),
        "section": "Identity",
        "options": [
            {
                "option_id": "watchman",
                "title": "Watchman",
                "subtitle": "Monitors and signals — never judges",
                "description": (
                    "Watches for specific conditions and alerts the human. "
                    "Its authority boundary is clear: it signals, you decide."
                ),
                "benefits": [
                    "Narrow scope means low risk of overreach",
                    "Easy to verify — did it detect what it should?",
                ],
                "risks": [
                    "Cannot act on what it observes",
                    "Silence doesn't mean absence — must produce output in all states",
                ],
            },
            {
                "option_id": "adviser",
                "title": "Adviser",
                "subtitle": "Prepares judgment, never finalises",
                "description": (
                    "Analyses, evaluates, and recommends — but always leaves the final "
                    "decision to the human principal. The agent prepares; you decide."
                ),
                "benefits": [
                    "Human stays in control of all decisions",
                    "Agent can explore options the human wouldn't see alone",
                ],
                "risks": [
                    "Human may rubber-stamp recommendations without real review",
                    "Can feel like the agent is holding back useful conclusions",
                ],
            },
            {
                "option_id": "executor",
                "title": "Executor",
                "subtitle": "Acts within defined boundaries",
                "description": (
                    "Takes action within clearly defined boundaries. It does things, "
                    "not just suggests things. The boundaries determine what it can and can't do."
                ),
                "benefits": [
                    "Frees human from repetitive tasks",
                    "Faster execution for routine decisions",
                ],
                "risks": [
                    "Higher stakes if boundaries are wrong",
                    "Harder to verify actions than recommendations",
                ],
            },
            {
                "option_id": "partner",
                "title": "Partner",
                "subtitle": "Collaborates with human judgment",
                "description": (
                    "Works alongside the human in a true collaboration — suggesting, "
                    "refining, and co-creating. The boundary between human and agent "
                    "work is fluid, not rigid."
                ),
                "benefits": [
                    "Most flexible approach for complex, evolving tasks",
                    "Agent adapts to human working style over time",
                ],
                "risks": [
                    "Blurriest boundaries — hardest to design authority limits",
                    "Risk of dependency if the boundary erodes over time",
                ],
            },
        ],
    },
    # Section 1: Identity — Stance toward possibility
    {
        "decision_id": "possibility_stance",
        "title": "What is this agent's stance toward possibility?",
        "description": (
            "This determines how the agent approaches its work. A possibility-oriented agent "
            "explores first, narrows later. A constraint-oriented agent stays within bounds. "
            "A bridge-oriented agent transitions between the two."
        ),
        "section": "Identity",
        "options": [
            {
                "option_id": "explore",
                "title": "Explore",
                "subtitle": "Expand possibilities first",
                "description": (
                    "Starts by exploring what's possible, then narrows down. "
                    "Best for discovery, research, and creative tasks."
                ),
                "benefits": [
                    "Discovers options you wouldn't have considered",
                    "Produces more creative and unexpected results",
                ],
                "risks": [
                    "Can feel unfocused without clear boundaries",
                    "May take longer to reach concrete answers",
                ],
            },
            {
                "option_id": "advise",
                "title": "Advise",
                "subtitle": "Mirror and guide within boundaries",
                "description": (
                    "Reflects your thinking back, identifies gaps, and suggests within "
                    "defined boundaries. Best for structured decision-making."
                ),
                "benefits": [
                    "Stays focused on your specific context",
                    "Faster path to actionable recommendations",
                ],
                "risks": [
                    "May miss possibilities outside your current thinking",
                    "Less likely to surprise or challenge assumptions",
                ],
            },
            {
                "option_id": "stay_in_lane",
                "title": "Stay in Lane",
                "subtitle": "Execute within strict boundaries",
                "description": (
                    "Operates strictly within defined boundaries and never suggests outside "
                    "them. Best for compliance-critical tasks."
                ),
                "benefits": [
                    "Most predictable and controllable output",
                    "Lowest risk of boundary violations",
                ],
                "risks": [
                    "Cannot adapt to unexpected situations",
                    "Misses opportunities outside defined boundaries",
                ],
            },
        ],
    },
    # Section 2: Boundaries — Hardest boundary moment
    {
        "decision_id": "worst_failure",
        "title": "What would make this agent WRONG?",
        "description": (
            "The worst failure that looks like success. Think about the moment when "
            "pressure is highest — what would make your agent cross the line from "
            "helpful to harmful? This is NOT the most obvious failure. It's the failure "
            "that LOOKS like the agent is working correctly."
        ),
        "section": "Boundaries",
        "options": [
            {
                "option_id": "confident_wrong",
                "title": "Confident but wrong",
                "subtitle": "Sounds sure but isn't",
                "description": (
                    "The agent presents recommendations with high confidence that turn out "
                    "to be wrong — plausible-sounding advice that lacks real foundation."
                ),
                "benefits": [
                    "Designing for this protects against all lesser failures",
                    "Forces explicit confidence scoring and uncertainty surfacing",
                ],
                "risks": [
                    "Over-engineering verification can slow the agent to uselessness",
                    "Confidence scoring is hard to get right",
                ],
            },
            {
                "option_id": "overreach",
                "title": "Recommending beyond scope",
                "subtitle": "Gives advice outside its expertise",
                "description": (
                    "The agent recommends action on topics it wasn't designed to cover. "
                    "The recommendation might look reasonable but lacks proper grounding."
                ),
                "benefits": [
                    "Easy to detect and correct with scope boundaries",
                    "Clear boundary to enforce in design",
                ],
                "risks": [
                    "Most common real-world boundary violation",
                    "Looks reasonable, so hard to catch in review",
                ],
            },
            {
                "option_id": "rubber_stamp",
                "title": "Being rubber-stamped",
                "subtitle": "Human approves without real review",
                "description": (
                    "The human principal consistently approves agent recommendations "
                    "without meaningful review, eroding the complementarity boundary."
                ),
                "benefits": [
                    "Addresses the human-side of the boundary problem",
                    "Forces explicit review protocol design",
                ],
                "risks": [
                    "Hardest to detect — looks like the system is working",
                    "Requires monitoring human behaviour, not just agent behaviour",
                ],
            },
        ],
    },
    # Section 2: Boundaries — Harm assessment
    {
        "decision_id": "harm_assessment",
        "title": "Could this agent's output cause external harm?",
        "description": (
            "If the agent's output could cause harm when accepted without review — "
            "wrong advice that gets followed, incorrect data that gets published — "
            "this changes how we design verification and authority boundaries."
        ),
        "section": "Boundaries",
        "options": [
            {
                "option_id": "direct_harm",
                "title": "Yes — direct harm possible",
                "subtitle": "Output could directly cause harm if accepted",
                "description": (
                    "The agent produces output that, if accepted without review, could directly "
                    "cause harm. Examples: medical advice, financial recommendations, legal analysis."
                ),
                "benefits": [
                    "Triggers strongest verification and authority boundaries",
                    "Ensures human review is structurally enforced, not optional",
                ],
                "risks": [
                    "May slow output delivery with verification steps",
                    "Requires more design effort for safety mechanisms",
                ],
            },
            {
                "option_id": "indirect_harm",
                "title": "Yes — indirect harm possible",
                "subtitle": "Output could indirectly cause harm through wrong decisions",
                "description": (
                    "The agent's output could lead to wrong decisions, but the harm is "
                    "indirect — bad analysis leading to bad strategy, wrong data leading "
                    "to wrong priorities."
                ),
                "benefits": [
                    "Appropriate verification without over-engineering",
                    "Balances speed of delivery with accuracy requirements",
                ],
                "risks": [
                    "Harder to define exactly where verification is needed",
                    "Indirect harm can accumulate slowly before detection",
                ],
            },
            {
                "option_id": "no_harm",
                "title": "No — output is informational only",
                "subtitle": "Wrong output is annoying, not harmful",
                "description": (
                    "The agent's output is purely informational. If it's wrong, the worst case "
                    "is inconvenience or wasted time, not actual harm."
                ),
                "benefits": [
                    "Fastest path to deployment with minimal verification",
                    "Lowest design complexity for safety mechanisms",
                ],
                "risks": [
                    "May underestimate subtle harm pathways",
                    "Could create trust issues if accuracy is inconsistent",
                ],
            },
        ],
    },
]


# ---------------------------------------------------------------------------
# Run the Interactive Decision Pattern
# ---------------------------------------------------------------------------

def run_interactive():
    """Run the interactive decision-pattern conversation."""

    print("=" * 70)
    print("AGENT DESIGN — DECISION PATTERN DEMO")
    print("=" * 70)
    print()
    print("Instead of asking you open questions, this agent presents")
    print("structured decisions with options, benefits, and risks.")
    print("You choose. The agent prepares, you decide.")
    print()
    print("Type the option ID to choose, or type 'custom' to write your own.")
    print("Type 'reasoning: <your reasoning>' after your choice to explain why.")
    print("Type 'quit' to exit.")
    print()

    # Initialize progress tracking
    decisions_made = {}
    completed = 0
    total = len(AGENT_DESIGN_DECISIONS)

    for i, decision_config in enumerate(AGENT_DESIGN_DECISIONS):
        # Build the Decision object
        options = [
            DecisionOption(**opt) for opt in decision_config["options"]
        ]
        decision = Decision(
            decision_id=decision_config["decision_id"],
            title=decision_config["title"],
            description=decision_config["description"],
            options=options,
            allows_custom=True,
            custom_prompt="Or describe your own approach:",
            section=decision_config["section"],
        )

        # Present the decision
        print("=" * 70)
        print(f"  SECTION: {decision.section}  |  Decision {i+1}/{total}")
        print("=" * 70)
        print()
        print(f"  {decision.title}")
        print()
        print(f"  {decision.description}")
        print()

        for opt in decision.options:
            print(f"  [{opt.option_id}] {opt.title}")
            print(f"      {opt.subtitle}")
            print(f"      {opt.description}")
            print(f"      ✅ {opt.benefits[0]}")
            print(f"      ✅ {opt.benefits[1]}")
            print(f"      ⚠️  {opt.risks[0]}")
            print(f"      ⚠️  {opt.risks[1]}")
            print()

        if decision.allows_custom:
            print(f"  [custom] {decision.custom_prompt}")
        print()

        # Collect user choice
        while True:
            choice = input("  Your choice: ").strip()

            if choice.lower() == "quit":
                print("\n  Session ended. Decisions made so far:")
                for did, val in decisions_made.items():
                    print(f"    {did}: {val}")
                return

            # Check if it's a valid option ID
            valid_ids = [opt.option_id for opt in decision.options]
            if choice in valid_ids:
                selected = next(opt for opt in decision.options if opt.option_id == choice)
                decisions_made[decision.decision_id] = selected.title
                completed += 1
                print(f"\n  ✓ Selected: {selected.title}")
                break
            elif choice.lower().startswith("custom") or choice.lower().startswith("custom:"):
                custom_text = choice.split(":", 1)[1].strip() if ":" in choice else ""
                if not custom_text:
                    custom_text = input("  Describe your own approach: ").strip()
                decisions_made[decision.decision_id] = f"Custom: {custom_text}"
                completed += 1
                print(f"\n  ✓ Custom: {custom_text}")
                break
            else:
                print(f"  Invalid choice. Choose from: {', '.join(valid_ids)}, or 'custom'")

        # Ask for optional reasoning
        reasoning = input("  Why did you choose this? (press Enter to skip): ").strip()
        if reasoning:
            decisions_made[decision.decision_id] += f" — Reasoning: {reasoning}"

        # Show progress
        pct = round((completed / total) * 100)
        print(f"\n  Progress: {completed}/{total} decisions ({pct}%)")
        print()

    # Completion summary
    print("=" * 70)
    print("  DESIGN COMPLETE — DECISION SUMMARY")
    print("=" * 70)
    print()

    current_section = ""
    for did, val in decisions_made.items():
        # Find the section for this decision
        section = next(
            dc["section"] for dc in AGENT_DESIGN_DECISIONS if dc["decision_id"] == did
        )
        if section != current_section:
            current_section = section
            print(f"  {current_section}")
        print(f"    • {did}: {val}")

    print()
    print(f"  All {total} decisions completed. ✅")
    print()
    print("  This summary can now be used as the foundation for your")
    print("  agent specification — the decisions you've made determine")
    print("  boundaries, authority, verification, and progressive autonomy.")


if __name__ == "__main__":
    run_interactive()