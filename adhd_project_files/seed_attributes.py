"""
Seed the `attributes` table with all 59 ADHD attributes.

Idempotent — uses UPSERT so safe to re-run.

Usage:
    python adhd_project_files/seed_attributes.py

Requires SurrealDB to be running:
    docker compose up -d surrealdb
"""

import asyncio
import json
import os
import re

from surrealdb import AsyncSurreal

URL = os.getenv("SURREALDB_URL", "ws://localhost:8000")
USER = os.getenv("SURREALDB_USER", "root")
PASS = os.getenv("SURREALDB_PASS", "root")
NS = os.getenv("SURREALDB_NS", "adhd_research")
DB = os.getenv("SURREALDB_DB", "research")

# fmt: off
ATTRIBUTES = [
    # -------------------------------------------------------------------------
    # Burnout & Systemic
    # -------------------------------------------------------------------------
    {"name": "Neurodivergent Burnout",       "category": "burnout_systemic",     "who_affected": "both",          "lif3_relevance_score": 9,  "description": "Distinct from occupational burnout; results from chronic masking and environmental mismatch; requires recovery time measured in months."},
    {"name": "Masking Behaviour",            "category": "burnout_systemic",     "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Consciously hiding symptoms to meet neurotypical expectations; accelerates burnout; 22 lost workdays/year per unmanaged ADHD employee."},
    {"name": "System Collapse Pattern",      "category": "burnout_systemic",     "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Organisational systems built with novelty energy collapse when novelty fades; requires adherence the user structurally lacks."},
    {"name": "Productivity Variability",     "category": "burnout_systemic",     "who_affected": "both",          "lif3_relevance_score": 7,  "description": "Neurodiverse employees can exceed neurotypical peers by up to 140% when well-matched; catastrophically underperform when mismatched."},
    {"name": "Comorbidity Complexity",       "category": "burnout_systemic",     "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "ADHD co-occurs with anxiety, depression, autism spectrum traits, dyslexia; single-profile design must flex."},
    {"name": "Delayed Diagnosis",            "category": "burnout_systemic",     "who_affected": "primary_user",  "lif3_relevance_score": 6,  "description": "Many adults undiagnosed until mid-life; years of internalised failure narrative before reframe as neurodivergence."},
    # -------------------------------------------------------------------------
    # Cognitive Challenge
    # -------------------------------------------------------------------------
    {"name": "Working Memory Deficit",       "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 10, "description": "Ideas, decisions, commitments evaporate unless externalised immediately. Core driver of capture-first design."},
    {"name": "Time Blindness",               "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 10, "description": "No visceral sense of time passing; 20 min and 2 hrs feel identical. Drives Terrain Canvas and temporal anchoring."},
    {"name": "Task Initiation Paralysis",    "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 10, "description": "Starting low-interest tasks feels neurologically impossible regardless of importance. Drives Daily 3 and single next action."},
    {"name": "Object Permanence for Tasks",  "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Out of sight = out of mind. Tasks not visible may as well not exist. Drives active surfacing over passive storage."},
    {"name": "Attention Dysregulation",      "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Selective attention — can hyperfocus on interest but cannot sustain on demand. Drives canvas-per-mode design."},
    {"name": "Shiny Object Gravity",         "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "New stimuli carry dopamine charge making them feel more urgent than existing work. Drives park-and-return mechanic."},
    {"name": "Completion Deficit",           "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Starts prolifically, finishes inconsistently; half-built things accumulate as emotional weight."},
    {"name": "Executive Dysfunction",        "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Broad deficit in planning, prioritising, initiating, sequencing tasks. Underpins most other cognitive challenges."},
    {"name": "Working Memory Under Emotion", "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Emotional states consume working memory capacity; impossible to hold multiple ideas during conflict or stress."},
    {"name": "Chronic Overestimation",       "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Consistently believes more will be done tomorrow than is achievable; genuine optimism + real disappointment cycle."},
    {"name": "Planning Aversion",            "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Structured planning feels like a tax on thinking. Planner, Adherence, Organiser are weakest traits."},
    {"name": "Context Switching Cost",       "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "High cognitive cost to switch between tasks; losing thread when interrupted can derail an entire session."},
    {"name": "Distraction Susceptibility",   "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Environmental noise, notifications, and novel stimuli break focus rapidly and unpredictably."},
    {"name": "Inconsistent Performance",     "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Output quality varies dramatically based on interest, environment, and neurological state — not effort."},
    {"name": "Decision Fatigue Amplification","category": "cognitive_challenge", "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Decisions deplete faster; too many choices create paralysis. Drives opinionated defaults over open optionality."},
    {"name": "Prospective Memory Failure",   "category": "cognitive_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Difficulty remembering to do something at a future time even when the intention is strong."},
    # -------------------------------------------------------------------------
    # Cognitive Strength
    # -------------------------------------------------------------------------
    {"name": "Hyperfocus",                   "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 10, "description": "Deep, sustained concentration on tasks of interest; identified as a top ADHD strength linked to better mental health."},
    {"name": "Divergent Thinking",           "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 10, "description": "Generates non-obvious connections and ideas rapidly; maps to Curiosity, Innovation, Creativity traits."},
    {"name": "Pattern Recognition",          "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Systems thinking and cross-domain pattern recognition at speed; Strategic Awareness as a strength."},
    {"name": "Creativity",                   "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Strongly endorsed ADHD strength; linked to better quality of life when recognised and applied."},
    {"name": "Mission-Driven Resilience",    "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "When meaning is alive, persists through setbacks; Bounceback and Mission as high strengths."},
    {"name": "Intuitive Leaps",              "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Arrives at correct conclusions via non-linear reasoning that is difficult to trace but often right."},
    {"name": "Catalytic Energy",             "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Brilliant at initiating; moves people and ideas from zero to alive; Catalyst as a top strength."},
    {"name": "Risk Tolerance",               "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Correlates with successful entrepreneurship; ADHD traits linked to innovation and crisis response."},
    {"name": "Externalised Thinking",        "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Verbalising and writing clarifies thinking; Narrator and Explainer as strengths; drives workspace-as-thinking-partner."},
    {"name": "Humour and Spontaneity",       "category": "cognitive_strength",   "who_affected": "primary_user",  "lif3_relevance_score": 5,  "description": "Top endorsed strengths in ADHD population; social glue and rapport builder."},
    # -------------------------------------------------------------------------
    # Emotional Challenge
    # -------------------------------------------------------------------------
    {"name": "Rejection Sensitive Dysphoria","category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 10, "description": "Up to 70% of adults with ADHD report intense, disproportionate pain from perceived rejection or criticism. Shame architecture must be eliminated."},
    {"name": "Emotional Dysregulation",      "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Emotions feel more intense and take longer to resolve due to circuit-level differences. Drives tone design throughout."},
    {"name": "Shame Spiral",                 "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 9,  "description": "Incomplete work triggers shame that makes starting again harder. Ready-when-you-are vs overdue language."},
    {"name": "Execution Dread",              "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "The gap between vision (energising) and operational tasks (draining) creates avoidance and guilt."},
    {"name": "Idea Grief",                   "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Recurring loss of ideas that felt important before vanishing; creates background anxiety about unrealised potential."},
    {"name": "Perfectionism Paralysis",      "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "High standards combined with initiation difficulty creates paralysis; nothing is good enough to start."},
    {"name": "Anxiety Comorbidity",          "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "ADHD adults have significantly greater odds of anxiety diagnosis than neurotypical adults."},
    {"name": "Frustration Intolerance",      "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Low threshold for frustration; obstacles can trigger disproportionate emotional responses and abandonment."},
    {"name": "Emotional Stickiness",         "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Rumination — emotional states persist and intrude on unrelated work (hyperfocus on negative feelings)."},
    {"name": "Comparison Paralysis",         "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Seeing others ship while still planning creates acute demoralisation and identity threat."},
    {"name": "Distrust of Own Systems",      "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Has built and abandoned many organisational systems; deep scepticism that any new tool will be different."},
    {"name": "Depression Comorbidity",       "category": "emotional_challenge",  "who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Greater odds of depression diagnosis; often driven by chronic gap between capability and output."},
    # -------------------------------------------------------------------------
    # Impact on Others
    # -------------------------------------------------------------------------
    {"name": "Accountability Dependency",    "category": "impact_on_others",     "who_affected": "both",          "lif3_relevance_score": 9,  "description": "Body doubling and external accountability are high-efficacy ADHD supports; the other person is instrumental."},
    {"name": "Perceived Unreliability",      "category": "impact_on_others",     "who_affected": "people_around", "lif3_relevance_score": 8,  "description": "Forgetting commitments, being late, disorganisation read as disrespect rather than symptoms; damages trust."},
    {"name": "Emotional Reactivity Spillover","category": "impact_on_others",    "who_affected": "people_around", "lif3_relevance_score": 8,  "description": "Emotional dysregulation affects partners, collaborators, and colleagues who absorb unpredictable reactions."},
    {"name": "Professional Trust Erosion",   "category": "impact_on_others",     "who_affected": "people_around", "lif3_relevance_score": 8,  "description": "Missed deadlines and inconsistency in workplace erode credibility and opportunity even when output quality is high."},
    {"name": "Masking Exhaustion",           "category": "impact_on_others",     "who_affected": "both",          "lif3_relevance_score": 8,  "description": "43% of neurodivergent employees experiencing burnout; masking to meet neurotypical expectations accelerates it."},
    {"name": "Communication Interruption",   "category": "impact_on_others",     "who_affected": "people_around", "lif3_relevance_score": 7,  "description": "Interrupting or finishing sentences; difficulty maintaining focus in conversations creates friction."},
    {"name": "Inconsistent Availability",    "category": "impact_on_others",     "who_affected": "people_around", "lif3_relevance_score": 7,  "description": "Available and present during hyperfocus, absent and scattered otherwise; confusing pattern for others."},
    {"name": "Partner Burnout",              "category": "impact_on_others",     "who_affected": "people_around", "lif3_relevance_score": 7,  "description": "Research shows higher conflict, depression, and relationship strain in households with ADHD adults."},
    {"name": "Stigma from Disclosure",       "category": "impact_on_others",     "who_affected": "both",          "lif3_relevance_score": 7,  "description": "93% of managers reported concerns after ADHD disclosure; stigma actively prevents support-seeking."},
    {"name": "Under-Diagnosis Burden Women", "category": "impact_on_others",     "who_affected": "people_around", "lif3_relevance_score": 6,  "description": "Women with ADHD face systemic barriers and under-diagnosis; affects teams and workplaces disproportionately."},
    # -------------------------------------------------------------------------
    # Physical / Environmental
    # -------------------------------------------------------------------------
    {"name": "Energy Dysregulation",         "category": "physical_environmental","who_affected": "primary_user",  "lif3_relevance_score": 8,  "description": "Boom-bust energy cycles; hours of hyperfocus followed by crashes. Drives Focus Reserve design."},
    {"name": "Sensory Sensitivity",          "category": "physical_environmental","who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "Noise, light, texture can be dysregulating; drives offline-first, distraction-free modes and calm UI design."},
    {"name": "Sleep Disruption",             "category": "physical_environmental","who_affected": "primary_user",  "lif3_relevance_score": 7,  "description": "ADHD linked to circadian rhythm disruption; worsens all cognitive symptoms and emotional regulation."},
    {"name": "Hunger Fatigue Blindness",     "category": "physical_environmental","who_affected": "primary_user",  "lif3_relevance_score": 6,  "description": "Biological triggers (hunger, tiredness) worsen emotional dysregulation but go unnoticed during hyperfocus."},
    {"name": "Movement Needs",               "category": "physical_environmental","who_affected": "primary_user",  "lif3_relevance_score": 5,  "description": "Physical movement can regulate attention; some ADHD individuals need to move to think."},
]
# fmt: on


def _slug(name: str) -> str:
    """Convert attribute name to a stable SurrealDB record ID slug."""
    s = name.lower().replace("-", " ")
    s = re.sub(r"[^a-z0-9\s]", "", s)
    s = re.sub(r"\s+", "_", s.strip())
    return s


async def seed() -> None:
    client = AsyncSurreal(url=URL)
    await client.signin({"username": USER, "password": PASS})
    await client.use(namespace=NS, database=DB)

    created = 0
    skipped = 0

    for attr in ATTRIBUTES:
        slug = _slug(attr["name"])
        record_id = f"attributes:`{slug}`"

        # Check if already exists
        existing = await client.query(f"SELECT id FROM {record_id}")
        if existing and existing[0].get("result"):
            skipped += 1
            continue

        data = {
            "name": attr["name"],
            "category": attr["category"],
            "who_affected": attr["who_affected"],
            "lif3_relevance_score": attr["lif3_relevance_score"],
            "description": attr["description"],
            "finding_count": 0,
            "source_count": 0,
            "research_confidence": "insufficient",
        }

        data_json = json.dumps(data)
        await client.query(f"CREATE {record_id} CONTENT {data_json}")
        created += 1

    await client.close()
    print(f"Seeded {created} attributes, skipped {skipped} (already exist).")
    print(f"Total in DB: {created + skipped} / {len(ATTRIBUTES)}")


if __name__ == "__main__":
    asyncio.run(seed())
