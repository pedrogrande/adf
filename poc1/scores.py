"""
PoC 1 — Score extraction
=========================

Parses structured scores out of the blind_evaluator and diagnostician
markdown outputs and returns a `scores` dict ready to embed in the result JSON.

All regexes are tuned to the exact output formats the agents produce —
tested against p01_9ec32423 as the reference run.
"""

import re

# Maps lowercase display label → canonical key
_DIM_MAP = {
    "completeness": "completeness",
    "depth of reasoning": "depth_of_reasoning",
    "groundedness": "groundedness",
    "internal consistency": "internal_consistency",
    "actionability": "actionability",
    "specificity": "specificity",
    "proportionality": "proportionality",
    "problem reframing": "problem_reframing",
    "non-obvious insight rate": "non_obvious_insight",
    "constraint identification": "constraint_identification",
}

# Framework composite weights (sum to 1.0).
# The five caste-specific metrics (fidelity, complementarity, attribution)
# are assessed separately in the diagnostic layer.
WEIGHTS: dict[str, float] = {
    "completeness": 0.15,
    "depth_of_reasoning": 0.15,
    "actionability": 0.15,
    "non_obvious_insight": 0.20,
    "problem_reframing": 0.10,
    "groundedness": 0.05,
    "internal_consistency": 0.05,
    "specificity": 0.05,
    "proportionality": 0.05,
    "constraint_identification": 0.05,
}


def parse_blind_scores(text: str, arm_assignment: dict) -> dict:
    """
    Extract dimension scores, weighted composite, winner and margin from
    the blind evaluator's markdown output.

    arm_assignment: {"A": "control"|"synthesis", "B": "control"|"synthesis"}
    """
    dimensions: dict[str, dict] = {}

    # Table rows:  | Dimension label | score_A | score_B |
    # Handles optional **bold** wrapping and /50 suffixes on TOTAL row (skipped).
    row_re = re.compile(
        r"^\|\s*\*{0,2}([^|*\d][^|]*?)\*{0,2}\s*"
        r"\|\s*\*{0,2}(\d+)(?:/\d+)?\*{0,2}\s*"
        r"\|\s*\*{0,2}(\d+)(?:/\d+)?\*{0,2}\s*\|",
        re.MULTILINE,
    )
    for m in row_re.finditer(text):
        raw = m.group(1).strip().lower()
        if raw in ("dimension", "total"):
            continue
        key = _DIM_MAP.get(raw)
        if key:
            dimensions[key] = {"A": int(m.group(2)), "B": int(m.group(3))}

    # Weighted composite — map A/B slots to their actual arm names
    a_arm = arm_assignment.get("A", "A")
    b_arm = arm_assignment.get("B", "B")

    def _weighted(slot: str) -> float | None:
        if not dimensions:
            return None
        total_w, total_s = 0.0, 0.0
        for dim, w in WEIGHTS.items():
            if dim in dimensions:
                total_s += dimensions[dim][slot] * w
                total_w += w
        return round(total_s / total_w, 2) if total_w else None

    composite = {a_arm: _weighted("A"), b_arm: _weighted("B")}

    # Winner — from Verdict section.
    # e.g. "**Output B is higher quality overall** by a **moderate** margin."
    winner_match = re.search(
        r"[Oo]utput\s+([AB])\s+is\s+higher\s+quality\s+overall", text
    )
    margin_match = re.search(
        r"\b(marginal|moderate|substantial)\b", text, re.IGNORECASE
    )

    if winner_match:
        slot = winner_match.group(1).upper()
        winner_arm = arm_assignment.get(slot, slot)
    elif composite[a_arm] is not None and composite[b_arm] is not None:
        ca, cb = composite[a_arm], composite[b_arm]
        winner_arm = a_arm if ca > cb else (b_arm if cb > ca else "tie")
    else:
        winner_arm = None

    # Explicit tie language overrides
    if re.search(r"\btie\b|\bequal\b|\bneither.*better\b", text, re.IGNORECASE):
        winner_arm = "tie"

    # Confidence — **HIGH** / **MEDIUM** / **LOW**
    conf_match = re.search(r"\*\*(HIGH|MEDIUM|LOW)\*\*", text)
    if not conf_match:
        conf_match = re.search(r"\b(HIGH|MEDIUM|LOW)\b", text)
    confidence = conf_match.group(1).upper() if conf_match else None

    return {
        "dimensions": dimensions,
        "weighted_composite": composite,
        "winner": winner_arm,
        "margin": margin_match.group(1).lower() if margin_match else None,
        "confidence": confidence,
    }


def parse_diagnostic_scores(text: str) -> dict:
    """
    Extract caste fidelity, complementarity, cross-pollination, and synthesis
    attribution from the diagnostician's markdown output.
    """
    # Fidelity table: | Critical | **PASS** | ... |
    fidelity: dict[str, str] = {}
    fid_re = re.compile(
        r"^\|\s*(Critical|Creative|Factual|Empathic|Procedural)\s*"
        r"\|\s*\*{0,2}(PASS|PARTIAL|FAIL)\*{0,2}\s*\|",
        re.IGNORECASE | re.MULTILINE,
    )
    for m in fid_re.finditer(text):
        fidelity[m.group(1).lower()] = m.group(2).upper()

    # Average pairwise overlap: **Average Pairwise Overlap**: **18.5%**
    overlap_match = re.search(
        r"[Aa]verage\s+[Pp]airwise\s+[Oo]verlap[^:]*:\s*\*{0,2}(\d+(?:\.\d+)?)\s*%",
        text,
    )
    avg_overlap = float(overlap_match.group(1)) if overlap_match else None

    # Cross-pollination table: | Critical | **Modified** | ... |
    cross_poll: dict[str, str] = {}
    cp_re = re.compile(
        r"^\|\s*(Critical|Creative|Factual|Empathic|Procedural)\s*"
        r"\|\s*\*{0,2}(Modified|Extended|Identical)\*{0,2}\s*\|",
        re.IGNORECASE | re.MULTILINE,
    )
    for m in cp_re.finditer(text):
        cross_poll[m.group(1).lower()] = m.group(2).capitalize()

    mod_count = sum(1 for v in cross_poll.values() if v == "Modified")
    mod_rate = round(mod_count / len(cross_poll) * 100) if cross_poll else None

    # Synthesis attribution density: **Estimated attribution: 85%**
    attr_match = re.search(
        r"[Ee]stimated\s+attribution[:\s]+\*{0,2}(\d+(?:\.\d+)?)\s*%",
        text,
    )
    attribution_density_pct = float(attr_match.group(1)) if attr_match else None

    # Panel verdict.
    # Format 1: **YES - Panel behaved as designed**
    # Format 2: Panel behaved as designed? YES / PARTIALLY / NO
    pv_match = re.search(
        r"\*{0,2}(YES|PARTIALLY|NO)\b[^*\n]*(?:panel|designed)",
        text,
        re.IGNORECASE,
    )
    if not pv_match:
        pv_match = re.search(
            r"[Pp]anel\s+behav[a-z]+\s+as\s+designed[^:\n]*[:\s]+\*{0,2}(YES|PARTIALLY|NO)",
            text,
        )
    panel_verdict = pv_match.group(1).upper() if pv_match else None

    # Avg fidelity: PASS=3, PARTIAL=2, FAIL=1
    score_map = {"PASS": 3, "PARTIAL": 2, "FAIL": 1}
    fid_scores = [score_map[v] for v in fidelity.values() if v in score_map]
    avg_fidelity = round(sum(fid_scores) / len(fid_scores), 2) if fid_scores else None

    return {
        "caste_fidelity": fidelity,
        "avg_fidelity_score": avg_fidelity,
        "pairwise_overlap_pct": avg_overlap,
        "cross_pollination": cross_poll,
        "pass2_modification_rate_pct": mod_rate,
        "attribution_density_pct": attribution_density_pct,
        "panel_verdict": panel_verdict,
    }


def extract_scores(result: dict) -> dict:
    """
    Given the full result dict from a workflow run, return a `scores` sub-dict
    ready to be merged into the result JSON before saving.
    """
    arm = result.get("arm_assignment", {"A": "A", "B": "B"})
    return {
        "blind": parse_blind_scores(result.get("blind_evaluation", ""), arm),
        "diagnostic": parse_diagnostic_scores(result.get("diagnostic", "")),
    }
