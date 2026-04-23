#!/usr/bin/env python3
"""
Migrate data from local Docker PostgreSQL to Supabase using the REST API.
Uses PostgREST to insert data since direct psql connection is not available.
"""

import psycopg2
import psycopg2.extras
import json
import urllib.request
import urllib.error
import os
import time

# Source: local Docker PostgreSQL
LOCAL_DSN = "postgresql://ai:ai@localhost:5532/ai"

# Supabase REST API
SUPABASE_URL = "https://hlydtvtkscdbjrcjekdn.supabase.co"
SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImhseWR0dnRrc2NkYmpyY2pla2RuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzY0OTMxMDMsImV4cCI6MjA5MjA2OTEwM30.6SoshwKMaZtK5TNl4RCEdsivr73rMZS_7_ZF53fKDtA"

# Tables to migrate (in dependency order)
TABLES = [
    ("ai", "agno_components"),
    ("ai", "agno_component_configs"),
    ("ai", "agno_memories"),
    ("ai", "agno_sessions"),
    ("ai", "agno_docs"),
]


def supabase_insert(schema, table, rows):
    """Insert rows into Supabase via REST API."""
    url = f"{SUPABASE_URL}/rest/v1/{schema}.{table}"
    headers = {
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }

    data = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return True, resp.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return False, f"HTTP {e.code}: {body[:500]}"
    except Exception as e:
        return False, str(e)


def convert_row_for_api(row, columns, col_types):
    """Convert a psycopg2 row dict to a dict suitable for PostgREST."""
    result = {}
    for col in columns:
        val = row[col]
        if val is None:
            result[col] = None
        elif col_types.get(col) == "vector":
            # Convert vector to string format for Supabase
            if hasattr(val, "tolist"):
                result[col] = "[" + ",".join(str(v) for v in val.tolist()) + "]"
            elif isinstance(val, str):
                result[col] = val
            else:
                result[col] = "[" + ",".join(str(v) for v in val) + "]"
        elif isinstance(val, dict) or isinstance(val, list):
            result[col] = val
        elif hasattr(val, "isoformat"):
            result[col] = val.isoformat()
        else:
            result[col] = val
    return result


def get_column_types(cur, schema, table):
    """Get column types for a table."""
    cur.execute(
        """
        SELECT column_name, udt_name 
        FROM information_schema.columns 
        WHERE table_schema = %s AND table_name = %s
        ORDER BY ordinal_position
    """,
        (schema, table),
    )
    return {row["column_name"]: row["udt_name"] for row in cur.fetchall()}


def main():
    print("Connecting to local PostgreSQL...")
    conn = psycopg2.connect(LOCAL_DSN)
    conn.autocommit = True
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    total_migrated = 0

    for schema, table in TABLES:
        full_table = f'{schema}."{table}"'

        # Get row count
        cur.execute(f"SELECT COUNT(*) FROM {full_table}")
        count = cur.fetchone()["count"]
        if count == 0:
            print(f"  {schema}.{table}: 0 rows — skipping")
            continue

        print(f"\n--- Migrating {schema}.{table} ({count} rows) ---")

        # Get column info
        col_types = get_column_types(cur, schema, table)
        cur.execute(f"SELECT * FROM {full_table}")
        rows = cur.fetchall()
        columns = list(rows[0].keys()) if rows else []

        # Convert rows for API
        api_rows = [convert_row_for_api(row, columns, col_types) for row in rows]

        # Insert in batches of 10
        batch_size = 10
        migrated = 0
        for i in range(0, len(api_rows), batch_size):
            batch = api_rows[i : i + batch_size]
            success, result = supabase_insert(schema, table, batch)
            if success:
                migrated += len(batch)
                print(f"  {schema}.{table}: {migrated}/{count} rows migrated")
            else:
                print(f"  ERROR: {result}")
                # Try one by one
                for row in batch:
                    success, result = supabase_insert(schema, table, [row])
                    if success:
                        migrated += 1
                    else:
                        print(f"    Row error: {result[:200]}")
                time.sleep(0.5)
            time.sleep(0.2)

        total_migrated += migrated
        print(f"  {schema}.{table}: {migrated}/{count} rows migrated")

    cur.close()
    conn.close()
    print(f"\n✅ Migration complete! Total rows migrated: {total_migrated}")


if __name__ == "__main__":
    main()
