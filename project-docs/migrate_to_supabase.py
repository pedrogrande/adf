#!/usr/bin/env python3
"""
Migrate data from local Docker PostgreSQL to Supabase.

Reads from: postgresql://ai:ai@localhost:5532/ai
Writes to:  Supabase (via pooler session-mode connection)

Usage:
    pip install psycopg2-binary
    python migrate_to_supabase.py
"""

import os
import sys
import psycopg2
import psycopg2.extras

# Source: local Docker PostgreSQL
LOCAL_DSN = "postgresql://ai:ai@localhost:5532/ai"

# Target: Supabase pooler (session mode) — uses direct connection for migration
# The pooler session-mode URL format:
SUPABASE_PASSWORD = os.environ.get("SUPABASE_PASSWORD", "KttqF8qCVUxWqPPa")
SUPABASE_PROJECT = os.environ.get("SUPABASE_PROJECT", "hlydtvtkscdbjrcjekdn")

# Direct connection (for migration — not for app runtime)
SUPABASE_DSN = (
    f"postgresql://postgres.{SUPABASE_PROJECT}:{SUPABASE_PASSWORD}"
    f"@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"
)

# Tables to migrate, in dependency order (respecting FK constraints)
# Public schema tables (all empty locally, but include for completeness)
PUBLIC_TABLES = [
    "users",
    "design_system",
    "template_definition",
    "template_section",
    "template_question",
    "template_dependency",
    "document_instance",
    "collaborator",
    "response",
    "response_history",
    "generated_document",
    "open_decision",
    "readiness_check",
    "cross_reference",
    "audit_event",
]

# AI schema tables — ordered by dependency
AI_TABLES = [
    "agno_components",
    "agno_component_configs",
    "agno_component_links",
    "agno_docs",
    "agno_sessions",
    "agno_approvals",
    "agno_knowledge",
    "agno_learnings",
    "agno_memories",
    "agno_metrics",
    "agno_schedules",
    "agno_schedule_runs",
    "agno_eval_runs",
    "agno_schema_versions",
    "cawdp_sessions",
    "document_registry",
    "focus_assessments",
    "idea_backlog",
    "ingestion_queue",
    "librarian_docs",
    "opportunities",
    "priorities",
    "scout_call_log",
]

BATCH_SIZE = 100


def get_connection(dsn):
    """Create a psycopg2 connection."""
    conn = psycopg2.connect(dsn)
    conn.autocommit = False
    return conn


def get_table_row_count(cur, schema, table):
    """Get row count for a table."""
    cur.execute(f'SELECT COUNT(*) FROM {schema}."{table}"')
    return cur.fetchone()[0]


def get_table_columns(cur, schema, table):
    """Get column names for a table, ordered by ordinal position."""
    cur.execute(
        """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = %s AND table_name = %s
        ORDER BY ordinal_position
        """,
        (schema, table),
    )
    return [row[0] for row in cur.fetchall()]


def migrate_table(src_cur, dst_cur, src_conn, dst_conn, schema, table):
    """Migrate a single table from source to destination."""
    full_table = f'{schema}."{table}"'

    # Get row count from source
    src_count = get_table_row_count(src_cur, schema, table)
    if src_count == 0:
        print(f"  {schema}.{table}: 0 rows — skipping")
        return 0

    # Get columns
    columns = get_table_columns(src_cur, schema, table)
    col_list = ", ".join(f'"{c}"' for c in columns)
    placeholders = ", ".join(["%s"] * len(columns))

    # Read from source in batches
    src_cur.execute(f"SELECT {col_list} FROM {full_table}")
    total_migrated = 0

    while True:
        rows = src_cur.fetchmany(BATCH_SIZE)
        if not rows:
            break

        # Insert into destination
        insert_sql = f"INSERT INTO {full_table} ({col_list}) VALUES ({placeholders})"
        try:
            dst_cur.executemany(insert_sql, rows)
            dst_conn.commit()
            total_migrated += len(rows)
            print(f"  {schema}.{table}: {total_migrated}/{src_count} rows migrated")
        except Exception as e:
            dst_conn.rollback()
            print(f"  {schema}.{table}: ERROR inserting batch: {e}")
            # Try row-by-row for problematic data
            for row in rows:
                try:
                    dst_cur.execute(insert_sql, row)
                    dst_conn.commit()
                    total_migrated += 1
                except Exception as e2:
                    dst_conn.rollback()
                    print(f"    Skipped row: {e2}")

    return total_migrated


def main():
    print("Connecting to local PostgreSQL...")
    src_conn = get_connection(LOCAL_DSN)
    src_cur = src_conn.cursor()

    print("Connecting to Supabase...")
    dst_conn = get_connection(SUPABASE_DSN)
    dst_cur = dst_conn.cursor()

    # Set search path on destination
    dst_cur.execute("SET search_path TO public, ai, extensions;")
    dst_conn.commit()

    total_rows = 0

    print("\n--- Migrating public schema ---")
    for table in PUBLIC_TABLES:
        count = migrate_table(src_cur, dst_cur, src_conn, dst_conn, "public", table)
        total_rows += count

    print("\n--- Migrating ai schema ---")
    for table in AI_TABLES:
        count = migrate_table(src_cur, dst_cur, src_conn, dst_conn, "ai", table)
        total_rows += count

    print(f"\n✅ Migration complete! Total rows migrated: {total_rows}")

    # Update embedded db_url references in agno_component_configs
    print("\n--- Updating embedded localhost references in agno_component_configs ---")
    try:
        dst_cur.execute(
            """
            UPDATE ai.agno_component_configs
            SET config = REPLACE(
                config::text,
                'postgresql+psycopg://ai:ai@localhost:5532/ai',
                %s
            )::jsonb
            WHERE config::text LIKE '%%localhost:5532%%'
        """,
            (
                f"postgresql+psycopg://postgres.{SUPABASE_PROJECT}:{SUPABASE_PASSWORD}@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres",
            ),
        )
        updated = dst_cur.rowcount
        dst_conn.commit()
        print(f"  Updated {updated} rows in agno_component_configs")
    except Exception as e:
        dst_conn.rollback()
        print(f"  Warning: Could not update embedded URLs: {e}")

    # Verify
    print("\n--- Verification ---")
    for schema, tables in [("public", PUBLIC_TABLES), ("ai", AI_TABLES)]:
        for table in tables:
            src_count = get_table_row_count(src_cur, schema, table)
            dst_count = get_table_row_count(dst_cur, schema, table)
            status = "✅" if src_count == dst_count else "❌"
            if src_count > 0:
                print(f"  {status} {schema}.{table}: {dst_count}/{src_count}")

    src_cur.close()
    src_conn.close()
    dst_cur.close()
    dst_conn.close()
    print("\nDone!")


if __name__ == "__main__":
    main()
