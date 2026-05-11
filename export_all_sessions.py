"""
Export all Agno sessions from Postgres as individual JSON files.

Usage:
    python export_all_sessions.py                  # export all sessions
    python export_all_sessions.py --dry-run        # list sessions without writing files
"""

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import create_engine, text

DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"
OUTPUT_DIR = "exported_agno_sessions"


def get_engine():
    return create_engine(DB_URL)


def ts_to_iso(ts: Optional[int]) -> str:
    """Convert Unix timestamp to ISO 8601 string."""
    if ts is None:
        return "N/A"
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def row_to_dict(row) -> Dict[str, Any]:
    """Convert a SQLAlchemy mapping row to a JSON-serialisable dict."""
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
    return session


def make_filename(session: Dict[str, Any]) -> str:
    """Build a human-friendly filename: <agent-name>_<session-id-prefix>.json"""
    agent_id = session.get("agent_id") or "unknown"
    agent_name = agent_id
    agent_data = session.get("agent_data")
    if agent_data and isinstance(agent_data, dict):
        agent_name = agent_data.get("name", agent_id)
    safe_name = agent_name.lower().replace(" ", "-").replace("'", "")[:40]
    sid_prefix = session.get("session_id", "unknown")[:8]
    return f"{safe_name}_{sid_prefix}.json"


def export_all(dry_run: bool = False):
    engine = get_engine()
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text(
                    """
            SELECT * FROM agno_sessions ORDER BY created_at ASC
        """
                )
            )
            .mappings()
            .all()
        )

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Found {len(rows)} sessions.\n")

    if dry_run:
        print(f"{'#':<4} {'Filename':<45} {'Agent':<25} {'Type':<8} {'Created'}")
        print("-" * 100)
        for i, row in enumerate(rows, 1):
            session = row_to_dict(row)
            fname = make_filename(session)
            agent_id = session.get("agent_id") or "N/A"
            agent_name = agent_id
            agent_data = session.get("agent_data")
            if agent_data and isinstance(agent_data, dict):
                agent_name = agent_data.get("name", agent_id)
            stype = session.get("session_type", "N/A")
            created = (
                session.get("created_at", "N/A")[:19]
                if session.get("created_at")
                else "N/A"
            )
            print(f"{i:<4} {fname:<45} {agent_name:<25} {stype:<8} {created}")
        return

    exported = 0
    skipped = 0
    for i, row in enumerate(rows, 1):
        session = row_to_dict(row)
        fname = make_filename(session)
        path = os.path.join(OUTPUT_DIR, fname)

        if os.path.exists(path):
            skipped += 1
            continue

        with open(path, "w") as f:
            json.dump(session, f, indent=2, default=str)

        agent_id = session.get("agent_id") or "N/A"
        agent_name = agent_id
        agent_data = session.get("agent_data")
        if agent_data and isinstance(agent_data, dict):
            agent_name = agent_data.get("name", agent_id)
        print(f"  [{i}/{len(rows)}] {fname}  ({agent_name})")
        exported += 1

    print(f"\n✓ Exported {exported} sessions to {OUTPUT_DIR}/")
    if skipped:
        print(f"  ({skipped} skipped — files already exist)")


def main():
    dry_run = "--dry-run" in sys.argv
    export_all(dry_run=dry_run)


if __name__ == "__main__":
    main()
