"""
Apply Phase 1 database schema for Strategic Innovation advisor team.
Run standalone: python advisor_team/apply_schema.py
"""

import os
from pathlib import Path

import psycopg

# Parse DB connection from shared.py format
# postgresql+psycopg://ai:ai@localhost:5532/ai → psycopg DSN
DB_URL = os.getenv("ADVISOR_DB_URL", "postgresql+psycopg://ai:ai@localhost:5532/ai")
DSN = DB_URL.replace("postgresql+psycopg://", "postgresql://")

# Read schema.sql from same directory as this script
SCHEMA_FILE = Path(__file__).parent / "schema.sql"


def apply_schema():
    """Execute schema.sql and report results."""
    if not SCHEMA_FILE.exists():
        print(f"❌ Schema file not found: {SCHEMA_FILE}")
        return False

    sql = SCHEMA_FILE.read_text()

    try:
        with psycopg.connect(DSN) as conn:
            with conn.cursor() as cur:
                # Execute the entire schema
                print(f"Executing schema from {SCHEMA_FILE}...")
                cur.execute(sql)
                conn.commit()
                print("✓ SQL executed successfully")

                # Verify Phase 1 tables
                phase1_tables = [
                    "priorities",
                    "opportunities",
                    "idea_backlog",
                    "focus_assessments",
                    "scout_call_log",
                ]
                cur.execute(
                    """
                    SELECT tablename FROM pg_tables 
                    WHERE schemaname = current_schema() 
                    AND tablename = ANY(%s)
                    ORDER BY tablename
                """,
                    (phase1_tables,),
                )
                tables = [row[0] for row in cur.fetchall()]

                print("\nPhase 1 tables:")
                all_created = True
                for table in phase1_tables:
                    if table in tables:
                        print(f"  ✓ {table}")
                    else:
                        print(f"  ✗ {table} (not found)")
                        all_created = False

                return all_created

    except Exception as e:
        print(f"❌ Schema application failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = apply_schema()
    exit(0 if success else 1)
