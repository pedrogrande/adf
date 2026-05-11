"""
Convert exported Agno session JSON files to readable Markdown.

Extracts only the essential conversation data:
  - User prompt (run > input > input_content)
  - Agent response (run > content)
  - Metadata: agent_name, created_at, session_id, run_id

Usage:
    python sessions_to_markdown.py                  # convert all JSON files
    python sessions_to_markdown.py --file X.json     # convert one file
    python sessions_to_markdown.py --dry-run          # preview without writing
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

INPUT_DIR = "exported_agno_sessions"
OUTPUT_DIR = "exported_agno_sessions/markdown_sessions"


def ts_to_iso(ts) -> str:
    """Convert Unix timestamp or ISO string to ISO 8601 string."""
    if ts is None:
        return "N/A"
    if isinstance(ts, str):
        return ts  # Already an ISO string from export_all_sessions.py
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def extract_run_data(run: Dict[str, Any]) -> Dict[str, Any]:
    """Extract the essential fields from a single run."""
    # User prompt
    inp = run.get("input", {})
    user_prompt = ""
    if isinstance(inp, dict):
        ic = inp.get("input_content", "")
        if isinstance(ic, list):
            # Multi-message input — extract just the user text
            parts = []
            for msg in ic:
                if isinstance(msg, dict):
                    role = msg.get("role", "")
                    content = msg.get("content", "")
                    if role == "user" and content:
                        parts.append(str(content))
            user_prompt = (
                "\n\n".join(parts) if parts else json.dumps(ic, default=str)[:500]
            )
        elif isinstance(ic, (dict, list)):
            user_prompt = json.dumps(ic, default=str)[:500]
        elif ic:
            user_prompt = str(ic)

    return {
        "run_id": run.get("run_id", "unknown"),
        "session_id": run.get("session_id", "unknown"),
        "agent_name": run.get("agent_name", run.get("agent_id", "unknown")),
        "created_at": run.get("created_at"),
        "status": run.get("status", "UNKNOWN"),
        "model": run.get("model", "unknown"),
        "user_prompt": user_prompt,
        "agent_response": _to_str(run.get("content", "") or ""),
    }


def _to_str(val: Any) -> str:
    """Convert a value to string, handling dicts and lists."""
    if isinstance(val, str):
        return val
    if isinstance(val, (dict, list)):
        return json.dumps(val, default=str, indent=2)
    return str(val)


def session_to_markdown(session: Dict[str, Any]) -> str:
    """Convert a session dict to a clean Markdown conversation transcript."""
    sid = session.get("session_id", "unknown")
    session_type = session.get("session_type", "unknown")
    agent_id = session.get("agent_id") or "unknown"
    agent_name = agent_id
    agent_data = session.get("agent_data")
    if agent_data and isinstance(agent_data, dict):
        agent_name = agent_data.get("name", agent_id)
    user_id = session.get("user_id") or "N/A"
    created_at = ts_to_iso(session.get("created_at"))
    updated_at = ts_to_iso(session.get("updated_at"))

    runs = session.get("runs") or []
    completed_runs = [r for r in runs if r.get("status") == "COMPLETED"]

    md = []
    md.append(f"# {agent_name}")
    md.append("")
    md.append(f"| Field | Value |")
    md.append(f"|-------|-------|")
    md.append(f"| **Session** | `{sid[:8]}...` |")
    md.append(f"| **Type** | {session_type} |")
    md.append(f"| **Agent** | {agent_name} |")
    md.append(f"| **User** | {user_id} |")
    md.append(f"| **Created** | {created_at[:19]} |")
    md.append(f"| **Runs** | {len(completed_runs)} completed / {len(runs)} total |")
    md.append("")

    for i, run in enumerate(runs):
        data = extract_run_data(run)
        status = data["status"]

        # Skip empty/error runs unless they have content
        if status == "ERROR" and not data["agent_response"]:
            md.append(f"## Run {i + 1} — {data['agent_name']} ⚠️ {status}")
            md.append("")
            md.append(f"*No response (run errored).*")
            md.append("")
            md.append("---")
            md.append("")
            continue

        # Run heading
        status_icon = "✓" if status == "COMPLETED" else "⚠️"
        md.append(f"## Run {i + 1} — {data['agent_name']} {status_icon} {status}")
        md.append("")

        # Timestamp
        if data["created_at"]:
            md.append(
                f"*{ts_to_iso(data['created_at'])[:19]}* · `{data['model']}` · `{data['run_id'][:8]}...`"
            )
            md.append("")

        # User prompt
        if data["user_prompt"]:
            md.append("### Prompt")
            md.append("")
            md.append(data["user_prompt"])
            md.append("")

        # Agent response
        if data["agent_response"]:
            md.append("### Response")
            md.append("")
            md.append(data["agent_response"])
            md.append("")

        md.append("---")
        md.append("")

    return "\n".join(md)


def convert_file(json_path: str, output_dir: str) -> str:
    """Convert a single JSON file to Markdown. Returns output path."""
    with open(json_path, "r") as f:
        session = json.load(f)

    md_content = session_to_markdown(session)

    basename = Path(json_path).stem
    md_filename = f"{basename}.md"
    md_path = os.path.join(output_dir, md_filename)

    os.makedirs(output_dir, exist_ok=True)
    with open(md_path, "w") as f:
        f.write(md_content)

    return md_path


def convert_all(input_dir: str, output_dir: str, dry_run: bool = False) -> None:
    """Convert all JSON files in input_dir to Markdown in output_dir."""
    json_files = sorted(Path(input_dir).glob("*.json"))

    if not json_files:
        print(f"No JSON files found in {input_dir}/")
        return

    print(f"Found {len(json_files)} JSON files in {input_dir}/\n")

    if dry_run:
        print(f"{'#':<4} {'Filename':<50} {'Agent':<25} {'Runs':>5} {'Created'}")
        print("-" * 100)
        for i, jf in enumerate(json_files, 1):
            with open(jf) as f:
                s = json.load(f)
            agent_name = "N/A"
            ad = s.get("agent_data")
            if ad and isinstance(ad, dict):
                agent_name = ad.get("name", s.get("agent_id", "N/A"))
            runs = s.get("runs") or []
            completed = sum(1 for r in runs if r.get("status") == "COMPLETED")
            created = (
                ts_to_iso(s.get("created_at"))[:19] if s.get("created_at") else "N/A"
            )
            print(f"{i:<4} {jf.name:<50} {agent_name:<25} {completed:>5} {created}")
        return

    converted = 0
    skipped = 0
    for i, jf in enumerate(json_files, 1):
        out_path = os.path.join(output_dir, f"{jf.stem}.md")
        if os.path.exists(out_path):
            skipped += 1
            continue

        try:
            md_path = convert_file(str(jf), output_dir)
            with open(jf) as f:
                s = json.load(f)
            agent_name = (
                s.get("agent_data", {}).get("name", s.get("agent_id", "?"))
                if s.get("agent_data")
                else s.get("agent_id", "?")
            )
            runs = s.get("runs") or []
            completed = sum(1 for r in runs if r.get("status") == "COMPLETED")
            print(
                f"  [{i}/{len(json_files)}] {jf.name}  ({agent_name}, {completed} runs)"
            )
            converted += 1
        except Exception as e:
            print(f"  [{i}/{len(json_files)}] {jf.name}  ERROR: {e}")

    print(f"\n✓ Converted {converted} sessions to {output_dir}/")
    if skipped:
        print(f"  ({skipped} skipped — files already exist)")


def main():
    dry_run = "--dry-run" in sys.argv
    file_arg = None
    for arg in sys.argv[1:]:
        if arg == "--dry-run":
            continue
        if arg == "--file":
            continue
        if not arg.startswith("-"):
            file_arg = arg

    if file_arg:
        json_path = (
            file_arg if os.path.exists(file_arg) else os.path.join(INPUT_DIR, file_arg)
        )
        if not os.path.exists(json_path):
            print(f"File not found: {json_path}")
            sys.exit(1)
        md_path = convert_file(json_path, OUTPUT_DIR)
        print(f"✓ Converted → {md_path}")
    else:
        convert_all(INPUT_DIR, OUTPUT_DIR, dry_run=dry_run)


if __name__ == "__main__":
    main()
