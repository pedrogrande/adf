#!/usr/bin/env python3
"""Run the ADHD research pipeline.

Usage:
    python run_pipeline.py --topic "working memory deficits in ADHD adults"
    python run_pipeline.py --topic "task switching in ADHD" --max-sources 8
"""
import argparse
import asyncio
import os
import sys

# Load .env if python-dotenv is available
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def check_env() -> list[str]:
    """Return list of missing required environment variables."""
    missing = []
    if not os.getenv("EXA_API_KEY"):
        missing.append("EXA_API_KEY")
    return missing


async def main(topic: str, max_sources: int, stage: int | None) -> None:
    if stage == 1:
        from adhd_project.pipeline import run_stage1_only

        print(f"\nRunning Stage 1 (Scout): '{topic}' (max_sources={max_sources})\n")
        result = await run_stage1_only(topic=topic, max_sources=max_sources)
        print(f"\nStage 1 complete: {result['sources_discovered']} sources discovered")
        if result.get("errors"):
            for err in result["errors"]:
                print(f"  - {err}")
        return
    elif stage == 2:
        from adhd_project.pipeline import run_stage2_only

        print(f"\nRunning Stage 2 (Critic + Specialists): '{topic}'\n")
        result = await run_stage2_only(topic=topic)
        print(
            f"\nStage 2 complete: approved={result['sources_approved']} rejected={result['sources_rejected']}"
        )
        if result.get("errors"):
            for err in result["errors"]:
                print(f"  - {err}")
        return
    elif stage == 3:
        from adhd_project.pipeline import run_stage3_only

        print(f"\nRunning Stage 3 (Findings Extraction): '{topic}'\n")
        result = await run_stage3_only(topic=topic)
        print(
            f"\nStage 3 complete: {result.get('findings_extracted', 0)} findings extracted"
        )
        if result.get("errors"):
            for err in result["errors"]:
                print(f"  - {err}")
        return
    else:
        from adhd_project.pipeline import run_pipeline

        print(f"\nRunning pipeline: '{topic}' (max_sources={max_sources})\n")

        try:
            result = await run_pipeline(topic=topic, max_sources=max_sources)
        except Exception as e:
            print(f"Pipeline failed: {e}", file=sys.stderr)
            sys.exit(1)

    print("=" * 60)
    print(f"Topic:             {result.topic}")
    print(f"Runtime:           {result.runtime_seconds:.1f}s")
    print(f"Sources discovered:{result.sources_discovered}")
    print(f"Sources approved:  {result.sources_approved}")
    print(f"Sources rejected:  {result.sources_rejected}")
    print(f"Sources held:      {result.sources_held_for_review}")
    print("=" * 60)

    if result.sources:
        print("\nSources:\n")
        for s in result.sources:
            score = (
                f"credibility={s.credibility_score}"
                if s.credibility_score is not None
                else "no score"
            )
            print(f"  [{s.status:12}] {score} — {s.title}")

    if result.pipeline_errors:
        print(f"\nErrors ({len(result.pipeline_errors)}):")
        for err in result.pipeline_errors:
            print(f"  - {err}")

    if result.exploration_suggestions:
        print(f"\nSuggested follow-up topics:")
        for suggestion in result.exploration_suggestions[:5]:
            print(f"  • {suggestion}")

    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the ADHD research pipeline")
    parser.add_argument("--topic", required=True, help="Research topic to investigate")
    parser.add_argument(
        "--max-sources",
        type=int,
        default=10,
        metavar="N",
        help="Maximum number of sources to discover (default: 10)",
    )
    parser.add_argument(
        "--stage",
        type=int,
        choices=[1, 2, 3],
        default=None,
        metavar="N",
        help="Run only a specific stage (1=Scout, 2=Critic+Specialists, 3=Findings). Omit to run all stages.",
    )
    args = parser.parse_args()

    missing = check_env()
    if missing:
        print(
            f"Error: missing required environment variables: {', '.join(missing)}",
            file=sys.stderr,
        )
        print("Set them in a .env file or export them in your shell.", file=sys.stderr)
        sys.exit(1)

    asyncio.run(main(topic=args.topic, max_sources=args.max_sources, stage=args.stage))
