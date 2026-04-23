#!/usr/bin/env python3
"""
Generate SQL INSERT statements from local PostgreSQL for Supabase migration.
Outputs SQL files that can be executed via Supabase MCP execute_sql.
"""

import json
import psycopg2
import psycopg2.extras

LOCAL_DSN = "postgresql://ai:ai@localhost:5532/ai"

# Tables with data to migrate (in dependency order)
TABLES = [
    ("ai", "agno_component_configs"),
    ("ai", "agno_memories"),
    ("ai", "agno_sessions"),
    ("ai", "agno_docs"),
]


def escape_sql_value(val):
    """Convert a Python value to a SQL literal."""
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, dict):
        # JSONB - escape single quotes
        return "'" + json.dumps(val, ensure_ascii=False).replace("'", "''") + "'::jsonb"
    if isinstance(val, str):
        # Check if it looks like a vector string
        if val.startswith("[") and val.endswith("]"):
            return "'" + val.replace("'", "''") + "'"
        return "'" + val.replace("'", "''").replace("\\", "\\\\") + "'"
    return "'" + str(val).replace("'", "''") + "'"


def main():
    conn = psycopg2.connect(LOCAL_DSN)
    conn.autocommit = True
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    for schema, table in TABLES:
        full_table = f'{schema}."{table}"'
        cur.execute(f"SELECT * FROM {full_table}")
        rows = cur.fetchall()
        if not rows:
            print(f"-- {schema}.{table}: 0 rows, skipping")
            continue

        columns = list(rows[0].keys())
        col_list = ", ".join(f'"{c}"' for c in columns)

        output_file = f"/tmp/supabase_{schema}_{table}.sql"
        with open(output_file, "w") as f:
            f.write(f"-- Migration data for {schema}.{table} ({len(rows)} rows)\n")
            f.write(f"INSERT INTO {full_table} ({col_list}) VALUES\n")

            values_list = []
            for i, row in enumerate(rows):
                values = []
                for col in columns:
                    val = row[col]
                    if col == "embedding":
                        # Vector type - need extensions.vector cast
                        if val is not None:
                            # Convert numpy array or list to string format
                            if hasattr(val, "tolist"):
                                vec_str = (
                                    "[" + ",".join(str(v) for v in val.tolist()) + "]"
                                )
                            elif isinstance(val, str):
                                vec_str = val
                            else:
                                vec_str = "[" + ",".join(str(v) for v in val) + "]"
                            values.append(f"'{vec_str}'::extensions.vector")
                        else:
                            values.append("NULL")
                    elif col in (
                        "config",
                        "session_data",
                        "memory",
                        "metadata",
                    ) and isinstance(val, (dict, str)):
                        if isinstance(val, dict):
                            values.append(escape_sql_value(val))
                        elif isinstance(val, str):
                            # Try to parse as JSON first
                            try:
                                parsed = json.loads(val)
                                values.append(escape_sql_value(parsed))
                            except (json.JSONDecodeError, TypeError):
                                values.append(escape_sql_value(val))
                        else:
                            values.append(escape_sql_value(val))
                    else:
                        values.append(escape_sql_value(val))

                if i < len(rows) - 1:
                    values_list.append(f"({', '.join(values)}),")
                else:
                    values_list.append(f"({', '.join(values)});")

            f.write("\n".join(values_list))
            f.write("\n")

        print(f"✅ {schema}.{table}: {len(rows)} rows → {output_file}")

    cur.close()
    conn.close()
    print("\nDone! SQL files written to /tmp/")


if __name__ == "__main__":
    main()
