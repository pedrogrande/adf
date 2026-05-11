"""
Export a single Agno session from Postgres to human-readable Markdown + JSON.

Usage:
    python export_session.py <session_id>
    python export_session.py --list              # list available sessions
    python export_session.py --latest             # export the most recent session
    python export_session.py --latest N           # export the N most recent sessions
"""

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import create_engine, inspect, text

DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"
OUTPUT_DIR = "exported_agno_sessions"


def get_engine():
    return create_engine(DB_URL)


def ts_to_iso(ts: Optional[int]) -> str:
    """Convert Unix timestamp to ISO 8601 string."""
    if ts is None:
        return "N/A"
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def truncate(val: Any, max_len: int = 2000) -> str:
    s = str(val)
    if len(s) > max_len:
        return s[:max_len] + f"\n... [truncated, {len(s)} chars total]"
    return s


def list_sessions(limit: int = 20):
    """Print a table of available sessions."""
    engine = get_engine()
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text(
                    """
            SELECT session_id, session_type, agent_id, 
                   agent_data->>'name' as agent_name,
                   jsonb_array_length(runs) as run_count,
                   created_at
            FROM agno_sessions 
            WHERE runs IS NOT NULL
            ORDER BY created_at DESC
            LIMIT :limit
        """
                ),
                {"limit": limit},
            )
            .mappings()
            .all()
        )

    print(
        f"\n{'Session ID':<38} {'Type':<8} {'Agent':<22} {'Name':<25} {'Runs':>5} {'Created'}"
    )
    print("-" * 120)
    for r in rows:
        print(
            f"{r['session_id']:<38} "
            f"{r['session_type']:<8} "
            f"{r['agent_id'] or 'N/A':<22} "
            f"{r['agent_name'] or 'N/A':<25} "
            f"{r['run_count']:>5} "
            f"{ts_to_iso(r['created_at'])[:19]}"
        )


def export_session(session_id: str) -> str:
    """Export a single session to Markdown + JSON. Returns the output path."""
    engine = get_engine()
    with engine.connect() as conn:
        row = (
            conn.execute(
                text(
                    """
            SELECT * FROM agno_sessions WHERE session_id = :sid
        """
                ),
                {"sid": session_id},
            )
            .mappings()
            .first()
        )

    if not row:
        print(f"Session {session_id} not found.")
        sys.exit(1)

    # Build Python dict from the row
    session: Dict[str, Any] = {}
    for k, v in row.items():
        if v is None:
            session[k] = None
        elif k in ("created_at", "updated_at") and isinstance(v, int):
            session[k] = ts_to_iso(v)
        elif isinstance(v, (dict, list)):
            session[k] = v
        else:
            session[k] = str(v)

    # Extract metadata
    sid = session["session_id"]
    session_type = session["session_type"]
    agent_id = session.get("agent_id") or "unknown"
    agent_name = agent_id
    if session.get("agent_data") and isinstance(session["agent_data"], dict):
        agent_name = session["agent_data"].get("name", agent_id)

    user_id = session.get("user_id") or "N/A"
    created_at = session.get("created_at", "N/A")
    updated_at = session.get("updated_at", "N/A")
    runs = session.get("runs") or []

    # ── Build Markdown ──────────────────────────────────────
    md = []
    md.append(f"# Session: {sid}")
    md.append("")
    md.append("## Metadata")
    md.append("")
    md.append(f"| Field | Value |")
    md.append(f"|-------|-------|")
    md.append(f"| **Session ID** | `{sid}` |")
    md.append(f"| **Type** | {session_type} |")
    md.append(f"| **Agent** | {agent_name} (`{agent_id}`) |")
    md.append(f"| **User** | {user_id} |")
    md.append(f"| **Created** | {created_at} |")
    md.append(f"| **Updated** | {updated_at} |")
    md.append(f"| **Runs** | {len(runs)} |")
    md.append("")

    # Agent config summary
    agent_data = session.get("agent_data")
    if agent_data and isinstance(agent_data, dict):
        md.append("### Agent Configuration")
        md.append("")
        model_info = agent_data.get("model", {})
        if isinstance(model_info, dict):
            md.append(
                f"- **Model**: {model_info.get('id', 'N/A')} ({model_info.get('provider', 'N/A')})"
            )
        md.append(f"- **Tools**: {', '.join(agent_data.get('tools', [])) or 'N/A'}")
        instructions = agent_data.get("instructions", "")
        if instructions:
            md.append(f"- **Instructions**: {truncate(instructions, 300)}")
        md.append("")

    # Session state
    session_data = session.get("session_data")
    if session_data and isinstance(session_data, dict):
        state = session_data.get("session_state", {})
        if state:
            md.append("### Session State")
            md.append("")
            for k, v in state.items():
                md.append(f"- **{k}**: {truncate(v, 200)}")
            md.append("")

    # ── Runs ────────────────────────────────────────────────
    md.append("## Runs")
    md.append("")

    for i, run in enumerate(runs):
        run_id = run.get("run_id", f"run-{i}")
        status = run.get("status", "UNKNOWN")
        model = run.get("model", "N/A")
        provider = run.get("model_provider", "N/A")
        created = ts_to_iso(run.get("created_at"))
        metrics = run.get("metrics", {})
        duration = (
            metrics.get("duration", "N/A") if isinstance(metrics, dict) else "N/A"
        )

        md.append(f"### Run {i + 1}: `{run_id}`")
        md.append("")
        md.append(f"| Field | Value |")
        md.append(f"|-------|-------|")
        md.append(f"| **Status** | {status} |")
        md.append(f"| **Model** | {model} ({provider}) |")
        md.append(f"| **Created** | {created} |")
        md.append(f"| **Duration** | {duration}s |")
        md.append("")

        # Input
        inp = run.get("input", {})
        input_content = (
            inp.get("input_content", "") if isinstance(inp, dict) else str(inp)
        )
        if input_content:
            md.append("#### Input")
            md.append("")
            if isinstance(input_content, list):
                for msg in input_content:
                    if isinstance(msg, dict):
                        role = msg.get("role", "unknown")
                        content = msg.get("content", "")
                        md.append(f"**[{role}]**")
                        md.append("")
                        md.append(truncate(content, 2000))
                        md.append("")
            else:
                md.append(truncate(input_content, 2000))
                md.append("")

        # Output / Content
        content = run.get("content", "")
        if content:
            md.append("#### Output")
            md.append("")
            md.append(truncate(content, 4000))
            md.append("")

        # Events (tool calls, etc.)
        events = run.get("events", [])
        if events:
            tool_events = [e for e in events if e.get("event") == "ToolCall"]
            if tool_events:
                md.append("#### Tool Calls")
                md.append("")
                for te in tool_events:
                    tool_name = te.get(
                        "tool_name", te.get("content", {}).get("tool_name", "unknown")
                    )
                    md.append(f"- `{tool_name}`")
                md.append("")

        md.append("---")
        md.append("")

    # ── Write files ─────────────────────────────────────────
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Sanitize agent_name for filename
    safe_name = agent_name.lower().replace(" ", "-").replace("'", "")[:40]
    md_filename = f"{safe_name}_{sid[:8]}.md"
    json_filename = f"{safe_name}_{sid[:8]}.json"

    md_path = os.path.join(OUTPUT_DIR, md_filename)
    json_path = os.path.join(OUTPUT_DIR, json_filename)

    with open(md_path, "w") as f:
        f.write("\n".join(md))

    with open(json_path, "w") as f:
        json.dump(session, f, indent=2, default=str)

    print(f"✓ Markdown → {md_path}")
    print(f"✓ JSON     → {json_path}")
    return md_path


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)

    arg = sys.argv[1]

    if arg == "--list":
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        list_sessions(limit)
    elif arg == "--latest":
        count = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        engine = get_engine()
        with engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        """
                SELECT session_id FROM agno_sessions 
                ORDER BY created_at DESC LIMIT :limit
            """
                    ),
                    {"limit": count},
                )
                .mappings()
                .all()
            )
        for r in rows:
            export_session(r["session_id"])
    else:
        export_session(arg)


if __name__ == "__main__":
    main()
