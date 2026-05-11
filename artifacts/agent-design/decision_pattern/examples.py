"""
Decision Presentation Pattern — Usage Examples
================================================

Three ways to use the decision pattern:
1. Single decision (simplest)
2. Multi-turn template walkthrough (full pattern)
3. Custom decisions for specific CAWDP phases
"""

from decision_pattern.agent import (
    create_decision_pattern_agent,
    get_completion_summary,
    record_decision,
)
from decision_pattern.models import (
    CustomOption,
    Decision,
    DecisionOption,
    DecisionResponse,
)


# ---------------------------------------------------------------------------
# Example 1: Single Decision (Simplest Usage)
# ---------------------------------------------------------------------------

def example_single_decision():
    """Present a single decision and get the user's choice.

    This is the simplest usage — create an agent, present one decision,
    record the choice. Useful for one-off decisions in any workflow.
    """

    # Create the decision (normally the agent generates this via output_schema)
    stance_decision = Decision(
        decision_id="identity_stance",
        title="What is this agent's stance toward possibility?",
        description=(
            "This determines how the agent approaches its work. "
            "A possibility-oriented agent explores and expands options. "
            "A constraint-oriented agent operates within defined boundaries. "
            "A bridge-oriented agent transitions between exploration and constraint."
        ),
        options=[
            DecisionOption(
                option_id="explore",
                title="Explore",
                subtitle="Expand possibilities first",
                description=(
                    "The agent starts by exploring what's possible, then narrows down. "
                    "Best for discovery, research, and creative tasks."
                ),
                benefits=[
                    "Discovers options you wouldn't have considered",
                    "Produces more creative and unexpected results",
                ],
                risks=[
                    "Can feel unfocused without clear boundaries",
                    "May take longer to reach concrete answers",
                ],
            ),
            DecisionOption(
                option_id="advise",
                title="Advise",
                subtitle="Mirror and guide within boundaries",
                description=(
                    "The agent reflects your thinking back, identifies gaps, and suggests "
                    "within defined boundaries. Best for structured decision-making."
                ),
                benefits=[
                    "Stays focused on your specific context",
                    "Faster path to actionable recommendations",
                ],
                risks=[
                    "May miss possibilities outside your current thinking",
                    "Less likely to surprise or challenge assumptions",
                ],
            ),
            DecisionOption(
                option_id="stay_in_lane",
                title="Stay in Lane",
                subtitle="Execute within strict boundaries",
                description=(
                    "The agent operates strictly within defined boundaries and never "
                    "suggests outside them. Best for compliance-critical tasks."
                ),
                benefits=[
                    "Most predictable and controllable output",
                    "Lowest risk of boundary violations",
                ],
                risks=[
                    "Cannot adapt to unexpected situations",
                    "Misses opportunities that fall outside defined boundaries",
                ],
            ),
        ],
        allows_custom=True,
        custom_prompt="Or describe your own stance:",
        section="Identity",
    )

    print(f"Decision: {stance_decision.title}")
    print(f"Context: {stance_decision.description}")
    print()
    for opt in stance_decision.options:
        print(f"  [{opt.option_id}] {opt.title} — {opt.subtitle}")
        print(f"      {opt.description}")
        print(f"      Benefits: {', '.join(opt.benefits)}")
        print(f"      Risks: {', '.join(opt.risks)}")
        print()

    if stance_decision.allows_custom:
        print(f"  [custom] {stance_decision.custom_prompt}")


# ---------------------------------------------------------------------------
# Example 2: Multi-Turn Template Walkthrough
# ---------------------------------------------------------------------------

def example_multi_turn_walkthrough():
    """Walk through the full template using multi-turn interaction.

    This shows the complete pattern: agent presents a decision,
    user responds, agent records the choice, presents next decision.

    In production, this would be driven by the Agno agent's
    output_schema returning Decision objects and session_state
    tracking progress across turns.
    """

    # Create agent with session persistence
    agent = create_decision_pattern_agent(
        db_url="postgresql://localhost:5432/agno",
        session_id="user_design_session_001",
    )

    # Turn 1: Agent presents first decision (identity stance)
    # In production, the agent generates this via output_schema
    print("=" * 60)
    print("TURN 1: Agent presents decision")
    print("=" * 60)

    first_decision = Decision(
        decision_id="identity_stance",
        title="What IS this agent?",
        description=(
            "This is the most important question. Not what it does, but what it IS at its core. "
            "This determines everything else — boundaries, authority, failure modes."
        ),
        options=[
            DecisionOption(
                option_id="watchman",
                title="Watchman",
                subtitle="Monitors and signals",
                description=(
                    "A monitoring agent that watches for specific conditions and alerts. "
                    "It never judges — it signals."
                ),
                benefits=[
                    "Clear, narrow scope reduces risk of overreach",
                    "Easy to verify output accuracy",
                ],
                risks=[
                    "Cannot act on what it observes",
                    "May miss patterns outside its monitoring scope",
                ],
            ),
            DecisionOption(
                option_id="adviser",
                title="Adviser",
                subtitle="Prepares judgment, never finalises",
                description=(
                    "An agent that analyses, evaluates, and recommends — but always leaves "
                    "the final decision to the human principal."
                ),
                benefits=[
                    "Human stays in control of all decisions",
                    "Agent can explore options the human wouldn't see",
                ],
                risks=[
                    "Human may rubber-stamp agent recommendations without real review",
                    "Can feel like the agent is holding back useful conclusions",
                ],
            ),
            DecisionOption(
                option_id="executor",
                title="Executor",
                subtitle="Acts within defined boundaries",
                description=(
                    "An agent that takes action within clearly defined boundaries. "
                    "It does things, not just suggests things."
                ),
                benefits=[
                    "Frees human from repetitive tasks",
                    "Faster execution for routine decisions",
                ],
                risks=[
                    "Higher stakes if boundaries are wrong",
                    "Harder to verify actions than recommendations",
                ],
            ),
        ],
        allows_custom=True,
        custom_prompt="Or describe what this agent IS in your own words:",
        section="Identity",
    )

    # Display the decision
    print(f"\n{first_decision.title}")
    print(f"{first_decision.description}\n")
    for opt in first_decision.options:
        print(f"  [{opt.option_id}] {opt.title} — {opt.subtitle}")
        print(f"      {opt.description}")
        print(f"      ✅ {opt.benefits[0]}")
        print(f"      ✅ {opt.benefits[1]}")
        print(f"      ⚠️  {opt.risks[0]}")
        print(f"      ⚠️  {opt.risks[1]}")
        print()
    if first_decision.allows_custom:
        print(f"  [custom] {first_decision.custom_prompt}")

    # User responds (simulated)
    print("\n" + "=" * 60)
    print("USER RESPONDS: 'adviser'")
    print("=" * 60)

    user_response = DecisionResponse(
        decision_id="identity_stance",
        selected_option_id="adviser",
        reasoning=(
            "I need analysis and recommendations, but I want to keep "
            "the final decision authority. The rubber-stamp risk is real — "
            "I'll need to stay engaged."
        ),
    )

    # Record in session state (simulated)
    print("\n  → Recorded: Adviser (monitors and signals)")
    print("  → Reasoning: Wants analysis with human decision authority")
    print("  → Progress: 1/8 decisions complete (12.5%)")
    print("  → Next section: Boundaries")

    # Turn 2: Agent presents next decision (hardest boundary)
    print("\n" + "=" * 60)
    print("TURN 2: Agent presents next decision")
    print("=" * 60)

    boundary_decision = Decision(
        decision_id="hardest_boundary",
        title="What would make this agent WRONG?",
        description=(
            "The hardest boundary moment reveals the agent's true identity more than any other question. "
            "Think about the moment when pressure is highest — what would make your adviser cross the line "
            "from helpful to harmful?"
        ),
        options=[
            DecisionOption(
                option_id="overreach",
                title="Recommending beyond its scope",
                subtitle="Agent gives advice outside its expertise",
                description=(
                    "The agent recommends action on topics it wasn't designed to cover. "
                    "The recommendation might look reasonable but lacks proper grounding."
                ),
                benefits=[
                    "Easy to detect and correct",
                    "Clear boundary to enforce in design",
                ],
                risks=[
                    "Most common real-world boundary violation",
                    "Looks reasonable, so hard to catch in review",
                ],
            ),
            DecisionOption(
                option_id="rubber_stamp",
                title="Being rubber-stamped",
                subtitle="Human approves without real review",
                description=(
                    "The human principal consistently approves agent recommendations "
                    "without meaningful review, eroding the complementarity boundary."
                ),
                benefits=[
                    "Addresses the human-side of the boundary problem",
                    "Forces explicit review protocol design",
                ],
                risks=[
                    "Hardest to detect — looks like the system is working",
                    "Requires monitoring human behavior, not just agent behavior",
                ],
            ),
            DecisionOption(
                option_id="confident_wrong",
                title="Confident but wrong",
                subtitle="Agent sounds sure but isn't",
                description=(
                    "The agent presents recommendations with high confidence that turn out "
                    "to be wrong — plausible-sounding advice that lacks real foundation."
                ),
                benefits=[
                    "Most dangerous failure mode — looks like success",
                    "Designing for this protects against all lesser failures",
                ],
                risks=[
                    "Over-engineering verification can slow the agent to uselessness",
                    "Confidence scoring is hard to get right",
                ],
            ),
        ],
        allows_custom=True,
        custom_prompt="Or describe the worst failure you can imagine for this agent:",
        section="Boundaries",
    )

    print(f"\n{boundary_decision.title}")
    print(f"{boundary_decision.description}\n")
    for opt in boundary_decision.options:
        print(f"  [{opt.option_id}] {opt.title} — {opt.subtitle}")
        print(f"      {opt.description}")
        print(f"      ✅ {opt.benefits[0]}")
        print(f"      ✅ {opt.benefits[1]}")
        print(f"      ⚠️  {opt.risks[0]}")
        print(f"      ⚠️  {opt.risks[1]}")
        print()


# ---------------------------------------------------------------------------
# Example 3: Custom Decision Builder
# ---------------------------------------------------------------------------

def build_decision(
    decision_id: str,
    title: str,
    description: str,
    section: str,
    options: list[dict],
    allows_custom: bool = True,
) -> Decision:
    """Build a Decision from simple dicts.

    Useful for programmatically creating decisions from a template
    definition or configuration.

    Args:
        decision_id: Unique identifier.
        title: Decision title.
        description: Why this decision matters.
        section: Template section this belongs to.
        options: List of dicts with keys: option_id, title, subtitle,
                 description, benefits (list[str]), risks (list[str]).
        allows_custom: Whether users can provide custom options.

    Returns:
        A Decision object ready for presentation.
    """

    decision_options = [
        DecisionOption(
            option_id=opt["option_id"],
            title=opt["title"],
            subtitle=opt["subtitle"],
            description=opt["description"],
            benefits=opt["benefits"],
            risks=opt["risks"],
        )
        for opt in options
    ]

    return Decision(
        decision_id=decision_id,
        title=title,
        description=description,
        options=decision_options,
        allows_custom=allows_custom,
        section=section,
    )


# Example: Building a harm assessment decision programmatically
HARM_ASSESSMENT_TEMPLATE = {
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
}


if __name__ == "__main__":
    print("=" * 70)
    print("EXAMPLE 1: Single Decision")
    print("=" * 70)
    example_single_decision()

    print("\n" + "=" * 70)
    print("EXAMPLE 2: Multi-Turn Template Walkthrough")
    print("=" * 70)
    example_multi_turn_walkthrough()

    print("\n" + "=" * 70)
    print("EXAMPLE 3: Building Decisions Programmatically")
    print("=" * 70)
    decision = build_decision(**HARM_ASSESSMENT_TEMPLATE)
    print(f"\nDecision: {decision.title}")
    print(f"Description: {decision.description}\n")
    for opt in decision.options:
        print(f"  [{opt.option_id}] {opt.title}")
        print(f"      {opt.subtitle}")
        print(f"      Benefits: {', '.join(opt.benefits)}")
        print(f"      Risks: {', '.join(opt.risks)}")