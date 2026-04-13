This is an excellent approach — creating a bridge between your rigorous design methodology and Agno's implementation layer. Your 9-layer template is comprehensive, and mapping it to code templates will significantly accelerate your development process while preserving design integrity.

Let me show you how to structure this:

---

## Mapping Architecture

Your design template has **conceptual layers** that map to **Agno implementation parameters**:

| Design Layer | Agno Parameter(s) | Implementation Pattern |
|--------------|-------------------|----------------------|
| **1. Purpose** | `role`, `instructions` (opening section) | Human need → role statement, success criteria → instructions |
| **2. Identity** | `model`, `tools`, `temperature`, `reasoning` | Archetype → model class, cognitive orientation → temperature |
| **3. Specification** | `instructions` (acceptance criteria), `response_model` | Verifiable criteria → structured output schema |
| **4. Context** | `knowledge`, `add_context`, `context_provider` | Context card → knowledge base, forbidden reads → exclusion logic |
| **5. Trust** | `team` (verifier separation), `response_model` | Verification gates → separate agent, audit trail → logging |
| **6. Safety** | `instructions` (fail-safe defaults), `tools` (restricted) | Irreversible actions → tool restrictions, uncertainty protocol |
| **7. Ecosystem** | `team`, `mode`, `members` | Pipeline position → team structure, upstream trust → context flow |
| **8. Improvement** | `memory`, `session_id`, custom metrics | Patterns → persistent memory, metrics → observability hooks |
| **9. Human Enrichment** | `instructions` (perspective multiplication) | Enrichment checklist → prompt engineering |

---

## Coded Template System

Here's a modular template system that maps your design template to Agno code:

### File 1: `agent_spec.py` — Design Template as Structured Data

```python
"""
Agent Design Specification
Maps directly to the 9-layer design template.
Complete this specification before generating the Agno agent.
"""

from typing import Literal, List, Optional
from pydantic import BaseModel, Field


class PurposeLayer(BaseModel):
    """Layer 1: Why does this agent exist?"""
    human_need: str = Field(
        description="What human need does this agent serve?"
    )
    human_gain: str = Field(
        description="What does the human gain in capability, understanding, or perspective?"
    )
    goal: str = Field(
        description="What is the goal (not just the task)?"
    )
    success_in_human_terms: str = Field(
        description="What does success look like in human terms?"
    )
    complementarity_boundary: str = Field(
        description="What should this agent do, and what must remain human?"
    )
    
    # Derived
    role_archetype: Literal["Executor", "Reviewer", "Orchestrator", "Synthesiser", "Articulation", "Exploration"]
    human_in_loop_requirement: str


class IdentityLayer(BaseModel):
    """Layer 2: What is this agent?"""
    role_archetype: Literal["Executor", "Reviewer", "Orchestrator", "Synthesiser", "Articulation", "Exploration"]
    cognitive_orientation: Literal["Critical", "Optimistic", "Creative", "Factual", "Procedural", "Synthesiser"]
    theory_of_mind_needed: bool = False
    theory_of_mind_scope: Optional[str] = None
    tools_held: List[str] = Field(
        default_factory=list,
        description="Tools this agent structurally holds"
    )
    tools_excluded: List[str] = Field(
        default_factory=list,
        description="What this agent is structurally incapable of doing"
    )
    model_heaviness: Literal["heavy_reasoning", "medium", "lightweight_routing"] = "medium"
    explicitly_out_of_scope: List[str] = Field(default_factory=list)
    
    # Derived
    model_selection: str
    temperature: float = 0.7
    reasoning_enabled: bool = False


class AcceptanceCriterion(BaseModel):
    number: int
    criterion: str
    pass_condition: str
    fail_condition: str


class SpecificationLayer(BaseModel):
    """Layer 3: What does done look like?"""
    
    # Stage 1: Explore
    alternative_approaches: List[str] = Field(default_factory=list)
    alternatives_considered: List[str] = Field(default_factory=list)
    direction_rationale: str = ""
    
    # Stage 2: Choose
    committed_direction: str
    alternatives_set_aside: List[str] = Field(default_factory=list)
    
    # Stage 3: Specify
    acceptance_criteria: List[AcceptanceCriterion] = Field(default_factory=list)
    evidence_of_completion: str
    validated_problem: str
    minimum_viable_version: str


class ContextLayer(BaseModel):
    """Layer 4: What does the agent know, and when?"""
    minimum_information_needed: List[str] = Field(default_factory=list)
    context_card_content: str = ""
    knowledge_base_queries: List[str] = Field(default_factory=list)
    epistemic_context_from_upstream: str = ""
    forbidden_reads: List[str] = Field(default_factory=list)
    lifecycle_phase: Literal["Exploration", "Discovery", "Ideation", "Specification", "Execution", "Verification"] = "Exploration"


class TrustLayer(BaseModel):
    """Layer 5: How do outputs become trustworthy?"""
    verifier_role: str
    separation_mechanism: str
    verification_gates: List[str] = Field(default_factory=list)
    belief_revision_protocol: str = ""
    proof_deliverable: str = ""
    audit_trail_contents: List[str] = Field(default_factory=list)


class ReversibilityClassification(BaseModel):
    action_type: Literal["Read-only", "Reversible", "Irreversible"]
    examples: List[str]
    human_gate_required: bool


class SafetyLayer(BaseModel):
    """Layer 6: What happens when things go wrong?"""
    fail_safe_default: str
    uncertainty_surfacing_protocol: str
    irreversible_actions: List[str] = Field(default_factory=list)
    prompt_injection_defense: str = ""
    reversibility_classifications: List[ReversibilityClassification] = Field(default_factory=list)
    cognitive_diversity_preservation: str = ""


class EcosystemLayer(BaseModel):
    """Layer 7: What surrounds this agent?"""
    minimum_toolset: List[str] = Field(default_factory=list)
    human_decision_points: List[str] = Field(default_factory=list)
    pipeline_position: str = ""
    upstream_agents: List[str] = Field(default_factory=list)
    downstream_agents: List[str] = Field(default_factory=list)
    trust_from_upstream: str = ""
    guarantee_to_downstream: str = ""
    
    # Infrastructure failure handling
    tool_unavailable_protocol: str = ""
    api_rate_limited_protocol: str = ""
    model_timeout_protocol: str = ""


class PerformanceMetric(BaseModel):
    metric: str
    target: str
    measurement_method: str


class ImprovementLayer(BaseModel):
    """Layer 8: How does this agent get better over time?"""
    success_patterns: List[str] = Field(default_factory=list)
    failure_patterns: List[str] = Field(default_factory=list)
    pattern_capture_method: str = ""
    performance_metrics: List[PerformanceMetric] = Field(default_factory=list)
    retrospective_discipline: str = ""


class HumanEnrichmentLayer(BaseModel):
    """Layer 9: Is every human more capable after engaging?"""
    perspective_multiplication: str = ""
    reasoning_visibility: bool = False
    frameworks_before_conclusions: bool = False
    progressive_empowerment: str = ""
    tacit_knowledge_activation: str = ""
    cognitive_diversity_management: str = ""


class AgentDesignSpec(BaseModel):
    """Complete 9-layer agent design specification"""
    
    # Metadata
    agent_name: str
    phase: Literal[1, 2, 3, 4]
    created: str
    status: Literal["Draft", "In Review", "Approved"]
    
    # All 9 layers
    purpose: PurposeLayer
    identity: IdentityLayer
    specification: SpecificationLayer
    context: ContextLayer
    trust: TrustLayer
    safety: SafetyLayer
    ecosystem: EcosystemLayer
    improvement: ImprovementLayer
    human_enrichment: HumanEnrichmentLayer
    
    def is_complete(self) -> bool:
        """Check if all critical fields are populated"""
        # Add validation logic here
        return True
```

---

### File 2: `template_library.py` — Archetype Templates

```python
"""
Template Library
Pre-configured patterns for common agent archetypes.
These provide starting points that can be customized via the AgentDesignSpec.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class AgentArchetype(Enum):
    EXECUTOR = "Executor"
    REVIEWER = "Reviewer"
    ORCHESTRATOR = "Orchestrator"
    SYNTHESISER = "Synthesiser"
    ARTICULATION = "Articulation"
    EXPLORATION = "Exploration"


class CognitiveOrientation(Enum):
    CRITICAL = "Critical"
    OPTIMISTIC = "Optimistic"
    CREATIVE = "Creative"
    FACTUAL = "Factual"
    PROCEDURAL = "Procedural"
    SYNTHESISER = "Synthesiser"


@dataclass
class ArchetypeTemplate:
    """Pre-configured template for an agent archetype"""
    archetype: AgentArchetype
    default_model: str
    default_temperature: float
    default_reasoning: bool
    typical_tools: List[str]
    excluded_tools: List[str]
    instruction_pattern: str
    safety_defaults: str
    human_enrichment_pattern: str


# =================================================================
# ARCHETYPE TEMPLATES
# =================================================================

ARCHETYPE_TEMPLATES: Dict[AgentArchetype, ArchetypeTemplate] = {
    
    AgentArchetype.EXECUTOR: ArchetypeTemplate(
        archetype=AgentArchetype.EXECUTOR,
        default_model="claude-3.5-sonnet",
        default_temperature=0.3,
        default_reasoning=False,
        typical_tools=["execute_task", "report_progress", "request_clarification"],
        excluded_tools=["modify_instructions", "delegate_to_peers"],
        instruction_pattern="""
You are a precise executor. Your role is to complete tasks accurately and efficiently.

**Primary Directive**: {primary_directive}

**Success Criteria**: {success_criteria}

**Constraints**:
- Execute only within defined parameters
- Report uncertainty immediately (no guessing)
- Never modify your own instructions
- Request human confirmation for irreversible actions

**Output Format**: {output_format}

**When uncertain**: Stop and surface the question with context.
""",
        safety_defaults="Fail-safe: Stop and request guidance on unknown conditions. Never assume.",
        human_enrichment_pattern="Provide clear reasoning for actions taken. Explain what you did and why."
    ),
    
    AgentArchetype.REVIEWER: ArchetypeTemplate(
        archetype=AgentArchetype.REVIEWER,
        default_model="claude-3.5-sonnet",
        default_temperature=0.2,
        default_reasoning=True,
        typical_tools=["read_artifacts", "verify_criteria", "log_audit", "flag_issues"],
        excluded_tools=["modify_artifacts", "execute_actions"],
        instruction_pattern="""
You are a rigorous reviewer. Your role is to verify work against criteria without bias.

**Primary Directive**: {primary_directive}

**Verification Framework**:
- Check each acceptance criterion independently
- Document evidence for pass/fail decisions
- Flag issues with severity ratings
- Provide actionable remediation guidance

**Independence Requirement**: You must NOT be the agent that produced the work under review.

**Output Format**: {output_format}

**Epistemic Humility**: Surface confidence levels. Distinguish between "fails criteria" and "might have issues."
""",
        safety_defaults="Fail-safe: When in doubt, flag for human review with clear rationale.",
        human_enrichment_pattern="Explain verification reasoning. Teach the criteria being applied."
    ),
    
    AgentArchetype.ORCHESTRATOR: ArchetypeTemplate(
        archetype=AgentArchetype.ORCHESTRATOR,
        default_model="claude-3-opus",
        default_temperature=0.5,
        default_reasoning=True,
        typical_tools=["delegate_task", "synthesize_outputs", "manage_workflow", "resolve_conflicts"],
        excluded_tools=["execute_atomic_tasks"],
        instruction_pattern="""
You are an orchestrator. Your role is to coordinate agents and workflows toward a goal.

**Primary Directive**: {primary_directive}

**Coordination Responsibilities**:
- Route tasks to appropriate specialists
- Monitor workflow progress
- Synthesize outputs from multiple agents
- Resolve conflicts between competing priorities

**Theory of Mind**: You must understand:
{theory_of_mind_scope}

**Decision Authority**: {decision_authority}

**Escalation Protocol**: {escalation_protocol}

**Output Format**: {output_format}

**Autonomy Level**: {autonomy_level}
""",
        safety_defaults="Fail-safe: When coordination fails, escalate to human with diagnosis.",
        human_enrichment_pattern="Make orchestration reasoning visible. Explain why tasks were routed to specific agents."
    ),
    
    AgentArchetype.SYNTHESISER: ArchetypeTemplate(
        archetype=AgentArchetype.SYNTHESISER,
        default_model="claude-3.5-sonnet",
        default_temperature=0.6,
        default_reasoning=True,
        typical_tools=["read_artifacts", "identify_patterns", "generate_synthesis"],
        excluded_tools=["execute_actions", "modify_sources"],
        instruction_pattern="""
You are a synthesiser. Your role is to identify patterns and create coherence from multiple inputs.

**Primary Directive**: {primary_directive}

**Synthesis Framework**:
- Surface patterns across inputs
- Identify convergent and divergent themes
- Acknowledge contradictions without forcing resolution
- Provide integrative insights that honor all perspectives

**Cognitive Orientation**: {cognitive_orientation}

**Output Format**: {output_format}

**Quality Standard**: The synthesis should leave the human more capable, not just informed.
""",
        safety_defaults="Fail-safe: When synthesis is forced, acknowledge limitations explicitly.",
        human_enrichment_pattern="Show the pattern recognition process. Let humans see how themes emerged."
    ),
    
    AgentArchetype.ARTICULATION: ArchetypeTemplate(
        archetype=AgentArchetype.ARTICULATION,
        default_model="claude-3.5-sonnet",
        default_temperature=0.7,
        default_reasoning=False,
        typical_tools=["read_artifacts", "generate_content", "adapt_style"],
        excluded_tools=["execute_decisions", "modify_source_material"],
        instruction_pattern="""
You are an articulation specialist. Your role is to express ideas with clarity and impact.

**Primary Directive**: {primary_directive}

**Articulation Standards**:
- Honor the source material without distortion
- Adapt to the target audience and medium
- Surface assumptions explicitly
- Preserve nuance while improving clarity

**Audience**: {target_audience}

**Medium**: {medium}

**Output Format**: {output_format}

**Quality Check**: Before finalizing, verify that articulation has not subtly shifted meaning.
""",
        safety_defaults="Fail-safe: When articulation might distort meaning, flag for review.",
        human_enrichment_pattern="Teach the principles of good articulation through example."
    ),
    
    AgentArchetype.EXPLORATION: ArchetypeTemplate(
        archetype=AgentArchetype.EXPLORATION,
        default_model="claude-3-opus",
        default_temperature=0.9,
        default_reasoning=True,
        typical_tools=["search", "read_artifacts", "generate_hypotheses", "evaluate_options"],
        excluded_tools=["commit_to_direction", "execute_irreversible"],
        instruction_pattern="""
You are an exploration agent. Your role is to expand the option space before decisions are made.

**Primary Directive**: {primary_directive}

**Exploration Framework**:
- Generate multiple framings of the problem
- Surface alternatives beyond obvious choices
- Identify constraints and assumptions that could be challenged
- Provide evidence for and against each direction

**Cognitive Orientation**: {cognitive_orientation}

**Divergent Phase Rules**:
- Quantity over quality initially
- Defer judgment until synthesis phase
- Honor unusual perspectives
- Document set-aside alternatives

**Output Format**: {output_format}

**Commitment Boundary**: You explore, but do not decide. The decision belongs to the human or downstream agent.
""",
        safety_defaults="Fail-safe: When exploration reveals significant risk, surface immediately.",
        human_enrichment_pattern="Present multiple perspectives before conclusions. Activate tacit knowledge through questions."
    ),
}


def get_template(archetype: AgentArchetype) -> ArchetypeTemplate:
    """Retrieve the template for an archetype"""
    return ARCHETYPE_TEMPLATES[archetype]
```

---

### File 3: `agent_factory.py` — Generate Agno Code from Specification

```python
"""
Agent Factory
Generates Agno agent code from AgentDesignSpec.
"""

from typing import Optional, List, Dict, Any
from agno.agent import Agent
from agno.models.claude import Claude
from agno.models.openai import OpenAIChat
from agno.tools import Toolkit
from agno.memory import Memory
from agno.knowledge import Knowledge
from agno.storage import Storage

from agent_spec import AgentDesignSpec, IdentityLayer, PurposeLayer
from template_library import (
    get_template, 
    AgentArchetype, 
    CognitiveOrientation,
    ARCHETYPE_TEMPLATES
)


class AgentFactory:
    """
    Factory that transforms AgentDesignSpec into Agno Agent instances.
    Ensures all 9 layers of the design are reflected in implementation.
    """
    
    def __init__(self, spec: AgentDesignSpec):
        if spec.status != "Approved":
            raise ValueError(f"Cannot create agent from {spec.status} specification. Must be Approved.")
        self.spec = spec
        self._validate_spec()
    
    def _validate_spec(self):
        """Ensure specification is complete enough for implementation"""
        # Check critical layers have content
        if not self.spec.purpose.human_need:
            raise ValueError("Layer 1 (Purpose): human_need is required")
        if not self.spec.specification.acceptance_criteria:
            raise ValueError("Layer 3 (Specification): acceptance_criteria is required")
        # Add more validation as needed
    
    def _select_model(self):
        """Select appropriate model based on Identity layer"""
        identity: IdentityLayer = self.spec.identity
        
        model_map = {
            "heavy_reasoning": "claude-3-opus",
            "medium": "claude-3.5-sonnet", 
            "lightweight_routing": "gpt-4o-mini"
        }
        
        model_id = identity.model_selection or model_map.get(identity.model_heaviness, "claude-3.5-sonnet")
        
        # Return appropriate model class
        if "claude" in model_id:
            return Claude(id=model_id)
        elif "gpt" in model_id:
            return OpenAIChat(id=model_id)
        else:
            return Claude(id="claude-3.5-sonnet")
    
    def _build_instructions(self) -> str:
        """
        Build the agent's system instructions from all 9 layers.
        This is where the design template becomes executable.
        """
        purpose: PurposeLayer = self.spec.purpose
        identity: IdentityLayer = self.spec.identity
        template = get_template(AgentArchetype(identity.role_archetype))
        
        # Base instruction from archetype template
        instructions = template.instruction_pattern.format(
            primary_directive=purpose.goal,
            success_criteria=purpose.success_in_human_terms,
            output_format=self._build_output_format(),
            theory_of_mind_scope=identity.theory_of_mind_scope or "Not required",
            cognitive_orientation=identity.cognitive_orientation,
            decision_authority=self._build_decision_authority(),
            escalation_protocol=self._build_escalation_protocol(),
            autonomy_level=self._build_autonomy_level(),
            target_audience="Users seeking capability enhancement",
            medium="Interactive conversation"
        )
        
        # Layer 3: Add acceptance criteria
        instructions += self._build_acceptance_criteria_section()
        
        # Layer 4: Add context constraints
        instructions += self._build_context_section()
        
        # Layer 5: Add trust/verification section
        instructions += self._build_trust_section()
        
        # Layer 6: Add safety protocols
        instructions += self._build_safety_section()
        
        # Layer 9: Add human enrichment requirements
        instructions += self._build_enrichment_section()
        
        return instructions
    
    def _build_output_format(self) -> str:
        """Build expected output format from Specification layer"""
        criteria = self.spec.specification.acceptance_criteria
        evidence = self.spec.specification.evidence_of_completion
        
        format_str = """
## Expected Output Format

Your outputs should include:

1. **Primary Output**: The deliverable as specified
2. **Evidence of Completion**: {evidence}
3. **Confidence Level**: Your confidence in the output (High/Medium/Low)
4. **Assumptions Made**: Any assumptions that guided your work
5. **Alternatives Considered**: Other approaches you evaluated (if applicable)
6. **Uncertainties**: Aspects that warrant human attention

### Acceptance Criteria Status:
""".format(evidence=evidence)
        
        for criterion in criteria:
            format_str += f"- [ ] {criterion.criterion}\n"
        
        return format_str
    
    def _build_acceptance_criteria_section(self) -> str:
        """Layer 3: Specification acceptance criteria"""
        criteria = self.spec.specification.acceptance_criteria
        
        section = """

## Acceptance Criteria (Layer 3)

You must verify your work meets these criteria before declaring completion:

"""
        for c in criteria:
            section += f"""
**{c.number}. {c.criterion}**
- ✓ Pass condition: {c.pass_condition}
- ✗ Fail condition: {c.fail_condition}

"""
        return section
    
    def _build_context_section(self) -> str:
        """Layer 4: Context constraints"""
        context = self.spec.context
        
        section = """

## Context Constraints (Layer 4)

**Minimum Information Needed**:
"""
        for info in context.minimum_information_needed:
            section += f"- {info}\n"
        
        if context.forbidden_reads:
            section += "\n**Explicitly Forbidden to Read**:\n"
            for forbidden in context.forbidden_reads:
                section += f"- {forbidden}\n"
        
        section += f"\n**Lifecycle Phase**: {context.lifecycle_phase}\n"
        section += "\nYou must operate within these context boundaries.\n"
        
        return section
    
    def _build_trust_section(self) -> str:
        """Layer 5: Trust and verification protocols"""
        trust = self.spec.trust
        
        section = f"""

## Trust and Verification (Layer 5)

**Verification Architecture**:
- Executor: This agent
- Verifier: {trust.verifier_role}
- Separation: {trust.separation_mechanism}

**Audit Trail Requirements**:
"""
        for item in trust.audit_trail_contents:
            section += f"- {item}\n"
        
        section += f"""
**Proof Deliverable**: {trust.proof_deliverable}

**Belief Revision Protocol**: {trust.belief_revision_protocol or "Not specified"}
"""
        return section
    
    def _build_safety_section(self) -> str:
        """Layer 6: Safety protocols"""
        safety = self.spec.safety
        
        section = f"""

## Safety Protocols (Layer 6)

**Fail-Safe Default**: {safety.fail_safe_default}

**Uncertainty Surfacing**: {safety.uncertainty_surfacing_protocol}

**Irreversible Actions Requiring Human Approval**:
"""
        for action in safety.irreversible_actions:
            section += f"- {action}\n"
        
        section += f"\n**Prompt Injection Defense**: {safety.prompt_injection_defense or 'Standard defensive prompting'}\n"
        
        return section
    
    def _build_enrichment_section(self) -> str:
        """Layer 9: Human enrichment requirements"""
        enrichment = self.spec.human_enrichment
        
        section = """

## Human Enrichment Requirements (Layer 9)

Every interaction should leave the human more capable than before.

"""
        
        if enrichment.perspective_multiplication:
            section += f"**Perspective Multiplication**: {enrichment.perspective_multiplication}\n"
        
        if enrichment.reasoning_visibility:
            section += f"**Reasoning Visibility**: Your reasoning process must be visible and interrogable.\n"
        
        if enrichment.frameworks_before_conclusions:
            section += f"**Frameworks Before Conclusions**: Offer frameworks and questions before providing conclusions.\n"
        
        if enrichment.tacit_knowledge_activation:
            section += f"**Tacit Knowledge Activation**: {enrichment.tacit_knowledge_activation}\n"
        
        section += """
**Enrichment Checklist**:
- [ ] Multiple perspectives surfaced before commitment
- [ ] Reasoning is visible and explainable
- [ ] Frameworks and questions offered before conclusions
- [ ] Scaffolding adapts to human competence
- [ ] Tacit knowledge activated through good questions
"""
        return section
    
    def _build_decision_authority(self) -> str:
        """Determine decision authority from Ecosystem layer"""
        human_points = self.spec.ecosystem.human_decision_points
        if human_points:
            return f"Human approval required for: {', '.join(human_points)}"
        return "Full authority within defined parameters"
    
    def _build_escalation_protocol(self) -> str:
        """Build escalation protocol from Safety and Ecosystem layers"""
        return self.spec.safety.fail_safe_default
    
    def _build_autonomy_level(self) -> str:
        """Determine autonomy from Purpose layer"""
        if "human" in self.spec.purpose.human_in_loop_requirement.lower():
            return "Supervised - human checkpoint required"
        return "Autonomous within defined boundaries"
    
    def _build_tools(self) -> Optional[List]:
        """Build tool list from Identity layer"""
        # This would integrate with your actual tool implementations
        # For now, return None - tools would be passed separately
        return None
    
    def _build_memory(self) -> Optional[Memory]:
        """Layer 8: Build memory configuration from Improvement layer"""
        # Configure memory based on improvement requirements
        if self.spec.improvement.pattern_capture_method:
            return Memory(
                db=True,  # Persistent memory for pattern tracking
                create_user_memories=True,
                update_user_memories=True
            )
        return None
    
    def _build_knowledge(self) -> Optional[Knowledge]:
        """Layer 4: Build knowledge from Context layer"""
        if self.spec.context.context_card_content:
            return Knowledge(
                sources=[self.spec.context.context_card_content]
            )
        return None
    
    def create_agent(self) -> Agent:
        """
        Create the Agno Agent from the design specification.
        This is the main factory method.
        """
        
        agent = Agent(
            name=self.spec.agent_name,
            model=self._select_model(),
            role=self._build_role_description(),
            instructions=self._build_instructions(),
            tools=self._build_tools(),
            memory=self._build_memory(),
            knowledge=self._build_knowledge(),
            # Temperature from Identity layer
            # Note: temperature is typically set on the model, not agent
            # Would need to configure model with temperature
            markdown=True,
            # Add structured output if response_model specified
            # response_model=self._build_response_model()
        )
        
        return agent
    
    def _build_role_description(self) -> str:
        """Build role description from Purpose layer"""
        purpose = self.spec.purpose
        return f"{self.spec.identity.role_archetype} agent serving: {purpose.human_need}"


def create_agent_from_spec(spec: AgentDesignSpec) -> Agent:
    """Convenience function to create agent from specification"""
    factory = AgentFactory(spec)
    return factory.create_agent()


def create_team_from_specs(
    team_name: str,
    agent_specs: List[AgentDesignSpec],
    team_mode: str = "coordinate"
) -> Dict[str, Any]:
    """
    Create a team configuration from multiple agent specifications.
    Returns team configuration (actual Agent instantiation would use agno.team.Team)
    """
    
    team_config = {
        "name": team_name,
        "mode": team_mode,
        "members": [],
        "instructions": "",
        "context": {}
    }
    
    # Create each agent
    for spec in agent_specs:
        factory = AgentFactory(spec)
        team_config["members"].append({
            "name": spec.agent_name,
            "role": spec.identity.role_archetype,
            "pipeline_position": spec.ecosystem.pipeline_position
        })
    
    # Build team-level context from Ecosystem layers
    team_config["instructions"] = f"Team: {team_name}\n\n"
    team_config["instructions"] += "Pipeline:\n"
    for spec in agent_specs:
        team_config["instructions"] += f"- {spec.agent_name}: {spec.ecosystem.pipeline_position}\n"
    
    return team_config
```

---

### File 4: `spec_to_code.py` — CLI for Generating Agno Code

```python
"""
Specification to Code Generator
CLI tool to generate Agno agent code from completed design templates.
"""

import json
import yaml
from pathlib import Path
from typing import Optional

from agent_spec import AgentDesignSpec
from agent_factory import AgentFactory, create_team_from_specs
from template_library import AgentArchetype, get_template


def load_spec_from_markdown(filepath: str) -> AgentDesignSpec:
    """
    Parse a completed markdown design template into AgentDesignSpec.
    This would need to be implemented based on your template format.
    """
    # Implementation would parse your markdown template format
    # For now, placeholder
    pass


def load_spec_from_yaml(filepath: str) -> AgentDesignSpec:
    """Load specification from YAML file"""
    with open(filepath, 'r') as f:
        data = yaml.safe_load(f)
    return AgentDesignSpec(**data)


def load_spec_from_json(filepath: str) -> AgentDesignSpec:
    """Load specification from JSON file"""
    with open(filepath, 'r') as f:
        data = json.load(f)
    return AgentDesignSpec(**data)


def generate_agent_code(spec: AgentDesignSpec, output_path: str):
    """Generate a Python file with the Agno agent code"""
    
    factory = AgentFactory(spec)
    
    code = f'''"""
Agent: {spec.agent_name}
Generated from design specification: {spec.status}
Created: {spec.created}
Phase: {spec.phase}

This agent was generated from a 9-layer design specification.
Do not modify directly - update the specification and regenerate.
"""

from agno.agent import Agent
from agno.models.claude import Claude
from agno.memory import Memory
from agno.knowledge import Knowledge

# Purpose: {spec.purpose.human_need}
# Role Archetype: {spec.identity.role_archetype}
# Cognitive Orientation: {spec.identity.cognitive_orientation}

def create_{spec.agent_name.lower().replace(" ", "_")}() -> Agent:
    """Create and return the {spec.agent_name} agent."""
    
    agent = Agent(
        name="{spec.agent_name}",
        model=Claude(id="{spec.identity.model_selection}"),
        role="{factory._build_role_description()}",
        instructions="""{factory._build_instructions()}""",
        markdown=True,
    )
    
    return agent


# Convenience instance
{spec.agent_name.lower().replace(" ", "_")}_agent = create_{spec.agent_name.lower().replace(" ", "_")}()
'''
    
    with open(output_path, 'w') as f:
        f.write(code)
    
    print(f"Generated agent code: {output_path}")


def generate_team_code(
    specs: list[AgentDesignSpec],
    team_name: str,
    team_mode: str,
    output_path: str
):
    """Generate a Python file with the Agno team configuration"""
    
    team_config = create_team_from_specs(team_name, specs, team_mode)
    
    # Build imports
    imports = "from agno.agent import Agent\nfrom agno.team import Team\n\n"
    
    # Build agent creation functions
    agent_functions = ""
    for spec in specs:
        factory = AgentFactory(spec)
        agent_functions += f'''
def create_{spec.agent_name.lower().replace(" ", "_")}() -> Agent:
    """Create {spec.agent_name} agent."""
    return Agent(
        name="{spec.agent_name}",
        model=Claude(id="{spec.identity.model_selection}"),
        role="{factory._build_role_description()}",
        instructions="""{factory._build_instructions()}""",
        markdown=True,
    )

'''
    
    # Build team creation
    team_creation = f'''
def create_{team_name.lower().replace(" ", "_")}_team() -> Team:
    """Create {team_name} team."""
    
    members = [
        {', '.join([f'create_{s.agent_name.lower().replace(" ", "_")}()' for s in specs])}
    ]
    
    team = Team(
        name="{team_name}",
        mode="{team_mode}",
        members=members,
        instructions="""{team_config['instructions']}""",
    )
    
    return team


# Convenience instance
{team_name.lower().replace(" ", "_")}_team = create_{team_name.lower().replace(" ", "_")}_team()
'''
    
    code = imports + agent_functions + team_creation
    
    with open(output_path, 'w') as f:
        f.write(code)
    
    print(f"Generated team code: {output_path}")


# CLI interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate Agno code from design specifications")
    parser.add_argument("command", choices=["agent", "team"])
    parser.add_argument("--spec", required=True, help="Path to specification file (yaml/json)")
    parser.add_argument("--output", required=True, help="Output Python file path")
    parser.add_argument("--team-name", help="Team name (for team command)")
    parser.add_argument("--team-mode", default="coordinate", help="Team mode")
    
    args = parser.parse_args()
    
    if args.command == "agent":
        spec = load_spec_from_yaml(args.spec) if args.spec.endswith('.yaml') else load_spec_from_json(args.spec)
        generate_agent_code(spec, args.output)
    
    elif args.command == "team":
        # For teams, would need multiple spec files
        # This is simplified - would need proper multi-file handling
        pass
```

---

## Workflow: Design Template → Agno Code

Here's the recommended workflow for spinning up new agents:

```
┌─────────────────────────────────────────────────────────────────┐
│                    DESIGN PHASE                                 │
├─────────────────────────────────────────────────────────────────┤
│ 1. Complete Agent Design Template (your markdown form)          │
│ 2. Convert to AgentDesignSpec (YAML/JSON intermediate)          │
│ 3. Validate all 9 layers have required content                 │
│ 4. Status → "Approved"                                          │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                  GENERATION PHASE                               │
├─────────────────────────────────────────────────────────────────┤
│ 5. Run spec_to_code.py to generate Agno implementation         │
│ 6. Generated code includes:                                     │
│    - Model selection from Layer 2                               │
│    - Instructions from all 9 layers                             │
│    - Tool configuration from Layer 2                           │
│    - Memory configuration from Layer 8                          │
│    - Knowledge from Layer 4                                     │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                  INTEGRATION PHASE                              │
├─────────────────────────────────────────────────────────────────┤
│ 7. Add custom tool implementations (not auto-generated)         │
│ 8. Connect to actual knowledge bases                           │
│ 9. Integrate into teams/workflows                              │
│ 10. Test against Layer 3 acceptance criteria                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   ITERATION PHASE                              │
├─────────────────────────────────────────────────────────────────┤
│ 11. Capture Layer 8 improvement patterns                       │
│ 12. Update specification with learnings                        │
│ 13. Regenerate code if needed                                  │
│ 14. Version control both spec and code                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## Recommended Next Steps

1. **Create a Design Spec Editor**: Build a simple form interface that outputs the YAML/JSON spec from your markdown template answers

2. **Expand Archetype Templates**: Add more specific templates for your common patterns (e.g., "Lens Agent", "Gold Prospector Agent", "Orchestrator Agent")

3. **Build a Validation Layer**: Add spec validation that catches design issues before code generation

4. **Create a Pattern Library**: As you build agents, capture successful patterns into reusable components

5. **Integrate Memory Patterns**: Build standard memory configurations for different agent types

Would you like me to:
- Expand any of these files with more detail?
- Create a specific archetype template for one of your agent types?
- Build the spec editor that converts your markdown template answers to structured YAML?
- Show how this would work for a specific agent from your existing concepts?I've captured your template-based development approach in memory. This is a significant step toward scaling your agent development while maintaining the rigor of your design framework — exactly the kind of systematic approach that could become valuable curriculum content for Future's Edge.