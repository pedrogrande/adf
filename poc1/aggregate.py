#!/usr/bin/env python3
"""
PoC 1 — Results Aggregator
===========================

Reads all scored poc1/results/*.json files and prints a summary table
with per-problem scores and aggregate statistics that test the PoC hypothesis.

Usage (from repo root):

  # Full summary table
  .venv/bin/python poc1/aggregate.py

  # Filter by complexity
  .venv/bin/python poc1/aggregate.py --complexity high

  # Emit JSON for programmatic use
  .venv/bin/python poc1/aggregate.py --json

Hypothesis thresholds (from evaluation framework):
  - Output quality: synthesis wins ≥ 7/12 problems
  - Caste diversity: average pairwise overlap < 30%
"""

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_REPO_ROOT))

_RESULTS_DIR = Path(__file__).parent / "results"
_COMPLEXITIES = ("high", "medium", "low")

# Hypothesis thresholds
_H1_WINS_NEEDED = 7
_H1_TOTAL_NEEDED = 12
_H2_OVERLAP_TARGET = 30.0


def _has_evaluation(r: dict) -> bool:
    """True only for runs that went through the full evaluation pipeline."""
    dims = r.get("scores", {}).get("blind", {}).get("dimensions", {})
    return bool(dims)


def _load_results(complexity: str | None = None) -> list[dict]:
    seen_problems: set[str] = set()
    results = []
    # Iterate newest-first (largest run_id_short suffix sorts last alphabetically)
    # so when a problem has been run multiple times we keep the latest scored run.
    for path in sorted(_RESULTS_DIR.glob("*.json"), reverse=True):
        try:
            r = json.loads(path.read_text())
        except Exception:
            continue
        if not _has_evaluation(r):
            continue
        if complexity and r.get("complexity") != complexity:
            continue
        pid = r.get("problem_id", "?")
        if pid in seen_problems:
            continue  # skip older duplicate runs for the same problem
        seen_problems.add(pid)
        results.append(r)
    # Re-sort by problem_id ascending for display
    results.sort(key=lambda x: x.get("problem_id", ""))
    return results


# ── Accessors ─────────────────────────────────────────────────────────────────


def _winner(r: dict) -> str:
    return r.get("scores", {}).get("blind", {}).get("winner") or "unknown"


def _composite(r: dict, arm: str) -> float | None:
    return r.get("scores", {}).get("blind", {}).get("weighted_composite", {}).get(arm)


def _overlap(r: dict) -> float | None:
    return r.get("scores", {}).get("diagnostic", {}).get("pairwise_overlap_pct")


def _fidelity(r: dict) -> float | None:
    return r.get("scores", {}).get("diagnostic", {}).get("avg_fidelity_score")


def _mod_rate(r: dict) -> float | None:
    return r.get("scores", {}).get("diagnostic", {}).get("pass2_modification_rate_pct")


def _panel_verdict(r: dict) -> str:
    return r.get("scores", {}).get("diagnostic", {}).get("panel_verdict") or "?"


def _fmt(val: float | None, spec: str = ".1f", na: str = "—") -> str:
    return format(val, spec) if val is not None else na


# ── Table ─────────────────────────────────────────────────────────────────────


def print_table(results: list[dict]) -> None:
    if not results:
        print("No scored results found in poc1/results/.")
        print("Run a problem first:  .venv/bin/python poc1/run.py --id p01")
        return

    COL = (
        f"{'ID':<6} {'CX':<7} {'WINNER':<12} {'CTRL':>6} {'SYN':>6} "
        f"{'MARGIN':<11} {'CONF':<7} {'OVERLAP%':>9} {'FIDELITY':>9} "
        f"{'MOD%':>5} {'PANEL':<9}"
    )
    SEP = "─" * len(COL)
    print(COL)
    print(SEP)

    for r in results:
        pid = r.get("problem_id", "?")
        cx = (r.get("complexity") or "?")[:6]
        w = _winner(r)
        ctrl = _composite(r, "control")
        syn = _composite(r, "synthesis")

        # Flag winner with asterisk
        ctrl_s = _fmt(ctrl)
        syn_s = _fmt(syn)
        if w == "control":
            ctrl_s = f"*{ctrl_s}*"
        elif w == "synthesis":
            syn_s = f"*{syn_s}*"

        margin = (r.get("scores", {}).get("blind", {}).get("margin") or "—")[:10]
        conf = (r.get("scores", {}).get("blind", {}).get("confidence") or "—")[:6]

        print(
            f"{pid:<6} {cx:<7} {w:<12} {ctrl_s:>7} {syn_s:>7} "
            f"{margin:<11} {conf:<7} {_fmt(_overlap(r), '.1f'):>9} "
            f"{_fmt(_fidelity(r), '.2f'):>9} {_fmt(_mod_rate(r), '.0f'):>5} "
            f"{_panel_verdict(r)[:9]:<9}"
        )

    print(SEP)
    _print_summary(results)


def _print_summary(results: list[dict]) -> None:
    n = len(results)
    wins: dict[str, int] = {}
    for r in results:
        w = _winner(r)
        wins[w] = wins.get(w, 0) + 1

    overlaps = [x for x in (_overlap(r) for r in results) if x is not None]
    fids = [x for x in (_fidelity(r) for r in results) if x is not None]
    mods = [x for x in (_mod_rate(r) for r in results) if x is not None]
    attrs = [
        x
        for x in (
            r.get("scores", {}).get("diagnostic", {}).get("attribution_density_pct")
            for r in results
        )
        if x is not None
    ]

    print(f"\nSUMMARY  ({n} result(s))")
    print(
        f"  Wins:  synthesis={wins.get('synthesis', 0)}"
        f"  control={wins.get('control', 0)}"
        f"  tie={wins.get('tie', 0)}"
        f"  unknown={wins.get('unknown', 0)}"
    )

    if overlaps:
        avg_olap = sum(overlaps) / len(overlaps)
        print(
            f"  Avg pairwise overlap:     {avg_olap:.1f}%  (target <{_H2_OVERLAP_TARGET:.0f}%)"
        )
    if fids:
        print(
            f"  Avg caste fidelity:       {sum(fids)/len(fids):.2f} / 3.0  (PASS=3, PARTIAL=2, FAIL=1)"
        )
    if mods:
        print(f"  Avg pass-2 mod rate:      {sum(mods)/len(mods):.0f}%  (target >50%)")
    if attrs:
        print(
            f"  Avg attribution density:  {sum(attrs)/len(attrs):.0f}%  (target >70%)"
        )

    print("\n  By complexity:")
    for cx in _COMPLEXITIES:
        subset = [r for r in results if r.get("complexity") == cx]
        if not subset:
            continue
        cx_wins = sum(1 for r in subset if _winner(r) == "synthesis")
        avg_cx_syn = [_composite(r, "synthesis") for r in subset]
        avg_cx_ctrl = [_composite(r, "control") for r in subset]
        avg_syn_s = _fmt(
            sum(x for x in avg_cx_syn if x) / max(sum(1 for x in avg_cx_syn if x), 1)
        )
        avg_ctrl_s = _fmt(
            sum(x for x in avg_cx_ctrl if x) / max(sum(1 for x in avg_cx_ctrl if x), 1)
        )
        print(
            f"    {cx:<7}:  synthesis wins {cx_wins}/{len(subset)}"
            f"  avg composite ctrl={avg_ctrl_s} syn={avg_syn_s}"
        )

    # Hypothesis check
    avg_olap_all = sum(overlaps) / len(overlaps) if overlaps else None
    syn_wins = wins.get("synthesis", 0)
    h1 = syn_wins >= _H1_WINS_NEEDED if n >= _H1_TOTAL_NEEDED else None
    h2 = avg_olap_all < _H2_OVERLAP_TARGET if avg_olap_all is not None else None

    def _tick(cond: bool | None) -> str:
        if cond is None:
            return "⧖ incomplete"
        return "✓ PASS" if cond else "✗ FAIL"

    print(
        f"\n  Hypothesis thresholds:"
        f"\n    Output quality (synthesis ≥{_H1_WINS_NEEDED}/{_H1_TOTAL_NEEDED}):  "
        f"{_tick(h1)}  [{syn_wins}/{n}]"
        f"\n    Caste diversity (overlap <{_H2_OVERLAP_TARGET:.0f}%):     "
        f"{_tick(h2)}  [{_fmt(avg_olap_all, '.1f')}%]"
    )


# ── JSON output ───────────────────────────────────────────────────────────────


def emit_json(results: list[dict]) -> None:
    wins: dict[str, int] = {}
    for r in results:
        w = _winner(r)
        wins[w] = wins.get(w, 0) + 1

    overlaps = [x for x in (_overlap(r) for r in results) if x is not None]

    by_cx = {}
    for cx in _COMPLEXITIES:
        subset = [r for r in results if r.get("complexity") == cx]
        by_cx[cx] = {
            "n": len(subset),
            "synthesis_wins": sum(1 for r in subset if _winner(r) == "synthesis"),
        }

    summary = {
        "n": len(results),
        "wins": {w: wins.get(w, 0) for w in ("synthesis", "control", "tie", "unknown")},
        "avg_pairwise_overlap_pct": (
            round(sum(overlaps) / len(overlaps), 1) if overlaps else None
        ),
        "by_complexity": by_cx,
        "results": [
            {
                "problem_id": r.get("problem_id"),
                "complexity": r.get("complexity"),
                "winner": _winner(r),
                "composite_control": _composite(r, "control"),
                "composite_synthesis": _composite(r, "synthesis"),
                "margin": r.get("scores", {}).get("blind", {}).get("margin"),
                "confidence": r.get("scores", {}).get("blind", {}).get("confidence"),
                "pairwise_overlap_pct": _overlap(r),
                "avg_fidelity_score": _fidelity(r),
                "pass2_modification_rate_pct": _mod_rate(r),
                "panel_verdict": _panel_verdict(r),
            }
            for r in results
        ],
    }
    print(json.dumps(summary, indent=2))


# ── Entry point ───────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(description="PoC 1 — Results Aggregator")
    parser.add_argument(
        "--complexity",
        choices=list(_COMPLEXITIES),
        help="Filter by complexity level",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit aggregated JSON instead of the text table",
    )
    args = parser.parse_args()

    results = _load_results(complexity=args.complexity)

    if args.as_json:
        emit_json(results)
    else:
        print_table(results)


if __name__ == "__main__":
    main()
