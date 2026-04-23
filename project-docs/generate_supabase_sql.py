#!/usr/bin/env python3
"""
Migrate data from local Docker PostgreSQL to Supabase using MCP execute_sql.
Generates SQL files that can be copy-pasted into Supabase SQL editor.
"""

import psycopg2
import psycopg2.extras
import json
import os

LOCAL_DSN = "postgresql://ai:ai@localhost:5532/ai"


def sql_escape(s):
    """Escape a string for SQL single-quoted string literal."""
    if s is None:
        return "NULL"
    return str(s).replace("'", "''")


def json_to_sql_jsonb(val):
    """Convert a Python value to a SQL jsonb literal."""
    if val is None:
        return "NULL"
    # json.dumps will produce valid JSON string
    j = json.dumps(val, ensure_ascii=False)
    # Escape single quotes for SQL
    j = j.replace("'", "''")
    return f"'{j}'::jsonb"


def text_to_sql(val):
    """Convert text to SQL text literal."""
    if val is None:
        return "NULL"
    return f"'{sql_escape(val)}'"


def varchar_to_sql(val):
    """Convert varchar to SQL literal."""
    if val is None:
        return "NULL"
    return f"'{sql_escape(val)}'"


def bigint_to_sql(val):
    """Convert bigint to SQL literal."""
    if val is None:
        return "NULL"
    return str(val)


def vector_to_sql(val):
    """Convert vector to SQL literal."""
    if val is None:
        return "NULL"
    if hasattr(val, "tolist"):
        vec_str = "[" + ",".join(str(v) for v in val.tolist()) + "]"
    elif isinstance(val, str):
        vec_str = val
    else:
        vec_str = "[" + ",".join(str(v) for v in val) + "]"
    return f"'{vec_str}'::extensions.vector"


def generate_memories_sql(cur, output_dir):
    """Generate SQL for agno_memories."""
    cur.execute(
        "SELECT memory_id, agent_id, memory, feedback, input, team_id, user_id, topics, created_at, updated_at FROM ai.agno_memories ORDER BY memory_id"
    )
    rows = cur.fetchall()

    # Batch size of 5
    batch_size = 5
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        values = []
        for row in batch:
            vals = [
                varchar_to_sql(row["memory_id"]),
                varchar_to_sql(row["agent_id"]),
                json_to_sql_jsonb(row["memory"]),
                text_to_sql(row["feedback"]),
                text_to_sql(row["input"]),
                varchar_to_sql(row["team_id"]),
                varchar_to_sql(row["user_id"]),
                json_to_sql_jsonb(row["topics"]),
                bigint_to_sql(row["created_at"]),
                bigint_to_sql(row["updated_at"]),
            ]
            values.append(f"({', '.join(vals)})")

        sql = "INSERT INTO ai.agno_memories (memory_id, agent_id, memory, feedback, input, team_id, user_id, topics, created_at, updated_at) VALUES\n"
        sql += ",\n".join(values) + ";"

        filepath = os.path.join(output_dir, f"memories_{i//batch_size:03d}.sql")
        with open(filepath, "w") as f:
            f.write(sql)
        print(f"  memories batch {i//batch_size}: {len(batch)} rows -> {filepath}")


def generate_component_configs_sql(cur, output_dir):
    """Generate SQL for agno_component_configs."""
    cur.execute(
        "SELECT component_id, version, label, stage, config, notes, created_at, updated_at, deleted_at FROM ai.agno_component_configs ORDER BY component_id, version"
    )
    rows = cur.fetchall()

    # One row at a time since configs are large
    for i, row in enumerate(rows):
        vals = [
            varchar_to_sql(row["component_id"]),
            bigint_to_sql(row["version"]),
            varchar_to_sql(row["label"]),
            varchar_to_sql(row["stage"]),
            json_to_sql_jsonb(row["config"]),
            text_to_sql(row["notes"]),
            bigint_to_sql(row["created_at"]),
            bigint_to_sql(row["updated_at"]),
            bigint_to_sql(row["deleted_at"]),
        ]
        sql = f"INSERT INTO ai.agno_component_configs (component_id, version, label, stage, config, notes, created_at, updated_at, deleted_at) VALUES\n({', '.join(vals)});"

        filepath = os.path.join(output_dir, f"component_configs_{i:03d}.sql")
        with open(filepath, "w") as f:
            f.write(sql)
        print(f"  component_configs row {i}: {filepath}")


def generate_sessions_sql(cur, output_dir):
    """Generate SQL for agno_sessions."""
    cur.execute(
        "SELECT session_id, agent_id, user_id, team_id, session_data, created_at, updated_at FROM ai.agno_sessions ORDER BY session_id"
    )
    rows = cur.fetchall()

    # One row at a time since session_data is large
    for i, row in enumerate(rows):
        vals = [
            varchar_to_sql(row["session_id"]),
            varchar_to_sql(row["agent_id"]),
            varchar_to_sql(row["user_id"]),
            varchar_to_sql(row["team_id"]),
            json_to_sql_jsonb(row["session_data"]),
            bigint_to_sql(row["created_at"]),
            bigint_to_sql(row["updated_at"]),
        ]
        sql = f"INSERT INTO ai.agno_sessions (session_id, agent_id, user_id, team_id, session_data, created_at, updated_at) VALUES\n({', '.join(vals)});"

        filepath = os.path.join(output_dir, f"sessions_{i:03d}.sql")
        with open(filepath, "w") as f:
            f.write(sql)
        print(f"  sessions row {i}: {filepath}")


def generate_docs_sql(cur, output_dir):
    """Generate SQL for agno_docs (with vector embeddings)."""
    cur.execute(
        "SELECT id, name, meta_data, filters, content, embedding, usage, created_at, updated_at, content_hash, content_id FROM ai.agno_docs ORDER BY id"
    )
    rows = cur.fetchall()

    # One row at a time since embeddings are large
    for i, row in enumerate(rows):
        vals = [
            varchar_to_sql(row["id"]),
            varchar_to_sql(row["name"]),
            json_to_sql_jsonb(row["meta_data"]),
            json_to_sql_jsonb(row["filters"]),
            text_to_sql(row["content"]),
            vector_to_sql(row["embedding"]),
            json_to_sql_jsonb(row["usage"]),
            f"'{row['created_at'].isoformat()}'" if row["created_at"] else "NULL",
            f"'{row['updated_at'].isoformat()}'" if row["updated_at"] else "NULL",
            varchar_to_sql(row["content_hash"]),
            varchar_to_sql(row["content_id"]),
        ]
        sql = f"INSERT INTO ai.agno_docs (id, name, meta_data, filters, content, embedding, usage, created_at, updated_at, content_hash, content_id) VALUES\n({', '.join(vals)});"

        filepath = os.path.join(output_dir, f"docs_{i:03d}.sql")
        with open(filepath, "w") as f:
            f.write(sql)

        if i % 10 == 0:
            print(f"  docs row {i}/{len(rows)}")

    print(f"  docs: {len(rows)} rows generated")


def main():
    output_dir = "/tmp/supabase_migration"
    os.makedirs(output_dir, exist_ok=True)

    print("Connecting to local PostgreSQL...")
    conn = psycopg2.connect(LOCAL_DSN)
    conn.autocommit = True
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    print("\n--- Generating agno_memories SQL ---")
    generate_memories_sql(cur, output_dir)

    print("\n--- Generating agno_component_configs SQL ---")
    generate_component_configs_sql(cur, output_dir)

    print("\n--- Generating agno_sessions SQL ---")
    generate_sessions_sql(cur, output_dir)

    print("\n--- Generating agno_docs SQL ---")
    generate_docs_sql(cur, output_dir)

    cur.close()
    conn.close()
    print(f"\n✅ All SQL files written to {output_dir}/")


if __name__ == "__main__":
    main()
