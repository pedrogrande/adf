"""Run all migrations in agentia/db/migrations/ in order."""

import pathlib
import psycopg

DB_DSN = "postgresql://ai:ai@localhost:5532/ai"
MIGRATIONS_DIR = pathlib.Path(__file__).parent / "db" / "migrations"


def run():
    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migration_files:
        print("No migration files found.")
        return

    with psycopg.connect(DB_DSN, autocommit=True) as conn:
        conn.execute("SET search_path TO public")
        for path in migration_files:
            print(f"Applying {path.name} ...")
            sql = path.read_text()
            # psycopg supports multi-statement SQL strings, including DO blocks.
            conn.execute(sql)
            print(f"  Done: {path.name}")

    print("All migrations applied.")


if __name__ == "__main__":
    run()
