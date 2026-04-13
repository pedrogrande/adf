#!/usr/bin/env python3
"""
PoC 1 — Caste Panel Runner
===========================

Usage (from the repo root):

  # Run all 12 problems
  .venv/bin/python poc1/run.py

  # Run a single problem by ID
  .venv/bin/python poc1/run.py --id p01

  # Run all high-complexity problems
  .venv/bin/python poc1/run.py --complexity high

  # Dry run — print problems that would be run without calling the API
  .venv/bin/python poc1/run.py --dry-run

  # Drop and recreate the TypeDB database before running (use after schema changes)
  .venv/bin/python poc1/run.py --reset-db
  .venv/bin/python poc1/run.py --id p01 --reset-db

Results are written to poc1/results/<problem_id>_<run_id_short>.json
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure the repo root is on sys.path when run directly
_REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_REPO_ROOT))
sys.path.insert(0, str(Path(__file__).parent))  # make poc1/ modules importable

# Load .env from the repo root before importing anything that needs API keys
from dotenv import load_dotenv  # noqa: E402

load_dotenv(_REPO_ROOT / ".env")

from agents.caste_panel import caste_panel_workflow  # noqa: E402
from scores import extract_scores  # noqa: E402
from tools.typedb_tools import _get_driver  # noqa: E402

_POC1_DB = "poc1_outputs"

_PROBLEMS_FILE = Path(__file__).parent / "problems.json"
_RESULTS_DIR = Path(__file__).parent / "results"


def _load_problems() -> list[dict]:
    return json.loads(_PROBLEMS_FILE.read_text())


def _filter_problems(
    problems: list[dict],
    ids: list[str] | None,
    complexity: str | None,
) -> list[dict]:
    if ids:
        problems = [p for p in problems if p["id"] in ids]
    if complexity:
        problems = [p for p in problems if p["complexity"] == complexity]
    return problems


async def _run_problem(problem: dict) -> dict:
    result_raw = await caste_panel_workflow.arun(
        {"problem_id": problem["id"], "problem_text": problem["problem"]}
    )
    # arun returns a WorkflowRunOutput; .content is the string we returned
    content = result_raw.content if hasattr(result_raw, "content") else str(result_raw)
    try:
        result = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        result = {"raw": content}

    result["complexity"] = problem["complexity"]
    return result


def _save_result(result: dict) -> Path:
    _RESULTS_DIR.mkdir(exist_ok=True)
    result["scores"] = extract_scores(result)
    run_id_short = result.get("run_id", "unknown")[:8]
    problem_id = result.get("problem_id", "unknown")
    filename = f"{problem_id}_{run_id_short}.json"
    out_path = _RESULTS_DIR / filename
    out_path.write_text(json.dumps(result, indent=2))
    return out_path


async def main(args: argparse.Namespace) -> None:
    if args.reset_db:
        print(f"Resetting TypeDB database '{_POC1_DB}'...")
        try:
            with _get_driver() as driver:
                if driver.databases.contains(_POC1_DB):
                    driver.databases.get(_POC1_DB).delete()
                    print(f"  Dropped '{_POC1_DB}'.")
                else:
                    print(f"  '{_POC1_DB}' did not exist, nothing to drop.")
        except Exception as e:
            print(f"  ERROR dropping database: {e}")
            return
        print()

    problems = _load_problems()
    problems = _filter_problems(
        problems,
        ids=args.id if args.id else None,
        complexity=args.complexity,
    )

    if not problems:
        print("No problems match the given filters.")
        return

    print(f"Running {len(problems)} problem(s)...\n")

    if args.dry_run:
        for p in problems:
            print(f"  [{p['id']}] ({p['complexity']}) {p['problem']}")
        print("\n(dry run — no API calls made)")
        return

    start_all = datetime.now(timezone.utc)
    saved_paths = []

    for problem in problems:
        print(f"{'─' * 60}")
        print(f"[{problem['id']}] ({problem['complexity']}) {problem['problem']}\n")
        try:
            result = await _run_problem(problem)
            out_path = _save_result(result)
            saved_paths.append(out_path)
            synthesis_preview = (result.get("synthesis") or "")[:300]
            blind_eval_preview = (result.get("blind_evaluation") or "")[:300]
            arm = result.get("arm_assignment", {})
            print(f"\n  Synthesis preview:\n  {synthesis_preview}...\n")
            print(
                f"  Blind eval (A={arm.get('A','?')}, B={arm.get('B','?')}):\n"
                f"  {blind_eval_preview}...\n"
            )
            print(f"  Saved → {out_path.relative_to(_REPO_ROOT)}")
        except Exception as e:
            print(f"  ERROR on {problem['id']}: {e}")

    elapsed = (datetime.now(timezone.utc) - start_all).total_seconds()
    print(f"\n{'═' * 60}")
    print(f"Done. {len(saved_paths)}/{len(problems)} completed in {elapsed:.1f}s")
    print(f"Results in: poc1/results/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PoC 1 — Caste Panel Runner")
    parser.add_argument(
        "--id",
        nargs="+",
        metavar="ID",
        help="Run specific problem ID(s), e.g. --id p01 p03",
    )
    parser.add_argument(
        "--complexity",
        choices=["high", "medium", "low"],
        help="Run all problems of this complexity level",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print problems that would run without calling the API",
    )

    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Drop and recreate the TypeDB database before running",
    )

    asyncio.run(main(parser.parse_args()))
